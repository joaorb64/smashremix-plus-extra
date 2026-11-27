"""Read-only native spear/flame air entry, terminal and hidden-root witness.

Reuses the qualified full-body/GC fixture. Status resource lookup, cache
construction and exhausted weapon pools are explicit services. Actual owned
initializers/main/cleanup, native NEWstatus/cleanup dispatch, figure load/play,
hidden ejection and common Fall selection execute on the qualified capture.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.audit_specials import transform
from scripts.scorpion.source_contract import display_triangles,sha
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

SPECIALS={'NSP_AIR':dict(action=0xE5,duration=56,scope='ScorpionSpear',initial='air_initial_',main='main_'),
          'DSP_AIR':dict(action=0xE7,duration=48,scope='ScorpionSpecial',initial='initial_dsp_air_',main='dsp_main_')}
BASELINE_ROM='b802adc54f79f57b6a62309cc3aa622b4781d372e0983657f328ff85f807e1c6'


class Continuity(A.NativeAirChecks):
    def slot(self,action):
        for slot,row in SPECIALS.items():
            if row['action']==action:return slot
        return super().slot(action)

    def binding(self,slot,action=None):
        if slot not in SPECIALS:return super().binding(slot,action)
        row=SPECIALS[slot];action=row['action'] if action is None else action
        self.assertEqual(action,row['action']);address=self.labels['Character.SCORPION_action_array']+(action-0xDC)*20
        record=[self.rom.word(address+i*4)for i in range(5)];index=record[0]>>22;params=self.rom.word(self.struct+0x64)
        file,command,flags=[self.rom.word(params+index*12+i*4)for i in range(3)]
        binary=bytes(self.table[file].extract('data'));self.assertEqual(file,self.files['SCORPION_ANIM_'+slot]);self.assertEqual(binary,(self.package/'animations'/f'{slot}.bin').read_bytes());self.assertEqual(flags,1);self.assertEqual(record[1],self.label(row['main'],row['scope']))
        empty_scope='ScorpionMovesData' if slot=='NSP_AIR' else 'ScorpionSpecialData'
        self.assertEqual(command,self.label('empty_moveset',empty_scope))
        self.native_bindings[slot]=dict(slot=slot,action=action,index=index,file=file,actual_event_address=command,flags=flags,callbacks=record[1:],clip_sha256=sha(self.package/'animations'/f'{slot}.bin'))
        # The qualified common loader adds its MOTION base. An explicit
        # address adapter supplies this owned status's compiled absolute
        # event address, without changing any captured native parameter.
        return dict(slot=slot,action=action,index=index,file=file,command=command-A.MOTION,flags=flags,binary=binary,callbacks=record[1:])

    def fixture(self,facing=1):
        c=super().fixture(facing);c.map(self.label('active_by_port','ScorpionSpear'),bytes(32));c.cleanup_trace=[];c.weapon_attempts=[]
        # Full matrix caches use separate correctly sized FTParts blocks;
        # the qualified 0x40-spaced metadata witnesses do not hold matrices.
        c.map(0x81700000,bytes(25*0x100))
        for i in range(25):
            cache=0x81700000+i*0x100;c.write(A.NODES+i*0x100+0x84,cache);c.write(cache+0xD,i+4,1)
        c.float_at(A.TOP+0x20,600.)
        original=c.ordinary
        def dispatch(pc):
            result=original(pc)
            if pc==0x800E6F9C:
                # The actual NEWstatus instruction has just executed. Keep
                # real native proc_status dispatch/clear, including its taken
                # BEQL path that converges at74D0 rather than74CC.
                saved=A.snapshot(c);callback=c.read(A.FP+0xA0C)
                try:
                    c.r[17]=A.FP;c.write(c.r[29]+0x90,A.O);c.run(0x800E74B4,stop_at=0x800E74D0,limit=120000)
                    self.assertEqual(c.read(A.FP+0xA0C),0);c.cleanup_trace.append(dict(new_status=c.read(A.FP+0x24),outgoing_callback=callback,registered_pointer_after=0))
                finally:A.restore(c,saved)
            return result
        c.ordinary=dispatch
        def exhausted(cpu):
            self.assertEqual(cpu.r[4],A.O);cpu.weapon_attempts.append(dict(status=cpu.read(A.FP+0x24),clock=cpu.float_at(A.O+0x78),descriptor=cpu.r[5],actual_position=[cpu.float_at(cpu.r[6]+i*4)for i in range(3)]));cpu.r[2]=0
        c.traps[0x801655C8]=exhausted
        return c

    def refresh_cache(self,c):
        for i,w in enumerate(self.world(c)):
            cache=0x81700000+i*0x100;c.write(cache+5,1,1)
            for r in range(4):
                for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(w[r,col]))

    def assert_pose(self,c,slot,frame):
        tracks=self.tracks(slot)
        error=max(abs(c.float_at(A.NODES+i*0x100+off)-value)for i in range(25)for off,value in zip(A.TRS,unpack_pose(tracks[i].sample(frame))))
        self.assertLess(error,.0001,(slot,frame));return error

    def delta(self,before,after):
        values={self.profile['joints'][i]['name']:float(np.linalg.norm(transform(q,before[i])-transform(q,after[i]),axis=1).max())for i,q in self.clouds.items()}
        return dict(maximum_actual_vertex_delta_native=max(values.values()),per_joint_actual_vertex_delta_native=values)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve earlier native attempts')
    if sha(args.capture/'ssb64asm_extra.z64')!=BASELINE_ROM:raise ValueError('Requires qualified c562c9b air ROM')
    A.CONFIG=SimpleNamespace(capture=args.capture);Continuity.setUpClass();case=Continuity('test_01_actual11_common_parameter_files_flags_and_callbacks');case.native_bindings={};case.clouds={};faces=0
    for i in range(25):
        field=struct.unpack_from('>I',case.model,case.profile['descriptor']['high_offset']+i*44+4)[0]
        if not field:continue
        tris=display_triangles(case.model,(field&65535)*4);faces+=len(tris)
        if tris:case.clouds[i]=np.asarray(sorted({tuple(v[:3])for tri in tris for v in tri}),float)
    case.assertEqual(faces,741)
    case.assertEqual([case.rom.word(a)for a in(0x800E6F9C,0x800E74B4,0x800E74B8,0x800E74C0,0x800E74C8)],[0xAE2B0024,0x8E220A0C,0x50400005,0x0040F809,0xAE200A0C])
    rows=[];active=None;error=None
    try:
        for slot,facing,jumps in(('NSP_AIR',1,1),('DSP_AIR',-1,2)):
            row=SPECIALS[slot];c=case.fixture(facing);active=dict(slot=slot,facing=facing,jumps_used=jumps,group='entry_and_natural_completion',phase='baseline')
            c.write(A.FP+0x14C,1);c.write(A.FP+0x148,jumps,1);fall='FALL'if jumps==1 else'FALL_AERIAL';case.load(c,fall);before=case.world(c,False)
            active['phase']='actual_initializer';c.run(case.label(row['initial'],row['scope']),a0=A.O,limit=250000);case.assertEqual(c.read(A.FP+0x24),row['action']);initial_error=case.assert_pose(c,slot,0);entry=case.delta(before,case.world(c,False));case.assertEqual(c.float_at(A.O+0x78),0.)
            clocks=[];terminal_before=None
            for tick in range(row['duration']+1):
                active.update(phase='actual_full_clock_and_owned_main',frame=tick)
                if tick:case.advance(c)
                case.assert_pose(c,slot,tick);clock=c.float_at(A.O+0x78)
                if tick==row['duration']:terminal_before=case.world(c,False)
                case.refresh_cache(c);c.run(case.label(row['main'],row['scope']),a0=A.O,limit=250000)
                expected=row['action'] if tick<row['duration'] else 0x1A if jumps==1 else 0x1B;case.assertEqual(c.read(A.FP+0x24),expected);clocks.append(dict(frame=tick,actual_clock_before_main=clock,status_after=c.read(A.FP+0x24)))
            final_error=case.assert_pose(c,fall,0);exit_delta=case.delta(terminal_before,case.world(c,False));case.assertEqual(c.read(A.FP+0xA0C),0);case.assertEqual(c.read(A.FP+0x8F0),0)
            expected_times=[12.]if slot=='NSP_AIR'else[12.,18.,24.];case.assertEqual([v['clock']for v in c.weapon_attempts],expected_times)
            rows.append(dict(**active,entry=entry,terminal_to_native_fall=exit_delta,initial_native_trs_error=initial_error,first_native_fall_trs_error=final_error,clock_rows=clocks,status_requests=c.status_requests,cleanup_trace=c.cleanup_trace,exhausted_weapon_pool_attempts=c.weapon_attempts,immediate_first_pose_is_exact_old_clip_zero=True,native_body_loader_replaces_pose_without_tween=True,world_travel_not_integrated=True))
        for slot,facing,jumps in(('NSP_AIR',-1,2),('DSP_AIR',1,1)):
            row=SPECIALS[slot];c=case.fixture(facing);active=dict(slot=slot,facing=facing,jumps_used=jumps,group='root2_interruption_cleanup')
            c.write(A.FP+0x14C,1);c.write(A.FP+0x148,jumps,1);case.load(c,'AIR_JUMP_B');case.assertEqual(c.read(A.FP+0x8F0),A.HNODE);c.run(case.label(row['initial'],row['scope']),a0=A.O,limit=250000);case.assertEqual(c.read(A.FP+0x8F0),0);case.assertEqual(c.read(A.NODES+0x14),A.TOP);error_pose=case.assert_pose(c,slot,0)
            rows.append(dict(**active,actual_status=c.read(A.FP+0x24),root2_after=0,body_parent=c.read(A.NODES+0x14),maximum_native_trs_error=error_pose,topology_events=c.topology_events,status_requests=c.status_requests,cleanup_trace=c.cleanup_trace,arbitrary_mid_backflip_visual_continuity_claimed=False))
        active=None
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),active_case=active)
    result=dict(pass_all=error is None,helper_sha256=sha(__file__),qualified_fixture_sha256=sha(A.__file__),rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(case.package/'source-manifest.json'),source_blend_sha256=sha(case.package/'scorpion.blend'),actual_model_faces=faces,actual_native_bindings=case.native_bindings,rows=rows,error=error,source_saved=False,production_code_changed=False,explicit_boundaries=['status descriptor/file lookup and earlier unrelated status bookkeeping','GC DObj/FTParts/XObj and bounded native GC pool construction','matrix-cache construction from actual played nativeTRS; real joint-point transform executes','weapon pools return genuine exhaustionNULL after actual muzzle/hand query; no new projectile simulation','no terrain/world integration or arbitrary-input blend claim'],live_gameplay_verified=False)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],cases=len(rows),error=error)));raise SystemExit(0 if error is None else 1)


if __name__=='__main__':main()
