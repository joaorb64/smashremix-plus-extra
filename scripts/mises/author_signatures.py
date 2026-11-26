"""Add original fictional book strike/hop Actions to a fresh Mises source copy."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.mises.pose import Posing,copy_pose,apply_pose,blend
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

CONTRACTS={
    'NSP_GROUND':(36,False,{'HIT_1_ON':12,'HIT_1_OFF':16}),
    'NSP_AIR':(36,False,{'HIT_1_ON':12,'HIT_1_OFF':16}),
    'USP_GROUND':(38,False,{'LAUNCH':6}),'USP_AIR':(38,False,{'LAUNCH':6}),
    'FALL_SPECIAL':(40,True,{}),'LANDING_SPECIAL':(18,False,{})}


def smooth(x):return x*x*(3-2*x)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--inventory',type=Path,default=ROOT/'artifacts/mises/signatures-20261126/source/inventory.json')
    p.add_argument('--reference-dir',type=Path,help='Prove an NSP_AIR-legs-only refinement against a saved prior candidate')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();folder.mkdir(parents=True,exist_ok=True);target=folder/'mises-signatures.blend'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    if target.exists():raise ValueError('Write a fresh candidate; preserve prior source')
    inventory=json.loads(a.inventory.read_text());source=PACKAGE/'mises.blend'
    if sha(source)!=inventory['source_sha256']:raise ValueError('Source differs from reviewed corrected inventory')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();actions={v.name:action_fingerprint(v) for v in bpy.data.actions}
    if before!=inventory['scene_fingerprint'] or any(actions[n]!=v['hash'] for n,v in inventory['actions'].items()):raise ValueError('Reviewed source assets/Actions differ')
    rig.animation_data.action=bpy.data.actions['MISES_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0);idle=copy_pose(rig);posing=Posing(rig,idle)
    fall=posing.pose(left=(.19,-.17,1.35),right=(-.25,-.01,1.20),air=.09,lean=.015,head=.025)
    fall_breath=posing.pose(left=(.19,-.175,1.355),right=(-.25,-.01,1.205),air=.095,lean=.022,head=.030)
    keys={
        'FALL_SPECIAL':{0:fall,20:fall_breath,40:fall},
        'LANDING_SPECIAL':{0:posing.pose(crouch=.12,lean=.10,head=.04,left=(.21,-.13,1.20),right=(-.24,-.04,1.13)),
                           8:posing.pose(crouch=.045,lean=.035,left=(.32,.015,1.02)),18:idle}}
    for suffix,air in (('GROUND',0.),('AIR',.08)):
        crouch=.055 if not air else 0.
        contact=(.27,-.46,1.16) if not air else (.27,-.41,1.19)
        keys['NSP_'+suffix]={0:idle,
            6:posing.pose(crouch=crouch,lean=-.025,left=(.40,.005,1.16),right=(-.27,-.10,1.15),book_yaw=.20),
            12:posing.pose(crouch=crouch,lean=.055,left=contact,right=(-.27,-.12,1.20),yaw=-.035),
            16:posing.pose(crouch=crouch*.8,lean=.035,left=(contact[0],contact[1]-.02,contact[2]-.015),right=(-.28,-.08,1.15)),
            24:posing.pose(crouch=crouch*.4,left=(.36,-.08,1.12)),36:idle}
        keys['USP_'+suffix]={0:idle,
            4:posing.pose(crouch=.075 if not air else 0.,lean=.045,left=(.03,-.24,1.35),right=(-.05,-.25,1.35),air=air),
            6:posing.pose(left=(.09,-.12,1.75),right=(-.16,-.10,1.35),air=.09,head=-.035),
            12:posing.pose(left=(.10,-.07,2.00),right=(-.25,.02,1.24),air=.15,lean=-.025,head=-.06,book_yaw=-.08),
            22:posing.pose(left=(.12,-.17,1.57),right=(-.22,-.02,1.24),air=.13,head=-.02),
            30:fall,38:fall}
    # Avoid mesh evaluation during every analytic source pose update/bake.
    visibility={o:(o.hide_get(),o.hide_viewport) for o in scene.objects if o.type=='MESH'}
    reports={};bindings={'IDLE':dict(action='MISES_IDLE',loop=True)}
    try:
        for obj in visibility:obj.hide_set(True);obj.hide_viewport=True
        for slot,(duration,loop,markers) in CONTRACTS.items():
            action=bpy.data.actions.new('MISES_'+slot);action.use_fake_user=True;action['mises_original_game_design']=True;action['historical_move_claim']=False
            for name,frame in markers.items():action.pose_markers.new(name).frame=frame
            previous={};ordered=sorted(keys[slot])
            for frame in range(duration+1):
                low=max(k for k in ordered if k<=frame);high=min(k for k in ordered if k>=frame);weight=0 if low==high else smooth((frame-low)/(high-low))
                rig.animation_data.action=None;scene.frame_set(frame);apply_pose(rig,blend(keys[slot][low],keys[slot][high],weight))
                ground=slot in ('NSP_GROUND','NSP_AIR','LANDING_SPECIAL') or slot=='USP_GROUND' and frame<markers['LAUNCH']
                original_join=(slot in ('NSP_GROUND','NSP_AIR','USP_GROUND') and frame==0 or slot in ('NSP_GROUND','NSP_AIR','LANDING_SPECIAL') and frame==duration)
                if ground and not original_join:posing.plant_feet()
                rig.animation_data.action=action
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:continue
                    bone=rig.pose.bones[joint['name']]
                    angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                    bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=frame,group=bone.name)
                rig.animation_data.action=None
            for c in curves(action):
                for key in c.keyframe_points:key.interpolation='LINEAR'
            binary,report=export_action(profile,rig,action,loop=loop);report['markers']=markers;reports[slot]=report
            path=folder/'animations'/f'{slot}.bin';path.parent.mkdir(exist_ok=True);path.write_bytes(binary);bindings[slot]=dict(action=action.name,loop=loop)
    finally:
        for obj,(hidden,viewport) in visibility.items():obj.hide_set(hidden);obj.hide_viewport=viewport
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in actions.items()):raise ValueError('Motion authoring changed original body/book/rig/idle')
    rig.animation_data.action=bpy.data.actions['MISES_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_start=0;scene.frame_end=60;scene.frame_set(0)
    scene['mises_original_game_design']='Physical held-book strike and finite upward hop; fictional game mechanics, no historical quote/voice claim'
    scene['custom_moves']='Original physical book Neutral B and finite upward hop; other combat remains native compatibility behavior'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target))
    for name,value in inventory['preserve_files'].items():
        if sha(PACKAGE/name)!=value:raise ValueError('Canonical source/export changed during authoring')
    (folder/'animation_sources.json').write_text(json.dumps(bindings,indent=2)+'\n')
    new_fingerprints={slot:action_fingerprint(bpy.data.actions['MISES_'+slot]) for slot in reports}
    def selection_state():
        scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
        return dict(frame=scene.frame_current,start=scene.frame_start,end=scene.frame_end,fps=scene.render.fps,fps_base=scene.render.fps_base,
            active_action=rig.animation_data.action.name if rig.animation_data.action else None,camera=scene.camera.name if scene.camera else None,
            objects={o.name:(o.hide_render,o.hide_viewport,o.hide_get(),[tuple(r) for r in o.matrix_world]) for o in scene.objects})
    new_state=selection_state();equivalence=None
    if a.reference_dir:
        from scripts.blitz_humanoid.animation import decode_tracks
        reference=a.reference_dir.resolve();old=json.loads((reference/'authoring.json').read_text());old_source=Path(old['candidate'])
        if sha(old_source)!=old['candidate_sha256']:raise ValueError('Reference source changed')
        bpy.ops.wm.open_mainfile(filepath=str(old_source),load_ui=False)
        unchanged=[slot for slot in reports if slot!='NSP_AIR']
        for slot in unchanged:
            if new_fingerprints[slot]!=action_fingerprint(bpy.data.actions['MISES_'+slot]):raise ValueError('Unrelated source curves changed: '+slot)
            if (folder/'animations'/f'{slot}.bin').read_bytes()!=(reference/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Unrelated native clip changed: '+slot)
        if before!=scene_fingerprint() or new_state!=selection_state():raise ValueError('Reference assets or camera-selection state changed')
        old_tracks=decode_tracks((reference/'animations/NSP_AIR.bin').read_bytes(),26);new_tracks=decode_tracks((folder/'animations/NSP_AIR.bin').read_bytes(),26)
        allowed={16,17,19,21,22,24}
        for joint in range(26):
            if joint not in allowed and any(old_tracks[joint].sample(f)!=new_tracks[joint].sample(f) for f in range(37)):
                raise ValueError('NSP_AIR refinement changed an unrelated native joint')
        contact_manifest=reference/'source-review/preview.json'
        equivalence=dict(reference_candidate_sha256=old['candidate_sha256'],reference_native_and_source_actions_exact=unchanged,
            original_assets_idle_camera_selection_state_exact=True,changed_nsp_air_joints_only=sorted(allowed),
            renderer_sha256=sha(ROOT/'scripts/mises/render_signatures.py'),
            preserved_ground_contact_manifest_sha256=sha(contact_manifest) if contact_manifest.exists() else None,
            reference_contact_images_rejected_for_camera_crop=True,reference_contact_images_reused=False)
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=inventory['source_sha256'],profile_sha256=inventory['profile_sha256'],
        preserved_assets=before,preserved_actions=actions,all_original_geometry_rig_book_idle_preserved=True,
        animation_reports=reports,actual_book=inventory['actual_book'],source_canonical_unchanged=True,
        new_action_fingerprints=new_fingerprints,reference_equivalence=equivalence,
        original_fictional_design=True,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),clips=list(reports),assets_preserved=True)))


if __name__=='__main__':main()
