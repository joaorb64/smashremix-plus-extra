"""Fresh live281 consumer prefix,177 API initialization and native Fall cleanup.

No destructor or subsequent GC occurs. The original prefix is copied/sealed and
its host observers are quiet while the unrelated177 path is observed separately.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_captured_tuck_control_v2 as BASE
from scripts.bomberman import native_captured_tuck_177_v1 as API

BASE_SHA='c5f0789703c3e0b4cb1ca53770f265c14c884013cbe4e2ff6f486df3dad8416f'
FALL=0x8013F9E0


def need(value,text):
    if not value:raise ValueError(text)


def fall_cleanup(q,subject,actor,out):
    """One-argument native API proven by the actual Abort caller JAL."""
    need(q.read(0x80149AD4,instruction=True)==q.rom.word(0x80149AD4)==0x0C04FE78
        and q.read(0x80149AD8,instruction=True)==0xAFAE0024,
        'Actual Abort->native Fall GObj argument provenance changed')
    need(FALL not in q.traps and q.read(FALL,instruction=True)==q.rom.word(FALL),'Native Fall is trapped/mismapped')
    fp,gobj=actor['FP'],actor['gobj'];epoch=q.read(fp+0x18)
    hooks=subject.report['capture_alignment_hooks']
    watched={FALL:'Fall',API.SET_STATUS:'SetStatus',hooks['on_action_changed']:'callback',
        hooks['ensure']:'ensure',hooks['native_alignment']:'alignment'}
    events=[];pending=[]
    def observe(pc):
        while pending and pc==pending[-1]['return_pc']and q.r[29]==pending[-1]['SP']:
            e=pending.pop();e.update(returned=True,result=q.r[2])
        kind=watched.get(pc)
        if kind is None:return
        relevant=q.r[4]==(fp if kind=='callback'else gobj)
        if not relevant:return
        e=dict(id=len(events),kind=kind,PC=pc,args=list(q.r[4:8]),SP=q.r[29],return_pc=q.r[31],
            returned=False,ancestry=[r['id']for r in pending])
        events.append(e);pending.append(e)
    report=dict(schema='bomberman-actual281-native177-Fall-cleanup-prefix-v1',passed=False,
        actual_Abort_caller=0x80149AD4,actual_Abort_JAL=0x0C04FE78,Fall_entry=FALL,
        FP=fp,GObj=gobj,player_num=epoch,events=events,GC_suffix_executed=False,
        Egg_physics_or_capture_or_GPU_qualified=False,host_FP_or_links_or_geometry_write=False)
    old=q.native_entry_observer
    try:
        object.__setattr__(q,'native_entry_observer',observe)
        q.r[5:8]=[0,0,0];q.run(FALL,a0=gobj,limit=12000000)
        if q.pc==0x8FFFFFFC:observe(q.pc)
        need(not pending and all(e['returned']for e in events),'Native Fall return ledger incomplete')
        need(len([e for e in events if e['kind']=='Fall'])==1
            and len([e for e in events if e['kind']=='SetStatus'and e['args'][:2]==[gobj,26]])==1,
            'Actual Fall did not select native26 exactly once')
        callbacks=[e for e in events if e['kind']=='callback']
        need(len(callbacks)==1 and callbacks[0]['args'][1:3]==[26,177]
            and len([e for e in events if e['kind']=='ensure'and callbacks[0]['id']in e['ancestry']])==1
            and not any(e['kind']=='alignment'for e in events),'Unrelated177 cleanup changed callback behavior')
        need(q.read(gobj+0x84)==fp and q.read(fp+0x18)==epoch and q.read(fp+0x24)==26
            and q.read(fp+0x14C)==1 and all(q.read(fp+o)==0 for o in(0x840,0x844)),
            'Native Fall cleanup identity/status/air-kinetics/links differ')
        report.update(passed=True,actual_native_status=26,actual_native_kinetics=1,
            native_cleanup_before_any_GC=True)
    except BaseException as e:
        report.update(exception=repr(e),fault_PC=q.pc,pending=pending);raise
    finally:
        object.__setattr__(q,'native_entry_observer',old)
        (out/'native177-Fall-cleanup.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return report


def main():
    need(hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest()==BASE_SHA,'Frozen281 consumer helper changed')
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--target-kind',choices=('Bomberman',),required=True)
    a,_=p.parse_known_args()
    module,_metadata=BASE.prepare();module.__file__=__file__
    def prefix_then_177(q,subject,actor_report):
        prefix=copy.deepcopy(BASE.validate_consumer(q,subject,actor_report))
        fp=q.capture['target_FP'];actor=dict(FP=fp,gobj=q.read(fp+4),kind=q.read(fp+8))
        old_consumer=q.tuck_consumer;old_facing=getattr(q,'target_facing_observer',None)
        old_observer=q.native_entry_observer
        class Quiet:
            def before_write(self,*_):return None
            def after_write(self,*_):return None
            def observe(self,*_):return None
        def call_status(gobj,status,frame_word,speed_word,flags):
            sp=q.r[29];need(q.region(sp+0x10,4)is not None,'Native stack argument is not mapped')
            before=q.read(sp+0x10)
            try:
                # Declared native O32 API argument only; no actor field write.
                q.write(sp+0x10,flags);q.r[5:8]=[status,frame_word,speed_word]
                q.run(API.SET_STATUS,a0=gobj,limit=12000000)
                need(q.r[29]==sp,'Native177 API did not restore caller SP')
            finally:q.write(sp+0x10,before)
        try:
            object.__setattr__(q,'tuck_consumer',Quiet())
            object.__setattr__(q,'target_facing_observer',None)
            object.__setattr__(q,'native_entry_observer',lambda _pc:None)
            initialized=API.run_177(q,subject,actor,call_status,a.output/'native177')
            cleaned=fall_cleanup(q,subject,actor,a.output/'native177')
        finally:
            object.__setattr__(q,'tuck_consumer',old_consumer)
            object.__setattr__(q,'target_facing_observer',old_facing)
            object.__setattr__(q,'native_entry_observer',old_observer)
        return dict(prefix,native177_initialization=initialized,native177_Fall_cleanup=cleaned,
            original_consumer_prefix_copied_and_observers_quiet=True,
            Egg_physics_or_177_GC_suffix_qualified=False)
    module.__dict__['_TUCK_VALIDATE']=prefix_then_177
    module.main()


if __name__=='__main__':main()
