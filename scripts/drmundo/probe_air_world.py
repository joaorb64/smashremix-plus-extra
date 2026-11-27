"""Actual common-air physics/position stores with prospective5295-body bounds.

Native25-DObj reset/load/parse/play precedes a bounded nominal-flight witness.
Terrain, update/event scheduling and status resource selection/construction
are declared boundaries. The source skin is independently quarter-audited.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from tests import test_drmundo_recovery_runtime as native
from tests import test_drmundo_dash_runtime as dash
from scripts.drmundo.probe_air_native import AirRom,Case,basic,root_actor,TRS,HNODE,BODY,AOBJS,SCRIPT
from scripts.drmundo.air_layout import split_body
from scripts.drmundo.native_recovery import local
from scripts.blitz_humanoid.animation import unpack_pose,decode_tracks
from tests.blitz_mips import float_word

O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
NODES,BODY_AOBJS,PARTS,BODY_SCRIPT,ARRAY,COMMON,DESC=(0x81030000,0x81110000,0x81118000,0x81340000,0x81360000,0x81361000,0x81362000)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def body_actor(case,row,spec,binary,facing):
    root=row['hidden_roots'];c=root_actor(case,row,bytes.fromhex(root[0]['program']['executed_hex']),facing)if root else basic(case,facing)
    c.map(NODES,bytes(25*0x100));c.map(BODY_AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80));c.map(BODY_SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32));model=(case.package/'character.bin').read_bytes();start=case.profile['descriptor']['high_offset'];descriptor=model[start:start+25*44]+(0x12).to_bytes(4,'big')+bytes(40);c.map(DESC,descriptor);c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(4,30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.float_at(TOP+0x34,facing*math.pi/2);c.write(FP+0x24,row['action']);c.write(FP+0x28,row['index']);c.write(FP+0x198,spec['native_flags']);c.write(FP+0x9CC,ARRAY);c.write(FP+0x86C,0);c.float_at(FP+0x868,1.)
    children={}
    for j in case.profile['joints'][:25]:children.setdefault(j['parent'],[]).append(j['index'])
    parent=HNODE if root else TOP;c.write(TOP+0x10,HNODE if root else NODES);c.write(TOP+8,0)
    if root:
        # Reconstruct the attached pre-loader tree with actual25 body nodes;
        # the native TransN detacher below then reparents this real body tree.
        c.write(HNODE+0x14,TOP);c.write(HNODE+0xC,0);c.write(HNODE+8,0);c.write(HNODE+0x10,NODES)
    for i,j in enumerate(case.profile['joints'][:25]):
        node=NODES+i*0x100;first=BODY_AOBJS+i*10*0x24;cache=PARTS+i*0x80;siblings=children[j['parent']];at=siblings.index(i);c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x14,parent if j['parent']is None else NODES+j['parent']*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        for off in TRS:c.float_at(node+off,999.+i)
        for t in range(10):a=first+t*0x24;c.write(a,a+0x24 if t<9 else 0);c.write(a+4,t+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    for i in range(26):c.write(ARRAY+i*4,BODY_SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
    c.traps[0x800EB648]=lambda cpu:None # Graphics/FTParts cached transform refresh only.
    c.air_row=row;c.air_spec=spec;c.body_root=bool(root);c.source_binary=binary
    return c


def load_body(case,c):
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.r[16]=HNODE if c.body_root else 0;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.);case.assertEqual(case.rom.word(0x800E6F9C),0xAE2B0024);c.r[11]=c.air_row['action'];c.ordinary(0x800E6F9C);c.run(0x800E766C,stop_at=0x800E780C,limit=200000)
        case.assertEqual({c.read(BODY_AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)},{0})
        if c.body_root:
            expected=BODY_SCRIPT+(int.from_bytes(c.source_binary[:4],'big')&65535)*4;case.assertEqual(c.read(HNODE+0x70),expected,'Actual extra-root loader must use the new mixed pointer table, not the prior root_actor script');c.loaded_root_script=expected
        if c.air_row['flags']&0x40000000:c.r[17]=FP;c.run(0x800E7808,stop_at=0x800E7844,limit=200000)
        case.assertEqual(c.read(NODES+0x14),HNODE if c.air_row['flags']&0x80000000 else TOP)
        c.traps.pop(0x800E0830,None);c.write(FP+0x86C,0);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=300000)
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def actual_body(case,c):
    matrices=[]
    for i,j in enumerate(case.profile['joints'][:25]):
        m=np.asarray(local(tuple(c.float_at(NODES+i*0x100+off)for off in TRS)));matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
    return matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--accepted-audit',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--mode',choices=('loads','body','flight','all'),default='all');a=p.parse_args()
    if a.output.exists():raise FileExistsError('Keep every nominal-world attempt')
    build=json.loads((a.capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['rom']);symbols=Path(build['symbols']);author=json.loads((a.study_dir/'authoring.json').read_text(encoding='utf-8'));reference=json.loads((a.reference_dir/'reference.json').read_text(encoding='utf-8'));audit=json.loads(a.accepted_audit.read_text(encoding='utf-8'));phase_path=a.study_dir.parent/'native-phase-v2.json';phase=json.loads(phase_path.read_text(encoding='utf-8'))
    if not phase['pass_all']or sha(phase_path)!=author['native_phase_sha256']or not audit['pass_all']or audit['source_sha256']!=sha(author['candidate'])or sha(author['candidate'])!=author['candidate_sha256']or sha(rom)!=reference['rom_sha256']or sha(symbols)!=reference['symbols_sha256']or sha(rom)!=build['rom_sha256']or sha(symbols)!=build['symbols_sha256']:raise ValueError('Exact own immutable ROM/source/full-audit identities required')
    native.CONFIG=dash.CONFIG=SimpleNamespace(rom=rom,symbols=symbols);Case.setUpClass();case=Case();case.rom=AirRom(rom)
    if any(sha(case.package/n)!=h or sha(ROOT/'extra_characters/DrMundo'/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Qualified239 differs')
    fighter=MF.load(case.package/'main.bin',case.package/'character.bin',main_int_head=case.profile['donor']['main']['table_head'],main_ext_head=case.profile['donor']['main']['resource_head'],char_int_head=case.profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=5295:raise ValueError('Actual selected classic5295 faces required')
    clouds={}
    for tri in geometry.tris:
        for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    clouds={i:np.asarray(sorted(q),float)for i,q in clouds.items()};rows=[];summaries=[];active=None;c=None
    result=dict(pass_all=False,source_sha256=sha(author['candidate']),rom_sha256=sha(rom),symbols_sha256=sha(symbols),audit_sha256=sha(a.accepted_audit),actual_native_faces=5295,rows=rows,summaries=summaries,body_rows=[],load_rows=[],mode=a.mode)
    def save():a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    root_rows={(r['slot'],r['tick']):r for r in phase['root_rows']if r['initial_facing']==1}
    def expected_world(tracks,t):
        out=[]
        for j in case.profile['joints'][:25]:
            m=np.asarray(local(unpack_pose(tracks[j['index']].sample(t))));out.append(m if j['parent']is None else out[j['parent']]@m)
        return out
    idle=expected_world(decode_tracks((case.package/'animations/IDLE.bin').read_bytes(),26),0);baseline_floor=min(float((q@idle[i][:3,:3].T+idle[i][:3,3])[:,1].min())*case.size for i,q in clouds.items())
    def verify_body(c,slot,tick,tracks):
        expected=expected_world(tracks,tick);actual=actual_body(case,c);maximum=max(abs(c.float_at(NODES+i*0x100+off)-v)for i in range(25)for off,v in zip(TRS,unpack_pose(tracks[i].sample(tick))))
        case.assertLessEqual(maximum,1e-5,(slot,tick,'actual25 native local TRS'))
        error=max(float(np.linalg.norm((q@actual[i][:3,:3].T+actual[i][:3,3])-(q@expected[i][:3,:3].T+expected[i][:3,3]),axis=1).max())*case.size for i,q in clouds.items())
        case.assertLessEqual(error,.03,(slot,tick,'actual native parser/player versus decoded5295 FK, not source codec'))
        root_error=0.
        if c.body_root:
            wanted=root_rows[slot,tick]['actual_root_trs'];root_error=max(abs(c.float_at(HNODE+off)-v)for off,v in zip(TRS,wanted));case.assertLessEqual(root_error,.003,(slot,tick,'actual copied hidden root'))
        return actual,dict(slot=slot,tick=tick,actual25_local_TRS_error=maximum,actual5295_packed_body_FK_error_native=error,actual_hidden_TRS_error=root_error,native_clock=c.float_at(O+0x78),resource_selection_is_prospective=True)
    try:
        data={}
        for slot,spec in author['motion_tuning'].items():
            body=(a.study_dir/'body-animations'/f'{slot}.bin').read_bytes();binary=(a.study_dir/'animations'/f'{slot}.bin').read_bytes()
            if sha(a.study_dir/'animations'/f'{slot}.bin')!=author['actions'][slot]['sha256']or sha(a.study_dir/'body-animations'/f'{slot}.bin')!=author['actions'][slot]['body_sha256']:raise ValueError('Exact prospective source/native file required')
            data[slot]=(reference['routes'][slot],spec,binary,split_body(slot,binary,body,reference))
        if a.mode in('loads','body','all'):
            for slot,(row,spec,binary,tracks)in data.items():
                routes=[row]+([reference['routes']['SHIELD_JUMP_SQUAT']]if slot=='JUMP_SQUAT'else[])
                for route in routes:
                    for facing in(-1,1):
                        active=dict(group='actual25_load',slot=slot,route_action=route['action'],facing=facing);c=body_actor(case,route,spec,binary,facing);load_body(case,c);unused,proof=verify_body(c,slot,0,tracks);result['load_rows'].append(dict(**proof,facing=facing,route_action=route['action'],extra_root_S0=HNODE if route['hidden_roots']else 0,actual_body_root_parent=c.read(NODES+0x14)))
                if a.mode=='loads':continue
                active=dict(group='actual25_body_clocks',slot=slot);c=body_actor(case,row,spec,binary,1);load_body(case,c)
                for tick in range(spec['duration_ticks']+1):
                    active['tick']=tick
                    if tick:c.run(0x800E07D4,a0=O,limit=300000)
                    unused,proof=verify_body(c,slot,tick,tracks);result['body_rows'].append(proof)
                save()
        if a.mode in('flight','all'):
            for slot in('JUMP_F','JUMP_B','AIR_JUMP_F','AIR_JUMP_B'):
                row,spec,binary,tracks=data[slot];root=row['hidden_roots']
                for facing in(-1,1):
                    active=dict(group='native_jump_initializer',slot=slot,facing=facing);c=body_actor(case,row,spec,binary,facing);air=slot.startswith('AIR_');neighbors=[c.read(FP+0x149+i,1)for i in range(3)];c.write(FP+0x14C,int(air));c.write(FP+0x148,1 if air else 0,1);c.write(FP+0x1C2,facing*(40 if slot.endswith('_F')else-40),1);c.float_at(FP+0xB18,70.);c.write(FP+0xB20,1);c.write(FP+0xB24,0);c.r[5]=1;c.run(0x8013FD74 if air else 0x8013F880,a0=O,limit=200000);case.assertEqual(c.requests[-1]['state'],row['action']);case.assertEqual(c.read(FP+0x148,1),c.read(ATTR+0x64)if air else 1);case.assertEqual([c.read(FP+0x149+i,1)for i in range(3)],neighbors)
                    # The setter's resource/play service was a construction
                    # boundary; now load that exact prospective resource and
                    # execute native reset/load/frame0 before any physics step.
                    load_body(case,c);c.write(FP+0x9E0,0x800D9160);start_y=600. if air else 0.;c.float_at(TOP+0x20,start_y);minimum=math.inf
                    for tick in range(spec['duration_ticks']+1):
                        active=dict(group='native25_clock_air_position',slot=slot,facing=facing,tick=tick)
                        if tick:
                            c.run(0x800E07D4,a0=O,limit=300000);saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
                            try:c.run(0x800E2048,a0=O,stop_at=0x800E2290,limit=200000)
                            finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
                        matrices,proof=verify_body(c,slot,tick,tracks);h=np.asarray(local(tuple(c.float_at(HNODE+off)for off in TRS)))if root else np.eye(4);top=np.asarray(local(tuple(c.float_at(TOP+off)for off in TRS)));prefix=top@h;points=np.concatenate([q@(prefix@matrices[i])[:3,:3].T+(prefix@matrices[i])[:3,3]for i,q in clouds.items()]);low=float(points[:,1].min());minimum=min(minimum,low);position=[c.float_at(TOP+off)for off in(0x1C,0x20,0x24)];velocity=[c.float_at(FP+off)for off in(0x48,0x4C,0x50)];floor_delta=low-baseline_floor
                        case.assertGreaterEqual(floor_delta,-2.,(slot,facing,tick,'nominal empty-flat-flight geometry; terrain not executed'))
                        rows.append(dict(**proof,facing=facing,actual_native_top_position=position,actual_native_velocity=velocity,actual_native_top_scale=[c.float_at(TOP+off)for off in(0x40,0x44,0x48)],actual_hidden_root=h.tolist(),all5295_native_body_minimum_world_y=low,all5295_native_body_maximum_world_y=float(points[:,1].max()),nominal_world_floor_delta_from_original_idle=floor_delta,terminal_resource_pose_only=tick==spec['duration_ticks'],next_Fall_not_loaded=True,terrain_not_executed=True))
                    summaries.append(dict(slot=slot,facing=facing,initial_actor_y=start_y,minimum_all5295_world_y=minimum,final_position=position,final_velocity=velocity,actual_jump_byte=c.read(FP+0x148,1),adjacent_original_bytes=neighbors));save()
        if sha(author['candidate'])!=author['candidate_sha256']or any(sha(case.package/n)!=h or sha(ROOT/'extra_characters/DrMundo'/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Read-only native probe changed source/captured/current239')
        result.update(pass_all=True,actual25_native_reset_load_parse_play=True,all_resource_body_clocks_executed=a.mode in('body','all'),common_air_and_position_stores_executed=a.mode in('flight','all'),prospective_native_resource_binding=True,fresh_installed_ROM_qualification_not_claimed=True,actual_native_common_air_physics='0x800D9160',actual_native_position_store_fragment=['0x800E2048','0x800E2290'],original_idle_floor_y=baseline_floor,initial_snapshot_has_no_physics_step=True,no_runtime_or_physics_change=True,explicit_boundaries=['prospective resource selection/relocation and DObj/AObj/FTParts construction from captured own main/model/profile','native NEWstatus store+25-body reset/load/parse/play and original hidden root execute; selected extra-root S0 preserved, actual TransN detachment executes','earlier status cleanup and resource selection are services; this is not proof of newly installed action bindings','graphics transform cache and GC/FTParts constructors','flight mode executes native jump initializers/commonair+position stores; native update/event scheduler, terrain/blastzone/collision following stores are omitted','ground launchY0 and representative aerial existing heightY600; flat-plane geometry bound is a nominal witness only','terminal resource sample only; next Fall body not loaded, its separate joins remain audited'],live_gameplay_verified=False);save();print(json.dumps(dict(pass_all=True,body_rows=len(result['body_rows']),load_rows=len(result['load_rows']),world_rows=len(rows))))
    except BaseException as exc:
        result.update(error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),active_case=active,pc=None if c is None else hex(c.pc),ra=None if c is None else hex(c.r[31]),registers=None if c is None else[hex(v)for v in c.r]));save();raise


if __name__=='__main__':main()
