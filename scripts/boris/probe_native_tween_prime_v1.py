"""Same-clock native16 parse-only priming before contact, not attack integration.

The native actor is reached by actual controller/GC updates. Only target
DObjDesc records and C ABI stack/register arguments are host inputs. Native
pose, GObj clock, FP, AObj and heap fields are never patched by the host.
"""
import argparse
import hashlib
from collections import Counter
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.probe_native_jab_chain_v4 import controller,state,code_readset
from scripts.boris.captured_jab_subject_v2 import CapturedBoris129,inventory,safe,sha,need,load
from scripts.boris import native_jab_man_v2 as M
from scripts.humanoid.animation import unpack_pose

REMOVE=0x80008EE4
REMOVE_SHA='02fd7f9a842acf9069528658590e4a254337a40fdc1bc231842ea6156d39b3aa'
PRIOR='d55ca1ce0ff20e897a3d1039ccd7025c2c206f935a4476ac197eebcbebeea98a'
PRIMITIVE_V2_SHA='79a2b7d8f235b9c82eda6d1081b9e7d38cacb6ce8e993be90cf9687bd94f55c6' # Actual passed two-context V2.
CONTINUATION_SHA='86ecffe37dc02141997055aae07d47887348e7df71655ddf96a1bde6c7181633'
PARSE=0x800EC238
ATTACH=0x800C87F4
ATTACH_SPANS=(
 (0x8000BD1C,0x8000BD54,'ebb05eb0f184c957dfaad2907eeb022c5bae318e068848904766e7e40702b355'),
 (0x800C87F4,0x800C88AC,'7590188f451975d5da81ec4e4436bc56a55174c16d0e078917f3f07f39a6fd92'),
 (0x80582E88,0x80582F58,'03fa13640b3ac7b92e5dc001325993e0291f3c2308956b03ddeb2e260a377602'),
 (0x800CDDD8,0x800CDE04,'71a65e79ff307da365249bf9ccdecf016ff5d0bb3de4a2cd5fe3bdba358bc03f'),
 (0x800E07D4,0x800E0830,'147af3acf5dac8dc49f025912369537b2ab5e5ae5282bbde5c5224450da6020c'),
 (0x800EC238,0x800ECCA4,'f1c663e7826c1e2ad288218ffac1e80fed26baa85b1dfbdd4e9b95a0fe205272'))
ENTRY=0x8000E8A8
TRACKS=(1,2,3,5,6,7,8,9,10)
FULL='2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31'


def word_float(x):return struct.unpack('>I',struct.pack('>f',x))[0]
def real(ctx,at):return struct.unpack('>f',ctx.block(at,4))[0]
def f32(x):return struct.unpack('>f',struct.pack('>f',x))[0]


def fp_guard(ctx):
    # Genuine native animation/matrix work may touch FTParts caches. These are
    # the gameplay/status/script/physics inputs that this API does not own.
    spans={'status_motion':(0x24,8),'physics':(0x48,0x30),'kinetics_followup':(0x14C,0x14),
        'move_flags':(0x180,0x14),'motion_flags':(0x198,4),'controller_input':(0x1B0,0x18),
        'motion_scripts':(0x868,0x80),'joint_pointers':(0x8E8,0x78),'figure_heap':(0x9C4,0x10),
        'callbacks':(0x9D4,0x20),'jab_state':(0xB18,8)}
    return {name:ctx.block(ctx.fp+off,n).hex() for name,(off,n) in spans.items()}


def pose_words(ctx,node):return [ctx.q.read(node+off)for off in M.N.TRS]


def f32_ulp(x):
    x=abs(f32(float(x)))
    bits=word_float(x)
    if bits==0:return 2.**-149
    return struct.unpack('>f',(bits+1).to_bytes(4,'big'))[0]-x


def physical_residual(actual,expected,scales):
    """Eight F32 ULPs at operand magnitude, including angular 2pi wrapping.

    This is an explicit arithmetic-roundoff diagnostic, not a mesh/support or
    source-format tolerance. Operand magnitude avoids cancellation at target0.
    """
    errors=[];budgets=[]
    for k,(a,b,s)in enumerate(zip(actual,expected,scales)):
        error=abs(math.remainder(a-b,2*math.pi))if k<3 else abs(a-b)
        magnitude=max(abs(a),abs(b),abs(s),2*math.pi if k<3 else 0.)
        budget=8*f32_ulp(magnitude)
        errors.append(error);budgets.append(budget)
    return dict(errors=errors,F32_roundoff_budgets=budgets,within_budget=all(a<=b for a,b in zip(errors,budgets)))


def body_pool(ctx):
    q=ctx.q;allocated={r['result']for r in q.events if r['name']=='AObj_get'}
    malloc={r['result']for r in q.malloc_rows if r['return_pc']==0x80007E28 and r['args'][:2]==[36,4]}
    need(allocated==malloc,'Every native AObj must have actual36-byte/align4 allocation provenance')
    linked=set();rows=[]
    for i,node in enumerate(ctx.body):
        at=q.read(node+0x6C);tracks=set();aobjs=[]
        while at:
            need(at in allocated and at not in linked,'Foreign/cyclic/aliased native tween AObj')
            linked.add(at);track=q.read(at+4,1);kind=q.read(at+5,1)
            need(track in TRACKS and track not in tracks,'Duplicate/foreign native body track')
            tracks.add(track)
            aobjs.append(dict(address=at,track=track,kind=kind,values=[real(ctx,at+off)for off in(8,0xC,0x10,0x14,0x18,0x1C)]))
            at=q.read(at)
        rows.append(dict(source_joint=i,DObj=node,tracks=sorted(tracks),AObjs=aobjs))
    free=set();at=q.read(M.N.AOBJ_HEAD)
    while at:
        need(at in allocated and at not in free and at not in linked,'Foreign/cyclic/owned native free AObj')
        free.add(at);at=q.read(at)
    need(q.read(M.N.AOBJ_ACTIVE)==len(allocated-free),'Native global AObj active/free accounting differs')
    return linked,dict(body_AObjs=len(linked),global_allocated=len(allocated),global_free=len(free),
                      global_active=q.read(M.N.AOBJ_ACTIVE),body=rows)


def reach(ctx,kind,clock):
    rows=[];settled=0;started=False;second=False
    for tick in range(50):
        s=state(ctx,False);held=0
        if not started and settled>=3:held=0x8000;started=True
        elif kind==0xBF and s['status']==0xBE and s['clock']>=9 and not second:
            held=0x8000;second=True
        raw=controller(ctx,held);ctx.invoke(0x8000A5E4);s=state(ctx)
        rows.append(dict(iteration=tick,input=raw,native=s))
        need(s['kinetics']==0 and s['floor_line']==1 and s['percent']==0 and not any(s['jostle']),
             'Native entry pose has stage/damage/air interference')
        if not started:settled=settled+1 if s['status']==10 else 0
        if s['status']==kind and s['clock']==clock:return rows
        need(s['status']in(10,0xBE,0xBF),'Unexpected native reach status')
    raise ValueError('Actual requested current pose not reached within50 GC updates')


def continue_native16(ctx,view,target_slot,contact,stable,top,target,original):
    """Explicit native API continuation; FP status/moveset scripts stay old.

    API frame arguments and existing compiled File IDs are fixture inputs.
    File/player/attach/removal code executes natively; no pose or clock patch.
    """
    q=ctx.q;start=state(ctx);own,pool_before=body_pool(ctx)
    prime=contact-1
    need(start['clock']==prime and all(r['anim_frame']==prime for r in start['body']),
         'Fresh tween did not reach exactly the current pre-contact3/4 clock')
    result=dict(target_slot=target_slot,contact_clock=contact,priming_clock=prime,before=start,
        old_FP_status_and_event_scripts_remain_authoritative=True,
        attack_integration_or_hit_timing_accepted=False,release_calls=[],steps=[])
    ctx.continuation_partial=result
    for begin,end,digest in ATTACH_SPANS:
        raw=ctx.block(begin,end-begin)
        need(raw==ctx.rom.block(begin,end-begin) and hashlib.sha256(raw).hexdigest()==digest,
             'Effective native attach/player/parser/File/static-mask span differs: '+hex(begin))
    hook=view.labels['StaticPart.skip_static_parts_']
    need(hook==0x80582E88 and view.labels['StaticPart.fix_ftCommonGuardUpdateJoints_']==0x80582F58
         and ctx.body_domain_proof['actual_static_OR_words']==[0,0]
         and q.read(ctx.top+0x10)==ctx.body[0],
         'Actual Boris root/static-mask/attach-hook domain differs')
    mark=len(q.events)
    for i,node in enumerate(ctx.body):
        sp=q.r[29];words=pose_words(ctx,node);ctx.invoke(REMOVE,node)
        result['release_calls'].append(dict(source_joint=i,entry=REMOVE,DObj=node,
            actual_return_PC=q.pc,caller_SP=sp,actual_return_SP=q.r[29]))
        need(q.pc==M.STOP and q.r[29]==sp and pose_words(ctx,node)==words and q.read(node+0x6C)==0,
             'Native tween release did not preserve visible pose/exact return')
    events=q.events[mark:];returned=[r['args'][0]for r in events if r['name']=='AObj_return']
    _,released=body_pool(ctx)
    need(Counter(returned)==Counter(own) and not any(r['name']=='AObj_get'for r in events)
         and released['body_AObjs']==0,'Native tween lifetimes were not each returned exactly once')
    need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top
         and state(ctx)['clock_word']==start['clock_word'],
         'Native tween release changed protected FP/TopN/GObj clock')
    result['tween_AObjs_returned_once']=sorted(returned);result['pool_after_tween_release']=released
    packet=view.bindings[target_slot]['binary'];fid=view.bindings[target_slot]['file']
    need(0<len(packet)<=ctx.anim_size and q.read(ctx.fp+0x9D0)==ctx.anim
         and q.read(ctx.fp+0x9CC)==ctx.anim,'Actual target exceeds its real native figatree allocation/pointer authority')
    relocated,sites=M.N.relocated_packet(packet,ctx.anim)
    sp=q.r[29];mark=len(q.events);value=ctx.invoke(M.N.FILE_FORCE,fid,ctx.anim)
    force=[r for r in q.events[mark:]if r['name']=='File_force']
    need(q.pc==M.STOP and q.r[29]==sp and len(force)==1
         and force[0]['args'][:2]==[fid,ctx.anim] and ctx.block(ctx.anim,len(packet))==relocated,
         'Real File-force target/return/full payload relocation differs')
    need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top
         and all(a['TRS']==b['TRS']for a,b in zip(start['body'],state(ctx)['body']))
         and state(ctx)['clock_word']==start['clock_word'],
         'Native File force changed actor status/pose/clock')
    pointers=[q.read(ctx.anim+4*i)for i in range(26)]
    bounds=list(zip(pointers,pointers[1:]+[ctx.anim+len(packet)]))
    need(len(set(pointers))==26 and pointers[0]==ctx.anim+104
         and all(ctx.anim+104<=a<b<=ctx.anim+len(packet)for a,b in bounds),
         'Complete actual26-track target pointer table is not its authenticated packed domain')
    result['native_File_force']=dict(entry=M.N.FILE_FORCE,File=fid,destination=ctx.anim,
        native_allocation_bytes=ctx.anim_size,packet_bytes=len(packet),packet_sha256=hashlib.sha256(packet).hexdigest(),
        relocation_sites=sites,entire_relocated_payload_exact=True,return_PC=q.pc,return_SP=q.r[29],
        result_v0=value,actual_event=force[0],actual26_track_pointers=pointers)
    sp=q.r[29];mark=len(q.events)
    observed=[];pending=[];callsites=[]
    def close_attach(pc):
        while pending and pc==pending[-1]['return_pc'] and q.r[29]==pending[-1]['SP']:
            row=pending.pop();row['returned']=True
            if row['entry']==0x8000BD1C:
                node=row['args'][0]
                row['after']=dict(cursor=q.read(node+0x70),wait=q.read(node+0x74),
                    frame_word=q.read(node+0x7C),TRS_words=pose_words(ctx,node))
    def observe_attach(pc):
        close_attach(pc)
        if pc==0x800C8854:
            need(q.read(pc)==0x0C002F47,'Actual body attach JAL differs')
            callsites.append(dict(pc=pc,instruction=q.read(pc),target=0x8000BD1C,
                current_DObj_s0=q.r[16],a1_script=q.r[5],a2_frame_word=q.r[6],SP=q.r[29],
                delay_slot_sets_a0=True))
        if pc not in (ATTACH,0x8000BD1C):return
        need(pc not in q.traps and q.read(pc)==ctx.rom.word(pc),'Observed native attach entry is trapped or stale')
        row=dict(entry=pc,args=list(q.r[4:8]),return_pc=q.r[31],SP=q.r[29],returned=False)
        observed.append(row);pending.append(row)
        if pc==0x8000BD1C:
            need(q.r[4]in ctx.body and q.r[5]==pointers[ctx.body.index(q.r[4])]
                 and q.r[6]==word_float(float(prime)) and q.r[31]==0x800C885C,
                 'Actual nested gcAddDObjAnimJoint arguments/return differ')
    old_observer=getattr(q,'native_entry_observer',None)
    old_close=q.movement_close_returns
    result['native_attach_callable_events']=observed
    result['native_attach_JAL_witnesses']=callsites
    q.native_entry_observer=observe_attach;q.movement_close_returns=close_attach
    try:
        ctx.invoke(ATTACH,ctx.body[0],ctx.anim,word_float(float(prime)),0)
    finally:
        q.native_entry_observer=old_observer;q.movement_close_returns=old_close
    need(not pending and len(observed)==26 and all(r['returned']for r in observed)
         and [r['args'][0]for r in observed[1:]]==ctx.body
         and len(callsites)==25 and [r['current_DObj_s0']for r in callsites]==ctx.body,
         'Actual attach did not complete its exact one-root/25-DObj call-return domain')
    attached=state(ctx);_,pool_attached=body_pool(ctx)
    result['native_attach']=dict(entry=ATTACH,a0_root=ctx.body[0],a1_native_figatree=ctx.anim,
        a2_frame_bits=word_float(float(prime)),caller_SP=sp,return_PC=q.pc,return_SP=q.r[29],
        before_GObj_clock=start['clock'],after_GObj_clock=attached['clock'],after=attached)
    need(q.pc==M.STOP and q.r[29]==sp and attached['clock_word']==word_float(float(prime))
         and pool_attached['body_AObjs']==0 and not any(r['name']in('AObj_get','AObj_return')for r in q.events[mark:]),
         'Native attach return/frame assignment or AObj ownership differs')
    need(all(q.read(n+0x70)==pointers[i] and q.read(n+0x74)==0xFEFFFFFF
         and real(ctx,n+0x7C)==prime and pose_words(ctx,n)==pose_words_from_snapshot(start['body'][i])
         for i,n in enumerate(ctx.body)), 'Native attach cursor/CHANGED clock/unchanged pose differs')
    need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top,'Native attach changed protected FP/TopN')
    need(attached['clock_word']==start['clock_word'],
         'Same-clock native attach changed the actual pre-contact GObj clock')
    parser_calls=[];result['native_parse_only_calls']=parser_calls
    for i,node in enumerate(ctx.body):
        sp=q.r[29];cursor_before=q.read(node+0x70);mark=len(q.events)
        ctx.invoke(PARSE,node)
        row=dict(source_joint=i,entry=PARSE,DObj=node,caller_SP=sp,actual_return_PC=q.pc,
            actual_return_SP=q.r[29],cursor_before=cursor_before,cursor_after=q.read(node+0x70),
            actual_anim_frame=real(ctx,node+0x7C),actual_anim_wait_word=q.read(node+0x74),
            GObj_clock_word=q.read(ctx.actor+0x78),TRS_words=pose_words(ctx,node),
            native_AObj_events=q.events[mark:])
        parser_calls.append(row)
        need(q.pc==M.STOP and q.r[29]==sp and real(ctx,node+0x7C)==prime
             and q.read(node+0x74)not in(0xFEFFFFFF,0xFF7FFFFF)
             and bounds[i][0]<=q.read(node+0x70)<=bounds[i][1],
             'Actual parse-only native return/current frame/wait/cursor differs')
        now=state(ctx)
        need(now['clock_word']==start['clock_word'] and fp_guard(ctx)==stable
             and pose_words(ctx,ctx.top)==top
             and all(pose_words(ctx,n)==pose_words_from_snapshot(start['body'][j])for j,n in enumerate(ctx.body)),
             'Native parse-only preparation changed visible tween pose/GObj clock/FP/TopN')
    primed=state(ctx);_,primed_pool=body_pool(ctx)
    result['after_parse_only']=primed;result['pool_after_parse_only']=primed_pool
    need(primed_pool['body_AObjs']==225 and all(r['tracks']==list(TRACKS)for r in primed_pool['body'])
         and all(r['anim_frame']==prime for r in primed['body']),
         'Parse-only preparation did not create its exact ordinary225-AObj current-frame domain')
    result['visible_tween_pose_GObj_clock_FP_TopN_unchanged_by_attach_and_parse']=True
    duration=view.tracks[target_slot][0].duration
    need(all(view.tracks[target_slot][i].duration==duration and not view.tracks[target_slot][i].loop
         for i in range(26)),'Authenticated continuation must have one finite26-track domain')
    result['target_duration']=duration
    first_eof=None
    for update in range(duration-contact+3):
        ctx.invoke(0x800E07D4,ctx.actor)
        current=state(ctx);_,pool=body_pool(ctx)
        eof=all(r['anim_wait_word']==0xFF7FFFFF for r in current['body'])
        clock=duration if eof else contact+update
        if eof and first_eof is None:first_eof=update
        expected=[list(unpack_pose(view.tracks[target_slot][i].sample(clock)))for i in range(25)]
        residual=[physical_residual(r['TRS'],expected[i],
            [max(abs(a),abs(b))for a,b in zip(original['body'][i]['TRS'],target[i])])for i,r in enumerate(current['body'])]
        cursors=[q.read(n+0x70)for n in ctx.body]
        row=dict(native_player_update=update,native=current,eof=eof,reference_packet_clock=clock,
            residual=residual,pool=pool,animation_cursors=cursors,
            event_scripts_unchanged=fp_guard(ctx)==stable)
        result['steps'].append(row)
        need(all(r['within_budget']for r in residual),'Actual native16 continuation differs from its authenticated target pose')
        need(eof==(update>=duration-contact) and current['clock']==(0. if eof else float(contact+update))
             and all(r['anim_frame']==(0. if eof else float(contact+update))for r in current['body']),
             'Native target clock/finite EOF schedule differs; keep actual observation')
        need(all(a<=p<=b and p%2==0 for p,(a,b)in zip(cursors,bounds[:25])),
             'Native16 script cursor escaped its exact compiled target track')
        need(pool['body_AObjs']==225 and all(r['tracks']==list(TRACKS)for r in pool['body']),
             'Actual continued packet lacks the exact225 ordinary initialized body AObjs')
        need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top,'Native continuation changed protected gameplay/status/FP/scripts/physics')
        need(ctx.block(ctx.anim,len(packet))==relocated,'Native player altered the authenticated target packet')
        ctx.check()
    result.update(passed=True,first_ordinary_contact_match=all(r['within_budget']for r in result['steps'][0]['residual']),
        first_EOF_update=first_eof,
        native_frame_assignment_is_an_explicit_API_input=True,
        moveset_scripts_advanced=False,automatic_original_motion_resume=False,
        attachment_does_not_change_FP_motion_or_status=True)
    return result


def pose_words_from_snapshot(row):return [word_float(v)for v in row['TRS']]


def context(view,length,old_status,old_clock,target_slot,target_tick):
    ctx=M.ManContext(view,1);q=ctx.q
    data=dict(facing=1,length=length,rate_kind=0,target_slot=target_slot,target_tick=target_tick,
              actor=ctx.actor,FP=ctx.fp,body_domain_proof=ctx.body_domain_proof,steps=[])
    try:
        need(ctx.block(ENTRY,0x8000EC64-ENTRY)==ctx.rom.block(ENTRY,0x8000EC64-ENTRY),
             'Entire effective native tween primitive differs from captured text')
        remove_text=ctx.block(REMOVE,0x60)
        need(remove_text==ctx.rom.block(REMOVE,0x60) and hashlib.sha256(remove_text).hexdigest()==REMOVE_SHA,
             'Entire native gcRemoveAObjFromDObj text differs from the proved primary/compiled span')
        need(q.read(0x8003DD64)==ctx.rom.word(0x8003DD64)==0xFF7FFFFF,
             'Actual native removal NULL sentinel differs')
        data['native_remove_text_sha256']=hashlib.sha256(remove_text).hexdigest()
        data['real_controller_reach']=reach(ctx,old_status,old_clock)
        original=state(ctx);stable=fp_guard(ctx);top=pose_words(ctx,ctx.top)
        data['before']=original;data['FP_guard_before']=stable
        own,pool_before=body_pool(ctx);data['pool_before']=pool_before
        need(pool_before['body_AObjs']==225,'Actual ordinary current actor lacks its225 initialized body AObjs')
        target=[list(unpack_pose(view.tracks[target_slot][i].sample(target_tick)))for i in range(25)]
        # Fixed fixture descriptor inputs, authenticated by the unchanged
        # compiled target packet. Layout is id,DL,translation,rotation,scale.
        desc=0x81002000;raw=b''.join(struct.pack('>II9f',view.profile['joints'][i]['kind_depth'],0,
            *v[3:6],*v[:3],*v[6:9])for i,v in enumerate(target))
        for i,byte in enumerate(raw):q.write(desc+i,byte,1)
        data['target_descriptor']=dict(base=desc,bytes=len(raw),raw_hex=raw.hex(),
            compiled_File=view.bindings[target_slot]['file'],compiled_packet_sha256=sha(view.package/'animations'/f'{target_slot}.bin'),
            target_TRS=target,host_fixture_input_only=True)
        # Native contouring changes visible leg DObjs after their AObjs were
        # applied. E8A8 prefers live old AObjs, so release them natively first.
        # No transform, cursor, FP or GObj clock is supplied by the host here.
        remove_calls=[];remove_mark=len(q.events)
        for i,node in enumerate(ctx.body):
            old_words=pose_words(ctx,node);sp=q.r[29];mark=len(q.events)
            old_addresses=[r['address']for r in pool_before['body'][i]['AObjs']]
            result=ctx.invoke(REMOVE,node)
            events=q.events[mark:]
            returned=[r['args'][0]for r in events if r['name']=='AObj_return']
            row=dict(source_joint=i,DObj=node,entry=REMOVE,caller_SP=sp,
                actual_return_PC=q.pc,actual_return_SP=q.r[29],result_v0=result,
                original_AObjs=old_addresses,returned_AObjs=returned,
                transform_words_before=old_words,transform_words_after=pose_words(ctx,node),
                actual_AObj_head=q.read(node+0x6C),actual_anim_wait_word=q.read(node+0x74))
            remove_calls.append(row)
            data['native_remove_calls']=remove_calls
            need(q.pc==M.STOP and q.r[29]==sp,'Native curve release lacks its exact entry/return stack boundary')
            need(Counter(returned)==Counter(old_addresses) and not any(r['name']=='AObj_get'for r in events),
                 'Native curve release did not return exactly its original owned AObjs')
            need(q.read(node+0x6C)==0 and q.read(node+0x74)==0xFF7FFFFF and pose_words(ctx,node)==old_words,
                 'Native curve release changed visible TRS or did not reach its native NULL state')
        removed=state(ctx);_,pool_removed=body_pool(ctx)
        data['after_native_remove']=removed;data['pool_after_native_remove']=pool_removed
        need(all(a['TRS']==b['TRS']for a,b in zip(original['body'],removed['body']))
             and removed['clock_word']==original['clock_word'] and fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top,
             'Native curve removal changed post-Map DObj pose/GObj clock/protected FP/TopN')
        returned=[r['args'][0]for r in q.events[remove_mark:]if r['name']=='AObj_return']
        need(Counter(returned)==Counter(own) and pool_removed['body_AObjs']==0
             and pool_before['global_active']-pool_removed['global_active']==len(own),
             'Native curve removal failed exact complete original ownership accounting')
        event_mark=len(q.events);calls=[]
        for i,node in enumerate(ctx.body):
            sp=q.r[29]
            need(q.region(sp+0x10,20)is not None,'Declared native C argument stack window missing')
            for off,value in((0x10,0),(0x14,word_float(float(length))),(0x18,0),(0x1C,0),(0x20,0)):
                q.write(sp+off,value)
            result=ctx.invoke(ENTRY,node,0,0,desc+44*i)
            calls.append(dict(source_joint=i,DObj=node,entry=ENTRY,caller_SP=sp,
                a1_target_animation_list=0,a2_anim_frame_bits=0,a3_descriptor=desc+44*i,
                rate_kind=0,length=length,returned_f0_word=q.f[0],result_v0=result))
        data['native_primitive_calls']=calls
        after=state(ctx);data['immediately_after_API']=after
        immediate=all(a['TRS']==b['TRS']for a,b in zip(original['body'],after['body']))
        need(immediate,'Native descriptor construction changed DObj transforms before its player application')
        need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top,'Native primitive altered protected FP/gameplay TopN')
        need(all(q.read(node+0x70)==0 for node in ctx.body),'Native primitive retained an unexpected script cursor')
        _,pool_tween=body_pool(ctx);data['pool_after_API']=pool_tween
        returned=[r['args'][0]for r in q.events[event_mark:]if r['name']=='AObj_return']
        need(not returned,'Descriptor-only utility unexpectedly returned old AObjs after their complete native release')
        need(all(a['kind']==2 for row in pool_tween['body']for a in row['AObjs']), 'Fixed mode0 created a non-linear tween track')
        initial_ok=final_ok=False;all_linear=True
        for tick in range(length):
            ctx.invoke(0x800E07D4,ctx.actor) # Actual native16 parser/apply, no moveset/physics/scheduler step.
            current=state(ctx);_,pool_now=body_pool(ctx)
            checks=[];linear_checks=[]
            expected=original['body']if tick==0 else None
            for i,row in enumerate(current['body']):
                reference=(expected[i]['TRS']if expected else target[i])
                checks.append(physical_residual(row['TRS'],reference,
                    [max(abs(a),abs(b))for a,b in zip(original['body'][i]['TRS'],target[i])]))
                predicted=list(original['body'][i]['TRS'])
                for obj in pool_tween['body'][i]['AObjs']:
                    channel=TRACKS.index(obj['track']);values=obj['values']
                    predicted[channel]=f32(values[2]+f32(min(tick,length)*values[4]))
                linear_checks.append(physical_residual(row['TRS'],predicted,
                    [max(abs(a),abs(b))for a,b in zip(original['body'][i]['TRS'],target[i])]))
            all_linear=all_linear and all(x['within_budget']for x in linear_checks)
            if tick==0:initial_ok=all(x['within_budget']for x in checks)
            if tick==length:final_ok=all(x['within_budget']for x in checks)
            need(fp_guard(ctx)==stable and pose_words(ctx,ctx.top)==top,'Player API changed protected status/moveset/physics/TopN')
            ctx.check()
            data['steps'].append(dict(tween_update=tick,native=current,pool=pool_now,
                reference=('original_current_pose'if tick==0 else 'contact_target'),residual=checks,
                actual_AObj_linear_formula_residual=linear_checks,
                cursor_words=[q.read(n+0x70)for n in ctx.body]))
        need(initial_ok and all_linear,
             'Fresh primitive current-pose/formula guard failed before same-clock priming')
        data['native16_continuation']=continue_native16(ctx,view,target_slot,target_tick,stable,top,target,original)
        final_ok=data['native16_continuation']['first_ordinary_contact_match']
        live,pool_end=body_pool(ctx)
        need(ctx.block(desc,len(raw))==raw,'Native API altered its target descriptor inputs')
        after_primitive_guard=fp_guard(ctx)
        mark=len(q.events);ctx.invoke(0x800D78E8,ctx.actor);ctx.actor_alive=False
        returned=[r['args'][0]for r in q.events[mark:]if r['name']=='AObj_return']
        need(all(returned.count(at)==1 for at in live),'Actual destroy did not return each current tween body AObj once')
        fp=ctx.invoke(0x800D7594);need(fp==ctx.fp,'Actual native FP free-pool roundtrip differs')
        ctx.invoke(0x800D75EC,fp);ctx.check()
        data.update(passed=initial_ok and final_ok and all_linear,execution_and_ownership_guards_passed=True,
            native_remove_preserved_current_DObj_pose_and_clocks=True,original_AObjs_natively_returned_once=len(own),
            immediate_pose_unchanged=immediate,first_applied_current_pose_within_F32_budget=initial_ok,
            next_ordinary_native16_contact_within_F32_budget=final_ok,per_update_native_linear_formula_passed=all_linear,
            FP_guard_after_primitive=after_primitive_guard,
            native_teardown=dict(current_body_AObjs_returned_once=len(live),actual_returns=len(returned),
                global_active_after=q.read(M.N.AOBJ_ACTIVE),FP_pool_roundtrip=True),
            real_native_allocations=q.malloc_rows,native_events=q.events,
            GObj_clock_after_native_API=after['clock'],native_global_clocks=[r['native']['clock']for r in data['steps']],
            native_curves_resumed_automatically=False,attack_timing_or_integration_accepted=False)
        return data
    except BaseException as e:
        data.update(passed=False,error=repr(e),traceback=traceback.format_exc(),
            native16_continuation=getattr(ctx,'continuation_partial',None),fault=dict(PC=q.pc,RA=q.r[31],SP=q.r[29],
            GPR=list(q.r),pending=q.pending,allocation=q.allocation_observation),real_native_allocations=q.malloc_rows)
        e.primitive_partial=data;raise
    finally:ctx.restore_controller()


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','package','readiness','baseline-readiness','baseline-native','prior-primitive','primitive-v2','continuation','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();started=time.monotonic()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole lease required')
    need(PRIMITIVE_V2_SHA is not None,'DISABLED: actual successful V2 primitive pin is pending')
    out=safe(a.output);cap=safe(a.capture);package=safe(a.package)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris')and not out.is_relative_to(cap)
         and not out.is_relative_to(package),'Fresh disjoint own primitive output required')
    ready=load(a.readiness);oldready=load(a.baseline_readiness);native=load(a.baseline_native)
    need(ready['schema']=='boris-native16-same-clock-priming-readiness-v1' and sha(a.baseline_native)==FULL
         and native['passed']is True,'Actual completed native baseline/own readiness required')
    need(sha(a.prior_primitive)==PRIOR==ready['prior_primitive_sha256'],
         'Exact retained V1 negative required')
    need(sha(a.primitive_v2)==PRIMITIVE_V2_SHA==ready['primitive_V2_sha256'],
         'Actual successful V2 primitive pin differs')
    primitive=load(a.primitive_v2)
    need(primitive['passed']is True and len(primitive['contexts'])==2 and all(primitive['protections'].values())
         and primitive['ROM_sha256']==native['ROM_sha256']
         and primitive['schema']=='boris-native-released-current-descriptor-fixed-tween-primitive-v2'
         and all(c['passed'] and c['fixed_length_target_within_F32_budget']
             and c['first_applied_current_pose_within_F32_budget']for c in primitive['contexts']),
         'Whole actual V2 primitive success is required before continuation')
    expected_primitive_code=dict(ready['code_RAW'])
    expected_primitive_code.pop(Path(__file__).relative_to(ROOT).as_posix())
    expected_primitive_code['scripts/boris/probe_native_tween_primitive_v2.py']='6cbd502dd3e2bbf5b2ed1a63e28932a1bc0d12e32fa0e97fde58e749e4937223'
    need(primitive['helper_RAW']==expected_primitive_code,'Successful V2 did not use the same exact prerequisite helper closure')
    need(sha(a.continuation)==CONTINUATION_SHA==ready['continuation_sha256'],
         'Actual completed native16 continuation prerequisite differs')
    continuation=load(a.continuation)
    expected_continuation_code=dict(ready['code_RAW'])
    expected_continuation_code.pop(Path(__file__).relative_to(ROOT).as_posix())
    expected_continuation_code['scripts/boris/probe_native_tween_reattach_v1.py']='490a7a833e6a667011c62bdd02d4e766b567d99c5050ac0ce4afc9ba67bfd906'
    need(continuation['passed']is True and continuation['helper_RAW']==expected_continuation_code
         and len(continuation['contexts'])==2 and all(continuation['protections'].values())
         and continuation['ROM_sha256']==native['ROM_sha256'],
         'Whole same-closure actual native16 continuation success required')
    prior=load(a.prior_primitive)
    need(prior['passed']is False and len(prior['contexts'])==2 and all(prior['protections'].values()),
         'Actual complete two-context V1 negative/readset authority differs')
    for n,h in ready['code_RAW'].items():need(sha(ROOT/n)==h,'Frozen primitive code differs: '+n)
    for n,h in ready['primary_RAW'].items():need(sha(ROOT/n)==h,'Primary primitive evidence changed: '+n)
    need(sha(a.baseline_readiness)==ready['baseline_readiness_sha256'],'Actual source/native subject readiness differs')
    abi_path=ROOT/ready['native_ABI_report']
    need(sha(abi_path)==ready['native_ABI_report_sha256'],'Actual compiled ABI evidence differs')
    abi=load(abi_path)
    need(abi['passed_static_audit']is True and abi['ROM_sha256']==native['ROM_sha256'],
         'Matching actual native descriptor-only ABI audit required')
    continuation_abi=ROOT/ready['continuation_ABI_report']
    need(sha(continuation_abi)==ready['continuation_ABI_report_sha256'],
         'Matching continuation ABI evidence changed')
    continuation_evidence=load(continuation_abi)
    need(continuation_evidence['passed_static_audit']is True
         and continuation_evidence['ROM_sha256']==native['ROM_sha256'],
         'Matching continuation primary/compiled ABI evidence required')
    view=CapturedBoris129(cap,package,oldready)
    need(view.RAW==native['source129_RAW']and native['ROM_sha256']==sha(view.rom_path),'Actual primitive subject differs')
    need(view.RAW==primitive['source129_RAW']==continuation['source129_RAW'],
         'Successful prerequisites used different Boris source inputs')
    need(code_readset()==ready['code_RAW'],'Actual imported primitive code closure differs')
    protected={str(ROOT/n):h for n,h in ready['code_RAW'].items()}
    protected.update({str(ROOT/n):h for n,h in ready['primary_RAW'].items()})
    protected.update({str(p):sha(p)for p in(a.readiness,a.baseline_readiness,a.baseline_native,a.prior_primitive,a.primitive_v2,a.continuation)})
    protected[str(abi_path)]=sha(abi_path)
    protected[str(continuation_abi)]=sha(continuation_abi)
    before=inventory(cap);source=inventory(package);failure=None
    report=dict(schema='boris-native16-same-clock-parse-only-contact-priming-v1',passed=False,contexts=[],
        helper_RAW=ready['code_RAW'],baseline_native_sha256=FULL,prior_negative_sha256=PRIOR,primitive_V2_sha256=PRIMITIVE_V2_SHA,continuation_sha256=CONTINUATION_SHA,ROM_sha256=native['ROM_sha256'],
        source129_RAW=source,host_pose_or_FP_or_clock_repairs=False,scratch_descriptors_are_declared_API_inputs=True,
        boundary='Real controller reach; explicit native tween, File-force, same-clock attach, parse-only priming and player only. FP status/moveset scripts deliberately stay old, so this is not attack integration.',
        gameplay_or_hit_timing_or_native16_reattachment_or_public_or_GPU_or_manual_accepted=False)
    try:
        for args in((4,0xBE,10.,'JAB2',4),(5,0xBF,12.,'JAB3',5)):
            report['contexts'].append(context(view,*args))
        report['passed']=all(c['passed']for c in report['contexts'])
    except BaseException as e:
        failure=e
        if hasattr(e,'primitive_partial'):report['contexts'].append(e.primitive_partial)
        report.update(error=repr(e),traceback=traceback.format_exc(),native_context_fault=getattr(e,'native_man_fault',None))
    finally:
        checks=dict(capture_unchanged=inventory(cap)==before,source129_unchanged=inventory(package)==source,
            code_and_evidence_unchanged=all(sha(n)==h for n,h in protected.items()))
        report.update(protections=checks,passed=report['passed']and all(checks.values()),elapsed_seconds=time.monotonic()-started)
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb')as f:f.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),SHA=sha(out),passed=report['passed'],contexts=len(report['contexts']),elapsed=report['elapsed_seconds'])))
    if failure:raise failure
    need(report['passed'],'Primitive current-pose/target arithmetic-budget or readset predicate refused; retain diagnostic')


if __name__=='__main__':main()
