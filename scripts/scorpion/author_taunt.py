"""One source-only60-tick challenge; all54 old Actions/51 BINs stay exact."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,assert_preserved,curves
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.taunt_pose import pose
from scripts.scorpion.taunt_data import ACTION,DURATION,RETURN,VOICE,CANCEL,MARKERS,BASELINE_SCENE,BASELINE_MANIFEST,NATIVE_CANCEL_HELPER,NATIVE_CLOCK_HELPER,NATIVE_CANCEL_RECORD,NATIVE_CLOCK_RECORD
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing shared lease')
    p=argparse.ArgumentParser();p.add_argument('--native-cancel',type=Path,required=True);p.add_argument('--native-clock',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve();target=folder/'scorpion-taunt.blend'
    if folder.exists():raise FileExistsError('Preserve all source attempts')
    manifest=verify(PACKAGE);snapshot={v.relative_to(PACKAGE).as_posix():sha(v)for v in PACKAGE.rglob('*')if v.is_file()};source=PACKAGE/'scorpion.blend'
    if len(snapshot)!=162 or len(manifest['animations'])!=51 or sha(source)!=BASELINE_SCENE or sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('Requires qualified e5e5f11 source162/51')
    if sha(args.native_cancel)!=NATIVE_CANCEL_RECORD or sha(args.native_clock)!=NATIVE_CLOCK_RECORD:raise ValueError('Accepted actual native reference records changed')
    cancel=json.loads(args.native_cancel.read_text(encoding='utf-8'));clock=json.loads(args.native_clock.read_text(encoding='utf-8'))
    for value,helper in((cancel,NATIVE_CANCEL_HELPER),(clock,NATIVE_CLOCK_HELPER)):
        if not value['pass_all']or value['error']or value['source_saved']or value['production_changed']or value['helper_sha256']!=helper or value['source_manifest_sha256']!=BASELINE_MANIFEST:raise ValueError('Measured current native taunt proof differs')
    if clock['natural_end_update']!=DURATION or len(clock['rows'])!=DURATION+1 or clock['actual_file_id']!=0x630 or clock['actual_native_flags']!=0 or clock['actual_body_count']!=25 or clock['rows'][-1]['status_after']!=0xA:raise ValueError('Original natural60-tick/25-body/Idle completion differs')
    if len(cancel['rows'])!=186 or any(r['flag1']!=int(r['event_clock']>=CANCEL)or r['requested_status']!=({'none':[],'guard':['guard'],'catch':['catch']}[r['input']]if r['event_clock']>=CANCEL else[])for r in cancel['rows']):raise ValueError('Native flag60 catch/guard gate differs')
    if [(r['clock'],r['fgm'])for r in cancel['services']if r['kind']=='audio_request']!=[(0.,337)]:raise ValueError('Actual explicit donor voice witness differs')
    profile=load_profile(PACKAGE/'profile.json');bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];air=json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8'));air_author=json_record(air,'authoring');root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old)!=54 or len(bindings)!=51 or ACTION in old:raise ValueError('All54 source Actions/51 clips required')
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects');ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([kind,item.name])
    def clear():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    def read_action(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();result=copy_pose(rig);rig.animation_data.action=None;return result
    def old_export(slot):
        clear();binding=bindings[slot];body,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,root)
        elif slot in AIR_MOTIONS:
            r=air_author['original_hidden_roots'].get(slot,{});body=native_clip(slot,body,bytes.fromhex(r.get('original_span_hex','')),bytes.fromhex(r.get('executed_program_hex','')))
        return body
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Current original51 Action reexport differs: '+slot)
    idle=read_action(bindings['IDLE']['action'],0);apply_pose(rig,idle);upper=rig.pose.bones['upper_arm.R'];lower=rig.pose.bones['forearm.R'];hand=rig.pose.bones['hand.R'];offset=hand.head-upper.head;direction=offset.normalized();pole=lower.head-upper.head;pole-=direction*pole.dot(direction)
    if pole.length<1e-5:raise ValueError('Actual Idle elbow bend is degenerate')
    guide=dict(spine_rotation=rig.pose.bones['spine'].matrix.to_quaternion(),hand_offset=offset.copy(),pole=pole.normalized());feet={s:rig.pose.bones['foot.'+s].matrix.copy()for s in'LR'}
    folder.mkdir(parents=True);sweep=[]
    for tick in range(DURATION+1):
        try:sweep.append(dict(frame=tick,pass_all=True,**pose(rig,idle,tick,guide)))
        except ValueError as exc:sweep.append(dict(frame=tick,pass_all=False,error=str(exc)))
    (folder/'reach-sweep.json').write_text(json.dumps(dict(pass_all=all(r['pass_all']for r in sweep),required_reach_reserve_m=.020,required_target_error_m=.00005,samples=sweep),indent=2)+'\n',encoding='utf-8')
    if any(not r['pass_all']for r in sweep):raise ValueError('Complete source reach sweep failed; see reach-sweep.json')
    apply_pose(rig,idle);action=bpy.data.actions.new(ACTION);action.use_fake_user=True;rig.animation_data.action=action;checks=[];previous={b.name:b.rotation_euler.copy()for b in rig.pose.bones}
    immutable=set(profile['authoring']['immutable_joints']);translation=set(profile['authoring']['translation_joints']);changed={'spine','head','upper_arm.R','forearm.R'}
    for tick in range(DURATION+1):
        rig.animation_data.action=None;row=pose(rig,idle,tick,guide)
        for name,matrix in idle.items():
            if name not in changed:
                error=max(abs(a-b)for r,s in zip(rig.pose.bones[name].matrix_basis,matrix)for a,b in zip(r,s))
                if error>2e-5:raise ValueError('Taunt changed unrelated source bone: '+str((tick,name,error)))
        foot_error=max(abs(feet[s][r][c]-rig.pose.bones['foot.'+s].matrix[r][c])for s in'LR'for r in range(4)for c in range(4))
        if foot_error>2e-5:raise ValueError('Taunt changed planted source feet: '+str((tick,foot_error)))
        rig.animation_data.action=action
        for j in profile['joints']:
            if j['index']in immutable:continue
            b=rig.pose.bones[j['name']];angles=b.matrix_basis.to_euler('XYZ',previous[b.name]);b.rotation_euler=angles;previous[b.name]=angles.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
            if j['index']in translation:b.keyframe_insert('location',frame=tick,group=b.name)
        rig.animation_data.action=None;checks.append(dict(frame=tick,maximum_planted_foot_matrix_error=foot_error,**row))
    for c in curves(action):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    for name,tick in MARKERS.items():action.pose_markers.new(name).frame=tick
    endpoints=[]
    for quarter in[0,*range(RETURN*4,DURATION*4+1)]:
        actual=read_action(ACTION,quarter/4);error=max(abs(actual[n][r][c]-idle[n][r][c])for n in idle for r in range(4)for c in range(4));endpoints.append(dict(frame=quarter/4,maximum_source_matrix_error=error))
        if error>2e-5:raise ValueError('Exact Idle endpoint/late-neutral interval differs')
    clear();data,entry=export_action(profile,rig,action,loop=False);idle_bytes=old_export('IDLE');packed=decode_tracks(data,26);anchor=decode_tracks(idle_bytes,26)
    for quarter in[0,*range(RETURN*4,DURATION*4+1)]:
        for i in range(26):
            if packed[i].sample(quarter/4)!=anchor[i].sample(0):raise ValueError('Packed Idle endpoint/late-neutral interval differs: '+str((quarter,i)))
    entry.update(markers=MARKERS,source_action=ACTION);fingerprint=action_fingerprint(action);(folder/'animations').mkdir();(folder/'animations/TAUNT.bin').write_bytes(data)
    clear();apply_pose(rig,idle);assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('An original54 Action changed')
    scene.frame_start=0;scene.frame_end=DURATION;scene.render.fps=60;scene['scorpion_taunt']='Original whole-arm closed-fist challenge; native60-clock/flag60 preserved. New voice request12 uses unchanged recording; no source-game animation/finger articulation claim.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(before)
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items())or action_fingerprint(bpy.data.actions[ACTION])!=fingerprint:raise ValueError('Saved old54/new1 source Action changed')
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original source datablock was purged: '+kind)
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved original51 source export differs: '+slot)
    clear();again,unused=export_action(profile,rig,bpy.data.actions[ACTION],loop=False)
    if again!=data:raise ValueError('Saved new TAUNT bytes differ')
    if any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only author changed canonical162 inputs')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=BASELINE_SCENE,canonical_package_sha256=snapshot,preserved_assets=before,preserved_actions=old,all51_original_action_reexports_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},original_datablock_ids=ids,retained_zero_user_ids=retained,new_action_fingerprints={ACTION:fingerprint},animation_reports={'TAUNT':entry},pose_guards=checks,neutral_joins=endpoints,native_cancel_path=str(args.native_cancel.resolve()),native_cancel_sha256=sha(args.native_cancel),native_clock_path=str(args.native_clock.resolve()),native_clock_sha256=sha(args.native_clock),unchanged_native_duration=DURATION,unchanged_native_cancel_flag=CANCEL,neutral_by_frame=RETURN,voice_request_frame=VOICE,voice_command='VOICE(nonloop, existing recorded FGM); continuation/stop behavior pending native acceptance',donor_voice_and_hand_model_events_not_reused=True,source_game_motion_claimed=False,finger_articulation_claimed=False,body_profile_audio_runtime_unchanged=True,uninstalled=True,visual_geometry_and_native_acceptance_pending=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=54,old_clips=51,new_actions=1,native_duration=DURATION,neutral_by=RETURN)))


if __name__=='__main__':main()
