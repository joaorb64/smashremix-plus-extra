"""Bake weapon-specific startup, recoil spacing and recovery from authored aim.

One-time authoring: write a fresh candidate, preserving the original firing
Actions under CADENCE_ORIGINAL names and every unrelated authored asset.
The saved Actions and weapons.json must agree before normal package export.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.create_melee_actions import apply, sample
from scripts.boris.firing import GUN_KEYS, declared_schedule, slots
from scripts.boris.source_snapshot import compare, snapshot
from scripts.boris.weapons import load_weapons
from scripts.humanoid.profile import load_profile


def source_frame(frame,schedule,original):
    shots = [schedule[n] for n in schedule if n.startswith('SHOT_')]
    source_shots = [original[f'SHOT_{i+1}'] for i in range(len(shots))]
    if frame > shots[-1]:
        # All accepted shot contact poses agree. Single shots enter the final
        # recoil/recovery directly, with no phantom intermediate firing poses.
        anchors = [(shots[-1],original['SHOT_3']),
                   (schedule['DURATION'],original['DURATION'])]
    else:
        anchors = [(0,0),(schedule['GUN_SHOW'],original['GUN_SHOW']),*zip(shots,source_shots)]
    for (a,x),(b,y) in zip(anchors,anchors[1:]):
        if a <= frame <= b:
            return x+(y-x)*(frame-a)/(b-a)
    return float(anchors[-1][1])


def bake(rig,profile,name,poses,schedule,weapon_key):
    if bpy.data.actions.get(name):
        raise ValueError('Firing Action already exists: '+name)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action['boris_weapon_cadence'] = weapon_key
    action['authoring_note'] = ('Weapon-owned firing: startup, shot recoil and recovery '
                               'match weapons.json. Edit saved Actions and cadence together.')
    rig.animation_data.action = action
    previous = {}
    for frame,pose in enumerate(poses):
        bpy.context.scene.frame_set(frame)
        apply(rig,pose)
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:
                continue
            bone = rig.pose.bones[joint['name']]
            bone.rotation_euler = (bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                                  if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            previous[bone.name] = bone.rotation_euler.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    for marker,tick in schedule.items():
        if marker != 'DURATION':
            action.pose_markers.new(marker).frame = tick
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == source:
        raise FileExistsError('Write a fresh candidate, never overwrite the input')
    before = snapshot()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    profile,rig = load_profile(),bpy.data.objects['HumanoidRig']
    saved_action = rig.animation_data.action
    saved_frame = (bpy.context.scene.frame_current,bpy.context.scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    originals = {}
    schedules = {}
    try:
        for side in ('GROUND','AIR'):
            old_name = 'BORIS_NSP_'+side
            original = bpy.data.actions[old_name]
            if original.get('boris_weapon_cadence'):
                raise ValueError('Cadence authoring has already been applied')
            original.name = old_name+'_CADENCE_ORIGINAL'
            original.use_fake_user = True
            markers = {m.name:m.frame for m in original.pose_markers}
            markers['DURATION'] = int(original.frame_range[1])
            # The phase splice is only valid when all contact poses agree.
            contact = [sample(rig,original,markers[n]) for n in ('SHOT_1','SHOT_2','SHOT_3')]
            assert all(max(abs(pose[n][r][c]-contact[0][n][r][c])
                           for n in pose for r in range(4) for c in range(4)) < 2e-5
                       for pose in contact[1:]),'Different source contacts require explicit recovery authoring'
            originals[side] = (original,markers)
        for weapon in load_weapons():
            if weapon['key'] not in GUN_KEYS:
                continue
            schedule = declared_schedule(weapon)
            for side,slot in zip(('GROUND','AIR'),slots(weapon['key'])):
                original,markers = originals[side]
                poses = [sample(rig,original,source_frame(f,schedule,markers))
                         for f in range(schedule['DURATION']+1)]
                bake(rig,profile,'BORIS_'+slot,poses,schedule,weapon['key'])
                schedules[slot] = schedule
    finally:
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_action.slots[0]
        bpy.context.scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    after = snapshot()
    preserved = json.loads(json.dumps(before))
    for side in ('GROUND','AIR'):
        name = 'BORIS_NSP_'+side
        expected = preserved['actions'].pop(name)
        assert after['actions'][name+'_CADENCE_ORIGINAL'] == expected
    compare(preserved,after)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source=str(source),source_sha256=source_hash,candidate=str(args.output.resolve()),
                  schedules=schedules,preserved=preserved)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(candidate=str(args.output),actions=len(schedules),preserved=True)))


if __name__ == '__main__':
    main()
