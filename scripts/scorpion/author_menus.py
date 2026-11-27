"""Fresh four-Action screen study; preserve every165 input/55 Action/52 old BIN."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,assert_preserved,curves,content_sha
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.menu_data import MENU,MARKERS
from scripts.scorpion.menu_pose import pose
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

BASE_SCENE='88437455ac5707a35c3b1004040bd4b3d451e0227f9908fcb8fa0729558b5233'
BODY='aa51588706c91e8b80c479f9529cc4b1cd9ef5ffb77e9932a455ab657d9600b7'
NATIVE_MENU='74eab97c24c7556566492ee60dd31d06ec88677f66326516c7e8f521329f87a8'


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native-menu',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve();target=folder/'scorpion-menu-study.blend'
    if folder.exists():raise FileExistsError('Preserve every study attempt')
    manifest=verify(PACKAGE);baseline={v.relative_to(PACKAGE).as_posix():sha(v)for v in PACKAGE.rglob('*')if v.is_file()}
    if len(baseline)!=165 or len(manifest['animations'])!=52 or not manifest['own_taunt'] or sha(PACKAGE/'scorpion.blend')!=BASE_SCENE or sha(PACKAGE/'character.bin')!=BODY:
        raise ValueError('Use the exact qualified165/52 selected MK4 taunt candidate')
    measured=json.loads(args.native_menu.read_text(encoding='utf-8'))
    if sha(args.native_menu)!=NATIVE_MENU or measured['helper_sha256']!='9293485a7089193c17cafe7f6043271172c403223d4fc38902552f771ce2e8cf':
        raise ValueError('Pinned executed native menu witness changed')
    if not measured['pass_all']or measured['error']or measured['source_saved']or measured['production_changed']or measured['source_manifest_sha256']!=sha(PACKAGE/'source-manifest.json'):
        raise ValueError('Use the actual current native menu observation')
    rows={r['slot']:r for r in measured['rows']if 'slot'in r}
    if measured['actual_menu_count']!=15 or measured['actual_selected_slot_from_current_config']!=4 or not measured['aliased3_and4']:
        raise ValueError('Preserve the real15-row/selected4/aliased3&4 contract; never slotF')
    for slot,end,loop in((0,275,True),(1,120,False),(2,120,False),(3,120,False),(4,120,False),(5,36,True)):
        row=rows[slot]
        if(row['resource_parser_frames'],row['resource_parser_loop'],row['first_native_clock_zero_update'],row['actual_screen_proc_update_is_NULL'])!=(end+1,loop,end,True):
            raise ValueError('The measured native menu clock/held/NULL contract differs: '+str(slot))
    profile=load_profile(PACKAGE/'profile.json');bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    air_author=json_record(json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8')),'authoring')
    dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'scorpion.blend'),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
    before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old)!=55 or len(bindings)!=52 or any(r['action']in old for r in MENU.values()):raise ValueError('All55 old Actions/52 native bindings required')
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects')
    ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:
                item.use_fake_user=True;retained.append([kind,item.name])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Do not rebase original Action fake-user identity')
    def clear():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    def read_action(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();result=copy_pose(rig);rig.animation_data.action=None;return result
    def old_export(slot):
        clear();binding=bindings[slot];body,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,dash_root)
        elif slot in AIR_MOTIONS:
            row=air_author['original_hidden_roots'].get(slot,{});body=native_clip(slot,body,bytes.fromhex(row.get('original_span_hex','')),bytes.fromhex(row.get('executed_program_hex','')))
        return body
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old source/native export differs: '+slot)
    idle=read_action(bindings['IDLE']['action'],0);apply_pose(rig,idle)
    guide=dict(spine_rotation=rig.pose.bones['spine'].matrix.to_quaternion(),arms={})
    feet={s:rig.pose.bones['foot.'+s].matrix.copy()for s in'LR'}
    for side in'LR':
        upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')]
        offset=hand.head-upper.head;direction=offset.normalized();pole=lower.head-upper.head;pole-=direction*pole.dot(direction)
        if pole.length<1e-5:raise ValueError('Actual Idle elbow plane is degenerate')
        guide['arms'][side]=dict(offset=offset.copy(),pole=pole.normalized())
    changed={'spine','head','upper_arm.R','forearm.R','upper_arm.L','forearm.L'}
    folder.mkdir(parents=True);(folder/'animations').mkdir();reports={};checks=[];fingerprints={};endpoints=[]
    for slot,spec in MENU.items():
        action=bpy.data.actions.new(spec['action']);action.use_fake_user=True;previous={}
        for tick in range(spec['duration_ticks']+1):
            clear();scene.frame_set(tick);row=pose(rig,idle,slot,tick,guide)
            for name,matrix in idle.items():
                if name not in changed and max(abs(rig.pose.bones[name].matrix_basis[r][c]-matrix[r][c])for r in range(4)for c in range(4))>2e-5:
                    raise ValueError('Menu pose changed an unrelated source bone: '+str((slot,tick,name)))
            foot_error=max(abs(feet[s][r][c]-rig.pose.bones['foot.'+s].matrix[r][c])for s in'LR'for r in range(4)for c in range(4))
            if foot_error>2e-5:raise ValueError('Upper-only menu pose moved actual planted feet')
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None;checks.append(dict(slot=slot,frame=tick,maximum_planted_foot_matrix_error=foot_error,**row))
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,tick in MARKERS[slot].items():action.pose_markers.new(name).frame=tick
        clear();data,entry=export_action(profile,rig,action,loop=spec['loop']);entry.update(markers=MARKERS[slot],source_action=spec['action'])
        reports[slot]=entry;fingerprints[spec['action']]=action_fingerprint(action);(folder/'animations'/f'{slot}.bin').write_bytes(data)
        times=[0,spec['duration_ticks']]if spec['loop']else list(range(100,121))if slot=='MENU_VICTORY_1'else list(range(108,121))if slot=='MENU_VICTORY_2'else list(range(64,121))
        reference=read_action(spec['action'],0)if spec['loop']else idle if slot!='MENU_SELECTED'else read_action(spec['action'],64)
        for tick in times:
            current=read_action(spec['action'],tick);error=max(abs(current[n][r][c]-reference[n][r][c])for n in current for r in range(4)for c in range(4))
            if error>2e-5:raise ValueError('Exact source loop/neutral/terminal hold differs: '+str((slot,tick,error)))
            endpoints.append(dict(slot=slot,frame=tick,source_pose_matrix_error=error))
    clear();apply_pose(rig,idle);assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('One of55 original source Actions changed')
    scene.frame_start=0;scene.frame_end=120;scene.render.fps=60;scene['scorpion_menu_study']='Four original quiet closed-fist/head gestures; native120/36/NULL/held semantics preserved. Menu0 will reuse owned275 Idle. Empty events, no source-game motion/finger/voice claim.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(before)
    for name,value in{**old,**fingerprints}.items():
        if action_fingerprint(bpy.data.actions[name])!=value:raise ValueError('Saved original/new source Action changed')
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original unused datablock was purged: '+kind)
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved old52 native clip changed: '+slot)
    for slot,spec in MENU.items():
        clear();again,unused=export_action(profile,rig,bpy.data.actions[spec['action']],loop=spec['loop'])
        if again!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved new source/native mismatch')
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Source-only author modified canonical165 files')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=BASE_SCENE,canonical_package_sha256=baseline,
        canonical_package_content_sha256={n:content_sha(PACKAGE/n)for n in baseline},preserved_assets=before,preserved_actions=old,
        all52_original_action_reexports_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},original_datablock_ids=ids,retained_zero_user_ids=retained,
        new_action_fingerprints=fingerprints,animation_reports=reports,menu_tuning=MENU,source_pose_guards=checks,source_terminal_and_loop_joins=endpoints,
        native_menu_observation_sha256=sha(args.native_menu),native_menu_helper_sha256=measured['helper_sha256'],native_menu_count=15,selected_config_preserved=4,
        untouched_menu_slots=[6,7,8,9,10,11,12,13,14],reuse_owned_idle_menu0=True,empty_owned_events_for_menu1_to5_pending=True,
        all_old_source_body_profile_audio_runtime_exact=True,source_saved_reload_verified=True,source_game_motion_claimed=False,articulated_fingers_claimed=False,
        gameplay_or_portrait_changed=False,uninstalled=True,full_source_native_geometry_visuals_and_runtime_pending=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(source_sha256=sha(target),new_actions=4,preserved_actions=55,preserved_clips=52,canonical_files=165)))

if __name__=='__main__':main()
