"""Source-only8 original ground motions, retaining qualified33 clips/34Actions/139files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import struct
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.motion_data import MOTIONS,action_name,markers
from scripts.scorpion.motion_pose import pose
from scripts.scorpion.dash_layout import native_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--reference-dir',type=Path,required=True);ap.add_argument('--capture',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve();target=folder/'scorpion-motions.blend'
    if folder.exists():raise FileExistsError('Choose a fresh candidate/evidence directory')
    manifest=verify(PACKAGE);source=PACKAGE/'scorpion.blend';baseline_sha=sha(source);package_sha={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()}
    if not manifest.get('own_native_dash')or len(manifest['animations'])!=33 or len(package_sha)!=139:raise ValueError('Requires qualified33-clip/139-file dash baseline')
    prior_dash=json.loads((PACKAGE/'dash-source.json').read_text());root=bytes.fromhex(prior_dash['root_script_hex']);bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']
    reference=json.loads((args.reference_dir/'probe.json').read_text());rows={r['name']:r for r in reference['inherited_endpoint_inventory']};motion_reference={}
    for slot,row in MOTIONS.items():
        native=rows[row['reference']]
        if int(native['action'],16)!=row['action']or native['native_frames']!=row['duration']+1 or native['loop']!=row['loop']or int(native['flags'],16)!=0:raise ValueError('Original native clock/tree differs: '+slot)
        motion_reference[slot]=native
    capture=json.loads((args.capture/'build.json').read_text(encoding='utf-8'));rom_path=Path(capture['rom']);symbol_path=Path(capture['symbols'])
    if rom_path.resolve().parent!=args.capture.resolve()or symbol_path.resolve().parent!=args.capture.resolve()or sha(rom_path)!=capture['rom_sha256']or sha(symbol_path)!=capture['symbols_sha256']or sha(PACKAGE/'source-manifest.json')!=capture['source_manifest_sha256']:raise ValueError('Actual qualified33-clip capture/source identity differs')
    rom=rom_path.read_bytes();labels={line.split()[1]:int(line.split()[0],16)for line in symbol_path.read_text().splitlines()if len(line.split())==2}
    def word(address):return struct.unpack_from('>I',rom,0x2C00000+address-0x80400000 if address>=0x80400000 else address-0x80084800)[0]
    native_entries={}
    for slot,row in MOTIONS.items():
        address=0x80128DD8+row['action']*20;motion=word(address)>>22;parameter=labels['Character.SCORPION_param_array']+motion*12;reference_entry=motion_reference[slot]
        if word(parameter)!=int(reference_entry['file_id'],16)or word(parameter+8)!=0:raise ValueError('Current captured common motion no longer matches inherited clock/tree: '+slot)
        native_entries[slot]=dict(action=row['action'],motion_index=motion,file_id=word(parameter),flags=word(parameter+8),callbacks=[word(address+i*4)for i in range(1,5)])
    captured_native_baseline=dict(rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),source_manifest_sha256=capture['source_manifest_sha256'],entries=native_entries)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions}
    if len(old)!=34:raise ValueError('All34 old source Actions required')
    def old_native(slot):
        binding=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);return native_clip(data,root)if slot=='DASH_ATTACK'else data
    for slot in bindings:
        if old_native(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old source/native differs: '+slot)
    action=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(0);baseline=copy_pose(rig);rig.animation_data.action=None;posing=CombatPosing(rig,baseline,profile)
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects');ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([kind,item.name])
    visible={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for name in visible:bpy.data.objects[name].hide_viewport=True
    folder.mkdir(parents=True);(folder/'animations').mkdir();reports={};guides=[]
    for slot,row in MOTIONS.items():
        if action_name(slot)in bpy.data.actions:raise ValueError('Do not overwrite an Action')
        action=bpy.data.actions.new(action_name(slot));action.use_fake_user=True;previous={}
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);targets,support=pose(posing,slot,tick)
            errors={s:(rig.pose.bones['foot.'+s].head-targets[s]).length for s in 'LR'}
            reach={}
            for side in 'LR':
                upper,lower,end=[rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot')];maximum=(lower.bone.head_local-upper.bone.head_local).length+(end.bone.head_local-lower.bone.head_local).length
                reach[side]=maximum-(targets[side]-upper.head).length
                if reach[side]<1e-5:raise ValueError('Actual fixed-link foot target is unreachable/clipped: '+str((slot,tick,side,reach[side])))
            support_height={s:abs(rig.pose.bones['foot.'+s].head.z-posing.feet[s].z)for s in support}
            if any(abs(targets[s].z-posing.feet[s].z)>1e-6 for s in support)or max(support_height.values(),default=0)>.005:raise ValueError('Declared support foot leaves baseline source contact height')
            if max(errors.values())>.005:raise ValueError('Fixed-link motion foot target exceeds5mm: '+str((slot,tick,errors)))
            guides.append(dict(slot=slot,frame=tick,support_sides=support,source_foot_targets={s:list(v)for s,v in targets.items()},source_ankle_error_m=errors,source_fixed_link_reach_margin_m=reach,source_support_height_error_m=support_height))
            if tick in (0,row['duration']):
                error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-matrix[r][c])for n,matrix in baseline.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Motion exact neutral/loop join differs: '+slot)
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angle=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angle;previous[bone.name]=angle.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,frame in markers(slot).items():action.pose_markers.new(name).frame=frame
        data,entry=export_action(profile,rig,action,loop=row['loop']);entry['markers']=markers(slot);reports[slot]=entry;(folder/'animations'/f'{slot}.bin').write_bytes(data)
        tracks=decode_tracks(data,26)
        if any(t.duration!=row['duration']or t.loop!=row['loop']or t.initial!=t.final for t in tracks.values()):raise ValueError('Native packed loop/neutral endpoints differ: '+slot)
    for name,value in visible.items():bpy.data.objects[name].hide_viewport=value
    rig.animation_data.action=None;apply_pose(rig,baseline)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Original art/rig/34Actions changed')
    scene.frame_start=0;scene.frame_end=275;scene.render.fps=60;scene.frame_set(0);scene['scorpion_major_motion_study']='Original in-place ninja ground motions; native world movement omitted. RunTurn TransN/back-jump XRotN/entrance32bit resources remain separate and unchanged.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Saved original art/material/pixels/rig/34Actions changed')
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved zero-user original datablocks lost: '+kind)
    for slot in bindings:
        if old_native(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved old33 native changed: '+slot)
    for slot,row in MOTIONS.items():
        data,entry=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
        if data!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved new motion/source differs: '+slot)
    if sha(source)!=baseline_sha or any(sha(PACKAGE/n)!=h for n,h in package_sha.items()):raise ValueError('Canonical139 baseline changed')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=baseline_sha,canonical_package_sha256=package_sha,preserved_assets=before,preserved_actions=old,
        old_native_clips_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},animation_reports=reports,actual_source_support_guides=guides,minimum_source_fixed_link_reach_margin_m=min(v for row in guides for v in row['source_fixed_link_reach_margin_m'].values()),saved_reloaded_original_source_exact=True,
        original_datablock_ids=ids,retained_zero_user_ids=retained,motion_tuning=MOTIONS,native_action_flags=1,original_native_endpoint_reference=motion_reference,
        captured_native_baseline=captured_native_baseline,all22_endpoint_routes_preserved_reference_sha256=sha(args.reference_dir/'probe.json'),source_saved_to_canonical=False,uninstalled=True,original_smash_acting=True,native_physics_unchanged=True,
        native_world_travel_omitted=True,air_and_RunTurn_XRotN_TransN_resources_unchanged=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=34,old_clips=33,new_clips=list(reports))))


if __name__=='__main__':main()
