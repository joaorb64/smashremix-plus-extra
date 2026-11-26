"""Fresh original smashes/flying attacks/landings on the accepted MK4 actor.

No installation. Preserve all16 old Actions/all15 native clips and the exact
selected source geometry/rig/materials/profile. Native Fall is an explicitly
labeled single angular reference, adapted to the fixed authoring contract.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.combat_data import COMBAT,AERIALS,markers
from scripts.scorpion.combat_pose import CombatPosing,air_pose,pose
from scripts.scorpion.verify_specials import verify
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--air-reference',type=Path,required=True);p.add_argument('--reference-dir',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    folder=a.output_dir.resolve();target=folder/'scorpion-combat.blend'
    if target.exists():raise FileExistsError('Preserve candidate; choose a fresh version')
    manifest=verify(PACKAGE)
    if not manifest.get('own_mk_normals')or len(manifest['animations'])!=15:raise ValueError('Start from the accepted15-clip A group')
    reference=json.loads(a.air_reference.read_text());source=PACKAGE/'scorpion.blend';source_hash=sha(source)
    if reference['profile_sha256']!=sha(PACKAGE/'profile.json')or reference['body_sha256']!=sha(PACKAGE/'character.bin'):raise ValueError('Air reference does not match selected actor/rig')
    package_hashes={str(v.relative_to(PACKAGE)).replace('\\','/'):sha(v)for v in PACKAGE.rglob('*')if v.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();old={v.name:action_fingerprint(v)for v in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];old_native={}
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Input source/native differs: '+slot)
        old_native[slot]=sha(PACKAGE/'animations'/f'{slot}.bin')
    if any('SCORPION_'+slot in bpy.data.actions for slot in COMBAT):raise ValueError('New combat names already exist; do not silently replace an accepted Action')
    rig.animation_data.action=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
    ground=copy_pose(rig);rig.animation_data.action=None;ground_posing=CombatPosing(rig,ground,profile)
    airborne=air_pose(rig,profile,reference);air_posing=CombatPosing(rig,airborne,profile);reports={};guides=[]
    visibility={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for n in visibility:bpy.data.objects[n].hide_viewport=True
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,row in COMBAT.items():
        posing=air_posing if slot in AERIALS else ground_posing;base=airborne if slot in AERIALS else ground
        action=bpy.data.actions.new('SCORPION_'+slot);action.use_fake_user=True;previous={}
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);pose(posing,slot,tick)
            if slot.startswith('LANDING_'):support='LR'
            elif slot=='FSMASH'and tick not in (0,row['duration']):support='L'
            elif slot=='DSMASH'and 8<tick<20:support='L'
            elif slot=='DSMASH'and 20<tick<row['duration']:support='R'
            else:support='LR'if slot not in AERIALS else ''
            errors={s:(rig.pose.bones['foot.'+s].head-posing.feet[s]).length for s in support}
            if errors and max(errors.values())>.005:raise ValueError('Combat support ankle exceeds unchanged5mm guard: '+str((slot,tick,errors)))
            guides.append(dict(slot=slot,frame=tick,support_sides=list(support),source_ankle_error_m=errors))
            endpoints=(tick==row['duration']or tick==0 and not slot.startswith('LANDING_'))
            if endpoints:
                error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in base.items()for r in range(4)for c in range(4))
                if error>2e-5:raise ValueError('Combat exact stance/air endpoint differs: '+str((slot,tick,error)))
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
    for n,value in visibility.items():bpy.data.objects[n].hide_viewport=value
    rig.animation_data.action=None;apply_pose(rig,ground)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('An accepted source asset/rig/Action changed')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('An accepted native clip changed: '+slot)
    rig.animation_data.action=None;apply_pose(rig,ground);scene.frame_start=0;scene.frame_end=max(r['duration']for r in COMBAT.values());scene.render.fps=60;scene.frame_set(0)
    scene['scorpion_combat_study']='Original power roundhouse/uppercut/sweeps and flying punches/kicks; finite owned landings. Publisher manualp14/16/17 identity, no imported MK4 animation.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target))
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in package_hashes.items()):raise ValueError('Canonical source/package changed')
    equivalence=None
    if a.reference_dir:
        previous_dir=a.reference_dir.resolve();previous_report=json.loads((previous_dir/'authoring.json').read_text());previous_source=Path(previous_report['candidate'])
        if sha(previous_source)!=previous_report['candidate_sha256']:raise ValueError('Previous candidate changed')
        unchanged=[s for s in COMBAT if s!='UAIR'];fingerprints={s:action_fingerprint(bpy.data.actions['SCORPION_'+s])for s in unchanged}
        if any((folder/'animations'/f'{s}.bin').read_bytes()!=(previous_dir/'animations'/f'{s}.bin').read_bytes()for s in unchanged):raise ValueError('UAIR-only correction changed another native clip')
        bpy.ops.wm.open_mainfile(filepath=str(previous_source),load_ui=False)
        if any(action_fingerprint(bpy.data.actions['SCORPION_'+s])!=h for s,h in fingerprints.items()):raise ValueError('UAIR-only correction changed another source Action')
        equivalence=dict(previous_candidate_sha256=previous_report['candidate_sha256'],twelve_other_new_action_curves_and_native_bytes_exact=True,only_new_action_changed='UAIR')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=source_hash,canonical_package_sha256=package_hashes,preserved_assets=before,preserved_actions=old,
        old_native_clips_exact=old_native,animation_reports=reports,actual_source_support_guides=guides,combat_tuning=COMBAT,
        default_actor_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0],air_reference=reference,
        air_reference_adaptation='One actual inherited ordinary-Fall angular pose. Preserve immutable root/item helpers and fixed local link translations; carry root offset via permitted pelvis translation. No resource/profile/physics change.',
        source_scene_unchanged=True,uninstalled=True,original_smash_acting=True,reference_equivalence=equivalence,manual=dict(url='https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf',
            pdf_sha256='9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929',printed_pages=[14,16,17],pdf_pages=[8,9,10]))
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(old),old_clips=len(old_native),new_clips=list(reports))))


if __name__=='__main__':main()
