"""Nominal native air physics/position stores with prospective packed-body bounds.

No animation/status/physics ROM bytes are changed. Status resource loading,
DObj/AObj construction/cache refresh and terrain after position stores are
declared boundaries. This isolated common-air trace does not claim collision
map acceptance or frame scheduling beyond the stated first-entry snapshot.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import test_scorpion_special_runtime as special
import test_scorpion_attacks_runtime as attacks
from scripts.scorpion.probe_air_native import AirRom,Case,root_actor,TRANS,TRS
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import split_body
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.scorpion.source_contract import sha,display_triangles
from scripts.blitz_humanoid.animation import decode_tracks

O,FP,TOP,ATTR=special.O,special.FP,special.TOP,special.ATTR
NODE,AOBJS,SCRIPTS=0x81008600,0x81100000,0x81200000


def ordinary_clock(case,c,binary,motion_index):
    # Real first body4 script is a clock witness; all25 source/native body
    # transforms are proved by the separate actual741-face Blender audit.
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(FP+0x8F8,NODE);c.write(FP+0x28,motion_index);c.write(FP+0x198,1);c.write(TOP+4,O);c.write(TOP+0x10,NODE);c.write(TOP+0x74,0xFF7FFFFF);c.write(NODE+4,O);c.write(NODE+0x14,TOP);c.write(NODE+0x6C,AOBJS);c.write(NODE+0x70,SCRIPTS+(int.from_bytes(binary[:4],'big')&65535)*4);c.write(NODE+0x74,0xFEFFFFFF);c.float_at(NODE+0x78,1.);c.float_at(NODE+0x7C,0.)
    c.map(AOBJS,bytes(10*0x24));c.map(SCRIPTS,binary);c.map(0x80130100,case.rom.block(0x80130100,0x74))
    for i in range(10):c.write(AOBJS+i*0x24,AOBJS+(i+1)*0x24 if i<9 else 0);c.write(AOBJS+i*0x24+4,i+1,1)
    for off,value in zip(TRS,(*case.profile['joints'][0]['bind_local']['rotation_radians'],*case.profile['joints'][0]['bind_local']['translation'],1,1,1)):c.float_at(NODE+off,value)
    c.traps[0x800EB648]=lambda cpu:None


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent shared lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve previous nominal-world evidence')
    attacks.CONFIG=SimpleNamespace(capture=args.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(Case);Case.rom=AirRom(args.capture/'ssb64asm_extra.z64');case=Case();author=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));reference=json.loads((args.reference_dir/'probe.json').read_text(encoding='utf-8'));references={r['slot']:r for r in reference['routes']}
    if sha(author['candidate'])!=author['candidate_sha256']or sha(args.capture/'ssb64asm_extra.z64')!=reference['capture_rom_sha256']or any(sha(case.package/n)!=h for n,h in author['canonical_package_sha256'].items()):raise ValueError('Frozen source/149/qualified ROM changed')
    clouds={};faces=0
    for i in range(25):
        field=int.from_bytes(case.model[case.profile['descriptor']['high_offset']+i*44+4:case.profile['descriptor']['high_offset']+i*44+8],'big')
        if not field:continue
        triangles=display_triangles(case.model,(field&65535)*4);faces+=len(triangles)
        if triangles:clouds[i]=np.asarray(sorted({tuple(v[:3])for tri in triangles for v in tri}),float)
    case.assertEqual(faces,741);rows=[];summaries=[];active=None;c=None
    try:
        for slot in('JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B'):
            row=AIR_MOTIONS[slot];native_row=references[slot];body=(args.study_dir/'body-animations'/f'{slot}.bin').read_bytes();binary=(args.study_dir/'animations'/f'{slot}.bin').read_bytes();root=author['original_hidden_roots'].get(slot);tracks=split_body(binary,body,bytes.fromhex(root['original_span_hex']))if root else decode_tracks(body,26)
            if sha(args.study_dir/'body-animations'/f'{slot}.bin')!=author['animation_reports'][slot]['sha256']or(not root and binary!=body):raise ValueError('Frozen owned body/native clock differs')
            for facing in(-1,1):
                active=dict(slot=slot,facing=facing,phase='native_initial');c=attacks.ScorpionAttackRuntimeTests.fixture(case,row['actions'][0],facing=facing)
                if root:c,unused,scale=root_actor(case,native_row,bytes.fromhex(root['executed_program_hex']),facing)
                else:scale=special.ScorpionSpecialRuntimeTests.actor_size(case,c,1.);c.float_at(TOP+0x34,facing*math.pi/2);ordinary_clock(case,c,body,native_row['motion_index'])
                air=slot.startswith('AIR_');c.write(FP+0x14C,int(air));c.write(FP+0x148,1 if air else 0,1);c.write(FP+0x1C2,facing*(40 if slot.endswith('_F')else-40),1);c.float_at(FP+0xB18,70.);c.write(FP+0xB20,1);c.write(FP+0xB24,0);changes=special.ScorpionSpecialRuntimeTests.status_services(case,c);c.r[5]=1;c.run(0x8013FD74 if air else 0x8013F880,a0=O);case.assertEqual(changes[-1][1],row['actions'][0]);case.assertEqual(c.read(FP+0x148,1),2 if air else 1);c.write(FP+0x9E0,0x800D9160);start_y=600. if air else 0.;c.float_at(TOP+0x20,start_y);minimum=math.inf
                for tick in range(row['duration']+1):
                    active=dict(slot=slot,facing=facing,frame=tick,phase='native_play_physics_position');c.run(0x800E07D4,a0=O,limit=120000)
                    if tick:
                        saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
                        try:c.run(0x800E2048,a0=O,stop_at=0x800E2290,limit=120000)
                        finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
                    position=[c.float_at(TOP+off)for off in(0x1C,0x20,0x24)];velocity=[c.float_at(FP+off)for off in(0x48,0x4C,0x50)];base=worlds(tracks,tick,case.profile);hidden=matrix(tuple(c.float_at(TRANS+off)for off in TRS))if root else np.eye(4);top=matrix(tuple(c.float_at(TOP+off)for off in TRS));points=np.concatenate([transform(q,top@hidden@base[i])for i,q in clouds.items()]);low=float(points[:,1].min());minimum=min(minimum,low);rows.append(dict(slot=slot,frame=tick,initial_facing=facing,actual_native_clock=c.float_at(O+0x78),actual_native_top_position=position,actual_native_air_velocity=velocity,actual_native_top_scale=list(scale),actual_root_prefix=hidden.tolist(),all741_packed_body_minimum_world_y=low,all741_packed_body_maximum_world_y=float(points[:,1].max()),terminal_resource_pose_only=tick==row['duration'],next_Fall_resource_not_loaded=True,native_stage_map_not_executed=True))
                summaries.append(dict(slot=slot,facing=facing,initial_actor_y=start_y,minimum_all741_model_world_y=minimum,actual_jump_byte=c.read(FP+0x148,1),final_actor_position=position,final_air_velocity=velocity))
        result=dict(pass_all=True,candidate_sha256=author['candidate_sha256'],rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),symbols_sha256=sha(args.capture/'symbols.log'),actual_native_faces=741,rows=rows,summaries=summaries,actual_common_air_physics=0x800D9160,actual_position_store_fragment=['0x800E2048','0x800E2290'],initial_snapshot_has_no_physics_step=True,fixed_original_air_callback_witness=True,no_physics_input_or_native_code_changed=True,original_hidden_rotation_not_baked=True,explicit_boundaries=['status resource loading','DObj/AObj/FTParts construction and graphics cache','initial ground launch startsactorY0, aerial launch representative existingair height600native','no common proc_update/event scheduler: inherited air physics is identical through these Jump/Fall statuses','terminal original-resource snapshot: nextFall source pose is separately seam-audited','remaining terrain/blastzone/collision after actual native position stores'],live_gameplay_verified=False)
    except Exception:
        result=dict(pass_all=False,active_case=active,rows=rows,summaries=summaries,native_pc=None if c is None else hex(c.pc),native_ra=None if c is None else hex(c.r[31]));args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');raise
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,rows=len(rows),summaries=summaries)))


if __name__=='__main__':main()
