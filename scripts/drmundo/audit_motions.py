"""Actual classic5295-face ground motion, source/native/11hurtbox/quarter-loop audit."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.native_recovery import local
from scripts.drmundo.motion_data import SLOTS
from scripts.drmundo.motion_stride import foot_path,hip_sway
from scripts.drmundo.author_recovery import scalar
from scripts.drmundo.motion_seams import compare as geometric_seam

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def transform(points,m):return np.asarray(points)@m[:3,:3].T+m[:3,3]
def worlds(tracks,tick,profile):
    result=[]
    for joint in profile['joints']:
        m=np.asarray(local(unpack_pose(tracks[joint['index']].sample(tick))),float)
        result.append(m if joint['parent']is None else result[joint['parent']]@m)
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--receipt-dir',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();receipts=(a.receipt_dir or folder).resolve();output=receipts/'source-native-motion-audit.json'
    if output.exists()or(receipts/'source-native-motion-audit-failed.json').exists():raise FileExistsError('Keep earlier evidence')
    receipts.mkdir(parents=True,exist_ok=True)
    author=json.loads((folder/'authoring.json').read_text());source=Path(author['candidate'])
    chart_aligned='native_chart_alignment'in author
    if chart_aligned and(not isinstance(author['native_chart_alignment'],dict)or author['native_chart_alignment'].get('version')!=1):
        raise ValueError('Unsupported explicit native-chart alignment version')
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline231_files'].items()):raise ValueError('Saved motion/canonical231 inputs changed')
    profile=json.loads((PACKAGE/'profile.json').read_text());main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=5295:raise ValueError('Exact actual5295face body required')
    clouds={}
    for tri in geometry.tris:
        for c in tri.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(p),float)for i,p in clouds.items()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];contract=json.loads(scene['drmundo_motion_original_source_contract'])
    if compare(contract,snapshot())or len(contract['actions'])!=37:raise ValueError('Saved original37Actions/art/native rig changed')
    for name,expected in author['original_pose_markers'].items():
        if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Old pose markers changed')
    conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
    rest=[np.asarray(rig.data.bones[j['name']].matrix_local)for j in profile['joints']];rest_inverse=[np.linalg.inv(m)for m in rest];bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    # Count the real source-held cleaver faces separately from torso hurt
    # coverage, retaining every actual104 held face without refit/substitution.
    mesh=bpy.data.objects['DrMundo_Riot_import'].data;attribute=mesh.attributes['ClassicSourceWeapon']
    to_hand=runtime_world_matrices(profile)[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()
    held=[[tuple(round(v)for v in to_hand@mesh.vertices[i].co)for i in face.vertices]for face in mesh.polygons if attribute.data[face.index].value]
    if len(held)!=104:raise ValueError('Exact104 held cleaver source faces required')
    remaining=Counter(tuple(sorted(face))for face in held);body={}
    for tri in geometry.tris:
        i=tri.corners[0][0];points=[tuple(c[1])for c in tri.corners];key=tuple(sorted(points))
        if i==12 and remaining[key]:remaining[key]-=1;continue
        body.setdefault(i,set()).update(points)
    if any(remaining.values()):raise ValueError('Source/actual packed held cleaver differs')
    body={i:np.asarray(sorted(p),float)for i,p in body.items()}
    groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)};boxes=[]
    for i in range(11):
        joint,placement,grab,*v=struct.unpack_from('>3i6f',main,profile['engine']['attribute_offset']+0x104+i*36)
        boxes.append((joint,np.asarray(v[:3]),np.asarray(v[3:])/2))
    baseline=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile)
    soles={i:float(transform(clouds[i],baseline[i])[:,1].min()*size)for i in(19,24)}
    baseline_floor=min(float(transform(p,baseline[i])[:,1].min()*size)for i,p in clouds.items())
    result=dict(pass_all=False,source_sha256=sha(source),model_sha256=sha(PACKAGE/'character.bin'),actual_native_faces=5295,
        actual_held_cleaver_faces=104,source_old37_actions_exact=True,owned_idle_byte_exact=sha(PACKAGE/'animations/IDLE.bin')==author['original_native_clips']['IDLE'],
        integer_samples=[],quarter_samples=[],hurtbox_coverage=[],joins=[],maximum_direct_source_native_vertex_default=0.,maximum_fixed_link_error_native=0.,
        minimum_body_floor_delta_native=math.inf,minimum_boot_floor_delta_native=math.inf,maximum_support_sole_error_native=0.,maximum_body_horizontal_carry_native=0.,maximum_quarter_leg_angle_radians=0.,
        maximum_pelvis_periodic_sway_native=0.,maximum_pelvis_analytic_sway_error_native=0.,pelvis_sway_bound_source_m=.075)
    def save(failed=False):
        path=receipts/('source-native-motion-audit-failed.json'if failed else output.name)
        path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    def source_pose(row,tick):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions[row['action_name']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        return [conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@inverse@bind[j['index']]for j in profile['joints']]
    def intended_sway(slot,tick,row):
        if slot=='TURN':return 0.
        time=tick;weight=1.
        if slot=='DASH':
            boundary=row['run_transition_tick'];time=tick-boundary if tick<boundary else max(0.,tick-boundary-1.)
            weight=scalar(tick,[(0,0),(4,1),(boundary+1,1),(row['duration_ticks'],0)])
        elif slot=='RUN_BRAKE':weight=scalar(tick,[(0,1),(10,1),(row['duration_ticks'],0)])
        if weight<1e-10:return 0.
        rate=row['backstroke_per_tick']
        if slot in('DASH','RUN_BRAKE'):
            trace=row['measured_speed_trace'];at=max(0.,tick-1.);index=min(int(at),len(trace)-2);fraction=at-index
            speed=max(0.,trace[index]['ground_speed']+(trace[index+1]['ground_speed']-trace[index]['ground_speed'])*fraction)
            if slot=='RUN_BRAKE'and tick==0:speed=rate*row['source_to_native_scale']*row['default_actor_size']
            measured=speed/(row['source_to_native_scale']*row['default_actor_size'])
            blend=scalar(tick,[(0,0),(row.get('run_transition_tick',16)-2,0),(row.get('run_transition_tick',16),1)])if slot=='DASH'else 0.
            rate=measured*(1-blend)+rate*blend
        paths={s:foot_path(time,period=row['period'],stance=row['stance'],backstroke_per_tick=rate,offset=offset,lift=0.,tangent_ticks=row['source_tangent_ticks'])for s,offset in(('L',row['plant_phase']),('R',row['plant_phase']+row['period']/2))}
        return hip_sway(paths,period=row['period'],stance=row['stance'],gain=row['source_hip_sway_gain'],center_offset=row['source_hip_center_offset_m'],bound=row['source_hip_sway_bound_m'],weight=weight)
    def actual_source_meshes():
        graph=bpy.context.evaluated_depsgraph_get();points={}
        for obj in scene.objects:
            if obj.type!='MESH'or obj.hide_render:continue
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();matrix=conversion@np.asarray(evaluated.matrix_world)
            if not len(mesh.vertices):evaluated.to_mesh_clear();continue
            points[obj.name]=np.asarray([(matrix@np.asarray((*v.co,1.)))[:3]for v in mesh.vertices])
            evaluated.to_mesh_clear()
        if not points:raise ValueError('Missing actual evaluated source mesh')
        return points
    def source_equal(left,right,first_meshes,last_meshes):
        if set(first_meshes)!=set(last_meshes)or any(first_meshes[k].shape!=last_meshes[k].shape for k in first_meshes):raise ValueError('Actual source mesh inventory differs at seam')
        rotation=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(left,right))
        translation=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(left,right))
        vertices=max(float(np.linalg.norm(first_meshes[k]-last_meshes[k],axis=1).max())for k in first_meshes)
        if rotation>2e-5 or translation>.003 or vertices>.003:raise ValueError('Full source bone/mesh seam is not the same pose: '+str((rotation,translation,vertices)))
        return dict(all26_source_bones_equal=True,source_rotation_matrix_error=rotation,source_world_origin_error_native=translation,
            actual_evaluated_source_vertex_error_native=vertices,source_mesh_vertices_compared=sum(len(v)for v in first_meshes.values()))
    source_base=source_pose(dict(action_name='DRMUNDO_IDLE'),0);base_meshes=actual_source_meshes()
    try:
        for slot in SLOTS:
            row=author['motion_tuning'][slot];data=(folder/'animations'/f'{slot}.bin').read_bytes();action=bpy.data.actions[row['action_name']]
            if chart_aligned:
                from scripts.drmundo.motion_export import export_motion
                actual,detail=export_motion(profile,rig,action,loop=row['loop'],neutral_payload=(PACKAGE/'animations/IDLE.bin').read_bytes())
            else:actual,detail=export_action(profile,rig,action,loop=row['loop'])
            if data!=actual or hashlib.sha256(data).hexdigest()!=author['actions'][slot]['sha256']:raise ValueError('Saved new source/native mismatch')
            tracks=decode_tracks(data,26);decoded=FT.load(fighter,data,0,1)
            if decoded['frames']!=row['duration_ticks']+1 or decoded['loop']!=row['loop']or decoded['names']!=[f'joint_{i:02d}'for i in range(25)]:raise ValueError('Actual native ordinary25 clock/tree differs')
            first=None;first_source=None;first_meshes=None;previous_source=None
            for step in range(row['duration_ticks']*4+1):
                tick=step/4;native=worlds(tracks,tick,profile);source_world=source_pose(row,tick)
                feet={i:float(transform(clouds[i],native[i])[:,1].min()*size)-base for i,base in soles.items()}
                floor=min(float(transform(p,native[i])[:,1].min()*size)for i,p in clouds.items())-baseline_floor
                # Model root0 remains fixed. Only the declared pelvis1 sway
                # may oscillate: compare to its independently reconstructed
                # analytic intent at integer keys, linearly played at quarters.
                carry=float(np.abs(native[0][[0,2],3]-baseline[0][[0,2],3]).max())
                lo=math.floor(tick);hi=min(lo+1,row['duration_ticks']);fraction=tick-lo
                sway=intended_sway(slot,lo,row)*(1-fraction)+intended_sway(slot,hi,row)*fraction
                if abs(sway)>.075000001:raise ValueError('Analytic local pelvis intent exceeds explicit.075m bound')
                expected_pelvis_z=baseline[1][2,3]-row['source_to_native_scale']*sway
                sway_error=max(abs(float(native[1][2,3])-expected_pelvis_z),abs(float(native[1][0,3]-baseline[1][0,3])))
                pelvis_sway=abs(float(native[1][2,3]-baseline[1][2,3]))
                result['maximum_pelvis_periodic_sway_native']=max(result['maximum_pelvis_periodic_sway_native'],pelvis_sway)
                result['maximum_pelvis_analytic_sway_error_native']=max(result['maximum_pelvis_analytic_sway_error_native'],sway_error)
                result['minimum_boot_floor_delta_native']=min(result['minimum_boot_floor_delta_native'],*feet.values())
                result['minimum_body_floor_delta_native']=min(result['minimum_body_floor_delta_native'],floor)
                result['maximum_body_horizontal_carry_native']=max(result['maximum_body_horizontal_carry_native'],carry)
                angle=0.
                if previous_source:
                    for i in(16,17,18,19,21,22,23,24):
                        angle=max(angle,math.acos(float(np.clip((np.trace(previous_source[i][:3,:3].T@source_world[i][:3,:3])-1)/2,-1,1))))
                result['maximum_quarter_leg_angle_radians']=max(result['maximum_quarter_leg_angle_radians'],angle);previous_source=source_world
                quarter=dict(slot=slot,frame=tick,boot_sole_delta_native={str(i):v for i,v in feet.items()},body_floor_delta_native=floor,horizontal_model_root_carry_native=carry,quarter_source_leg_angle_radians=angle,
                    declared_periodic_pelvis_sway_source_m=sway,pelvis_analytic_sway_error_native=sway_error)
                result['quarter_samples'].append(quarter)
                if min(feet.values())< -2 or floor< -2 or carry>.25 or sway_error>.25 or angle>=.5:
                    raise ValueError('Actual native quarter floor/carry or source leg continuity fails: '+str(quarter))
                if step%4:continue
                frame_error=0.
                for j in profile['joints']:
                    i=j['index'];values=unpack_pose(tracks[i].sample(tick))
                    if max(abs(v-1)for v in values[6:])>1e-6:raise ValueError('Movement scales a limb')
                    if i not in profile['authoring']['translation_joints']:
                        result['maximum_fixed_link_error_native']=max(result['maximum_fixed_link_error_native'],float(np.abs(np.asarray(values[3:6])-j['bind_local']['translation']).max()))
                    if i in clouds:frame_error=max(frame_error,float(np.linalg.norm(transform(clouds[i],source_world[i])-transform(clouds[i],native[i]),axis=1).max())*size)
                result['maximum_direct_source_native_vertex_default']=max(result['maximum_direct_source_native_vertex_default'],frame_error)
                guide=next(g for g in author['source_support_guides']if g['slot']==slot and g['frame']==tick)
                support=max((abs(feet[i])for i,side in ((19,'L'),(24,'R'))if side in guide['support']),default=0.)
                result['maximum_support_sole_error_native']=max(result['maximum_support_sole_error_native'],support)
                for joint,center,half in boxes:
                    inv_native=np.linalg.inv(native[joint-4]);inv_source=np.linalg.inv(source_world[joint-4]);outside=src_outside=-math.inf
                    for child in groups[joint]:
                        if child-4 in body:
                            outside=max(outside,float((np.abs(transform(body[child-4],inv_native@native[child-4])-center)-half).max()))
                            src_outside=max(src_outside,float((np.abs(transform(body[child-4],inv_source@source_world[child-4])-center)-half).max()))
                    result['hurtbox_coverage'].append(dict(slot=slot,frame=tick,engine_joint=joint,maximum_body_outside_native=outside,maximum_source_body_outside_native=src_outside))
                    if max(outside,src_outside)>0:raise ValueError('Unchanged actual11hurtbox coverage fails: '+str(result['hurtbox_coverage'][-1]))
                result['integer_samples'].append(dict(slot=slot,frame=tick,source_native_vertex_default=frame_error,maximum_planted_sole_error_native=support))
                if frame_error>2 or support>2:raise ValueError('Saved-source/native2unit cloud or actual planted sole bound fails: '+str(result['integer_samples'][-1]))
                if first is None:first=native;first_source=source_world;first_meshes=actual_source_meshes()
                if tick==row['duration_ticks']:
                    target=first if row['loop']else baseline
                    src_target=first_source if row['loop']else source_base;target_meshes=first_meshes if row['loop']else base_meshes
                    equality=source_equal(source_world,src_target,actual_source_meshes(),target_meshes)
                    proof=geometric_seam(profile,native,target,clouds,size)
                    result['joins'].append(dict(slot=slot,source_pose_equality=equality,native_geometric_seam=proof))
        result['native_fractional_dash_run_joins']=[]
        dash=decode_tracks((folder/'animations/DASH.bin').read_bytes(),26);run=decode_tracks((folder/'animations/RUN.bin').read_bytes(),26)
        boundary=author['motion_tuning']['DASH']['run_transition_tick']
        run_source=source_pose(author['motion_tuning']['RUN'],0);run_meshes=actual_source_meshes();run_world=worlds(run,0,profile)
        for tick in(boundary,boundary+.25,boundary+.5,boundary+.75,boundary+1):
            error=max(abs(a-b)for i in range(26)for a,b in zip(dash[i].sample(tick),dash[i].sample(boundary)))
            if error>1e-9:raise ValueError('Native Dash intra-clip hold changes a packed field')
            dash_source=source_pose(author['motion_tuning']['DASH'],tick);dash_meshes=actual_source_meshes()
            equality=source_equal(dash_source,run_source,dash_meshes,run_meshes)
            proof=geometric_seam(profile,worlds(dash,tick,profile),run_world,clouds,size)
            result['native_fractional_dash_run_joins'].append(dict(frame=tick,all26_intra_clip_packed_hold_error=error,source_pose_equality=equality,native_geometric_handoff=proof))
        if result['maximum_fixed_link_error_native']>.1251:raise ValueError('Fixed limb packing differs')
        if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline231_files'].items()):raise ValueError('Source/baseline changed during audit')
        result.update(pass_all=True,maximum_hurtbox_body_outside_native=max(max(r['maximum_body_outside_native'],r['maximum_source_body_outside_native'])for r in result['hurtbox_coverage']),
            all_quarter_frames=True,model_root0_horizontal_carry_unchanged=True,pelvis_sway_analytic_bound_and_loop_zero_net_proved=True,
            source_saved=False,world_footplant_under_actual_native_position_pending=True,native_status_no_tween_execution_pending=True,live_gameplay_verified=False)
        save();print(json.dumps({k:v for k,v in result.items()if k not in('integer_samples','quarter_samples','hurtbox_coverage','joins')}))
    except Exception:
        save(True);(receipts/'motion-audit-exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':main()
