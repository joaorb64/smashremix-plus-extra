"""Fresh saved original punch/roundhouse/uppercut/sweep Actions; no installation.

Midway MK4 PS1 manual p14/p16 gives the basic move direction. These are newly
authored native26 FK/IK poses and reversible Smash timing, not a game rip.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.pose import Posing,copy_pose,apply_pose
from scripts.scorpion.attack_pose import solve_chain,arm
from scripts.scorpion.attack_data import ATTACKS,markers
from scripts.scorpion.verify_specials import verify
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def scalar(tick,keys):
    low=max(t for t,v in keys if t<=tick);high=min(t for t,v in keys if t>=tick)
    a=next(v for t,v in keys if t==low);b=next(v for t,v in keys if t==high)
    t=0. if low==high else (tick-low)/(high-low);t=t*t*(3-2*t)
    return a+(b-a)*t


def pose(posing,slot,tick):
    rig=posing.rig;row=ATTACKS[slot];on=row['on'];last=row['off']-1;duration=row['duration'];recover=row.get('combo',duration);wind=max(1,on-3)
    w=scalar(tick,[(0,0),(wind,1),(last,1),(recover,0),(duration,0)])
    if w<1e-10:apply_pose(rig,posing.idle);return
    hit=scalar(tick,[(0,0),(wind,0),(on,1),(last,1),(recover,0),(duration,0)])
    is_kick=row['limb'].startswith('foot.')
    crouch=(.24 if slot=='DTILT' else .14*(1-.65*hit) if slot=='UTILT' else .035 if is_kick else .02)*w
    yaw=scalar(tick,[(0,0),(wind,-.28),(on,.10),(last,.60),(recover,0),(duration,0)]) if is_kick else (.10 if slot=='JAB_1' else -.12)*w
    if slot=='UTILT':yaw=.08*w
    lean=(.045 if slot!='UTILT' else -.06)*hit
    apply_pose(rig,posing.pose(crouch=crouch,lean=lean))
    pelvis=rig.pose.bones['pelvis'];origin=pelvis.head.copy()
    pelvis.matrix=Matrix.Translation(origin)@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation(-origin)@pelvis.matrix
    bpy.context.view_layer.update()
    # Guard hand targets turn with the body. The striking hand crosses forward
    # in model space; real source hands are retained, never enlarged/replaced.
    for side in 'LR':
        sign=1 if side=='L' else -1
        guard=Vector((sign*.25,-.12,1.36-crouch))
        guard=origin+Matrix.Rotation(yaw,3,'Z')@(guard-origin)
        target=guard
        if row['limb']=='hand.'+side:
            if slot=='UTILT':gather=Vector((-.20,-.10,1.12-crouch));contact=Vector((-.16,-.30,1.91))
            else:gather=Vector((sign*.25,.015,1.35-crouch));contact=Vector((sign*.19,-.53 if side=='L' else -.57,1.43 if side=='L' else 1.45))
            target=posing.hand_start[side].copy()
            target=target.lerp(gather,w).lerp(contact,hit)
        else:
            target=posing.hand_start[side].lerp(guard,w)
        arm(posing,side,target)
    for side in 'LR':
        target=posing.feet[side].copy();rotation=posing.foot_rot[side].copy()
        if is_kick and side=='R':
            swing=scalar(tick,[(0,0),(wind,-1),(on,-.20),(last,1),(recover,0),(duration,0)])
            if slot=='DTILT':
                chamber=Vector((-.30,-.15,max(.18,posing.sweep_ankle_height+.03)))
                contact=Vector((-.03+.19*swing,-.62,posing.sweep_ankle_height))
            else:chamber=Vector((-.42,-.12,.70));contact=Vector((-.02+.15*swing,-.78,row['height']))
            target=target.lerp(chamber,w).lerp(contact,hit)
            rotation=Matrix.Rotation(yaw+.25*hit,4,'Z').to_quaternion()@rotation
        elif is_kick:
            # In-place support-foot pivot rotates about vertical; exact ankle
            # and sole height are checked again from saved and packed clouds.
            rotation=Matrix.Rotation(.22*yaw,4,'Z').to_quaternion()@rotation
        solve_chain(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(0,-1,.04))
        foot=rig.pose.bones['foot.'+side];foot.matrix=Matrix.LocRotScale(foot.head,rotation,(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1)
    bpy.context.view_layer.update()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--reference-dir',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    folder=a.output_dir.resolve();target=folder/'scorpion-attacks.blend'
    if target.exists():raise FileExistsError('Preserve candidate; use a fresh version')
    verify(PACKAGE);source=PACKAGE/'scorpion.blend';source_hash=sha(source)
    package_hashes={str(v.relative_to(PACKAGE)).replace('\\','/'):sha(v) for v in PACKAGE.rglob('*') if v.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();old={v.name:action_fingerprint(v) for v in bpy.data.actions};old_native={}
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Input source/native differs: '+slot)
        old_native[slot]=sha(PACKAGE/'animations'/f'{slot}.bin')
    rig.animation_data.action=bpy.data.actions[bindings['NSP_GROUND']['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
    idle=copy_pose(rig);rig.animation_data.action=None;posing=Posing(rig,idle)
    posing.hand_start={s:rig.pose.bones['hand.'+s].head.copy() for s in 'LR'}
    # The selected saved stance has a pitched boot and ankle at0.124m, not
    # the profile's bare bind ankle0.057m. A global-vertical yaw preserves the
    # actual boot's heel/toe drop, so carry that saved ankle height plus10mm.
    posing.sweep_ankle_height=posing.feet['R'].z+.010;reports={};guides=[]
    visibility={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for n in visibility:bpy.data.objects[n].hide_viewport=True
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,row in ATTACKS.items():
        action=bpy.data.actions.new('SCORPION_'+slot);action.use_fake_user=True;previous={}
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);pose(posing,slot,tick)
            supports='L' if row['limb']=='foot.R' and tick not in (0,row['duration']) else 'LR'
            errors={s:(rig.pose.bones['foot.'+s].head-posing.feet[s]).length for s in supports}
            if max(errors.values())>.005:raise ValueError('Source support ankle drift exceeds existing native2-unit intent: '+str((slot,tick,errors)))
            guides.append(dict(slot=slot,frame=tick,support_sides=list(supports),actual_source_ankle_error_m=errors))
            if tick in (0,row['duration'],row.get('combo',-1)):
                err=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c]) for n,m in idle.items() for r in range(4) for c in range(4))
                if err>2e-5:raise ValueError('Actual source endpoint/jab chain pose differs: '+str((slot,tick,err)))
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name]) if bone.name in previous else bone.matrix_basis.to_euler('XYZ')
                bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None
        for curve in curves(action):
            for k in curve.keyframe_points:k.interpolation='LINEAR'
        for name,frame in markers(slot).items():action.pose_markers.new(name).frame=frame
        data,report=export_action(profile,rig,action);report['markers']=markers(slot);reports[slot]=report;(folder/'animations'/f'{slot}.bin').write_bytes(data)
    for n,state in visibility.items():bpy.data.objects[n].hide_viewport=state
    rig.animation_data.action=None;apply_pose(rig,idle)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Original source body/rig/materials/Actions changed')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Existing special changed after authoring: '+slot)
    rig.animation_data.action=None;apply_pose(rig,idle);scene.frame_start=0;scene.frame_end=max(r['duration'] for r in ATTACKS.values());scene.render.fps=60;scene.frame_set(0)
    scene['scorpion_attack_study']='Original finite two-punch chain, rotating roundhouse angles, crouching uppercut and low sweep; no game animation import.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target))
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in package_hashes.items()):raise ValueError('Canonical package changed during authoring')
    equivalence=None
    if a.reference_dir:
        reference=a.reference_dir.resolve();previous=json.loads((reference/'authoring.json').read_text())
        if sha(Path(previous['candidate']))!=previous['candidate_sha256']:raise ValueError('Previous candidate changed')
        if any((folder/'animations'/f'{s}.bin').read_bytes()!=(reference/'animations'/f'{s}.bin').read_bytes() for s in ATTACKS if s!='DTILT'):raise ValueError('Sweep-only refinement changed another native attack')
        new_curves={s:action_fingerprint(bpy.data.actions['SCORPION_'+s]) for s in ATTACKS if s!='DTILT'}
        bpy.ops.wm.open_mainfile(filepath=str(previous['candidate']),load_ui=False)
        if any(action_fingerprint(bpy.data.actions['SCORPION_'+s])!=h for s,h in new_curves.items()):raise ValueError('Sweep-only refinement changed another source attack')
        equivalence=dict(previous_candidate_sha256=previous['candidate_sha256'],six_other_new_action_curves_and_native_bytes_exact=True,only_new_action_changed='DTILT')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=source_hash,canonical_package_sha256=package_hashes,preserved_assets=before,preserved_actions=old,
        old_native_clips_exact=old_native,animation_reports=reports,actual_source_support_guides=guides,
        default_actor_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0],source_scene_unchanged=True,uninstalled=True,
        original_smash_acting=True,attack_tuning=ATTACKS,reference_equivalence=equivalence,
        sweep_sole_calibration=dict(saved_stance_ankle_height_m=posing.feet['R'].z,contact_ankle_height_m=posing.sweep_ankle_height,
            method='Actual saved boot orientation retained with global-vertical yaw; preserve its heel/toe drop and add10mm clearance, verify decoded whole boot'),
        manual=dict(url='https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf',
            pdf_sha256='9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929',printed_pages=[14,16],pdf_pages=[8,9],names=['High/low punch','Roundhouse','Uppercut','Footsweep']))
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(old),old_native_clips=len(old_native),new_actions=list(reports))))


if __name__=='__main__':main()
