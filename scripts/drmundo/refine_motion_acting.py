"""Fresh Run/Dash/Brake source refinement, protecting V3 and its other41 Actions."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.author_combat import fit_left_wrist
from scripts.drmundo.dash_data import native_clip
from scripts.drmundo.motion_data import SLOTS
from scripts.drmundo.refined_motion_pose import pose,FAMILY,TUNING
from scripts.drmundo.motion_boot_pitch import limiter

PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing heavy lease required')
    parser=argparse.ArgumentParser();parser.add_argument('--study-dir',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);seed=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve every earlier study')
    report=json.loads((seed/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate'])
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/name)!=expected for name,expected in report['baseline231_files'].items()):raise ValueError('Exact V3 source/current231 package required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=snapshot();contract=json.loads(scene['drmundo_motion_original_source_contract']);old_markers={a.name:[[m.name,m.frame]for m in a.pose_markers]for a in bpy.data.actions}
    if len(before['actions'])!=44 or compare(contract,before):raise ValueError('All37 old plus seven V3 source Actions/art required')
    changed={'DRMUNDO_'+slot for slot in FAMILY};protected=copy.deepcopy(before)
    for name in changed:del protected['actions'][name]
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    def old_export(slot):
        binding=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':
            manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));old=manifest['dash_authoring'];data=native_clip(data,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
        return data
    for slot,expected in report['original_native_clips'].items():
        if hashlib.sha256(old_export(slot)).hexdigest()!=expected:raise ValueError('Old36 native source mismatch: '+slot)
    reports=copy.deepcopy(report['actions']);guides=[r for r in report['source_support_guides']if r['slot']not in FAMILY];new_native={};wrist_rows=[];saved_poses={}
    rig.animation_data.action=None;wrist_fit=fit_left_wrist(rig,profile,PACKAGE,wrist_rows)
    prior_proof=json.loads((seed/'audit-geometric-seams-v5/source-native-motion-audit.json').read_text(encoding='utf-8'))
    if not prior_proof['pass_all']or prior_proof['source_sha256']!=sha(source):raise ValueError('Measured V3 source/codec/quarter reserve required')
    reserve=math.ceil(prior_proof['maximum_direct_source_native_vertex_default']+prior_proof['maximum_support_sole_error_native'])
    TUNING['airborne_pitch_clearance_reserve_native']=reserve
    boot_fit=limiter(rig,profile,PACKAGE,reserve_native=reserve,size=report['motion_tuning']['RUN']['default_actor_size'])
    for slot in FAMILY:
        row=report['motion_tuning'][slot];row.update(lift=TUNING['requested_airborne_lift_m'],source_maximum_shin_angle_degrees=TUNING['lower_link_down_limit_degrees'],run_acting_refinement=copy.deepcopy(TUNING))
        action=bpy.data.actions[row['action_name']];bpy.data.actions.remove(action);poses=[]
        for tick in range(row['duration_ticks']+1):
            rig.animation_data.action=None;scene.frame_set(tick);guide=pose(rig,slot,tick,row,wrist_fit,boot_fit)
            errors={side:(rig.pose.bones['foot.'+side].head-point).length for side,point in guide['targets'].items()}
            if max(errors.values(),default=0)>.002:raise ValueError('Changed actual2mm foot target: '+str((slot,tick,errors)))
            poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones})
            guides.append(dict(slot=slot,frame=tick,support=guide['support'],source_foot_targets={s:list(v)for s,v in guide['targets'].items()},source_ankle_error_m=errors,
                source_path=guide['path'],source_lift_coordination=guide.get('lift_coordination',{}),source_weight=guide['weight'],source_pelvis_dip_m=guide.get('pelvis_dip_m',0.),
                source_pelvis_periodic_sway_m=guide.get('pelvis_periodic_sway_m',0.),airborne_boot_pitch_radians=guide.get('airborne_boot_pitch_radians',{}),airborne_boot_clearance=guide.get('airborne_boot_clearance',[])))
        saved_poses[slot]=poses
        action=bpy.data.actions.new(row['action_name']);action.use_fake_user=True;rig.animation_data.action=action;previous={}
        for tick,matrices in enumerate(poses):
            scene.frame_set(tick)
            for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];bone.rotation_mode='XYZ';angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy()
                bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
        for curve in _curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,tick in old_markers[action.name]:action.pose_markers.new(name).frame=tick
        payload,detail=export_action(profile,rig,action,loop=row['loop']);new_native[slot]=payload;reports[slot]=dict(report=detail,sha256=hashlib.sha256(payload).hexdigest(),markers=old_markers[action.name])
    joins=[]
    def difference(a,b):return max(abs(a[name][r][c]-b[name][r][c])for name in a for r in range(4)for c in range(4))
    for first,tick,last,other in(('DASH',16,'RUN',0),('DASH',17,'RUN',0),('RUN',0,'RUN_BRAKE',0)):
        error=difference(saved_poses[first][tick],saved_poses[last][other]);joins.append(dict(first=[first,tick],second=[last,other],source_matrix_error=error))
        if error>2e-5:raise ValueError('Refined native status source join differs: '+str(joins[-1]))
    loop_error=difference(saved_poses['RUN'][0],saved_poses['RUN'][-1])
    if loop_error>2e-5:raise ValueError('Refined20tick Run source loop differs')
    if compare(protected,snapshot()):raise ValueError('Refinement changed an unrelated41 Actions or original art/rig')
    for slot in SLOTS:
        if slot in FAMILY:continue
        row=report['motion_tuning'][slot];data,unused=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
        if data!=(seed/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Protected Walk/Turn native clip differs: '+slot)
    for slot,expected in report['original_native_clips'].items():
        if hashlib.sha256(old_export(slot)).hexdigest()!=expected:raise ValueError('Refinement changed an old36 native clip: '+slot)
    for name in protected['actions']:
        if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=old_markers[name]:raise ValueError('Protected source marker differs: '+name)
    report.update(actions=reports,source_support_guides=sorted(guides,key=lambda r:(SLOTS.index(r['slot']),r['frame'])),left_wrist_fit=wrist_rows,native_status_pose_joins=joins,
        loop_endpoints=[r for r in report['loop_endpoints']if r['slot']!='RUN']+[dict(slot='RUN',source_matrix_error=loop_error)],
        refinement=dict(seed_sha256=sha(source),changed_slots=list(FAMILY),protected_other_four_new_clips_and41_source_actions=True,tuning=TUNING))
    report.pop('candidate',None);report.pop('candidate_sha256',None);scene['drmundo_motion_authoring']=json.dumps(report)
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;folder.mkdir(parents=True);(folder/'animations').mkdir()
    for slot in SLOTS:(folder/'animations'/f'{slot}.bin').write_bytes(new_native[slot]if slot in new_native else(seed/'animations'/f'{slot}.bin').read_bytes())
    target=folder/'drmundo-ground-motions.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if compare(protected,snapshot()):raise ValueError('Saved source lost original art/rig/protected41 Actions')
    for slot in SLOTS:
        row=report['motion_tuning'][slot];data,unused=export_action(profile,rig,bpy.data.actions[row['action_name']],loop=row['loop'])
        if data!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved source/native mismatch: '+slot)
    for slot,expected in report['original_native_clips'].items():
        if hashlib.sha256(old_export(slot)).hexdigest()!=expected:raise ValueError('Saved old36 native clip differs: '+slot)
    if any(sha(PACKAGE/name)!=expected for name,expected in report['baseline231_files'].items())or sha(source)!=report['refinement']['seed_sha256']:raise ValueError('Changed preserved V3/canonical231')
    report.update(candidate=str(target),candidate_sha256=sha(target),saved_reload_full_source_guard_passed=True)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),changed=list(FAMILY))))


if __name__=='__main__':main()
