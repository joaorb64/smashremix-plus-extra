"""Measure every actual grounded sole and constant shoe-offset feasibility.

All twelve original clips are evaluated at quarter frames. Source shoe motion
is evaluated by Blender; native candidate shoes use the actual exporter float32
rounding and unchanged native clip transforms. No source/model is saved, no
tolerance changes, and pass_all always stays false: measurement is not acceptance.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import numpy as np
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.rodman.author_visual_study import sha, inventory
from scripts.rodman.author_kit import action_record,digest
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.rodman.signature_data import DUNK_LAUNCH


def transform(q,m):return q@m[:3,:3].T+m[:3,3]


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True)
    p.add_argument('--export',dest='export_dir',type=Path,required=True)
    p.add_argument('--failed-audit',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study,exported,failed,output=[v.resolve() for v in (a.study,a.export_dir,a.failed_audit,a.output)]
    if output.exists():raise FileExistsError('Preserve prior measured envelope')
    output.mkdir(parents=True);result=dict(pass_all=False,measurement_completed=False,acceptance_claimed=False,rows=[])
    def save():(output/'sole-envelope.json').write_text(json.dumps(result,indent=2)+'\n')
    try:
        author=json.loads((study/'visual-study.json').read_bytes());report=json.loads((exported/'model-report.json').read_bytes());failure=json.loads(failed.read_bytes())
        if not author['pass_all'] or not report['pass_all'] or failure['pass_all'] or not failure['all_actual_source_native_faces_exact'] or failure['source_sha256']!=author['candidate_sha256'] or failure['export_sha256']!=sha(exported/'model-report.json'):
            raise ValueError('Actual failed all-face-qualified source/native sole subject required')
        if any(sha(exported/n)!=r['sha256'] for n,r in report['files'].items()):raise ValueError('Actual exported bytes changed')
        before=inventory();source=Path(author['candidate']);bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=load_profile(ROOT/'extra_characters/Rodman/profile.json')
        if {x.name:digest(action_record(x)) for x in bpy.data.actions}!=author['all13_Actions']:raise ValueError('Original thirteen Actions changed')
        main=(exported/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        C=Matrix(profile['authoring_to_runtime']).to_4x4();conv=np.asarray(C);bind=runtime_world_matrices(profile)
        rest_inv={j['name']:rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']}
        # Relative offsets from the current V6 shoes; no candidate is installed.
        deltas=np.asarray([i*.0005 for i in range(-40,21)],float)
        candidate_min=np.full(len(deltas),np.inf);candidate_max=np.full(len(deltas),-np.inf)
        source_interval=[-math.inf,math.inf];parts={};normal_current={};source_ranges={s:[math.inf,-math.inf] for s in ('L','R')};native_ranges={s:[math.inf,-math.inf] for s in ('L','R')}
        for side,joint in [('L',19),('R',24)]:
            for kind in ('shoe','sock'):
                obj=bpy.data.objects['Rodman_photo_'+kind+'_'+side]
                owner=joint if kind=='shoe' else next(j['index'] for j in profile['joints'] if j['name']=='shin.'+side)
                inverse=bind[owner].inverted()@C@obj.matrix_world
                local=np.asarray([[round(v) for v in inverse@vertex.co] for vertex in obj.data.vertices],float)
                parts[side,kind]=dict(obj=obj,owner=owner,local=local)
                if kind=='shoe':
                    candidates=[]
                    for delta in deltas:
                        points=[]
                        for vertex in obj.data.vertices:
                            co=vertex.co.copy();co.z+=float(delta);points.append([round(v) for v in inverse@co])
                        candidates.append(points)
                    parts[side,kind]['candidate_local']=np.asarray(candidates,float)
        bindings=json.loads((ROOT/'extra_characters/Rodman/animation_sources.json').read_bytes())['bindings'];expected_all=0;grounded_count=0
        result.update(source_sha256=sha(source),export_sha256=sha(exported/'model-report.json'),failed_audit_sha256=sha(failed),helper_sha256=sha(__file__),
            default_size_applied_once=size,actual_native_DUNK_launch_marker=DUNK_LAUNCH,candidate_source_Z_offsets=deltas.tolist(),
            phases='DUNK_GROUND only before actual LAUNCH7; ordinary grounded/landing states; all AIR/FALL_SPECIAL excluded from floor requirements',
            native_candidate_rounding='Actual float32 source coordinate shift then canonical inverse-bind/C float32 transform and integer round, before unchanged native pose')
        for slot,binding in bindings.items():
            action=bpy.data.actions[binding['action']];duration=round(action.frame_range[1]-action.frame_range[0]);expected_all+=duration*4+1
            tracks=decode_tracks((exported/'animations'/(slot+'.bin')).read_bytes(),26)
            for quarter in range(duration*4+1):
                tick=quarter/4;grounded=slot in ('IDLE','PASS_GROUND','LANDING_SPECIAL','BOXOUT_GROUND','JAB_1','JAB_2','JAB_3') or slot=='DUNK_GROUND' and tick<DUNK_LAUNCH
                if not grounded:continue
                grounded_count+=1;rig.animation_data.action=None
                for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
                rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);graph=bpy.context.evaluated_depsgraph_get()
                native_world=[]
                for j in profile['joints']:
                    v=unpack_pose(tracks[j['index']].sample(tick));m=np.eye(4);m[:3,:3]=MF.rot_zyx(*v[:3])@np.diag(v[6:]);m[:3,3]=v[3:6]
                    native_world.append(m if j['parent'] is None else native_world[j['parent']]@m)
                row=dict(slot=slot,tick=tick,feet={})
                for side in ('L','R'):
                    measured={}
                    for kind in ('shoe','sock'):
                        part=parts[side,kind];obj=part['obj'].evaluated_get(graph);mesh=obj.to_mesh()
                        xyz=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',xyz);source_points=transform(xyz.reshape((-1,3)),conv@np.asarray(obj.matrix_world))*size;obj.to_mesh_clear()
                        measured[kind]=dict(source=float(source_points[:,1].min()),native=float((transform(part['local'],native_world[part['owner']])*size)[:,1].min()))
                    owner=parts[side,'shoe']['owner'];name=profile['joints'][owner]['name']
                    deformation=rig.pose.bones[name].matrix@rest_inv[name]
                    coefficient=float((C@deformation@Vector((0,0,1,0)))[1])*size
                    source_shoe=measured['shoe']['source'];source_sock=measured['sock']['source']
                    native_sock=measured['sock']['native'];source_whole=min(source_shoe,source_sock);native_whole=min(measured['shoe']['native'],native_sock)
                    source_ranges[side][0]=min(source_ranges[side][0],source_whole);source_ranges[side][1]=max(source_ranges[side][1],source_whole)
                    native_ranges[side][0]=min(native_ranges[side][0],native_whole);native_ranges[side][1]=max(native_ranges[side][1],native_whole)
                    # Shoe surface is the movable part. Sock geometry is held
                    # exact; a sock below-2 would make any shoe shift infeasible.
                    if source_sock < -2:source_interval=[math.inf,-math.inf]
                    if abs(coefficient)>1e-8 and source_sock>2:
                        ends=sorted(((-2-source_shoe)/coefficient,(2-source_shoe)/coefficient))
                        source_interval[0]=max(source_interval[0],ends[0]);source_interval[1]=min(source_interval[1],ends[1])
                    elif abs(coefficient)<=1e-8 and not -2<=source_whole<=2:source_interval=[math.inf,-math.inf]
                    cand_local=parts[side,'shoe']['candidate_local'];nw=native_world[owner]
                    candidate_native=np.min((cand_local@nw[:3,:3].T+nw[:3,3])*size,axis=1)[:,1]
                    candidate_native=np.minimum(candidate_native,native_sock)
                    candidate_source=np.minimum(source_shoe+deltas*coefficient,source_sock)
                    candidate_min=np.minimum(candidate_min,np.minimum(candidate_native,candidate_source));candidate_max=np.maximum(candidate_max,np.maximum(candidate_native,candidate_source))
                    row['feet'][side]=dict(source_whole_sole=source_whole,native_whole_sole=native_whole,
                        source_shoe=source_shoe,source_sock=source_sock,native_shoe=measured['shoe']['native'],native_sock=native_sock,
                        source_nativeY_derivative_per_sourceZ=coefficient)
                result['rows'].append(row)
            save()
        grid=[dict(source_Z_offset=float(d),minimum_grounded_sole=float(lo),maximum_grounded_sole=float(hi),within_unchanged_absolute2=bool(lo>=-2 and hi<=2)) for d,lo,hi in zip(deltas,candidate_min,candidate_max)]
        if inventory()!=before or sha(source)!=author['candidate_sha256'] or len(result['rows'])!=grounded_count:raise ValueError('Read-only complete sole measurement changed protected inputs')
        feasible=[r for r in grid if r['within_unchanged_absolute2']]
        result.update(measurement_completed=True,pass_all=False,all12_clips_examined=True,all_clip_quarter_domain=expected_all,
            actual_grounded_quarter_rows=grounded_count,actual_source_sole_envelopes=source_ranges,actual_native_sole_envelopes=native_ranges,
            continuous_source_offset_intersection=source_interval,continuous_source_offset_feasible=source_interval[0]<=source_interval[1],
            actual_quantized_native_and_source_candidate_grid=grid,feasible_grid_candidates=feasible,
            constant_shift_feasibility_measured_not_accepted=True,source_and_all13_Actions_and12_BINS_unchanged=True,
            runtime_kinetics_collision_or_new_model_acceptance_claimed=False)
        save();print(json.dumps(dict(measurement_completed=True,grounded_rows=grounded_count,source_envelopes=source_ranges,native_envelopes=native_ranges,continuous_source_interval=source_interval,feasible_grid_candidates=len(feasible),pass_all=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(output/'exception.txt').write_text(result['exception']);raise


if __name__=='__main__':main()
