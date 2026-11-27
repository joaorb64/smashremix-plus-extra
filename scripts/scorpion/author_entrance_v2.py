"""Uninstalled two-Action entry source; preserve exact177/59/56 selected MK4 set."""
import argparse,json,math,os,struct,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,scene_fingerprint,action_fingerprint,assert_preserved,curves
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.entrance_pose import pose
from scripts.scorpion.entrance_data import ENTRY,MARKERS,NATIVE_FLAGS,native_clip,neutral_root,split_body
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip as air_clip
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.scorpion.air_contract import json_record
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

BASE_SCENE='8cd46e0b3fd9eef3ef61196a151167d13919237a81ae983ac84b26b396cda855'
CONTRACT='bf5dfdbb5c78157bbd20704efc3d7184895e3303f5301f29f3ce0c3183934f99'


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--native-contract',type=Path,required=True);p.add_argument('--host-preflight',type=Path,required=True);p.add_argument('--host-preflight-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve every original/candidate source attempt')
    measured=json.loads(a.native_contract.read_text(encoding='utf-8'))
    if sha(a.native_contract)!=CONTRACT or not measured['pass_all']or measured['observed_facings']!=[1,-1]or measured['actual_start_End_Wait_ticks']!=[90,120]or not measured['RIGHT_completed_subbank_from_overall_failed_V3']or not measured['LEFT_targeted_V4_pass']:raise ValueError('Use exact measured both-facing90+30 honest-union contract')
    preflight=json.loads(a.host_preflight.read_text(encoding='utf-8'))
    if sha(a.host_preflight)!=a.host_preflight_sha256 or preflight.get('full_host_package_verification_passed')is not True:raise ValueError('Pinned host package/image verification is required before Blender source work')
    manifest=preflight['verified_manifest'];baseline={v.relative_to(PACKAGE).as_posix():sha(v)for v in PACKAGE.rglob('*')if v.is_file()}
    if manifest!=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'))or baseline!=preflight['canonical177_RAW_sha256']:raise ValueError('Host-verified manifest/complete177 inventory changed before Blender source work')
    if len(baseline)!=177 or len(manifest['animations'])!=56 or not manifest.get('own_stock_hud_icons')or sha(PACKAGE/'scorpion.blend')!=BASE_SCENE:raise ValueError('Use the exact qualified177/56 source8cd')
    profile=load_profile(PACKAGE/'profile.json');bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];air_author=json_record(json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8')),'authoring');dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'scorpion.blend'),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();old={v.name:action_fingerprint(v)for v in bpy.data.actions}
    if len(old)!=59 or any(v['action']in old for v in ENTRY.values()):raise ValueError('Keep all59 original source Actions and add only two fresh roles')
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects');ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([kind,item.name])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Do not change original Action retention identity')
    def clear():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    def sample(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();value=copy_pose(rig);rig.animation_data.action=None;return value
    def old_export(slot):
        clear();binding=bindings[slot];body,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,dash_root)
        elif slot in AIR_MOTIONS:
            row=air_author['original_hidden_roots'].get(slot,{});body=air_clip(slot,body,bytes.fromhex(row.get('original_span_hex','')),bytes.fromhex(row.get('executed_program_hex','')))
        return body
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('An old56 source/native export differs: '+slot)
    idle=sample(bindings['IDLE']['action'],0);guard=sample(bindings['MENU_SELECTED']['action'],64);apply_pose(rig,idle);feet={s:rig.pose.bones['foot.'+s].matrix.copy()for s in'LR'};allowed={'spine','head','upper_arm.L','upper_arm.R','forearm.L','forearm.R'}
    for n in idle:
        if n not in allowed and max(abs(guard[n][r][c]-idle[n][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('Accepted guard unexpectedly changes lower body or closed-hand basis: '+n)
    folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'strict-body').mkdir();checks=[];reports={};fingerprints={};joins=[]
    for slot,spec in ENTRY.items():
        clear();action=bpy.data.actions.new(spec['action']);action.use_fake_user=True;previous={}
        for tick in range(spec['duration_ticks']+1):
            clear();scene.frame_set(tick);row=pose(rig,idle,guard,slot,tick)
            for n in idle:
                if n not in allowed and max(abs(rig.pose.bones[n].matrix_basis[r][c]-idle[n][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('New entry changed unrelated source channel: '+str((slot,tick,n)))
            foot_error=max(abs(feet[s][r][c]-rig.pose.bones['foot.'+s].matrix[r][c])for s in'LR'for r in range(4)for c in range(4))
            if foot_error>2e-5:raise ValueError('Actual planted whole-foot source transform moved')
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None;checks.append(dict(slot=slot,frame=tick,maximum_planted_foot_matrix_error=foot_error,**row))
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,tick in MARKERS[slot].items():action.pose_markers.new(name).frame=tick
        action.update_tag();clear();body,entry=export_action(profile,rig,action,loop=False);native=native_clip(body,spec['duration_ticks']);(folder/'strict-body'/f'{slot}.bin').write_bytes(body);(folder/'animations'/f'{slot}.bin').write_bytes(native);fingerprints[spec['action']]=action_fingerprint(action)
        entry.update(source_action=spec['action'],markers=MARKERS[slot],native_flags=NATIVE_FLAGS,strict_body_sha256=sha(folder/'strict-body'/f'{slot}.bin'),native_sha256=sha(folder/'animations'/f'{slot}.bin'),native_bytes=len(native),explicit_neutral_TransN_program_hex=neutral_root(spec['duration_ticks']).hex(),native_body_codec='16-bit FigaTree flags1; explicit32-bit TransN',native_mixed_joint_order=[1,*range(4,29)],donor_car_motion_retained=False);reports[slot]=entry
    for left,lt,right,rt in((ENTRY['ENTRY_START']['action'],90,ENTRY['ENTRY_END']['action'],0),(ENTRY['ENTRY_END']['action'],30,bindings['IDLE']['action'],0)):
        first=sample(left,lt);last=sample(right,rt);error=max(abs(first[n][r][c]-last[n][r][c])for n in first for r in range(4)for c in range(4))
        if error>2e-5:raise ValueError('Exact source shared-action/owned-Idle join differs')
        joins.append(dict(first=left,first_tick=lt,last=right,last_tick=rt,source_matrix_error=error))
    clear();apply_pose(rig,idle);assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('One of59 original source Actions changed')
    scene.frame_start=0;scene.frame_end=90;scene.render.fps=60;scene['scorpion_entry_study']='Original quiet grounded gather/guard and settle over native90+30. Actor only, no teleportFX/source-game motion claim. Proposed neutral TransN and saved-LR native setup are uninstalled.'
    target=folder/'scorpion-entrance.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(before)
    for n,h in{**old,**fingerprints}.items():
        if action_fingerprint(bpy.data.actions[n])!=h:raise ValueError('Saved source Action changed: '+n)
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original unused data purged: '+kind)
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved original56 native clip changed: '+slot)
    for slot,spec in ENTRY.items():
        clear();body,unused=export_action(profile,rig,bpy.data.actions[spec['action']],loop=False)
        if body!=(folder/'strict-body'/f'{slot}.bin').read_bytes()or native_clip(body,spec['duration_ticks'])!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved source/strict-body/native entry differ')
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only source author changed qualified177 input')
    report=dict(host_preflight_sha256=a.host_preflight_sha256,full_package_image_verification_on_host=True,candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=BASE_SCENE,canonical_package_sha256=baseline,canonical_package_content_sha256={n:content_sha(PACKAGE/n)for n in baseline},preserved_assets=before,preserved_actions=old,original_datablock_ids=ids,retained_zero_user_ids=retained,all56_original_action_reexports_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},new_action_fingerprints=fingerprints,animation_reports=reports,entry_tuning=ENTRY,source_pose_guards=checks,source_joins=joins,native_contract_sha256=CONTRACT,native_contract_path=str(a.native_contract.resolve()),original_native_start_End_ticks=[90,30],shared_right_left_source_Actions=True,source_saved_reload_verified=True,source_game_motion_claimed=False,teleport_effect_rendered_or_installed=False,all_old_body_profile_texture_runtime_config_portrait_stock_HUD_voice_exact=True,uninstalled=True,full_geometry_quarter_pose_native_default_and_visual_gates_pending=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(source_sha256=sha(target),new_actions=2,preserved_actions=59,preserved_clips=56,canonical_files=177)))


if __name__=='__main__':main()
