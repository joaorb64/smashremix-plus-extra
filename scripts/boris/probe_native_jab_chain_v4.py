"""V4 Boris jab diagnostic: distinguish native caller witness from function entry.

Native Man setup, scheduler, status, moveset, animation, Map and physics run.
No FP/action/clock/pose fields are supplied or repaired. This diagnostic may
measure an abrupt join; its pass flag means the requested observation completed,
not that the existing acting or gameplay is accepted.
"""
import argparse
import hashlib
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
from scripts.boris.captured_jab_subject_v2 import CapturedBoris129, ACTIONS, need, sha, safe, inventory, load
from scripts.boris import native_jab_man_v2 as M
from scripts.humanoid.animation import unpack_pose

STATUS_SLOT={action:slot for slot,action in ACTIONS.items()}
WATCH={0x800E6F24:'SetStatus',0x800E07D4:'PlayAnim',0x800E02A8:'motion_events',
       0x8014EBB4:'Jab3SetStatus',0x800D87D0:'velocity_transfer'}


def code_readset():
    out={}
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).absolute()
        if path.suffix=='.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
            out[path.relative_to(ROOT).as_posix()]=sha(path)
    out[Path(__file__).relative_to(ROOT).as_posix()]=sha(__file__)
    return out


def f32(ctx,at):
    return struct.unpack('>f',ctx.block(at,4))[0]


def state(ctx,include_pose=True):
    q,fp,g=ctx.q,ctx.fp,ctx.actor
    vec=lambda at:list(struct.unpack('>3f',ctx.block(at,12)))
    row=dict(status=q.read(fp+0x24),motion=q.read(fp+0x28),clock=f32(ctx,g+0x78),
        clock_word=q.read(g+0x78),rate=f32(ctx,ctx.top+0x78),LR=M.signed(q.read(fp+0x44)),
        kinetics=q.read(fp+0x14C),position=vec(ctx.top+0x1C),percent=q.read(fp+0x2C),
        ground_velocity=vec(fp+0x60),air_velocity=vec(fp+0x48),jostle=list(struct.unpack('>2f',ctx.block(fp+0x70,8))),
        floor_line=M.signed(q.read(fp+0xEC)),floor_flags=q.read(fp+0xF4),
        controller=q.read(fp+0x1B0),controller_raw=ctx.block(M.CONTROLLER,10).hex(),
        native_input_hex=ctx.block(fp+0x1B4,0x14).hex(),native_control_flags=q.read(fp+0x18C),
        native_motion_flags=q.read(fp+0x198),native_figatree=q.read(fp+0x9CC),
        native_animation_heap=q.read(fp+0x9D0),motion_flag1=q.read(fp+0x180),
        native_jab_input_count=q.read(fp+0xB18),actual_callbacks=[q.read(fp+0x9D4+4*i) for i in range(4)],
        hitboxes=[dict(state=q.read(fp+0x294+0xC4*i),joint=q.read(fp+0x29C+0xC4*i),
            damage=q.read(fp+0x2A0+0xC4*i),radius=f32(ctx,fp+0x2B8+0xC4*i)) for i in range(4)])
    need(all(math.isfinite(v) for v in [row['clock'],row['rate'],*row['position'],*row['ground_velocity'],*row['air_velocity']]),
         'Nonfinite native actor clock/transform/velocity')
    if include_pose:
        row['body']=[dict(source_joint=i,DObj=node,anim_wait_word=q.read(node+0x74),
            anim_frame=f32(ctx,node+0x7C),anim_speed=f32(ctx,node+0x78),
            TRS=[f32(ctx,node+off) for off in M.N.TRS]) for i,node in enumerate(ctx.body)]
    return row


def pose_comparison(ctx,row):
    """Record the native DObj clock and compare that explicit time, not a guess.

    Negative finite EOF clocks are retained verbatim and are not silently
    reinterpreted as an endpoint. SetStatus/PlayAnim events provide the clocks
    needed to establish what the native transition actually loads/displays.
    """
    slot=STATUS_SLOT.get(row['status'])
    if slot is None:return dict(slot=None,comparison_available=False)
    differences=[];samples=[]
    for body in row['body']:
        tick=body['anim_frame'];i=body['source_joint']
        if tick<0 or not math.isfinite(tick):
            return dict(slot=slot,comparison_available=False,reason='Native finite EOF/negative DObj clock retained',
                        negative_source_joints=[r['source_joint'] for r in row['body'] if r['anim_frame']<0])
        values=list(unpack_pose(ctx.view.tracks[slot][i].sample(tick)))
        delta=[a-b for a,b in zip(body['TRS'],values)]
        samples.append(values);differences.append(delta)
    maximum=max(abs(x) for row_ in differences for x in row_)
    owner,axis=max(((i,k) for i in range(len(differences)) for k in range(9)),key=lambda z:abs(differences[z[0]][z[1]]))
    return dict(slot=slot,comparison_available=True,clock_authority='Each actual DObj.anim_frame at+0x7C',
        maximum_local_TRS_error=maximum,worst_source_joint=owner,worst_channel=axis,
        source_packet_TRS=samples,actual_minus_packet=differences,
        exact_pose_or_geometry_or_aesthetic_accepted=False)


class Observe:
    def __init__(self,ctx):
        self.ctx,self.events,self.pending,self.tick=ctx,[],[],-1
        self.callsites=[]
        self.watch=dict(WATCH)
        for label in ('BorisMelee.on_action_changed_','BorisMelee.jab2_main_','BorisMelee.jab3_main_'):
            self.watch[ctx.view.labels[label]]=label
        ctx.q.native_entry_observer=self.entry;ctx.q.movement_close_returns=self.close

    def close(self,pc):
        q=self.ctx.q
        while self.pending and pc==self.pending[-1]['return_pc'] and q.r[29]==self.pending[-1]['SP']:
            row=self.pending.pop();row.update(returned=True,after=state(self.ctx))
            if row['kind'] in ('PlayAnim','SetStatus'):
                row['after_packet_comparison']=pose_comparison(self.ctx,row['after'])
            if row['kind']=='SetStatus':
                need(row['after']['status']==row['args'][1], 'Native SetStatus returned a different requested status')
                slot=STATUS_SLOT.get(row['after']['status'])
                if slot:
                    need(row['after']['native_motion_flags']==1 and row['after']['native_animation_heap']==self.ctx.anim,
                         'Native status did not retain its own ordinary flags1/real animation heap')

    def entry(self,pc):
        self.close(pc);q=self.ctx.q
        if pc==0x8014EA84 and q.r[4]==self.ctx.actor:
            # Exact native JAL site: r31 still belongs to the preceding callee.
            # Observe it without manufacturing a callable-entry return pair.
            need(q.read(pc)==self.ctx.rom.word(pc)==0x0C039BC9 and
                 q.read(pc+4)==self.ctx.rom.word(pc+4)==0x3C073F80,
                 'Native Jab1 SetStatus caller/delay-slot ABI differs')
            self.callsites.append(dict(iteration=self.tick,pc=pc,kind='Jab1_SetStatus_callsite',
                instruction=q.read(pc),target=0x800E6F24,args_before_delay_slot=list(q.r[4:8]),
                preceding_callee_RA=q.r[31],SP=q.r[29],before=state(self.ctx),
                expected_SetStatus_return_PC=pc+8,callable_function_entry=False))
        if pc not in self.watch:return
        # on_action_changed receives FP; all other watched functions receive GObj.
        label=self.watch[pc];expected=self.ctx.fp if label.endswith('on_action_changed_') else self.ctx.actor
        if q.r[4]!=expected:return
        need(pc not in q.traps and q.read(pc)==self.ctx.rom.word(pc), 'Watched native entry trapped or stale')
        process=q.read(0x80046A60)
        need(process and q.read(process+0x18)==self.ctx.actor,'Jab/status callback has no native scheduler ownership')
        row=dict(sequence=len(self.events),iteration=self.tick,kind=label,entry=pc,args=list(q.r[4:8]),
                 return_pc=q.r[31],SP=q.r[29],process=process,before=state(self.ctx),returned=False)
        self.events.append(row);self.pending.append(row)


def controller(ctx,held):
    need(held in (0,0x8000),'Only neutral/A device input is declared')
    previous=ctx.q.read(M.CONTROLLER,2)
    tap=(held^previous)&held;release=(held^previous)&previous
    # SYController boundary only; Man creates its own FP input/counter fields.
    for off,value in ((0,held),(2,tap),(4,held),(6,release),(8,0),(9,0)):
        ctx.q.write(M.CONTROLLER+off,value,1 if off>=8 else 2)
    return dict(held=held,tap=tap,release=release,raw=ctx.block(M.CONTROLLER,10).hex())


def one_context(view,facing,scenario):
    ctx=M.ManContext(view,facing);obs=Observe(ctx)
    out=dict(facing=facing,scenario=scenario,frames=[],events=obs.events,native_caller_witnesses=obs.callsites,controller_inputs=[],
        actual_descriptor=ctx.submitted_descriptor.hex(),default_descriptor=ctx.default_descriptor.hex(),
        actor=ctx.actor,FP=ctx.fp,actual_body_domain=ctx.body_domain,body_domain_proof=ctx.body_domain_proof,native_sizing_row=ctx.own_sizes,
        real_animation_heap=dict(base=ctx.anim,bytes=ctx.anim_size),stage=ctx.stage_observation,
        native_control_boundary=ctx.control_boundary,native_processes=ctx.processes,
        initialization=ctx.q.initialization_receipt)
    settled=0;started=False;wait_suffix=0;requested=[];order=[];last_hold=False
    try:
        for tick in range(96):
            obs.tick=tick;before=state(ctx,False);held=0
            if not started and settled>=3:
                held=0x8000;started=True;requested.append('JAB1')
            elif scenario=='chain' and started and not last_hold:
                next_=((0xBE,9.,'JAB2'),(0xBF,11.,'JAB3'))
                for action,clock,slot in next_:
                    if before['status']==action and before['clock']>=clock and slot not in requested:
                        held=0x8000;requested.append(slot);break
            out['controller_inputs'].append(dict(iteration=tick,**controller(ctx,held)))
            last_hold=bool(held)
            ctx.invoke(0x8000A5E4)
            after=state(ctx);after['iteration']=tick;out['frames'].append(after)
            if not order or order[-1]!=after['status']:order.append(after['status'])
            need(after['LR']==facing and not after['percent'] and not any(after['jostle']),
                 'Facing/damage/jostle interference invalidates the declared input scenario')
            need(after['kinetics']==0 and after['floor_line']==1, 'Actor left the declared static native main floor')
            if not started:
                settled=settled+1 if after['status']==10 else 0
                need(tick<29 or settled>=3, 'Three neutral native Wait updates were not earned within30')
            elif after['status']==10:
                wait_suffix+=1
                if wait_suffix==4:break
            else:
                need(after['status'] in (0xBE,0xBF,0xDC), 'Unexpected native status in the declared single/chained jab scenario')
            ctx.check()
        else:raise ValueError('Native requested jab/Wait suffix did not complete within96 scheduler updates')
        expected=[10,0xBE,10] if scenario=='single' else [10,0xBE,0xBF,0xDC,10]
        need(order==expected and wait_suffix==4 and not obs.pending
             and all(e['returned'] for e in obs.events),'Native jab status sequence/return/Wait suffix incomplete')
        _,pool=ctx.actor_aobjs()
        out.update(passed=True,status_order=order,requested_controller_pulses=requested,Wait_suffix=wait_suffix,
            live_native_pool=pool,actual_AObj_and_malloc_events=ctx.q.events,
            real_native_mallocs=ctx.q.malloc_rows,actual_audio_enqueue_service=ctx.device_audio,
            actual_rumble_device_service=ctx.device_rumble,host_controller_writes=ctx.q.host_controller_writes,
            actual_motion_pointer_reads={str(k):sorted(v) for k,v in ctx.q.motion_pointer_reads.items()})
    except BaseException as e:
        out.update(passed=False,error=repr(e),traceback=traceback.format_exc(),fault=dict(PC=ctx.q.pc,RA=ctx.q.r[31],SP=ctx.q.r[29],
            GPR=list(ctx.q.r),pending_status_or_callback=obs.pending,native_calls=list(ctx.q.calls)[-30:],
            allocation=ctx.q.allocation_observation),real_native_mallocs=ctx.q.malloc_rows)
        e.jab_partial=out;raise
    finally:
        ctx.q.native_entry_observer=None;ctx.q.movement_close_returns=None;ctx.restore_controller()
    try:out['native_destroy']=ctx.destroy()
    except BaseException as e:
        out.update(passed=False,cleanup_error=repr(e));e.jab_partial=out;raise
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','package','readiness','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--mode',choices=('smoke','chain'),required=True)
    ap.add_argument('--smoke',type=Path)
    a=ap.parse_args();started=time.monotonic()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole heavy lease required')
    out=safe(a.output);cap=safe(a.capture);package=safe(a.package)
    need(out.is_relative_to(ROOT/'artifacts/boris') and not out.exists()
         and not out.is_relative_to(cap) and not out.is_relative_to(package), 'Fresh disjoint Boris artifact report required')
    ready=load(a.readiness)
    need(ready['schema']=='boris-current129-native-jab-chain-readiness-v4','Exact own readiness role required')
    # Pending compile authorities refuse before reading ROM or making output.
    for name in ('rom_sha256','symbols_sha256','Boris_capture_authority_sha256'):
        need(type(ready[name]) is str and len(ready[name])==64, 'Actual completed matching capture pin pending: '+name)
    protected={str(safe(a.readiness)):sha(a.readiness)}
    for name,digest in ready['consumed_code_RAW'].items():
        need(sha(ROOT/name)==digest,'Frozen consumed code differs: '+name);protected[str(ROOT/name)]=digest
    for name,digest in ready['primary_evidence_RAW'].items():
        need(sha(ROOT/name)==digest,'Primary body-domain evidence differs: '+name);protected[str(ROOT/name)]=digest
    need((a.mode=='chain')==(a.smoke is not None),'Fresh same-closure smoke is required before full chain')
    view=CapturedBoris129(cap,package,ready)
    capture_before=inventory(cap);package_before=inventory(package)
    closure=code_readset()
    need(closure==ready['consumed_code_RAW'],'Runtime imported code closure differs from readiness')
    report=dict(schema='boris-current129-real-controller-native-jab-diagnostic-v4',passed=False,mode=a.mode,
        ROM_sha256=sha(view.rom_path),symbols_sha256=sha(view.symbol_path),fighter_id=view.fighter_id,
        input_helpers_RAW=closure,source129_RAW=view.RAW,actual_resource_rows=view.resource_rows,
        actual_Main_model=view.static_rows,actual_status_bindings={k:{x:y for x,y in v.items() if x!='binary'} for k,v in view.bindings.items()},
        contexts=[],no_host_FP_action_clock_pose_or_pointer_repairs=True,
        boundaries=['Fresh initialized native segments with declared diagnostic Task arena',
            'ROM DMA and VPK decompression transports','libc bzero',
            'recursive aligned File-size leaf during native roster sizing only',
            'audio enqueue returnsNULL; outgoing rumble device commands',
            'scene descriptor inputs, native skip-entry then genuine UnlockPlayerControl',
            'raw SYController A/neutral inputs; native gcRunAll iterations, not full scene frames'],
        source_or_gameplay_or_hitbox_or_speed_change=False,native_GPU_video_manual_or_full_scene_8Mi_accepted=False,
        actual_aesthetic_pop_or_fix_accepted=False)
    if a.smoke:
        prior=load(a.smoke)
        need(prior['passed'] is True and prior['mode']=='smoke' and prior['input_helpers_RAW']==closure
             and prior['ROM_sha256']==report['ROM_sha256'] and prior['source129_RAW']==view.RAW
             and prior['protections']['all_inputs_unchanged'] is True, 'Actual same-closure successful smoke required')
        protected[str(safe(a.smoke))]=sha(a.smoke);report['smoke_sha256']=sha(a.smoke)
    failure=None
    try:
        for facing,scenario in ([(1,'single')] if a.mode=='smoke' else [(f,s) for f in (-1,1) for s in ('single','chain')]):
            report['contexts'].append(one_context(view,facing,scenario))
        report['passed']=True
    except BaseException as e:
        failure=e
        if hasattr(e,'jab_partial'):report['contexts'].append(e.jab_partial)
        report.update(error=repr(e),traceback=traceback.format_exc(),native_context_fault=getattr(e,'native_man_fault',None),
            observed_body_domain=getattr(e,'observed_body_domain',None))
    finally:
        checks=dict(capture_unchanged=inventory(cap)==capture_before,source129_unchanged=inventory(package)==package_before,
                    helper_and_readiness_unchanged=all(sha(n)==h for n,h in protected.items()))
        checks['all_inputs_unchanged']=all(checks.values())
        report.update(protections=checks,passed=report['passed'] and all(checks.values()),elapsed_seconds=time.monotonic()-started)
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as stream:stream.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),sha256=sha(out),passed=report['passed'],contexts=len(report['contexts']),elapsed=report['elapsed_seconds'])))
    if failure:raise failure
    need(report['passed'],'Protected input changed')


if __name__=='__main__':main()
