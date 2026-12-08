"""Fresh genuine281 prefix, native .25 tree consumer, native destructor prefix."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_captured_tuck_control_v2 as BASE
from scripts.bomberman import native_captured_tuck_quarters_v1 as QUARTERS
from scripts.bomberman import native_captured_tuck_teardown_v1 as TEARDOWN

BASE_SHA='c5f0789703c3e0b4cb1ca53770f265c14c884013cbe4e2ff6f486df3dad8416f'
MERGED_SHA='71dfbc59f1edd6a50d7099c8b7a1fcdee57a6bf9b6f3848abc917fafd7c60043'


def need(value,text):
    if not value:raise ValueError(text)


def main():
    need(hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest()==BASE_SHA,'Frozen281 consumer changed')
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--merged-study',type=Path,required=True)
    p.add_argument('--target-kind',choices=('Bomberman',),required=True)
    a,_=p.parse_known_args();raw=(a.merged_study/'combined-source56.json').read_bytes()
    need(hashlib.sha256(raw).hexdigest()==MERGED_SHA,'Exact genuine saved56 authority required')
    merged=json.loads(raw);need(merged['passed']is True and merged['source_saved']is True,'Qualified actual56 required')
    rows=merged['captured_readbacks']['saved56-reload']
    module,_metadata=BASE.prepare();module.__file__=__file__
    def prefix_then_quarters(q,subject,actor):
        prefix=copy.deepcopy(BASE.validate_consumer(q,subject,actor))
        need(subject.report['source56_scene_sha256']==merged['candidate_sha256'],'Native/source56 subject differs')
        old_consumer=q.tuck_consumer;old_facing=getattr(q,'target_facing_observer',None);old_observer=q.native_entry_observer
        def call_status(gobj,status,frame_word,speed_word,flags):
            sp=q.r[29];need(q.region(sp+0x10,4)is not None,'Mapped native O32 stack argument required')
            before=q.read(sp+0x10)
            try:
                q.write(sp+0x10,flags);q.r[5:8]=[status,frame_word,speed_word]
                q.run(QUARTERS.SET_STATUS,a0=gobj,limit=12000000)
                need(q.r[29]==sp,'Native API did not restore caller SP')
            finally:q.write(sp+0x10,before)
        try:
            # run_quarters installs a fresh real native cohort ledger. It never
            # appends this independent API trial to the sealed capture prefix.
            fractional,fresh=QUARTERS.run_quarters(q,subject,rows,call_status,a.output/'native-quarter')
            object.__setattr__(q,'tuck_consumer',fresh)
            object.__setattr__(q,'target_facing_observer',None)
            destruction=TEARDOWN.run_teardown(q,subject,fractional,a.output/'native-quarter/native-teardown')
        finally:
            object.__setattr__(q,'tuck_consumer',old_consumer)
            object.__setattr__(q,'target_facing_observer',old_facing)
            object.__setattr__(q,'native_entry_observer',old_observer)
        return dict(prefix,native_fractional_API_consumer=fractional,native_fractional_destructor_prefix=destruction,
            ordinary_fractional_gameplay_or_scheduler_suffix_or_GPU_qualified=False)
    module.__dict__['_TUCK_VALIDATE']=prefix_then_quarters
    module.main()


if __name__=='__main__':main()
