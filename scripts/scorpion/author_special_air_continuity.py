"""Duplicate two saved specials and refine only their neutral envelopes.

Read-only canonical source; a passing captured entry/completion witness is
required. All52 original Actions and51 old-source reexports remain exact.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,assert_preserved,curves
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.pose import copy_pose,apply_pose,blend
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks

BASELINE_SCENE='728736e10a95ce141c9377eaeb07487b903c3da4985c1d3889bf7ecedaf45f88'


def smooth(t):return t*t*(3-2*t)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing shared lease')
    p=argparse.ArgumentParser();p.add_argument('--native-proof',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve();target=folder/'scorpion-special-air.blend'
    if folder.exists():raise FileExistsError('Keep prior source attempts; use a fresh directory')
    manifest=verify(PACKAGE);snapshot={v.relative_to(PACKAGE).as_posix():sha(v)for v in PACKAGE.rglob('*')if v.is_file()};source=PACKAGE/'scorpion.blend'
    if len(snapshot)!=161 or len(manifest['animations'])!=51 or not manifest.get('own_air_motions')or sha(source)!=BASELINE_SCENE:raise ValueError('Requires qualified c562c9b161-file/51-clip source')
    native=json.loads(args.native_proof.read_text(encoding='utf-8'));natural=[r for r in native['rows']if r['group']=='entry_and_natural_completion'];roots=[r for r in native['rows']if r['group']=='root2_interruption_cleanup']
    if not native['pass_all']or native['error']or native['source_saved']or native['production_code_changed']or native['actual_model_faces']!=741 or native['source_blend_sha256']!=BASELINE_SCENE or native['source_manifest_sha256']!=snapshot['source-manifest.json']or native['helper_sha256']!=sha(ROOT/'scripts/scorpion/probe_special_air_continuity.py')or native['qualified_fixture_sha256']!=sha(ROOT/'scripts/scorpion/air_native_checks.py'):raise ValueError('Captured actual entry/completion/cleanup witness differs')
    if len(natural)!=2 or len(roots)!=2 or{r['slot']for r in natural}!={'NSP_AIR','DSP_AIR'}or any(not r['immediate_first_pose_is_exact_old_clip_zero']or not r['native_body_loader_replaces_pose_without_tween']or r['entry']['maximum_actual_vertex_delta_native']<=0 or r['terminal_to_native_fall']['maximum_actual_vertex_delta_native']<=0 for r in natural)or any(r['root2_after']or r['arbitrary_mid_backflip_visual_continuity_claimed']for r in roots):raise ValueError('Measured neutral cuts and real Root2 cleanup are required')
    profile=load_profile(PACKAGE/'profile.json');bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];proof=json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8'));air_author=json_record(proof,'authoring');dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old)!=52 or len(bindings)!=51:raise ValueError('All52 old Actions/51 original clips required')
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects');ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([kind,item.name])
    def clear():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    def read_action(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();result=copy_pose(rig);eulers={b.name:b.rotation_euler.copy()for b in rig.pose.bones};rig.animation_data.action=None;return result,eulers
    def old_export(slot):
        clear();binding=bindings[slot];body,entry=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,dash_root)
        elif slot in AIR_MOTIONS:
            root=air_author['original_hidden_roots'].get(slot,{});body=native_clip(slot,body,bytes.fromhex(root.get('original_span_hex','')),bytes.fromhex(root.get('executed_program_hex','')))
        return body
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Qualified old source/native differs before authoring: '+slot)
    anchor,anchor_eulers=read_action(bindings['NAIR']['action'],0)
    folder.mkdir(parents=True);(folder/'animations').mkdir();reports={};active_checks=[];changed_keys={};new_fingerprints={}
    for slot,row in SPECIAL_AIR.items():
        original=bpy.data.actions[bindings[slot]['action']]
        if row['action']in bpy.data.actions:raise ValueError('Preserve existing named source Action')
        if {m.name:m.frame for m in original.pose_markers}!=row['markers']or tuple(original.frame_range)!=(0.,float(row['duration'])):raise ValueError('Original markers/finite duration differ: '+slot)
        if any(k.interpolation!='LINEAR'for c in curves(original)for k in c.keyframe_points):raise ValueError('Envelope refinement requires the actual original linear curves')
        action=original.copy();action.name=row['action'];action.use_fake_user=True;changed=[]
        # Solve windup Euler charts backwards from the unchanged first key;
        # solve recovery forward from its unchanged start. No long chart flip
        # may be hidden between sparse source keys.
        previous=read_action(original.name,row['windup_end'])[1]
        wind=list(reversed(range(row['windup_end'])));recovery=list(range(row['recovery_begin']+1,row['duration']+1))
        for section,times in(('windup',wind),('recovery',recovery)):
            if section=='recovery':previous=read_action(original.name,row['recovery_begin'])[1]
            for tick in times:
                current,unused=read_action(original.name,tick)
                if section=='windup':pose=blend(anchor,current,smooth(tick/row['windup_end']))
                else:pose=blend(current,anchor,smooth((tick-row['recovery_begin'])/(row['duration']-row['recovery_begin'])))
                clear();apply_pose(rig,pose);rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
                for j in profile['joints']:
                    if j['index']in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];angles=b.matrix_basis.to_euler('XYZ',previous[b.name]);b.rotation_euler=angles;previous[b.name]=angles.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if j['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
                rig.animation_data.action=None;changed.append(dict(frame=tick,section=section))
        for c in curves(action):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        # Complete matrices at quarter frames prove copied acting is truly
        # unchanged between active keys, not merely identical key labels.
        low,high=row['preserved_interval'];maximum=0.
        for quarter in range(low*4,high*4+1):
            tick=quarter/4;a,unused=read_action(original.name,tick);b,unused=read_action(action.name,tick);error=max(abs(a[n][r][c]-b[n][r][c])for n in a for r in range(4)for c in range(4));maximum=max(maximum,error)
        if maximum>2e-5:raise ValueError('Unchanged active source matrices differ: '+str((slot,maximum)))
        endpoint=[]
        for tick in(0,row['duration']):
            pose,unused=read_action(action.name,tick);error=max(abs(pose[n][r][c]-anchor[n][r][c])for n in pose for r in range(4)for c in range(4));endpoint.append(dict(frame=tick,maximum_source_basis_matrix_difference=error))
            if error>2e-5:raise ValueError('Complete source neutral endpoint differs: '+str((slot,tick,error)))
        clear();data,entry=export_action(profile,rig,action,loop=False);new=decode_tracks(data,26);prior=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);packed_error=0.
        for quarter in range(low*4,high*4+1):
            tick=quarter/4;packed_error=max(packed_error,max(abs(a-b)for i in range(26)for a,b in zip(new[i].sample(tick),prior[i].sample(tick))))
        if packed_error>1e-8:raise ValueError('An original active packed channel changed: '+str((slot,packed_error)))
        (folder/'animations'/f'{slot}.bin').write_bytes(data);entry.update(markers=row['markers'],preserved_source_interval=[low,high],source_action=action.name);reports[slot]=entry;changed_keys[slot]=changed;new_fingerprints[action.name]=action_fingerprint(action);active_checks.append(dict(slot=slot,source_quarter_frame_count=(high-low)*4+1,maximum_active_source_matrix_error=maximum,maximum_active_packed_channel_error=packed_error,neutral_endpoints=endpoint))
    clear();apply_pose(rig,anchor);assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('An original52 source Action changed')
    scene.frame_start=0;scene.frame_end=56;scene.render.fps=60;scene['scorpion_special_air_continuity']='Original neutral-envelope polish only. Cast/pull/breath active source and native poses, runtime, clocks, physics and weapon tuning remain exact. USP helpless family stays separate.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items())or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in new_fingerprints.items()):raise ValueError('Saved original52 or new2 Action curves changed')
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved original unused IDs missing: '+kind)
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved original51 Action reexport differs: '+slot)
    for slot,row in SPECIAL_AIR.items():
        clear();data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
        if data!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved new continuity export differs: '+slot)
    if any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only author changed canonical161 inputs')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=BASELINE_SCENE,canonical_package_sha256=snapshot,preserved_assets=before,preserved_actions=old,all51_original_action_reexports_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},original_datablock_ids=ids,retained_zero_user_ids=retained,new_action_fingerprints=new_fingerprints,animation_reports=reports,changed_envelope_keys=changed_keys,active_pose_checks=active_checks,native_preflight_path=str(args.native_proof.resolve()),native_preflight_sha256=sha(args.native_proof),accepted_neutral_anchor='Preserved NAIR0 / owned FALL0 family',only_rebound_slots=list(SPECIAL_AIR),source_game_motion_claimed=False,runtime_data_physics_voice_model_profile_unchanged=True,uninstalled=True,source_visual_and_native_geometry_review_pending=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=52,old_source_native_clips=51,new_actions=2,active_pose_checks=active_checks)))


if __name__=='__main__':main()
