"""One bounded original dash forearm/palm; preserve32clips/33Actions and native root carry."""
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
from scripts.scorpion.dash_pose import pose
from scripts.scorpion.dash_layout import DASH,native_clip,markers,FLAGS
from scripts.scorpion.verify_specials import verify
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    folder=a.output_dir.resolve();target=folder/'scorpion-dash.blend'
    if target.exists():raise FileExistsError('Preserve the prior candidate; choose a fresh folder')
    manifest=verify(PACKAGE)
    if not manifest.get('own_native_grabs')or len(manifest['animations'])!=32:raise ValueError('Start from accepted32-clip fighter')
    source=PACKAGE/'scorpion.blend';source_hash=sha(source);package_hashes={str(v.relative_to(PACKAGE)).replace('\\','/'):sha(v)for v in PACKAGE.rglob('*')if v.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();old={v.name:action_fingerprint(v)for v in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];old_native={}
    if len(old)!=33:raise ValueError('Accepted33source Action count differs')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Input accepted source/native mismatch: '+slot)
        old_native[slot]=sha(PACKAGE/'animations'/f'{slot}.bin')
    rig.animation_data.action=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
    baseline=copy_pose(rig);rig.animation_data.action=None;posing=CombatPosing(rig,baseline,profile);reports={};guides=[];junctions={}
    reference=json.loads((a.reference_dir/'probe.json').read_text());root_script=(a.reference_dir/'original-transn-script.bin').read_bytes()
    if reference['source_sha256']!=source_hash or reference['original_native_dash']['duration_ticks']!=40:raise ValueError('Exact root/source preflight required')
    if 'SCORPION_DASH_ATTACK'in bpy.data.actions:raise ValueError('Do not replace an accepted Action')
    id_kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects')
    old_ids={k:[v.name for v in getattr(bpy.data,k)]for k in id_kinds};retained=[]
    for kind in id_kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:
                item.use_fake_user=True;retained.append([kind,item.name])
    visibility={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for n in visibility:bpy.data.objects[n].hide_viewport=True
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,row in [('DASH_ATTACK',DASH)]:
        action=bpy.data.actions.new('SCORPION_'+slot);action.use_fake_user=True;previous={}
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);pose(posing,tick)
            support='LR'
            errors={s:(rig.pose.bones['foot.'+s].head-posing.feet[s]).length for s in support}
            if max(errors.values())>.005:raise ValueError('Dash source support ankle exceeds unchanged5mm guard: '+str((slot,tick,errors)))
            guides.append(dict(slot=slot,frame=tick,support_sides=list(support),source_ankle_error_m=errors))
            if tick in (0,row['duration']):
                error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in baseline.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Dash source exact owned stance endpoint differs')
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None
        for c in curves(action):
            for k in c.keyframe_points:k.interpolation='LINEAR'
        for name,frame in markers().items():action.pose_markers.new(name).frame=frame
        body,entry=export_action(profile,rig,action);data=native_clip(body,root_script);entry['markers']=markers();entry['body_only_sha256']=__import__('hashlib').sha256(body).hexdigest();entry['native_payload_sha256']=__import__('hashlib').sha256(data).hexdigest();entry['native_layout']='TransN1,descriptor4..28; unused29 absent';reports[slot]=entry;(folder/'body-animation.bin').write_bytes(body);(folder/'animations'/f'{slot}.bin').write_bytes(data)
    for n,value in visibility.items():bpy.data.objects[n].hide_viewport=value
    rig.animation_data.action=None;apply_pose(rig,baseline)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Accepted source asset/rig/Action changed')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Accepted native clip changed: '+slot)
    rig.animation_data.action=None;apply_pose(rig,baseline);scene.frame_start=0;scene.frame_end=40;scene.render.fps=60;scene.frame_set(0)
    scene['scorpion_dash_study']='Original finite close forearm/palm; MK4 manual p15 identity only. Actual inherited40tick TransN/raw physics preserved separately; carrier/world omitted from actor pose, never baked twice.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target))
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in package_hashes.items()):raise ValueError('Canonical package changed')
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Saved/reloaded original source changed')
    for kind,names in old_ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved original unused datablocks lost: '+kind)
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved old native clip changed: '+slot)
    body,unused=export_action(profile,rig,bpy.data.actions['SCORPION_DASH_ATTACK'])
    if body!=(folder/'body-animation.bin').read_bytes()or native_clip(body,root_script)!=(folder/'animations/DASH_ATTACK.bin').read_bytes():raise ValueError('Saved dash source/native differs')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=source_hash,canonical_package_sha256=package_hashes,preserved_assets=before,preserved_actions=old,
        old_native_clips_exact=old_native,animation_reports=reports,actual_source_support_guides=guides,source_scene_unchanged=True,saved_reloaded_original_source_exact=True,original_datablock_ids=old_ids,retained_zero_user_ids=retained,
        uninstalled=True,original_smash_acting=True,dash_tuning=DASH,default_actor_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0],native_action_flags=FLAGS,
        native_root_reference=reference['original_native_dash'],body_ordinary26_then_native26_reordered=True,actual_native_joint_order=[1,*range(4,29)],unused_descriptor29_omitted_only_in_new_dash=True,
        original_native_callbacks_and_physics_preserved=True,root_motion_baked_into_body=False,source_preview_omits_native_world_carrier=True,
        manual=dict(url='https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf',pdf_sha256='9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929',printed_pages=[15],pdf_pages=[9]))
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(old),old_clips=len(old_native),new_clips=list(reports))))


if __name__=='__main__':main()
