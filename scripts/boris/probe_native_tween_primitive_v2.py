"""V2 native-release/current-DObj descriptor E8A8 proof, not attack integration.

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
        for tick in range(length+2):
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
            fixed_length_target_within_F32_budget=final_ok,per_update_native_linear_formula_passed=all_linear,
            FP_guard_after_primitive=after_primitive_guard,
            native_teardown=dict(current_body_AObjs_returned_once=len(live),actual_returns=len(returned),
                global_active_after=q.read(M.N.AOBJ_ACTIVE),FP_pool_roundtrip=True),
            real_native_allocations=q.malloc_rows,native_events=q.events,
            GObj_clock_after_native_API=after['clock'],native_global_clocks=[r['native']['clock']for r in data['steps']],
            native_curves_resumed_automatically=False,attack_timing_or_integration_accepted=False)
        return data
    except BaseException as e:
        data.update(passed=False,error=repr(e),traceback=traceback.format_exc(),fault=dict(PC=q.pc,RA=q.r[31],SP=q.r[29],
            GPR=list(q.r),pending=q.pending,allocation=q.allocation_observation),real_native_allocations=q.malloc_rows)
        e.primitive_partial=data;raise
    finally:ctx.restore_controller()


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','package','readiness','baseline-readiness','baseline-native','prior-primitive','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();started=time.monotonic()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole lease required')
    out=safe(a.output);cap=safe(a.capture);package=safe(a.package)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris')and not out.is_relative_to(cap)
         and not out.is_relative_to(package),'Fresh disjoint own primitive output required')
    ready=load(a.readiness);oldready=load(a.baseline_readiness);native=load(a.baseline_native)
    need(ready['schema']=='boris-native-descriptor-tween-primitive-readiness-v2' and sha(a.baseline_native)==FULL
         and native['passed']is True,'Actual completed native baseline/own readiness required')
    need(sha(a.prior_primitive)==PRIOR==ready['prior_primitive_sha256'],
         'Exact retained V1 negative required')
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
    view=CapturedBoris129(cap,package,oldready)
    need(view.RAW==native['source129_RAW']and native['ROM_sha256']==sha(view.rom_path),'Actual primitive subject differs')
    need(code_readset()==ready['code_RAW'],'Actual imported primitive code closure differs')
    protected={str(ROOT/n):h for n,h in ready['code_RAW'].items()}
    protected.update({str(ROOT/n):h for n,h in ready['primary_RAW'].items()})
    protected.update({str(p):sha(p)for p in(a.readiness,a.baseline_readiness,a.baseline_native,a.prior_primitive)})
    protected[str(abi_path)]=sha(abi_path)
    before=inventory(cap);source=inventory(package);failure=None
    report=dict(schema='boris-native-released-current-descriptor-fixed-tween-primitive-v2',passed=False,contexts=[],
        helper_RAW=ready['code_RAW'],baseline_native_sha256=FULL,prior_negative_sha256=PRIOR,ROM_sha256=native['ROM_sha256'],
        source129_RAW=source,host_pose_or_FP_or_clock_repairs=False,scratch_descriptors_are_declared_API_inputs=True,
        boundary='Only real controller reach uses gcRunAll. The tween is an explicit native per-DObj/player API primitive.',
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
