"""Read-only own first squat source/native interpolation diagnostic; no pose edits."""
import argparse
import hashlib
import json
import math
import os
import struct
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import _curves
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.audit_air_motions import worlds,transform
PACKAGE=ROOT/'extra_characters/SubZero'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease only')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve each first diagnostic')
    author=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);result=dict(pass_all=False,source_saved=False,pose_or_curve_edited=False,samples=[])
    try:
        if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Exact preserved first source and72 inputs required')
        profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(geometry.tris)!=741:raise ValueError('Actual selected blue741 points required')
        clouds={}
        for tri in geometry.tris:
            for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={i:np.asarray(sorted(points),float)for i,points in clouds.items()}
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=snapshot();C=np.eye(4);C[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(C);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inverse=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        slot='JUMP_SQUAT';row=author['motion_tuning'][slot];action=bpy.data.actions[row['action_name']];binary=args.study_dir/'body-animations'/f'{slot}.bin';tracks=decode_tracks(binary.read_bytes(),26)
        curve_samples={}
        for curve in _curves(action):
            if curve.data_path.endswith('rotation_euler'):curve_samples[curve.data_path+':'+str(curve.array_index)]={str(t):curve.evaluate(t)for t in(0.,.25,.5,.75,1.)}
        result.update(source_sha256=sha(source),body_sha256=sha(binary),slot=slot,source_rotation_curve_samples=curve_samples,actual_native_faces=741)
        native_zero=worlds(tracks,0,profile);baseline_euler=[]
        for j in profile['joints']:
            parent=j['parent'];matrix=native_zero[j['index']]if parent is None else np.linalg.inv(native_zero[parent])@native_zero[j['index']]
            baseline_euler.append(Matrix(matrix).to_euler('XYZ'))
        for tick in(0.,.001,.01,.0625,.125,.25,.5,.75,1.,1.25,1.5,2.,2.5,3.,4.):
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
            source_world=[C@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inverse[j['index']]@Ci@bind[j['index']]for j in profile['joints']];native=worlds(tracks,tick,profile);bones=[];worst=None;maximum=0.
            for j in profile['joints']:
                i=j['index'];parent=j['parent'];a=source_world[i]if parent is None else np.linalg.inv(source_world[parent])@source_world[i];b=native[i]if parent is None else np.linalg.inv(native[parent])@native[i];angles=Matrix(a).to_euler('XYZ',baseline_euler[i]);values=unpack_pose(tracks[i].sample(tick));angle=math.acos(float(np.clip((np.trace(a[:3,:3].T@b[:3,:3])-1)/2,-1,1)))
                bone=dict(index=i,name=j['name'],parent=parent,actual_source_basis_euler=list(rig.pose.bones[j['name']].rotation_euler),actual_source_native_local_euler=list(angles),actual_source_native_local_matrix=a.tolist(),decoded_native_local_matrix=b.tolist(),decoded_native_TRS=list(values),decoded_native_words=list(tracks[i].sample(tick)),local_rotation_difference_radians=angle,local_translation_difference_native=float(np.abs(a[:3,3]-b[:3,3]).max()),maximum_own_joint_cloud_error_native=0.)
                if i in clouds:
                    errors=np.linalg.norm(transform(clouds[i],source_world[i])-transform(clouds[i],native[i]),axis=1)*size;at=int(errors.argmax());bone['maximum_own_joint_cloud_error_native']=float(errors[at])
                    if float(errors[at])>maximum:maximum=float(errors[at]);worst=dict(joint=i,bone=j['name'],point=clouds[i][at].tolist(),actual_source_native_point=transform(clouds[i][at:at+1],source_world[i])[0].tolist(),decoded_native_point=transform(clouds[i][at:at+1],native[i])[0].tolist())
                bones.append(bone)
            limbs=[]
            for kind,names in(('arm',('upper_arm','forearm','hand')),('leg',('thigh','shin','foot'))):
                for side in('L','R'):
                    upper,middle,end=(rig.pose.bones[n+'.'+side]for n in names);direction=(end.head-upper.head).normalized();bend=middle.head-upper.head-direction*(middle.head-upper.head).dot(direction);rest_direction=(end.bone.head_local-upper.bone.head_local).normalized();rest_bend=middle.bone.head_local-upper.bone.head_local-rest_direction*(middle.bone.head_local-upper.bone.head_local).dot(rest_direction)
                    dot=None if min(bend.length,rest_bend.length)<1e-8 else float(bend.normalized().dot(rest_bend.normalized()))
                    limbs.append(dict(kind=kind,side=side,actual_bend_direction=list(bend),rest_bend_direction=list(rest_bend),actual_bend_m=bend.length,rest_bend_m=rest_bend.length,bend_plane_dot_vs_rest=dot,actual_end_distance_m=(end.head-upper.head).length))
            result['samples'].append(dict(tick=tick,maximum_source_native_vertex_default_native=maximum,worst=worst,bones=bones,limbs=limbs))
        if compare(before,snapshot())or sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline72_files'].items()):raise ValueError('Read-only diagnostic changed source/canonical')
        result.update(pass_all=True,helper_sha256=sha(__file__),canonical72_unchanged=True,all_saved_source_data_unchanged=True)
    except BaseException as error:result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());raise
    finally:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,output=str(args.output),samples=len(result['samples']),worst=max(result['samples'],key=lambda r:r['maximum_source_native_vertex_default_native'])['worst'])),flush=True)


if __name__=='__main__':main()
