"""Smoke-first genuine controller/Man DASH-RUN-BRAKE diagnostic.

No source authoring, speed edits, emulator or RSP/GPU execution. Full mode
requires the same-closure smoke. Foot clearance/drift is measured, not granted
an invented aesthetic pass. GC iterations are not the complete scene frame loop.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import ground_compact_public_contract_v1 as P
from scripts.subzero.compiled_ground_compact_private_v1 import CapturedGroundCompact104
from scripts.subzero import ground_movement_man_v6 as M
from scripts.subzero import ground_compact_native_demo_v2 as N
import model_files as MF

C = P.C
RUNWAY_SHA = '7f698447332cf56c52937e0965e76378c0cf98c8b256318c1c6325e8522f7c7f'
EXPECTED_ATTRIBUTES = dict(traction=struct.unpack('>f',bytes.fromhex('3FE66666'))[0],
    dash_speed=80.,dash_decel=6.,run_speed=75.,dash_to_run=16.)
WATCH = {0x8013ED00:'DashSetStatus',0x8013EEE8:'RunSetStatus',0x8013F05C:'BrakeSetStatus',
    0x800E6F24:'SetStatus',0x8013EA40:'DashUpdate',0x8013EA90:'DashInterrupt',
    0x8013EC58:'DashPhysics',0x8013ECB0:'DashMap',0x8013EE50:'RunInterrupt',
    0x800D8B94:'RunPhysics',0x800DDEC4:'RunMap',0x800D94C4:'BrakeUpdate',
    0x8013EFB0:'BrakeInterrupt',0x8013F014:'BrakePhysics',0x800DDEE8:'WaitBrakeMap',
    0x800D8BB4:'WaitPhysics',0x800D87D0:'VelocityTransfer'}


def helpers():
    out = {}
    for mod in list(sys.modules.values()):
        name = getattr(mod, '__file__', None)
        if name:
            path = Path(name).resolve()
            if path.suffix == '.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                out[str(path)] = C.sha(path)
    out[str(Path(__file__).resolve())] = C.sha(Path(__file__))
    return out


def f32(x):
    return struct.unpack('>f',struct.pack('>f',x))[0]


def state(ctx):
    q, fp, g = ctx.q, ctx.fp, ctx.actor
    vec = lambda at: list(struct.unpack('>3f',ctx.block(at,12)))
    row = dict(status=q.read(fp+0x24), motion=q.read(fp+0x28), clock_word=q.read(g+0x78),
        clock=struct.unpack('>f',ctx.block(g+0x78,4))[0], rate=struct.unpack('>f',ctx.block(ctx.top+0x78,4))[0],
        LR=M.signed(q.read(fp+0x44)), kinetics=q.read(fp+0x14C), percent=q.read(fp+0x2C),
        controller_x=M.signed(q.read(fp+0x1C2,1),8), position=vec(ctx.top+0x1C),
        controller_pointer=q.read(fp+0x1B0),controller_raw_hex=ctx.block(M.CONTROLLER,10).hex(),
        native_control_flags_word=q.read(fp+0x18C),
        air_velocity=vec(fp+0x48), ground_velocity=vec(fp+0x60),
        jostle=list(struct.unpack('>2f',ctx.block(fp+0x70,8))),
        floor_line=M.signed(q.read(fp+0xEC)), floor_flags=q.read(fp+0xF4), floor_normal=vec(fp+0xF8),
        native_motion_flags=q.read(fp+0x198), native_figatree=q.read(fp+0x9CC),
        last_native_loaded_File=q.allowed_motion[0] if q.allowed_motion else None)
    values=[row['clock'],row['rate'],*row['position'],*row['air_velocity'],*row['ground_velocity'],*row['jostle'],*row['floor_normal']]
    if not all(math.isfinite(x) for x in values):
        raise ValueError('Native movement contains a nonfinite clock/transform/velocity')
    return row


class Observe:
    def __init__(self, ctx):
        self.ctx, self.events, self.pending, self.tick = ctx, [], [], -1
        ctx.q.native_entry_observer = self.entry
        ctx.q.movement_close_returns = self.close

    def close(self, pc):
        q = self.ctx.q
        while self.pending and pc == self.pending[-1]['return_pc'] and q.r[29] == self.pending[-1]['SP']:
            row = self.pending.pop()
            row.update(returned=True, after=state(self.ctx))
            if row['kind'] in ('DashPhysics','RunPhysics','BrakePhysics'):
                self.check_physics(row)

    def entry(self, pc):
        self.close(pc)
        q = self.ctx.q
        if pc not in WATCH or q.r[4] != self.ctx.actor:
            return
        if pc in q.traps or q.read(pc) != self.ctx.rom.word(pc):
            raise ValueError('Watched movement entry is trapped or differs from ROM')
        process = q.read(0x80046A60)
        if not process or q.read(process+0x18) != self.ctx.actor:
            raise ValueError('Movement callback lacks native scheduler Process ownership')
        row = dict(sequence=len(self.events), tick=self.tick, kind=WATCH[pc], entry=pc,
            args=list(q.r[4:8]), return_pc=q.r[31], SP=q.r[29], process=process,
            before=state(self.ctx), returned=False)
        self.events.append(row)
        self.pending.append(row)

    def check_physics(self, row):
        before, after = row['before'], row['after']
        status = {'DashPhysics':15,'RunPhysics':16,'BrakePhysics':17}[row['kind']]
        if before['status'] != status or after['status'] != status:
            raise ValueError('Physics entry/return changed its own movement status')
        expected = before['ground_velocity'][0]
        if row['kind']=='DashPhysics' and before['clock']>=7:
            expected = max(0.,f32(expected-self.ctx.attributes['dash_decel']))
        if row['kind']=='BrakePhysics':
            expected = max(0.,f32(expected-f32(self.ctx.attributes['traction']*1.25)))
        if after['ground_velocity'][0] != expected:
            raise ValueError('Native ground velocity differs from its actual loaded physics branch')
        nx, ny = before['floor_normal'][:2]
        x = f32(f32(f32(before['LR']*ny)*expected)+before['jostle'][0])
        y = f32(f32(before['LR']*-nx)*expected)
        if max(abs(after['air_velocity'][0]-x),abs(after['air_velocity'][1]-y))>1e-4:
            raise ValueError('Native ground-to-world velocity transfer differs from its actual floor normal')
        row['loaded_attribute_physics_error'] = max(abs(after['air_velocity'][0]-x),abs(after['air_velocity'][1]-y))


def model_foot_points(view):
    me, ce = [view.table[view.definitions[n]] for n in ('SUBZERO_MAIN','SUBZERO_CHARACTER')]
    f = MF.load(view.processed/'main.bin',view.processed/'character.bin',
        main_int_head=me.tbl,main_ext_head=me.res,char_int_head=ce.tbl)
    detail=f.details['hi']
    geo,_=MF.decode_model(f,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geo.tris)!=741:
        raise ValueError('Actual matched high-detail model is not the reviewed741-triangle body')
    out={}
    for j in (19,24):
        points=sorted({(int(c[0]),tuple(float(x)for x in c[1]))for t in geo.tris if t.joint==j for c in t.corners})
        if not points or any(not 0<=owner<25 for owner,xyz in points):
            raise ValueError('Foot display group has no bounded actual packed vertices')
        out[j]=points
    return out


def foot_sample(ctx, points):
    out={}
    for draw_joint, local in points.items():
        values=[]
        for owner, xyz in local:
            at=0x81006000
            for i,word in enumerate(struct.unpack('>3I',struct.pack('>3f',*xyz))):
                ctx.q.write(at+4*i,word)
            # Primary gmcollision.c: actual DObj + mutable vector offset API.
            # This naturally updates native FTParts matrix caches, not pose data.
            ctx.invoke(0x800EDF24,ctx.body[owner],at)
            world=list(struct.unpack('>3f',ctx.block(at,12)))
            segments=[(a,b)for index,(a,b)in enumerate(zip(ctx.floor_points,ctx.floor_points[1:]))
                if a[0]<=world[0] and (world[0]<b[0] or(index==len(ctx.floor_points)-2 and world[0]==b[0]))]
            if len(segments)!=1:
                raise ValueError('Foot point is outside the declared continuous native runway')
            a,b=segments[0];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
            signed_height=((world[0]-a[0])*-dy+(world[1]-a[1])*dx)/length
            vertical_height=world[1]-(a[1]+(world[0]-a[0])*dy/dx)
            values.append(dict(owner=owner,local_xyz=xyz,world_xyz=world,signed_floor_height=signed_height,
                vertical_floor_height=vertical_height,floor_segment=[a,b]))
        out[str(draw_joint)]=values
    return out


def one_context(view, facing, mode, points):
    ctx=M.ManContext(view,facing)
    rec=Observe(ctx)
    data=dict(facing=facing,stage=M.STAGE,native_MapSpawn_argument=ctx.spawn,
        submitted_FTDesc=ctx.submitted_descriptor.hex(),default_FTDesc=ctx.default_descriptor.hex(),
        native_spawn_position=ctx.spawn_position,actor=ctx.actor,FP=ctx.fp,actual_attributes=ctx.attributes,
        native_GC_setup=ctx.gc_setup,native_roster_count=ctx.files.fighter_count,native_sizing_row=ctx.own_sizes,
        real_animation_heap=ctx.anim,real_animation_heap_bytes=ctx.anim_size,processes=ctx.processes,
        initialization=ctx.q.initialization_receipt,frames=[],events=rec.events,
        actual_controller_input_writes=ctx.q.host_controller_writes,
        stage_observation=ctx.stage_observation,native_control_boundary=ctx.control_boundary,
        native_malloc_count=len(ctx.q.malloc_rows),
        zero_alignment_allocations=[r for r in ctx.q.malloc_rows if r['args'][1]==0])
    frame_counter_before=ctx.q.read(0x8003CB30)
    _,data['native_initial_body_AObjs']=ctx.actor_aobjs()
    if ctx.attributes != EXPECTED_ATTRIBUTES:
        raise ValueError('Actor attributes differ from the measured public104 resource')
    phase='settle';run_wraps=0;last_run_clock=None;wait_suffix=0;neutral=False;settled=0
    try:
        for tick in range(128 if mode=='full'else 40):
            rec.tick=tick
            if phase=='settle' and settled>=3:
                ctx.q.write(M.CONTROLLER+8,(80*facing)&255,1)
                phase='held'
            ctx.invoke(0x8000A5E4)
            row=state(ctx);row.update(iteration=tick,phase=phase)
            if row['percent'] or any(row['jostle']):
                raise ValueError('Stage/edge/damage/jostle interference precludes the controlled movement attribution')
            ground_wait=row['status']==10 and row['kinetics']==0 and row['floor_line']==1
            if phase=='settle':
                settled=settled+1 if ground_wait else 0
                if tick>=29 and settled<3:
                    raise ValueError('Native actor did not earn three neutral grounded Wait updates within30')
            elif row['kinetics']!=0 or row['floor_line']!=1:
                raise ValueError('Moving actor left the declared continuous native main floor')
            if phase!='settle' and row['LR']!=facing:
                raise ValueError('Native movement unexpectedly changed the declared facing')
            expected_slot={10:'IDLE',15:'DASH',16:'RUN',17:'RUN_BRAKE'}.get(row['status'])
            if phase!='settle' and (expected_slot is None or row['native_motion_flags']!=1 or row['native_figatree']!=ctx.anim
                    or row['last_native_loaded_File']!=view.bindings[expected_slot]['file']):
                raise ValueError('Native movement status/File/flags1 publication differs')
            if phase!='settle' and row['rate']!=1.:
                raise ValueError('Declared default-rate movement scenario encountered a native rate modifier')
            row['feet']=foot_sample(ctx,points)
            if data['frames']:
                previous=data['frames'][-1]
                row['root_delta']=[a-b for a,b in zip(row['position'],previous['position'])]
                for joint,feet in row['feet'].items():
                    for now,old in zip(feet,previous['feet'][joint]):
                        delta=[a-b for a,b in zip(now['world_xyz'],old['world_xyz'])]
                        a,b=now['floor_segment'];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
                        now['world_delta']=delta
                        now['world_tangent_displacement']=(delta[0]*dx+delta[1]*dy)/length
            data['frames'].append(row)
            ctx.check()
            if mode=='smoke' and row['status']==15 and any(e['kind']=='DashPhysics'and e['returned']for e in rec.events):
                if row['controller_x']!=80*facing:
                    raise ValueError('Actual Man input consumer did not receive the supplied device X')
                data['smoke_native_controller_Dash_physics']=True
                break
            if row['status']==16:
                if row['ground_velocity'][0]!=ctx.attributes['run_speed']:
                    raise ValueError('Native RUN does not retain the loaded run speed')
                if last_run_clock is not None and row['clock']<last_run_clock:
                    run_wraps+=1
                last_run_clock=row['clock']
                if run_wraps==2 and not neutral:
                    ctx.q.write(M.CONTROLLER+8,0,1);neutral=True;phase='neutral'
            if neutral and row['status']==10:
                wait_suffix+=1
                if wait_suffix>=8:
                    break
        else:
            raise ValueError('Bounded native input sequence did not complete its requested movement opportunity')
        statuses=[]
        moving=[r for r in data['frames'] if r['phase']!='settle']
        for r in [dict(status=10),*moving]:
            if not statuses or statuses[-1]!=r['status']:statuses.append(r['status'])
        expected=[10,15]if mode=='smoke'else[10,15,16,17,10]
        if statuses!=expected or rec.pending or any(not e['returned']for e in rec.events):
            raise ValueError('Native status order or matching callback returns differ')
        if mode=='full'and(run_wraps!=2 or wait_suffix<8):
            raise ValueError('Continuous two-wrap/neutral-Brake/Wait suffix is incomplete')
        data.update(passed=True,status_order=statuses,actual_RUN_wraps=run_wraps,Wait_suffix_updates=wait_suffix,
            actual_neutral_settling_updates=sum(r['phase']=='settle'for r in data['frames']),
            native_Task_mallocs=ctx.q.malloc_rows,actual_audio_enqueue_service=ctx.device_audio,
            actual_rumble_device_service=ctx.device_rumble,native_foot_world_queries=True,
            native_speed_API_calls=[r for r in ctx.q.events if r['name']=='speed_API'],
            entire_native_motion_File_loads=[r for r in ctx.q.events if r['name']=='File_force'],
            scene_frame_counter_before=frame_counter_before,scene_frame_counter_after=ctx.q.read(0x8003CB30),
            time_axis='Actual gcRunAll iterations and native logical clocks; not full scene frames or wall-clock gameplay.',
            model_foot_height_drift_or_GPU_aesthetic_accepted=False)
    except BaseException as error:
        data.update(passed=False,error=repr(error),fault=dict(PC=ctx.q.pc,RA=ctx.q.r[31],SP=ctx.q.r[29],registers=list(ctx.q.r),
            callbacks_pending=rec.pending,last_native_calls=list(ctx.q.calls)[-16:],
            allocation_observation=ctx.q.allocation_observation))
        error.movement_partial=data
        raise
    finally:
        ctx.q.native_entry_observer=None;ctx.q.movement_close_returns=None
        ctx.restore_controller()
    try:
        data['native_destroy']=ctx.destroy()
    except BaseException as error:
        data.update(passed=False,cleanup_error=repr(error))
        error.movement_partial=data
        raise
    return data


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','private-capture','baseline-capture','package','runway','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--mode',choices=('smoke','full'),required=True)
    ap.add_argument('--smoke',type=Path)
    a=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists()or((a.mode=='full')!=(a.smoke is not None)):
        raise ValueError('Existing sole lease/fresh output/smoke-first gate required')
    readroots=[p.resolve()for p in(a.capture,a.private_capture,a.baseline_capture,a.package)]
    output=P.fresh_output(a.output,readroots)
    if not output.is_relative_to(a.capture.resolve().parent):
        raise ValueError('Native diagnostic must use a fresh sibling artifact report outside capture inputs')
    report=dict(schema='subzero-public104-native-Man-ground-movement-coupling-v6',passed=False,mode=a.mode,
        contexts=[],native_full_scene_frame_loop_8Mi_RSP_GPU_manual_or_publication_accepted=False,
        existing_native_head_legs_draw_issue_open=True,no_source_or_physics_speed_changes=True)
    protected={};closure=None;started=time.monotonic();failure=None
    try:
        public=P.guard(a.package);parity=P.require_public_compile(a.capture,a.package)
        view=CapturedGroundCompact104(a.private_capture,a.baseline_capture)
        if public['private_RAW']!=view.view['RAW']or view.build['rom_sha256']!=P.ROM_SHA:
            raise ValueError('Current public104 does not exactly project to the matched native private104 subject')
        if C.sha(a.runway)!=RUNWAY_SHA:
            raise ValueError('Exact measured native Sector Z opportunity authority required')
        runway=C.read(a.runway)
        if runway['passed']is not True or runway['ROM_sha256']!=P.ROM_SHA:
            raise ValueError('Static runway subject differs')
        points=model_foot_points(view)
        closure=helpers();protected.update(closure)
        for path in(a.runway,a.capture/'build.json',a.private_capture/'build.json',view.rom_path,view.symbol_path):
            protected[str(path.resolve())]=C.sha(path)
        protected.update(view.baseline_readset)
        primary=list(N.PRIMARY)+['artifacts/bomberman/research/native/gmcollision.c','artifacts/bomberman/research/native/mpcollision.c',
            'artifacts/bomberman/research/native/fttypes.h','artifacts/bomberman/research/native/mptypes.h',
            'artifacts/bomberman/research/native/ftparam.c','artifacts/bomberman/research/native/controller.h',
            'artifacts/scorpion/motions-20261127/native-reference/ftcommondash.c','artifacts/scorpion/motions-20261127/native-reference/ftcommonrun.c',
            'artifacts/scorpion/motions-20261127/native-reference/ftcommonrunbrake.c',
            'artifacts/bomberman/push-field-consumer-audit-20261207-v1/matching-source/src/ft/ftphysics.c']
        for name in primary:
            digest=C.sha(ROOT/name)
            if name in N.PRIMARY and digest!=N.PRIMARY[name]:
                raise ValueError('Pinned primary native ABI changed: '+name)
            protected[str(ROOT/name)]=digest
        report.update(public_parity=parity,public104_RAW=public['RAW'],input_helper_RAW=closure,
            ROM_sha256=P.ROM_SHA,symbols_sha256=P.SYMBOLS_SHA,runway_sha256=RUNWAY_SHA,
            boundaries=['ROM DMA','VPK','libc bzero','recursive aligned File-size leaf only during roster scan',
                'outgoing rumble device command','audio enqueue service800269C0 returnsNULL; no audio mixer execution'],
            motion_source65_sha256=P.Q.SOURCE,model_foot_points=points,primary_native_source_RAW={p:h for p,h in protected.items()if p not in closure})
        if a.smoke is not None:
            prior=C.read(a.smoke)
            if(prior['passed']is not True or prior['mode']!='smoke'or prior['input_helper_RAW']!=closure
                    or prior['public104_RAW']!=public['RAW']or prior['ROM_sha256']!=P.ROM_SHA
                    or prior['finally_all_readsets_unchanged']is not True):
                raise ValueError('Actual same-closure startup/controller smoke required')
            protected[str(a.smoke.resolve())]=C.sha(a.smoke);report['smoke_sha256']=C.sha(a.smoke)
        for facing in((1,)if a.mode=='smoke'else(1,-1)):
            report['contexts'].append(one_context(view,facing,a.mode,points))
        report['passed']=True
    except BaseException as error:
        failure=error;report['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if hasattr(error,'movement_partial'):report['partial_context']=error.movement_partial
        if hasattr(error,'native_demo_fault'):report['native_first_fault']=error.native_demo_fault
        if hasattr(error,'native_man_fault'):report['native_Man_first_fault']=error.native_man_fault
    finally:
        report['seconds']=time.monotonic()-started
        try:
            unchanged=bool(protected)and all(C.sha(Path(p))==h for p,h in protected.items())
            if closure is not None:unchanged &= helpers()==closure
            if 'public'in locals():
                unchanged &= P.guard(a.package)['RAW']==public['RAW']
                unchanged &= P.guard(a.capture/'inputs')['RAW']==public['RAW']
            if 'view'in locals():
                unchanged &= C.inventory(view.package)==view.build['source_inputs_sha256']
                unchanged &= C.inventory(view.processed)==view.build['processed_inputs_sha256']
                unchanged &= C.inventory(view.baseline_capture/'inputs')==view.baseline_RAW
        except BaseException as error:
            unchanged=False;report['protection_error']=repr(error)
        report['finally_all_readsets_unchanged']=bool(unchanged);report['protected_readset_RAW']=protected
        if not unchanged:
            report['passed']=False
            if failure is None:failure=ValueError('Consumed code/source/capture readset changed')
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('xb')as f:f.write(C.encode(report))
    if failure is not None:raise failure
    print(json.dumps(dict(passed=True,mode=a.mode,contexts=len(report['contexts']),report=str(output),seconds=report['seconds'])))


if __name__=='__main__':
    main()
