"""Read-only current Gengar source-key/packed movement boundary audit.

Coordinator lease only. No Blender, package generation, CPU/native or render.
Common-model coordinates exclude real TopN, native facing and TransN carriers.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import numpy as np

ROOT=Path(__file__).absolute().parents[2];sys.path.insert(0,str(ROOT))
from scripts.build_gengar_ghost_animations import installed_bindings,pose_for_frame,VISIBLE
from scripts.gengar_ghost_motion import choreography
from scripts.gengar_action_contract import fighter,MF,runtime_order
from scripts.gengar_figatree_runtime import simulate
from scripts.gengar_runtime_layout import JOINT_NAMES,CONTRACT

PACKAGE=ROOT/'extra_characters/Gengar'
CLIPS=('HOVER_IDLE','DASH','RUN','RUN_BRAKE','WALK_END','TURN','TURN_RUN',
       'LANDING','HOVER_JUMP','HOVER_FALL','HOVER_LANDING','FALL_SPECIAL',
       *(f'FLIGHT_LIFT_{i}' for i in range(1,6)))


def need(ok,message):
    if not ok:raise ValueError(message)


def sha_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def inventory(root):
    result={}
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&0x400,'Reparse source input refused')
        if p.is_file():result[p.relative_to(root).as_posix()]=sha_file(p)
        need(len(result)<=1024,'Current Gengar inventory exceeds declared bound')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator shared heavy lease required')
    out=a.output.absolute();need(not out.exists() and out.is_relative_to(ROOT/'artifacts'),'Fresh ignored audit output required')
    before=inventory(PACKAGE);own=sha_file(Path(__file__));started=time.monotonic()
    helper_names=('scripts/build_gengar_ghost_animations.py','scripts/gengar_ghost_motion.py','scripts/gengar_action_contract.py',
        'scripts/gengar_figatree_runtime.py','scripts/gengar_runtime_layout.py','scripts/gengar_model_contract.py',
        'scripts/gengar_transform_contract.py','scripts/ssb64_model/model_files.py','scripts/ssb64_model/figatree.py')
    helpers={n:sha_file(ROOT/n) for n in helper_names};out.mkdir(parents=True)
    report=dict(schema='gengar-current-ghost-movement-source-key-packed-transition-audit-v1',passed=False,
        source_or_model_or_texture_or_physics_changed=False,new_Blender_build_native_render=False,
        source_before=before,helpers=helpers,actual_CPU_or_GPU_or_gameplay_qualified=False)
    try:
        book=json.loads((PACKAGE/'ghost-pose-book.json').read_bytes());metadata=json.loads((PACKAGE/'animation-actions.json').read_bytes())
        rows=installed_bindings();need(len(book['clips'])==161 and len(metadata['blender_actions'])==161,'Current named161 clip/library domain required')
        need(sha_file(PACKAGE/book['source_scene'])==book['source_scene_sha256'] and
             sha_file(PACKAGE/metadata['derivative_scene'])==metadata['blender_library_sha256'],'Preserved source/derivative identity differs')
        for name,entry in book['clips'].items():need(sha_file(PACKAGE/f'animations/{name}.bin')==entry['sha256'],'Current packed clip differs: '+name)
        f=fighter();detail=f.details['hi'];joints=detail['joints'];need(len(joints)==32,'Actual32-joint native rig required')
        geo=MF.decode_model(f,joints,detail['mobjs'],[(j.index,j.dl) for j in joints if j.dl is not None])
        need(len(geo.tris)==CONTRACT['geometry']['expected_counts']['runtime_triangles']==1424,'Actual fixed model triangle domain differs')
        # Movement presentation hides the complete tongue part. No other geometry
        # is omitted; per-corner owner is retained rather than assuming DL owner.
        tris=[(i,t) for i,t in enumerate(geo.tris) if t.joint!=15]
        owners=np.array([c[0] for _,t in tris for c in t.corners]);vertices=np.array([[*c[1],1.] for _,t in tris for c in t.corners])
        provenance=[(i,t.joint,c[0],k) for i,t in tris for k,c in enumerate(t.corners)]
        need(all(0<=i<32 for i in owners),'Actual model corner owner outside rig')
        poses={};surfaces={};source_poses={};clips={};character=(PACKAGE/'character.bin').read_bytes()
        for name in CLIPS:
            entry=book['clips'][name];duration=entry['duration'];keys=[(v['frame'],v['pose']) for v in entry['key_poses']]
            canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
            need(canonical(keys)==canonical(choreography(name,duration,loop=entry['loop'],attack_events=entry['attack_events'])),
                 'Saved source pose book differs from the current authored vocabulary: '+name)
            binding=[r for r in rows if r['animation']==name]
            need(binding and all(runtime_order(r['flags'])==runtime_order(entry['flags']) for r in binding),'Actual binding tree differs')
            raw=(PACKAGE/f'animations/{name}.bin').read_bytes();points=[];matrices=[];source=[]
            for tick in range(duration+1):
                native=simulate(raw,character,tick,entry['flags']);worlds=np.asarray(native['world'],float)
                points.append(np.einsum('nij,nj->ni',worlds[owners],vertices)[:,:3]);matrices.append(worlds)
                source.append(pose_for_frame(name,entry['family'],keys,tick,duration,{}))
            points=np.asarray(points);delta=np.linalg.norm(points[1:]-points[:-1],axis=2);at=np.unravel_index(int(delta.argmax()),delta.shape)
            ti,dl,j,k=provenance[at[1]]
            clips[name]=dict(duration=duration,loop=entry['loop'],flags=entry['flags'],sha256=entry['sha256'],
                bound_states=[r['state'] for r in binding],source_key_frames=[t for t,_ in keys],
                maximum_single_tick_vertex_model=float(delta[at]),worst_single_tick=dict(tick=at[0]+1,triangle=ti,DL_joint=dl,corner_owner=JOINT_NAMES[j],corner=k),
                body_minimum_model_Y=[float(x[:,1].min()) for x in points],
                exact_actual_native_clock_or_TopN_claim=False)
            surfaces[name]=points;poses[name]=matrices;source_poses[name]=source
        def compare(x,t,y,u):
            a_=surfaces[x][t];b_=surfaces[y][u];d=np.linalg.norm(b_-a_,axis=1);at=int(d.argmax());ti,dl,j,k=provenance[at]
            sp=source_poses[x][t];sq=source_poses[y][u]
            angles={c:max(abs(a-b) for a,b in zip(sp[c],sq[c])) for c in ('body','right','left','legs')}
            return dict(before=[x,t],after=[y,u],body_vertex_maximum_model=float(d[at]),
                worst=dict(triangle=ti,DL_joint=dl,corner_owner=JOINT_NAMES[j],corner=k,vector=(b_[at]-a_[at]).tolist()),
                authored_local_channel_max_degrees=angles,authored_visual_height_delta=sq['height']-sp['height'],
                native_facing_root_motion_floor_and_runtime_join_not_proved=True)
        joins={}
        def pair(label,x,t,y,u):joins[label]=compare(x,t,y,u)
        pair('nominal_idle0_to_dash0','HOVER_IDLE',0,'DASH',0)
        pair('nominal_dash_end_to_run0','DASH',book['clips']['DASH']['duration'],'RUN',0)
        pair('nominal_brake_end_to_idle0','RUN_BRAKE',book['clips']['RUN_BRAKE']['duration'],'HOVER_IDLE',0)
        pair('nominal_turn_end_to_idle0','TURN',book['clips']['TURN']['duration'],'HOVER_IDLE',0)
        pair('nominal_turn_run_end_to_run0','TURN_RUN',book['clips']['TURN_RUN']['duration'],'RUN',0)
        pair('nominal_jump_end_to_fall0','HOVER_JUMP',book['clips']['HOVER_JUMP']['duration'],'HOVER_FALL',0)
        pair('nominal_landing_end_to_idle0','HOVER_LANDING',book['clips']['HOVER_LANDING']['duration'],'HOVER_IDLE',0)
        phase={}
        for label,x,y in [('run_to_brake','RUN','RUN_BRAKE'),('run_to_turn_run','RUN','TURN_RUN'),
                          ('fall_to_landing','HOVER_FALL','HOVER_LANDING'),
                          *[(f'fall_to_lift{i}','HOVER_FALL',f'FLIGHT_LIFT_{i}') for i in range(1,6)],
                          *[(f'lift{i}_to_lift{i+1}',f'FLIGHT_LIFT_{i}',f'FLIGHT_LIFT_{i+1}') for i in range(1,5)]]:
            all_=[compare(x,t,y,0) for t in range(book['clips'][x]['duration'])]
            phase[label]=dict(minimum_body_model=min(r['body_vertex_maximum_model'] for r in all_),
                worst=max(all_,key=lambda r:r['body_vertex_maximum_model']),
                integer_phase_count=len(all_),all_phases_native_eligible_claim=False)
        squat=[compare('LANDING',t,'HOVER_JUMP',0) for t in range(min(6,book['clips']['LANDING']['duration'])+1)]
        for i in range(1,6):pair(f'nominal_lift{i}_end_to_fall0',f'FLIGHT_LIFT_{i}',20,'HOVER_FALL',0)
        report.update(passed=True,clips=clips,nominal_authored_joins=joins,phase_dependent_joins=phase,
            shared_JumpSquat_LANDING_prefix_to_jump0=squat,native_JumpSquat_exit_clock_known=False,
            source_key_book_and_generator_exact=True,source_library_actual_Action_census_or_pose_sampled=False,
            protected_model=dict(runtime_triangles=len(geo.tris),movement_visible_triangles=len(tris),hidden_tongue_joint=15,
                model_SHA256=before['character.bin'],selected_meshes_textures_unchanged=True),
            limits=['Independent packed simulator/common-model FK, not actual FT constructor, TopN, native facing/TransN or floor.',
                'Nominal endpoints can be dead animation tails; actual runtime entry/return clocks remain a later gate.',
                'The source key book is checked; the actual saved Blender Action library still needs read-only pose/paired pixel inspection.',
                'Tongue part15 is hidden in these movement actions. No other body/cap geometry was filtered.',
                'Phase maxima are diagnostics, not new global tolerances or a claim every phase is an eligible native input.'])
    except BaseException as e:report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(whole_matched_package_exact=inventory(PACKAGE)==before,helpers_exact=all(sha_file(ROOT/n)==h for n,h in helpers.items()),own_helper_exact=sha_file(Path(__file__))==own)
        report.update(protections=checks,passed=report['passed'] and all(checks.values()),elapsed_seconds=time.monotonic()-started,helper_sha256=own)
        (out/'movement-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');need(all(checks.values()),'Protected Gengar audit inputs changed')
    print(json.dumps(dict(passed=True,receipt=str(out/'movement-audit.json'),sha256=sha_file(out/'movement-audit.json'),
                         clips=len(CLIPS),nominal_joins={k:r['body_vertex_maximum_model'] for k,r in joins.items()})))


if __name__=='__main__':main()
