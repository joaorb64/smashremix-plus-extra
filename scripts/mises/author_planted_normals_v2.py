"""Append seven measured-foot takes; preserve all original17 source references.

V2 clones old Actions and replaces only their six leg rotation curves.
Only new Action leg rotations change. Old source14, owned crouch3, installed7,
body/book/rig, timing/markers and upper-body poses remain reference bytes.
DTilt still has its old Idle join here; a separate appended crouch take follows.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.mises.pose import copy_pose,apply_pose
from scripts.mises.crouch_pose import CrouchPosing
from scripts.mises.attack_data import ATTACKS
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks

SOURCE='cab5be59a18f7df678cddbb1787a1029b02a69f9e621b0ac041c79a2906302c2'
LEG_NAMES={part+'.'+side for part in('thigh','shin','foot')for side in'LR'}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--crouch-study',type=Path,required=True)
    p.add_argument('--attack-study',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--nonleg-diagnosis',type=Path,required=True);p.add_argument('--nonleg-diagnosis-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);crouch,attack,output=a.crouch_study.resolve(),a.attack_study.resolve(),a.output_dir.resolve()
    output.mkdir(parents=True,exist_ok=False)
    report=dict(schema='mises-appended7-measured-planted-source-study-v1',saved_readback_passed=False,
        installed=False,DTilt_binding_withheld=True,source_body_hurtbox_and_CUBIC_full879_pending=True)
    def save():(output/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    try:
        if sha(a.nonleg_diagnosis)!=a.nonleg_diagnosis_sha256:raise ValueError('Actual first nonleg diagnosis must be pinned')
        diagnosis=json.loads(a.nonleg_diagnosis.read_text());witness=diagnosis['first_actual_nonleg_failure']
        delta=lambda x,y:max(abs(x[r][c]-y[r][c])for r in range(4)for c in range(4))
        if (witness['unchanged_bound']!=1e-7 or witness['maximum_basis_matrix_error']<=1e-7 or
                delta(witness['before'],witness['after_apply'])!=witness['maximum_basis_matrix_error'] or
                delta(witness['after_apply'],witness['after_solver'])!=0):
            raise ValueError('Actual witness must prove the nonleg error came from matrix roundtrip, not leg solving')
        original=json.loads((crouch/'authoring.json').read_text());attacks=json.loads((attack/'authoring.json').read_text())
        source=crouch/'mises-crouch.blend'
        if sha(source)!=SOURCE or original['candidate_sha256']!=SOURCE or not original['saved_readback_passed']:
            raise ValueError('Actual owned17 measured-crouch source required')
        if sha(Path(attacks['candidate']))!='4f10f05c041e603cbb59e67f77998270b10445de1298b89ee05330731e25e1b2':
            raise ValueError('Actual immutable original14 attack reference source required')
        before=original['original_package_RAW']
        if len(before)!=27 or any(sha(PACKAGE/n)!=h for n,h in before.items()):raise ValueError('Protected physical27 changed')
        profile=load_profile(PACKAGE/'profile.json');bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];assets=scene_fingerprint()
        preserved={x.name:action_fingerprint(x)for x in bpy.data.actions}
        if len(preserved)!=17 or assets!=original['preserved_assets']:
            raise ValueError('Complete unchanged old17/body/book/rig required')
        reference={}
        for slot,binding in json.loads((PACKAGE/'animation_sources.json').read_text()).items():
            reference[binding['action']]=(PACKAGE/'animations'/(slot+'.bin'),binding['loop'])
        reference.update({'MISES_'+slot:(attack/'animations'/(slot+'.bin'),False)for slot in ATTACKS})
        reference.update({'MISES_'+slot:(crouch/'animations'/(slot+'.bin'),row['loop'])for slot,row in original['animation_reports'].items()})
        if set(reference)!=set(preserved):raise ValueError('Every old17 source Action requires its actual native reference')
        def original_native_exact():
            for name,(path,loop)in reference.items():
                data,_=export_action(profile,rig,bpy.data.actions[name],loop=loop)
                if data!=path.read_bytes():raise ValueError('Old17 Action/native reference changed: '+name)
        original_native_exact()
        rig.animation_data.action=bpy.data.actions['MISES_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
        idle=copy_pose(rig)
        idle_channels={b.name:dict(location=b.location.copy(),rotation_mode=b.rotation_mode,
            rotation_euler=b.rotation_euler.copy(),rotation_quaternion=b.rotation_quaternion.copy(),
            rotation_axis_angle=tuple(b.rotation_axis_angle),scale=b.scale.copy())for b in rig.pose.bones}
        actual_feet={s:rig.pose.bones['foot.'+s].head.copy()for s in'LR'}
        actual_foot_rotation={s:rig.pose.bones['foot.'+s].matrix.to_quaternion()for s in'LR'}
        posing=CrouchPosing(rig,idle)
        # The posing constructor also assigns a full matrix copy. Restore its
        # RNA channels directly, preserving unkeyed nonleg scales as well as
        # the cloned FCurves. No matrix decomposition touches those channels.
        for bone in rig.pose.bones:
            row=idle_channels[bone.name];bone.rotation_mode=row['rotation_mode'];bone.location=row['location'];bone.scale=row['scale']
            if bone.rotation_mode=='QUATERNION':bone.rotation_quaternion=row['rotation_quaternion']
            elif bone.rotation_mode=='AXIS_ANGLE':bone.rotation_axis_angle=row['rotation_axis_angle']
            else:bone.rotation_euler=row['rotation_euler']
        bpy.context.view_layer.update();posing.feet=actual_feet;posing.foot_rot=actual_foot_rotation
        (output/'animations-linear-reference').mkdir()
        reports={};changed=[];max_foot=0.;max_nonleg=0.;nonleg_proofs={}
        def curve_record(curve):
            return (curve.data_path,curve.array_index,curve.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),
                k.interpolation,k.handle_left_type,k.handle_right_type)for k in curve.keyframe_points])
        def leg_rotation(curve):
            return any(curve.data_path=='pose.bones["'+name+'"].rotation_euler'for name in LEG_NAMES)
        def nonleg_records(action):return [curve_record(c)for c in curves(action)if not leg_rotation(c)]
        def select_action(action,frame):
            rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
            scene.frame_set(int(frame),subframe=frame%1)
        for slot,spec in ATTACKS.items():
            old=bpy.data.actions['MISES_'+slot];name='MISES_'+slot+'_PLANTED'
            if name in bpy.data.actions:raise ValueError('Never overwrite a reference/new source Action')
            action=old.copy();action.name=name;action.use_fake_user=True
            action['original_reference_action']=old.name;action['historical_attack_claim']=False
            expected_nonleg=nonleg_records(old)
            previous={};slot_changes=[]
            for frame in range(spec['duration']+1):
                select_action(old,frame)
                original_pose=copy_pose(rig)
                original_leg_euler={n:rig.pose.bones[n].rotation_euler.copy()for n in LEG_NAMES}
                # Detach evaluated channels without assigning a matrix to an
                # unaffected bone. Directly solving the six leg bones then
                # leaves every other RNA channel/basis untouched.
                rig.animation_data.action=None
                if frame not in(0,spec['recover'],spec['duration']):posing.plant_feet()
                planted=copy_pose(rig)
                for bone_name in planted:
                    error=max(abs(planted[bone_name][r][c]-original_pose[bone_name][r][c])for r in range(4)for c in range(4))
                    if bone_name not in LEG_NAMES:
                        max_nonleg=max(max_nonleg,error)
                        if error>1e-7:raise ValueError('Planted take changed a nonleg source channel: '+str((slot,frame,bone_name,error)))
                    elif error>0:slot_changes.append(dict(frame=frame,bone=bone_name,maximum_basis_matrix_change=error))
                for side in'LR':
                    error=(rig.pose.bones['foot.'+side].head-posing.feet[side]).length;max_foot=max(max_foot,error)
                    if error>.00002:raise ValueError('Actual own planted foot exceeds unchanged source bound')
                if frame in(0,spec['recover'],spec['duration']):
                    previous.update(original_leg_euler)
                    continue
                new_euler={n:rig.pose.bones[n].matrix_basis.to_euler('XYZ',previous[n])if n in previous else
                    rig.pose.bones[n].matrix_basis.to_euler('XYZ')for n in LEG_NAMES}
                rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
                for name,rotation in new_euler.items():
                    bone=rig.pose.bones[name];bone.rotation_euler=rotation;previous[name]=rotation.copy()
                    bone.keyframe_insert('rotation_euler',frame=frame,group=name)
                rig.animation_data.action=None
            if nonleg_records(action)!=expected_nonleg:raise ValueError('Unchanged original nonleg FCurves/keys/handles differ')
            for curve in curves(action):
                if leg_rotation(curve):
                    for key in curve.keyframe_points:key.interpolation='LINEAR'
            # Prove untouched basis channels across all source quarters, not
            # just at the rewritten integer leg keys.
            for q in range(spec['duration']*4+1):
                select_action(old,q/4);reference_pose=copy_pose(rig)
                select_action(action,q/4);candidate_pose=copy_pose(rig)
                for name in reference_pose:
                    if name in LEG_NAMES:continue
                    error=max(abs(candidate_pose[name][r][c]-reference_pose[name][r][c])for r in range(4)for c in range(4))
                    max_nonleg=max(max_nonleg,error)
                    if error>1e-7:raise ValueError('Copied nonleg quarter basis differs: '+str((slot,q/4,name,error)))
            nonleg_proofs[slot]=dict(all_nonleg_FCurves_keys_handles_and_interpolation_exact=True,
                actual_quarter_basis_observations=spec['duration']*4+1,original_endpoint_leg_keys_not_rewritten=True)
            data,encoded=export_action(profile,rig,action,loop=False)
            old_tracks=decode_tracks((attack/'animations'/(slot+'.bin')).read_bytes(),26)
            new_tracks=decode_tracks(data,26)
            for endpoint in (0,spec['recover'],spec['duration']):
                if any(new_tracks[j].sample(endpoint)!=old_tracks[j].sample(endpoint)for j in range(26)):
                    raise ValueError('Original all26 packed Idle join changed: '+str((slot,endpoint)))
            (output/'animations-linear-reference'/(slot+'.bin')).write_bytes(data)
            encoded.update(markers={m.name:m.frame for m in action.pose_markers},grounded=True,
                physical_surface='original left-hand book',original_action=old.name)
            reports[slot]=encoded;changed.extend(dict(slot=slot,**entry)for entry in slot_changes)
        if assets!=scene_fingerprint()or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items()):raise ValueError('Original17 source/body/book/rig changed')
        original_native_exact()
        rig.animation_data.action=bpy.data.actions['MISES_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
        for bone in rig.pose.bones:
            if bone.name in LEG_NAMES:continue
            row=idle_channels[bone.name]
            if (list(bone.location)!=list(row['location'])or list(bone.scale)!=list(row['scale'])or
                    list(bone.rotation_euler)!=list(row['rotation_euler'])or bone.rotation_mode!=row['rotation_mode']):
                raise ValueError('Original nonleg Idle RNA channels, including unkeyed scales, changed: '+bone.name)
        scene['mises_planted_normals_authoring']=json.dumps(dict(original17_source_sha256=SOURCE,
            preserved_actions=preserved,changed_channel_scope=sorted(LEG_NAMES),DTilt_CrouchWait_binding_withheld=True))
        candidate=output/'mises-planted-normals.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate));bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['HumanoidRig']
        if assets!=scene_fingerprint()or len(bpy.data.actions)!=24 or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in preserved.items()):
            raise ValueError('Saved/readback full24/original17 differs')
        original_native_exact()
        for slot,row in reports.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if data!=(output/'animations-linear-reference'/(slot+'.bin')).read_bytes():raise ValueError('Saved new planted take does not reproduce')
        if sha(source)!=SOURCE or any(sha(PACKAGE/n)!=h for n,h in before.items()):raise ValueError('Read-only authoring changed original source/canonical27')
        for slot in ATTACKS:
            if nonleg_records(bpy.data.actions['MISES_'+slot+'_PLANTED'])!=nonleg_records(bpy.data.actions['MISES_'+slot]):
                raise ValueError('Saved nonleg reference curves changed')
        report.update(saved_readback_passed=True,candidate=str(candidate),candidate_sha256=sha(candidate),
            author_revision=2,actual_matrix_roundtrip_counterexample_sha256=a.nonleg_diagnosis_sha256,
            original_nonleg_curves_and_all879_quarter_bases_exact=nonleg_proofs,
            original_unkeyed_nonleg_scale_and_Idle_RNA_channels_exact=True,
            original17_source_sha256=SOURCE,original_attack_source_sha256=attacks['candidate_sha256'],
            preserved_assets=assets,preserved_actions=preserved,total_editable_Actions=24,
            complete_package_RAW_before=before,profile_sha256=sha(PACKAGE/'profile.json'),
            original17_native_reference_sha256={n:sha(path)for n,(path,loop)in reference.items()},
            animation_reports=reports,actual_book=attacks['actual_book'],maximum_integer_foot_error_source=max_foot,
            maximum_nonleg_basis_change=max_nonleg,changed_leg_channel_records=changed,
            new_native_linear_packets_are_reference_only=True,
            next='Fit actual new source quarters with owned CUBIC, derive source regional boxes and audit879 before views/adoption; append separate DTiltCrouchWait take after that pass',
            helper_sha256=sha(__file__))
        save();print(json.dumps(dict(saved_readback_passed=True,old_actions=17,new_actions=7,total=24,
            maximum_source_foot_error=max_foot,maximum_nonleg_basis_change=max_nonleg)))
    except BaseException:
        report['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
