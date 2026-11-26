"""Fresh source-only catch/pull/forward/back throws; preserve accepted28/29."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.combat_pose import CombatPosing
from scripts.scorpion.grab_pose import pose
from scripts.scorpion.grab_data import GRABS,markers,FLAGS
from scripts.scorpion.verify_specials import verify
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    folder=a.output_dir.resolve();target=folder/'scorpion-grabs.blend'
    if target.exists():raise FileExistsError('Preserve the prior candidate; choose a fresh folder')
    manifest=verify(PACKAGE)
    if not manifest.get('own_mk_power_and_air')or len(manifest['animations'])!=28:raise ValueError('Start from accepted28-clip fighter')
    source=PACKAGE/'scorpion.blend';source_hash=sha(source);package_hashes={str(v.relative_to(PACKAGE)).replace('\\','/'):sha(v)for v in PACKAGE.rglob('*')if v.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();old={v.name:action_fingerprint(v)for v in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];old_native={}
    if len(old)!=29:raise ValueError('Accepted source Action count differs')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Input accepted source/native mismatch: '+slot)
        old_native[slot]=sha(PACKAGE/'animations'/f'{slot}.bin')
    rig.animation_data.action=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
    baseline=copy_pose(rig);rig.animation_data.action=None;posing=CombatPosing(rig,baseline,profile);reports={};guides=[];junctions={}
    if any('SCORPION_'+s in bpy.data.actions for s in GRABS):raise ValueError('Do not replace an accepted Action')
    visibility={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for n in visibility:bpy.data.objects[n].hide_viewport=True
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,row in GRABS.items():
        action=bpy.data.actions.new('SCORPION_'+slot);action.use_fake_user=True;previous={}
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);pose(posing,slot,tick)
            support='L'if slot=='THROW_F'and 5<tick<row['duration']else 'LR'
            errors={s:(rig.pose.bones['foot.'+s].head-posing.feet[s]).length for s in support}
            if max(errors.values())>.005:raise ValueError('Grab source support ankle exceeds unchanged5mm guard: '+str((slot,tick,errors)))
            guides.append(dict(slot=slot,frame=tick,support_sides=list(support),source_ankle_error_m=errors))
            if (slot=='GRAB'and tick==row['on'])or(slot=='GRAB_PULL'and tick in (0,row['duration']))or(slot.startswith('THROW_')and tick==0):junctions[(slot,tick)]=copy_pose(rig)
            if (slot=='GRAB'and tick in (0,row['duration']))or(slot.startswith('THROW_')and tick==row['duration']):
                error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in baseline.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Grab source exact stance endpoint differs')
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None
        for c in curves(action):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        for name,frame in markers(slot).items():action.pose_markers.new(name).frame=frame
        data,entry=export_action(profile,rig,action);entry['markers']=markers(slot);reports[slot]=entry;(folder/'animations'/f'{slot}.bin').write_bytes(data)
    for akey,bkey in ((('GRAB',GRABS['GRAB']['on']),('GRAB_PULL',0)),(('GRAB_PULL',GRABS['GRAB_PULL']['duration']),('THROW_F',0)),(('GRAB_PULL',GRABS['GRAB_PULL']['duration']),('THROW_B',0))):
        if max(abs(junctions[akey][n][r][c]-junctions[bkey][n][r][c])for n in baseline for r in range(4)for c in range(4))>2e-5:raise ValueError('Exact grab/pull/held/throw source join differs')
    for n,value in visibility.items():bpy.data.objects[n].hide_viewport=value
    rig.animation_data.action=None;apply_pose(rig,baseline)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Accepted source asset/rig/Action changed')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Accepted native clip changed: '+slot)
    rig.animation_data.action=None;apply_pose(rig,baseline);scene.frame_start=0;scene.frame_end=max(r['duration']for r in GRABS.values());scene.render.fps=60;scene.frame_set(0)
    scene['scorpion_grab_study']='Original close reach/pull/knee-front/back-toss; MK4 publisher p15 identity. Actor-only study; native target attachment and damage are separate gates. GrabWait holds terminal Pull; no invented sentinel binding.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target))
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in package_hashes.items()):raise ValueError('Canonical package changed')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=source_hash,canonical_package_sha256=package_hashes,preserved_assets=before,preserved_actions=old,
        old_native_clips_exact=old_native,animation_reports=reports,actual_source_support_guides=guides,grab_tuning=GRABS,source_scene_unchanged=True,uninstalled=True,original_smash_acting=True,
        default_actor_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0],native_action_flags=FLAGS,
        held_pose_contract='Actual A8 has sentinel motion3FE and holds terminal Pull. Four real clips only; no wait BIN/ordinary binding.',
        attachment_contract='Source actor only. Actual hidden29 creation, native hand-relative victim physics at both facings/Size, reciprocal live ownership/takeover and post-service original-FP token required before install.',
        manual=dict(url='https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf',pdf_sha256='9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929',printed_pages=[15],pdf_pages=[9]))
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(old),old_clips=len(old_native),new_clips=list(reports))))


if __name__=='__main__':main()
