"""Narrow native177 SetStatus initialization, before unsupported Egg physics.

Root supplies its verified native SetStatus invoker and real registered actor.
This function constructs no CPU/FP/pool and makes no actor-field writes.
"""
import json
import os
from pathlib import Path

SET_STATUS=0x800E6F24
FILE_LOAD=0x800CDDD8


def need(value,text):
    if not value:raise ValueError(text)


def run_177(q,subject,actor,call_set_status,output):
    """call_set_status(GObj,177,frameWord0,speedWord1,preserveFlags0).

    The supplied invoker must execute the ordinary native API with its real
    stack argument. Actual entry operands are checked before acceptance.
    No GC tick follows177 here; native Wait/Fall cleanup is a separate caller gate.
    """
    from scripts.bomberman.captured_tuck_matched_contract_v2 import chain
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    need(not getattr(q,'native_pending',[])and not getattr(q,'alignment_pending',[]),
         'Prior native tokens must be closed')
    gobj,fp,kind=actor['gobj'],actor['FP'],actor['kind']
    need(q.read(gobj+0x84)==fp and q.read(fp+4)==gobj and q.read(fp+8)==kind==subject.report['fighter_id'],
         'Actual registered Bom actor identity differs')
    need(q.read(0x80116E10+kind*4)==subject.report['character_struct'], 'Actual published fighter-data identity differs')
    need(q.read(fp+0x24)in(10,26)and all(q.read(fp+o)==0 for o in (0x840,0x844)),
         'Fresh neutral actor without fabricated capture links required')
    out=chain(output,True);root=Path(__file__).absolute().parents[2]
    need(not out.exists()and out.is_relative_to(root/'artifacts/bomberman')
        and not out.is_relative_to(subject.capture)and not subject.capture.is_relative_to(out),'Fresh disjoint177 evidence output required')
    hooks=subject.report['capture_alignment_hooks']
    watched={SET_STATUS:'SetStatus',FILE_LOAD:'FileLoad',hooks['on_action_changed']:'callback',
        hooks['ensure']:'ensure',hooks['native_alignment']:'alignment'}
    for pc in watched:
        need(pc not in q.traps and q.read(pc,instruction=True)==q.rom.word(pc),
             'Actual native177 helper entry is trapped or mismapped')
    pending=[];events=[]
    def state():
        need(q.read(gobj+0x84)==fp and q.read(fp+4)==gobj,'Actor identity changed during177 initialization')
        return dict(GObj=gobj,FP=fp,player_num=q.read(fp+0x18),status=q.read(fp+0x24),motion=q.read(fp+0x28),
            TopN=q.read(gobj+0x74),catch=q.read(fp+0x840),captured_by=q.read(fp+0x844))
    before=state()
    report=dict(schema='bomberman-actual281-native177-initialization-API-prefix-v1',passed=False,
        subject_ROM_sha256=subject.report['rom_sha256'],
        subject_qualification_sha256=subject.report['compiled_qualification_sha256'],before=before,events=events,
        ordinary_GC_or_Yoshi_capture_or_Egg_physics_or_cleanup_qualified=False,
        host_FP_or_geometry_or_links_write=False,declared_API_status=177)
    def observe(pc):
        while pending and pc==pending[-1]['return_pc']and q.r[29]==pending[-1]['SP']:
            e=pending.pop();e.update(returned=True,result=q.r[2],after=state())
        kind_name=watched.get(pc)
        if kind_name is None:return
        relevant=(kind_name=='SetStatus'and q.r[4]==gobj)or(kind_name=='callback'and q.r[4]==fp)
        relevant|=kind_name=='FileLoad'and bool(pending)
        relevant|=kind_name in('ensure','alignment')and q.r[4]==gobj
        if not relevant:return
        e=dict(id=len(events),kind=kind_name,PC=pc,args=list(q.r[4:8]),SP=q.r[29],return_pc=q.r[31],
            before=state(),returned=False,ancestry=[r['id']for r in pending])
        if kind_name=='SetStatus':
            e['preserve_flags_stack10']=q.read(q.r[29]+0x10)
            need(e['args']==[gobj,177,0,0x3F800000]and e['preserve_flags_stack10']==0,
                 'Actual native177 API register/stack operands differ')
        events.append(e);pending.append(e)
    old=getattr(q,'native_entry_observer',None)
    old_was_present='native_entry_observer'in q.__dict__
    out.mkdir(parents=True,exist_ok=False)
    try:
        object.__setattr__(q,'native_entry_observer',observe)
        call_set_status(gobj,177,0,0x3F800000,0)
        if q.pc==0x8FFFFFFC:observe(q.pc)
        need(not pending and events and all(e['returned']for e in events),'Native177 return tokens incomplete')
        status=[e for e in events if e['kind']=='SetStatus']
        need(len(status)==1,'Exactly one actual native177 request required')
        loads=[e for e in events if e['kind']=='FileLoad'and status[0]['id']in e['ancestry']]
        need(loads and all(e['args'][0]==5528 for e in loads), '177 loaded a different/new capture File')
        callbacks=[e for e in events if e['kind']=='callback']
        need(len(callbacks)==1 and callbacks[0]['args'][1]==177
            and len([e for e in events if e['kind']=='ensure'and callbacks[0]['id']in e['ancestry']])==1
            and not any(e['kind']=='alignment'for e in events),'177 was remapped or changed existing callback behavior')
        after=state()
        need(after['status']==177 and after['motion']==150 and after['player_num']==before['player_num']
            and after['catch']==after['captured_by']==0,'Native177 state/epoch/link lineage differs')
        st=subject.report['character_struct'];motion=subject.rom.word(st+0x64)
        descriptor=subject.rom.block(motion+150*12,12).hex()
        need(descriptor=='00001598000001b880000001','Preserved actual150/File5528/relative-events/flags differs')
        slots=[q.read(fp+0x8E8+i*4)for i in range(32)];local=[]
        for game,node in enumerate(slots):
            if node in(0,1):continue
            need(q.region(node,0x88)is not None and q.read(node+4)==gobj,'Native177 joint belongs to another/unmapped actor')
            blob=lambda at,n:bytes(q.read(at+i,1)for i in range(n)).hex()
            local.append(dict(game=game,DObj=node,parent14=q.read(node+0x14),
                translate_RAW=blob(node+0x1C,12),rotate_RAW=blob(node+0x30,12),scale_RAW=blob(node+0x40,12),
                anim_joint=q.read(node+0x70),anim_wait_word=q.read(node+0x74),
                anim_speed_word=q.read(node+0x78),anim_frame_word=q.read(node+0x7C)))
        report.update(passed=True,after=after,actual_original150_descriptor_RAW=descriptor,
            old_File5528_loaded=True,new171_lookup_not_selected=True,
            original_shared177_initialization_only=True,ensure_once_alignment_zero=True,
            actual_initial_joint_slots32=slots,actual_initial_local_pose=local,
            recorded_pointer_sentinels=[dict(game=i,value=n)for i,n in enumerate(slots)if n in(0,1)],
            initial_pose_reference_comparison_qualified=False,cleanup_required_before_any_GC=True)
    except BaseException as e:
        report.update(exception=repr(e),fault_PC=q.pc,pending=pending);raise
    finally:
        if old_was_present:object.__setattr__(q,'native_entry_observer',old)
        else:object.__delattr__(q,'native_entry_observer')
        (out/'native177-initialization.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return report
