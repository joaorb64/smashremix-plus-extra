"""Private R110 native controls; preserve the qualified base and actor.json."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_grab_owner_control_v1 as A
from scripts.bomberman import hurt_audio_contract_v2 as V2

ROM='3914000b60b547ff996bc08a43dcec5ac05b4123bca3dcbee50105b151a6e7fc'
SYMBOLS='88aa0dfa4ee4c9fffbdc3ca52f90a551ec13abf0dc41167b0f62f4dbb0fe2e86'
BASE_ROM='751ea04c2087aa9a533e06106de943e444efede1b0ec8e6cd3d4133fe09a7094'
PROFILE='grab_envelope_source/profile.json'
SEARCH=(0x800E5E58,0x800E6100)
GEOMETRY=(0x800EFBA4,0x800EFD58) # Diagnostic bound, not a function-end assertion.


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def subject(capture,module):
    raw=(capture/'build.json').read_bytes();build=json.loads(raw)
    profile_raw=(capture/'inputs'/PROFILE).read_bytes();profile=json.loads(profile_raw)
    need(build['schema']=='bomberman-private-gameplay-catch-envelope-compiled-trial-v1'and build['passed']is True,'Passed private trial required')
    need(sha((capture/'ssb64asm_extra.z64').read_bytes())==build['rom_sha256']==ROM,'Wrong private ROM')
    need(sha((capture/'symbols.log').read_bytes())==build['symbols_sha256']==SYMBOLS,'Wrong matching symbols')
    need(build['baseline_ROM_sha256']==BASE_ROM,'Wrong predecessor')
    inputs=V2.snapshot(capture.resolve()/'inputs',276)
    need({n:sha(b)for n,b in inputs.items()}==build['source_inputs_sha256'],'Complete private source inputs changed')
    need(encode(profile)==encode(build['exact_candidate_contract']),'Profile/build contract differs')
    expected=dict(schema='bomberman-private-gameplay-catch-envelope-study-v1',motion='GRAB_NATIVE_V1',
        action=0xA6,search_window=dict(start=8,end_exclusive=11),joint=16,center=[3,2,1],
        source_visual_glove_radius=30,gameplay_catch_radius=110,
        actor_root_physics_push_width_pose_and_capture_logic_unchanged=True,
        public_source_export_qualified=False,canonical_adoption_selected=False)
    for key,value in expected.items():need(encode(profile[key])==encode(value),'Wrong private profile '+key)
    need(build['all_packed_Files_RAW_exact']==5657 and build['body_and_all196_packets_RAW_unchanged']is True
        and build['canonical_package_unchanged']is True and build['installed']is False,'Compiled protection differs')
    protection=json.loads((capture.parent/'final-protection.json').read_bytes())
    need(protection['passed']is True and all(protection['checks'].values()),'Private build final protection did not pass')
    labels=module.symbols(capture/'symbols.log');field=labels['Bomberman.BombermanGrabsData.grab_native_v1']+0x18
    need(int(build['catch_radius_halfword_address'],0)==field and module.InitRom(capture/'ssb64asm_extra.z64').word(field)>>16==0xDC,'Compiled source radius differs')
    return dict(rom_sha256=ROM,symbols_sha256=SYMBOLS,build_receipt_sha256=sha(raw),
        private_profile_sha256=sha(profile_raw),catch_radius_halfword_address=field)


def main():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--incoming-target',action='store_true');p.add_argument('--target-x-offset',type=float,default=120)
    args,_=p.parse_known_args()
    need(math.isfinite(args.target_x_offset)and not args.incoming_target,'Finite stationary control required')
    expected_negative=args.target_x_offset<0 or args.target_x_offset>=300
    module,metadata=A.make_adapter();checked=subject(args.capture,module);OriginalCpu=module.Cpu;instances=[]
    class ObservedCpu(OriginalCpu):
        def __init__(self,*positional,**keywords):
            self.envelope_trace=[]
            super().__init__(*positional,**keywords);instances.append(self)
        def __setattr__(self,name,value):
            if name=='native_entry_observer'and callable(value)and getattr(value,'_envelope_cpu',None)is not self:
                original=value
                def composed(pc):
                    pending=getattr(self,'native_pending',());closing=None
                    if pending:
                        top=pending[-1]
                        if pc==top['return_pc']and self.r[29]==top['sp']:closing=top
                    original(pc)
                    self.record_envelope_dispatch(pc,closing if closing and closing.get('returned')else None)
                composed._envelope_cpu=self;value=composed
            super().__setattr__(name,value)
        def record_envelope_dispatch(self,pc,closed):
            capture=getattr(self,'capture',None)
            if not capture:return
            pending=getattr(self,'native_pending',())
            search=next((r for r in reversed(pending)if r['kind']=='CatchSearch'and r['args'][0]==capture['owner_GObj']),None)
            if search is None:return
            geometry=next((r for r in reversed(pending)if r['kind']=='geometry'),None)
            in_search=SEARCH[0]<=pc<SEARCH[1]
            in_geometry=geometry is not None and GEOMETRY[0]<=pc<GEOMETRY[1]
            if not(in_search or in_geometry):return
            need(isinstance(self.condition,bool),'Actual FPU condition missing')
            gpr=[int(v)&0xFFFFFFFF for v in self.r];fp=capture['owner_FP'];target=capture['target_FP']
            self.envelope_trace.append(dict(serial=len(self.envelope_trace)+1,tick=capture['tick'],PC=pc,
                word=super().read(pc,4,instruction=True),scope='CatchSearch'if in_search else'geometry-diagnostic-range',
                search_id=search['id'],geometry_id=geometry['id']if geometry else None,
                returned_event_id=closed['id']if closed else None,returned_event_kind=closed['kind']if closed else None,
                GPR=gpr,FPU_condition=self.condition,FPU_words=list(self.f),owner_FP=fp,target_FP=target,
                hitbox_state=super().read(fp+0x294,4),radius_word=super().read(fp+0x294+0x24,4),
                target_FP_registers=[i for i,v in enumerate(gpr)if v==target]))
    module.Cpu=ObservedCpu;failure=None
    try:module.main()
    except BaseException as error:failure=error
    finally:
        module.Cpu=OriginalCpu
        observed=[cpu for cpu in instances if cpu.envelope_trace]
        if args.output.is_dir():save(args.output/'envelope-observations.json',dict(
            schema='bomberman-private-R110-native-dispatch-observations-v3',subject=checked,adapter=metadata,
            observer_helper_sha256=sha(Path(__file__).read_bytes()),argv=sys.argv[1:],
            ranges_half_open=dict(CatchSearch=SEARCH,geometry_diagnostic_only=GEOMETRY),
            base_exception=repr(failure)if failure else None,subjects=[q.envelope_trace for q in observed],
            qualification_accepted=False,native_RAM_or_result_modified=False))
    known_miss=type(failure)is ValueError and failure.args==(A.MISS,)
    if failure is not None and not(expected_negative and known_miss):raise failure.with_traceback(failure.__traceback__)
    raw=(args.output/'actor.json').read_bytes();report=json.loads(raw)
    need(len(observed)==1,'Exactly one observed native actor CPU required');q=observed[0];trace=q.envelope_trace
    need(report['rom_sha256']==ROM and report['symbols_sha256']==SYMBOLS,'Actor belongs to another ROM')
    need(report['control_actor_owner_kind']==report['BOM_resource_preflight_id']==report['fighter_id']==0x4D,'Wrong actual owner')
    hold=report.get('native_capture_hold',{});events=report.get('events')or hold.get('events')or[]
    need(events and all(r['returned']for r in events)and not report.get('pending'),'Unclosed native event')
    need(len({r['id']for r in events})==len(events),'Duplicate native event IDs')
    active=[r for r in trace if r['hitbox_state']==2]
    need(active and all(r['radius_word']==0x42DC0000 for r in active),'Actual active native R110 not observed')
    closed={r['id']for r in events if r['kind']=='CatchSearch'and r['returned']and r['args'][0]==q.capture['owner_GObj']}
    need(all(r['search_id']in closed for r in active),'Active search did not close')
    need(any(r['target_FP_registers']for r in active),'Actual eligible target FP not visited')
    geometry=[r for r in events if r['kind']=='geometry'];rectangles=[r for r in events if r['kind']=='rectangle'];rejected=[]
    need(all(r['radius_word']=='0x42dc0000'for r in rectangles),'Native rectangle consumer radius differs')
    need(all(r['attack_bytes'][0x24*2:0x28*2]=='42dc0000'for r in geometry),'Actual native attack struct radius at+24 differs')
    for event in geometry:
        if event['result']==0:
            need(any(r['returned_event_id']==event['id']and r['returned_event_kind']=='geometry'
                and r['PC']==event['return_pc']and r['GPR'][2]==0 for r in trace),'Missing actual geometry rejection return')
            rejected.append(event['id'])
    result=dict(schema='bomberman-private-R110-native-envelope-control-v3',subject=checked,
        actor_report_sha256=sha(raw),observations_sha256=sha((args.output/'envelope-observations.json').read_bytes()),
        declared_constructor_target_x_offset=args.target_x_offset,expected_negative=expected_negative,
        independently_crosschecked_attack_radius_offset=0x24,old_V1_reader_offset_1C_was_local_Y=True,
        actual_geometry_queries=len(geometry),actual_rectangle_queries=len(rectangles),
        actual_rejected_geometry_return_ids=rejected,closed_active_search_ids=sorted({r['search_id']for r in active}),
        target_FP_in_GPR_is_visit_evidence_only=True,fighter_ready=False,public_export_qualified=False,
        installed=False,GPU_or_player_input_acceptance=False)
    if expected_negative:
        need(known_miss and report['passed']is False,'Unexpected hold/nonmiss in declared negative')
        frames=report['frames'];need(len(frames)==45,'Incomplete negative opportunity')
        need(not any(r['kind']in('CatchStat','Capture')for r in events),'Negative reached capture')
        for frame in frames:
            need(frame['owner']['LR']==1,'Owner facing changed')
            for actor in(frame['owner'],frame['target']):
                need(not actor['catch']and not actor['captured_by']and actor['status']!=0xA8,'Negative acquired hold/link')
        links={fp+off for fp in(q.capture['owner_FP'],q.capture['target_FP'])for off in(0x840,0x844)}
        need(not any(r['address']in links and r['after']!=0 for r in q.capture['writes']),'Transient negative capture link')
        result['negative_opportunity']=A.negative_opportunity(report)if geometry else dict(
            saved_frames=45,actual_geometry_queries=0,all_events_closed=True,no_geometry_acceptance_or_capture_links=True)
        pending=not rectangles
        result.update(execution_completed=True,passed=not pending,
            status='NEGATIVE_BRANCH_REVIEW_PENDING'if pending else'NEGATIVE_NATIVE_GEOMETRY_REJECTION_OBSERVED',
            negative_branch_review_required=pending)
    else:
        need(failure is None and report['passed']is True and hold.get('passed')is True,'Positive did not earn genuine hold')
        need(type(hold['paired_hold_updates'])is int and hold['paired_hold_updates']==3,'Wrong paired hold duration')
        release=report['native_held_release']
        need(release['API']=='0x80149AC8'and len(release['suffix'])==8
            and release['host_link_or_position_or_status_write']is False,'Clean native abort/suffix missing')
        need(any(r['result']for r in geometry),'Positive lacks genuine geometry acceptance')
        result.update(execution_completed=True,passed=True,status='POSITIVE_NATIVE_R110_CAPTURE_HOLD_ABORT')
    save(args.output/'envelope-control.json',result)
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
