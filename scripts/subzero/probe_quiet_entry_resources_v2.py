"""Quiet27 quarter playback, real END/hold and separately requested Wait reset."""
import argparse,hashlib,json,os,struct,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero import quiet_entry_resource_contract_v1 as F
Q,OLD,C,A,V=F.Q,F.OLD,F.C,F.A,F.V


def node_state(c,node):
    aobj=c.read(node+0x6C);objects=[];seen=set()
    while aobj:
        Q.need(aobj not in seen and len(seen)<10,'Actual bounded AObj list, no foreign/cyclic list')
        seen.add(aobj);objects.append(dict(address=aobj,track=c.read(aobj+4,1),kind=c.read(aobj+5,1),
            words=[c.read(aobj+off)for off in range(8,0x20,4)]));aobj=c.read(aobj)
    return dict(node=node,parent=c.read(node+0x14),child=c.read(node+0x10),next=c.read(node+8),prev=c.read(node+0xC),
        DL=c.read(node+0x50),flags=c.read(node+0x54,1),
        TRS_words=[c.read(node+off)for off in A.TRS],head=c.read(node+0x6C),cursor=c.read(node+0x70),
        wait_word=c.read(node+0x74),speed_word=c.read(node+0x78),frame_word=c.read(node+0x7C),AObjs=objects)


def body_state(c):
    return {game:node_state(c,c.read(V.FP+0x8E8+game*4))for game in(1,*range(4,29))}


class ResourceCase(OLD.QuietCase):
    def load(self,c,slot,action=None,start=0.,rate=1.):
        if slot!='IDLE':return super().load(c,slot,action,start,rate)
        # Actual Wait resource/parameters, with the real loader tail retained.
        # Unlike the inherited general loader, this never writes an AObj head.
        row=self.binding(slot,action);raw=row['binary'];pointers,links=Q.FT.pointer_array(raw,Q.FT.first_pointer_head(raw))
        self.assertEqual((row['action'],row['flags'],len(pointers),len(links)),(0xA,1,26,26))
        self.assertTrue(all(v is not None for v in pointers));saved=A.snapshot(c);read=c.read;reads=set()
        def observe(address,*args,**kwargs):
            value=read(address,*args,**kwargs)
            if A.ARRAY<=address<A.ARRAY+26*4 and not kwargs.get('instruction',False):reads.add((address-A.ARRAY)//4)
            return value
        try:
            c.map(A.BODY_SCRIPT,raw);c.map(A.ARRAY,b''.join(struct.pack('>I',A.BODY_SCRIPT+v)for v in pointers))
            c.write(V.FP+0x9CC,A.ARRAY);c.write(V.FP+0x28,row['index']);c.write(A.PARAM+8,row['flags'])
            c.r[29]-=0x100;c.r[17],c.r[11]=V.FP,row['action']
            self.assertEqual(self.rom.word(0x800E6F9C),0xAE2B0024);c.ordinary(0x800E6F9C)
            self.reset_native_flags(c,0);c.r[17]=V.FP;c.run(0x800E7178,stop_at=0x800E719C)
            c.write(c.r[29]+0x24,A.PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=300000)
            c.write(c.r[29]+0x84,A.ATTR);c.write(c.r[29]+0x90,V.O)
            c.float_at(c.r[29]+0x98,start);c.float_at(c.r[29]+0x9C,rate)
            c.read=observe;c.run(0x800E766C,stop_at=0x800E78A8,limit=400000);c.read=read
            self.assertEqual(sorted(reads),list(range(25)),'Ordinary Wait consumes actual25body, no TransN/header shift')
            c.write(V.FP+0x86C,0 if row['command']==0x80000000 else A.MOTION+row['command'])
            c.float_at(V.FP+0x868,rate);c.run(0x800E0830,a0=V.O,limit=500000);c.air_slot=slot
            self.last_direct_Wait_load=dict(action=0xA,flags=1,command=row['command'],actual_File=row['file'],
                native_array_indices_read=sorted(reads),heavy26_NONNULL_unconsumed=True,real_loader_tail_through_E78A8=True)
        except BaseException:
            if self.pre_restore_fault is None:self.pre_restore_fault=C.fault_context(c,'Direct Wait resource native fault BEFORE caller restore')
            raise
        finally:c.read=read;A.restore(c,saved)

    def observe_cpu(self,c):
        original=c.run
        def run(*args,**kwargs):
            try:return original(*args,**kwargs)
            except BaseException:
                if self.pre_restore_fault is None:self.pre_restore_fault=C.fault_context(c,'Quiet27 native fault BEFORE any loader register restore')
                raise
        c.run=run

    def pose(self,c,slot,quarter,root_anchor):
        row=self.quiet_pose(c,slot,quarter/4);self.quiet_rows.pop()
        state=body_state(c);root=state[1]
        self.assertEqual(root,root_anchor,'NULL TransN rest/head/cursor/frame/AObjs unchanged, never forced clear')
        self.assertEqual(node_state(c,V.TOP),self.top_anchor,'TopN graph/rest/clock/flags stay fixed during resource-only playback')
        self.assertEqual(row['actual_flags'],Q.FLAGS)
        self.assertEqual(c.read(V.FP+0x86C),0,'Explicit no-command candidate only; no inherited entry voice/car stream')
        self.assertEqual(c.read(V.FP+0x24),self.expected_quiet_action,'Resource player must not invent an END status callback')
        self.assertEqual(c.read(V.FP+0x8E8+29*4),0,'Heavy descriptor26 remains unconsumed')
        self.assertFalse(c.entry_services,'Quiet resource must not submit inherited sound/car/display events')
        row.update(quarter=quarter,actual_body_wait_words={g:v['wait_word']for g,v in state.items()if g!=1},
            actual_body_frame_words={g:v['frame_word']for g,v in state.items()if g!=1},
            NULL_TransN_unchanged=True,actual_status=c.read(V.FP+0x24))
        return row,state

    def wait_reset(self,c,facing):
        """Explicit request, not an END callback or automatic entry transition."""
        original_status=c.read(V.FP+0x24);root=c.read(V.FP+0x8EC);before=len(c.entry_requests);events_before=len(c.root_events)
        idle=self.binding('IDLE',0xA)
        self.assertEqual(idle['flags'],1,'Actual own ordinary Wait flags; inherited root-head write branch must be false')
        self.assertEqual(self.rom.word(F.WAIT),0x27BDFFD8)
        c.run(F.WAIT,a0=V.O,limit=500000)
        self.assertEqual(c.read(V.FP+0x24),0xA)
        self.assertEqual(c.entry_requests[before:],[dict(action=0xA,slot='IDLE',start=0.,rate=1.,preserve=0)])
        self.assertEqual(c.read(V.FP+0x8EC),0,'Actual ordinary selector ejects TransN')
        self.assertIn(('eject',root),c.root_events[events_before:])
        self.assertEqual(c.read(A.NODES+0x14),V.TOP,'Real ordinary body root remains parented to TopN')
        self.assertEqual(c.read(V.FP+0x198),1)
        tracks=Q.decode_tracks(idle['binary'],26);maximum=0.
        for game in range(4,29):
            node=c.read(V.FP+0x8E8+game*4);expected=Q.unpack_pose(tracks[game-4].sample(0))
            actual=[c.float_at(node+off)for off in A.TRS]
            maximum=max(maximum,*[abs(a-b)for a,b in zip(actual,expected)])
        self.assertLessEqual(maximum,.03)
        self.assertFalse(c.entry_services,'No original entry audio/car/device submission after direct Wait')
        return dict(previous_action=original_status,requested_constructor=hex(F.WAIT),requests=c.entry_requests[before:],
            actual_status=c.read(V.FP+0x24),actual_GObj_clock=c.float_at(V.O+0x78),maximum_Idle0_scalar_difference=maximum,
            actual_flags=1,actual_hidden_events=list(c.root_events[events_before:]),facing=facing,
            actual_resource_load=self.last_direct_Wait_load,
            explicit_direct_request_not_native_END_callback_or_natural_entry_lifecycle=True)


def main():
    Q.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--mode',choices=['timing','full'],required=True);p.add_argument('--output-dir',type=Path,required=True)
    for n in('timing-prefix','timing-root'):p.add_argument('--'+n,type=Path)
    for n in('timing-prefix-sha256','timing-root-sha256'):p.add_argument('--'+n)
    a=p.parse_args();ready=Q.read(a.readiness);F.frozen(ready);baseline,profile,transport=F.authority(ready)
    Q.need(ready['actual_full_resource_END_hold_Wait_sha256']is None,'Never predeclare full resource success')
    if a.mode=='full':F.full_authority(ready,a.timing_prefix,a.timing_prefix_sha256,a.timing_root,a.timing_root_sha256,__file__)
    else:Q.need(ready['actual_timing_prefix_sha256']is None,'Fresh timing prefix required')
    protected=(Q.SOURCE,ROOT/'extra_characters/SubZero',F.NATIVE.parent)
    Q.need(not a.output_dir.exists()and all(a.output_dir.resolve()!=v.resolve()and v.resolve()not in a.output_dir.resolve().parents for v in protected),
           'Fresh output outside current/source/prior native evidence');a.output_dir.mkdir(parents=True)
    r=dict(schema='subzero-quiet27-sequential-resource-protocol-v1',completed=False,pass_timing_prefix_only=False,
        full_resource_END_hold_Wait_pass=False,mode=a.mode,cases=[],pose_rows=0,ordinary_updates=0,
        maximum_scalar_difference=0.,
        ordinary_update_seconds=[],cold_seconds=[],direct_Wait_seconds=[],actual_visual_own_begin_END_callback_or_entry_lifecycle_positive=None,
        model_File_binding_install_or_GPU_positive=None,compiled_or_installed_resource=False)
    path=a.output_dir/'native-quiet-resource-protocol.json';poses=a.output_dir/'resource-poses.jsonl'
    case=None;c=None;start=time.perf_counter()
    def save():Q.write(path,r)
    try:
        case=ResourceCase();C.prepare(case,ready);case.quiet=transport;case.quiet_rows=[]
        Q.need(all(hashlib.sha256(case.rom.block(lo,hi-lo)).hexdigest()==pin for(lo,hi),pin in F.CODE.items()),
               'Actual own129 Wait/parser/player native words changed')
        for slot,(duration,actions)in Q.SLOTS.items():
            for facing in(-1,1):
                action=actions[0 if facing==1 else 1];r['active_case']=dict(slot=slot,facing=facing,action=action,phase='cold actor/resource loader')
                save();cold=time.perf_counter();c=case.entrance_actor(facing);case.observe_cpu(c)
                case.expected_quiet_action=action
                case.load(c,V.ROLES[action],action,rate=.25);r['cold_seconds'].append(time.perf_counter()-cold)
                case.top_anchor=node_state(c,V.TOP)
                root_anchor=node_state(c,c.read(V.FP+0x8EC));case.assertEqual(root_anchor['wait_word'],F.NULL)
                terminal=None;stop=F.TIMING_QUARTERS[slot]if a.mode=='timing'else duration*4+F.HOLD_QUARTERS
                summary=dict(slot=slot,facing=facing,action=action,actual_load=case.last_quiet_load,pose_rows=0,first_all_body_NULL_quarter=None,
                    original_duration=duration,ordinary_steps=0,maximum_scalar_difference=0.)
                r['cases'].append(summary)
                with poses.open('a',encoding='utf-8',newline='\n')as stream:
                    for quarter in range(stop+1):
                        r['active_case'].update(quarter=quarter,phase='ordinary quarter native player'if quarter else'first loaded native pose')
                        if quarter:
                            t=time.perf_counter();case.advance(c);r['ordinary_update_seconds'].append(time.perf_counter()-t)
                            r['ordinary_updates']+=1;summary['ordinary_steps']+=1
                        row,state=case.pose(c,slot,quarter,root_anchor)
                        r['maximum_scalar_difference']=max(r['maximum_scalar_difference'],row['maximum_scalar_difference'])
                        summary['maximum_scalar_difference']=max(summary['maximum_scalar_difference'],row['maximum_scalar_difference'])
                        if quarter<duration*4:
                            for game in range(4,29):
                                case.assertEqual(c.float_at(state[game]['node']+0x7C),quarter/4,'Exact active DObj resource clock')
                                case.assertEqual(state[game]['speed_word'],0x3E800000,'Actual native quarter speed')
                        ended=all(n['wait_word']==F.NULL for g,n in state.items()if g!=1)
                        if ended and summary['first_all_body_NULL_quarter']is None:summary['first_all_body_NULL_quarter']=quarter
                        if quarter<duration*4:case.assertFalse(ended,'No early finite END')
                        if a.mode=='full'and quarter>=duration*4:
                            case.assertTrue(ended,'Actual whole body finite END at original clock required')
                            if terminal is None:terminal=state;summary['actual_END_state']=state
                            else:case.assertEqual(state,terminal,'Every native post-END scalar/AObj/cursor/clock/graph word must hold')
                        row.update(slot=slot,facing=facing,all_body_native_NULL=ended)
                        stream.write(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n');r['pose_rows']+=1;summary['pose_rows']+=1
                        if quarter%16==0:save()
                if a.mode=='full':case.assertEqual(summary['first_all_body_NULL_quarter'],duration*4)
                r['active_case']['phase']='separately requested real Wait reset';save()
                wait_started=time.perf_counter();summary['direct_Wait_reset']=case.wait_reset(c,facing)
                r['direct_Wait_seconds'].append(time.perf_counter()-wait_started)
                save()
        Q.need((r['pose_rows'],r['ordinary_updates'])==F.expected_count(a.mode),'Exact full or timing row/update counts')
        Q.need(Q.baseline_guard()==baseline,'All qualified95/59/current129 bytes remain exact');F.frozen(ready)
        r.update(completed=True,pass_timing_prefix_only=a.mode=='timing',full_resource_END_hold_Wait_pass=a.mode=='full',
            role_observations=r['pose_rows']*26,pose_archive_sha256=Q.sha(poses),helper_sha256=Q.sha(__file__),
            contract_sha256=Q.sha(F.__file__),execution_readiness_sha256=Q.sha(a.readiness),seconds=time.perf_counter()-start,
            source61_typed90_30_flags40000001_only=True,source_Main95_current129_unchanged=True,
            real_END_no_callback_invented=True,no_pose_AObj_head_cache_or_cursor_restoration_between_updates=True)
        if a.mode=='timing':r['derived_full_timeout_seconds']=F.full_budget(r)
        save()
    except BaseException:
        r['exception']=traceback.format_exc()
        if case is not None:r['pre_restore_fault_context']=case.pre_restore_fault;r['failed_load']=getattr(case,'failed_load',None)
        if c is not None:
            try:r['last_observed_native_state']=body_state(c)
            except BaseException:r['secondary_snapshot_observer_error']=traceback.format_exc()
        save();raise


if __name__=='__main__':main()
