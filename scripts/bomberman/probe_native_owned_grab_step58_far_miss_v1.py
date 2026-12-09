"""One declared DK far miss: constructor offset500, stage6,64 settling updates.

Reuses the actual284/R30 fixture. Passive callbacks prove native Catch update ->
animation-end Wait selection and clean recovery. Not all25 AObj retirement proof.
Run only after the coordinator reviews the initial DK/short/mirror controls.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_owned_grab_step58_v1 as NATIVE

NATIVE_SHA='62ca2172ccbb17a63fc861fc7858b335a8fccd4fc021a6d9f77004a247bac8ee'
WATCH={0x80149A10:'CatchUpdate',0x800D94C4:'AnimEndSetWait',0x800D9480:'AnimEndCheck',0x8013E1C8:'WaitSet',0x800E6F24:'SetStatus'}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,text):
    if not ok:raise ValueError(text)


def f32(word):return struct.unpack('>f',struct.pack('>I',word))[0]


def position(raw):return list(struct.unpack('>3f',bytes.fromhex(raw)))


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--expected-rom-sha256',required=True);p.add_argument('--expected-symbols-sha256',required=True)
    a=p.parse_args();need(sha(Path(NATIVE.__file__).read_bytes())==NATIVE_SHA,'Frozen actual284 native adapter changed')
    module,adaptation=NATIVE.prepare_namespace();original_make=module.make_adapter;instances=[]
    def make(subject):
        actor,metadata=original_make(subject);Base=actor.Cpu
        need(subject.rom.word(0x80128DD8+0xA6*20+4)==0x80149A10,'Actual A6 update must remain native CatchProcUpdate')
        need(subject.rom.word(0x80149AB0)==0x0C036531,'Actual Catch update must call native AnimEndSetWait')
        class EndCpu(Base):
            def __init__(self,*args,**kwargs):
                self.end_events=[];self.end_pending=[]
                super().__init__(*args,**kwargs);instances.append(self)
            def __setattr__(self,name,value):
                if name=='native_entry_observer'and callable(value):
                    original=value
                    def observed(pc):
                        if self.end_pending and pc==self.end_pending[-1]['return_pc']and self.r[29]==self.end_pending[-1]['sp']:
                            row=self.end_pending.pop();row.update(returned=True,result=self.r[2],
                                owner_status_after=self.read(self.capture['owner_FP']+0x24),owner_clock_after=self.read(self.capture['owner_GObj']+0x78))
                        original(pc)
                        context=getattr(self,'capture',None)
                        if not context or pc not in WATCH or self.r[4]!=context['owner_GObj']:return
                        if pc==0x800E6F24 and (self.r[5]!=10 or not any(x['kind']=='AnimEndSetWait'for x in self.end_pending)):return
                        need(pc not in self.traps and self.read(pc,instruction=True)==subject.rom.word(pc),
                            'Native end/Wait callback must remain actual and untrapped')
                        need(self.read(context['owner_GObj']+0x84)==context['owner_FP'],'Live owner GObj/FP identity changed')
                        row=dict(id=len(self.end_events),kind=WATCH[pc],PC=pc,word=self.read(pc,instruction=True),
                            tick=context['tick'],args=list(self.r[4:8]),return_pc=self.r[31],sp=self.r[29],returned=False,
                            owner_status_before=self.read(context['owner_FP']+0x24),owner_clock_before=self.read(context['owner_GObj']+0x78),
                            ancestry=[x['id']for x in self.end_pending])
                        self.end_events.append(row);self.end_pending.append(row)
                    value=observed
                super().__setattr__(name,value)
        actor.Cpu=EndCpu
        return actor,metadata
    module.make_adapter=make;old_argv=sys.argv;failure=None
    try:
        sys.argv=[old_argv[0],'--capture',str(a.capture),'--output',str(a.output),
            '--expected-rom-sha256',a.expected_rom_sha256,'--expected-symbols-sha256',a.expected_symbols_sha256,
            '--expected-outcome','miss','--target-kind','DK','--target-x-offset','500',
            '--stage','6','--settle-updates','64','--release-held']
        module.main()
    except BaseException as error:failure=error
    finally:sys.argv=old_argv
    path=a.output/'lower-grab-control.json';actor_path=a.output/'actor.json'
    need(path.is_file()and actor_path.is_file(),'No actual far-miss prefix: '+repr(failure))
    raw,actor_raw=path.read_bytes(),actor_path.read_bytes();control,report=json.loads(raw),json.loads(actor_raw)
    cpus=[q for q in instances if q.end_events];events=cpus[0].end_events if len(cpus)==1 else[]
    result=dict(schema='bomberman-owned58-R30-declared-DK-far-miss-and-native-Wait-v1',passed=False,
        stationary_constructor_input=dict(stage=6,target_offset_X=500,settle_updates=64),
        parent_native_adapter_sha256=NATIVE_SHA,adapter=adaptation,control_sha256=sha(raw),actor_sha256=sha(actor_raw),
        native_end_events=events,base_exception=repr(failure)if failure else None,
        host_actor_or_clock_or_pose_or_result_writes=False,all25_AObj_destruction_or_GPU_or_adoption_accepted=False)
    try:
        if failure is not None:raise failure.with_traceback(failure.__traceback__)
        need(control['passed']is True and control['status']=='COMPLETE45_NATIVE_R30_REJECTION'
            and len(report['frames'])==45,'Actual full45 eligible native miss required')
        need(len(cpus)==1 and not cpus[0].end_pending and all(x['returned']for x in events),'Native end callback tokens incomplete')
        need(control['actual_geometry_queries']>0 and all(not x['result']for x in report['events']if x['kind']=='geometry'),
            'Miss must contain actual eligible geometry rejections')
        actors=report['native_two_Man']['actors'];descriptors=[bytes.fromhex(x['descriptor'])for x in actors]
        ctor=[list(struct.unpack_from('>3f',d,4))for d in descriptors]
        need(ctor[1][0]-ctor[0][0]==500 and ctor[0][1:]==ctor[1][1:],'Only the declared constructor separation changed')
        top,bottom,right,left=report['native_stage']['map_bounds']
        need(all(left<x[0]<right and bottom<x[1]<top for x in ctor),'Constructor lies outside the actual reported native stage bounds')
        settled=report['native_settling'][-1]
        need(all(settled[k]['kinetics']==0 for k in('owner','target')),'Both far participants must settle genuinely on ground')
        ended=[x for x in events if x['kind']=='AnimEndSetWait'and x['owner_status_before']==0xA6
            and math.isfinite(f32(x['owner_clock_before']))and f32(x['owner_clock_before'])<=0 and x['owner_status_after']==10]
        need(len(ended)==1,'Exactly one native end predicate must turn A6 into Wait')
        end=ended[0];by={x['id']:x for x in events}
        need(any(by[i]['kind']=='CatchUpdate'for i in end['ancestry']),'EndWait must be called by native Catch update')
        wait=[x for x in events if x['kind']=='WaitSet'and end['id']in x['ancestry']]
        selected=[x for x in events if x['kind']=='SetStatus'and end['id']in x['ancestry']and x['args'][1]==10]
        need(len(wait)==len(selected)==1,'Native EndWait must causally invoke Wait initializer and SetStatus10 once')
        suffix=[x for x in report['frames']if x['tick']>=end['tick']]
        need(len(suffix)>=8 and all(x['owner']['status']==10 and not x['owner']['heavy28']for x in suffix),
            'Natural miss must reach Wait and retain eight clean updates without hidden28')
        need(all(not x[k]['catch']and not x[k]['captured_by']for x in report['frames']for k in('owner','target')),
            'Unexpected capture link in declared far miss')
        result.update(passed=True,actual_constructor_positions=ctor,actual_native_stage_bounds=report['native_stage']['map_bounds'],
            actual_final_settled_positions={k:position(settled[k]['position'])for k in('owner','target')},
            eligible_rejected_geometry_queries=control['actual_geometry_queries'],native_end_tick=end['tick'],
            native_EndWait_event=end['id'],native_WaitSet_event=wait[0]['id'],native_SetStatus_event=selected[0]['id'],
            clean_Wait_suffix_updates=len(suffix),new_Grab_selected_File=control['subject']['bindings']['166']['file_id'],
            new_Pull_not_exercised=True,all_native_tokens_closed=True)
    finally:
        result['helper_sha256']=sha(Path(__file__).read_bytes())
        with(a.output/'far-miss-end-Wait.json').open('xb')as stream:stream.write((json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps(dict(passed=result['passed'],native_miss_END_to_Wait=True,adoption_accepted=False)))


if __name__=='__main__':main()
