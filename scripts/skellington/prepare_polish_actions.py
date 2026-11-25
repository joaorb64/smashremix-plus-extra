"""Prepare supported, editable polish Actions without replacing accepted motion.

One-time authoring: write a fresh candidate and review before installing it as
the canonical source. Routine exports/builds only read the saved Actions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import ANIMATION_SLOTS, load_bindings
from scripts.skellington_humanoid.export_animation import export_action, _curves
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington.create_actions import (Choreography, apply_pose,
    blend_pose, copy_pose, smooth)
from scripts.skellington.import_animation_return import (action_fingerprint,
    asset_fingerprints)
from scripts.skellington.create_scare_head import fingerprint_materials

# Defensive durations are the donor's existing clip lengths; native status
# physics, intangibility and event timing are not edited by this authoring tool.
POLISH = {
    'FALL_SPECIAL': (40, {}, 'Post-Up-B airborne pose: loose limbs; close the loop.'),
    'LANDING_SPECIAL': (24, {}, 'Post-Up-B landing: compress, settle, return to standing.'),
    'ENTRY': (60, {'APPEAR': 0}, 'Visible at frame 0; theatrical arrival/bow; head stays attached.'),
    'CSS': (120, {}, 'Character-select standing gesture; head stays attached; close the loop.'),
    'VICTORY': (120, {}, 'One complete theatrical victory ending in a held standing pose.'),
    'CLAP': (48, {}, 'Restrained losing/results clap; close the loop.'),
    'CROUCH': (8, {}, 'Enter the crouch at native timing.'),
    'CROUCH_IDLE': (160, {}, 'Small crouched breathing motion; close the loop.'),
    'CROUCH_END': (10, {}, 'Return from crouch at native timing.'),
    'SHIELD_ON': (4, {}, 'Raise long arms defensively at native timing.'),
    'SHIELD': (40, {}, 'Defensive hold reference; close the loop.'),
    'SHIELD_OFF': (12, {}, 'Lower arms from guard at native timing.'),
    'SHIELD_STUN': (8, {}, 'Small guard-impact recoil reference.'),
    'ROLL_F': (42, {}, 'Forward somersault body motion; native TransN owns travel.'),
    'ROLL_B': (42, {}, 'Backward somersault body motion; native TransN owns travel.'),
}


def sample(rig, name, frame):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    action = bpy.data.actions['SKELLINGTON_' + name]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    return copy_pose(rig)


def gesture(rig, base, *, lean=0, head=0, right=None, left=None):
    rig.animation_data.action = None
    apply_pose(rig, base)
    rig.pose.bones['spine'].rotation_euler.x += lean
    rig.pose.bones['head'].rotation_euler.z += head
    bpy.context.view_layer.update()
    # The existing analytic FK posing helper bakes rotations on the native rig.
    # Creating it temporarily resets the pose, so preserve/reapply our base.
    pose = copy_pose(rig)
    choreo = Choreography(rig)
    apply_pose(rig, pose)
    if right is not None:
        choreo.arm('R', right, fingers=(0, -.2, -1))
    if left is not None:
        choreo.arm('L', left, fingers=(0, -.2, -1))
    return copy_pose(rig)


def keys_for(rig, idle, fall, land):
    present = gesture(rig, idle, head=-.08, right=(-.60, -.28, 1.38),
                      left=(.27, .05, 1.16))
    present_soft = gesture(rig, idle, lean=.025, head=-.02,
                           right=(-.57, -.25, 1.34), left=(.27, .05, 1.16))
    bow = gesture(rig, idle, lean=.42, head=-.12,
                  right=(-.10, -.34, 1.26), left=(.44, .10, 1.03))
    bow_deep = gesture(rig, idle, lean=.58, head=-.12,
                       right=(-.10, -.36, 1.16), left=(.44, .10, 1.03))
    fall_a = gesture(rig, fall, lean=-.02, head=-.04,
                     right=(-.46, -.03, 1.40), left=(.46, -.09, 1.37))
    fall_b = gesture(rig, fall, lean=.025, head=.04,
                     right=(-.42, -.06, 1.34), left=(.49, -.04, 1.43))
    clap_open = gesture(rig, idle, head=.02,
                        right=(-.25, -.33, 1.43), left=(.25, -.33, 1.43))
    clap_closed = gesture(rig, idle, head=-.02,
                          right=(-.065, -.38, 1.43), left=(.065, -.38, 1.43))
    rig.animation_data.action = None
    choreo = Choreography(rig)
    choreo.stance(crouch=.30, lean=.32)
    choreo.arm('R', (-.33, -.36, .98))
    choreo.arm('L', (.33, -.30, 1.02))
    crouch = copy_pose(rig)
    crouch_breath = gesture(rig, crouch, lean=.012, head=.025)
    choreo.stance(crouch=.10, lean=.13)
    choreo.arm('R', (-.17, -.36, 1.55))
    choreo.arm('L', (.17, -.36, 1.55))
    shield = copy_pose(rig)
    shield_breath = gesture(rig, shield, lean=.012, head=.025)
    shield_hit = gesture(rig, shield, lean=-.09, head=.06,
                         right=(-.24, -.32, 1.57), left=(.24, -.32, 1.57))
    choreo.stance(crouch=.35, lean=.85)
    choreo.arm('R', (-.16, -.30, 1.02))
    choreo.arm('L', (.16, -.30, 1.02))
    tuck = copy_pose(rig)

    def rolled(fraction, direction):
        apply_pose(rig, tuck)
        bone = rig.pose.bones['pelvis']
        matrix = bone.matrix.copy()
        bone.matrix = (Matrix.Translation(matrix.translation) @
                       Matrix.Rotation(direction * fraction * math.tau, 4, 'X') @
                       matrix.to_quaternion().to_matrix().to_4x4())
        bpy.context.view_layer.update()
        return copy_pose(rig)

    rolls = {slot:{0:idle, 5:tuck, 13:rolled(.25, direction),
                   21:rolled(.50, direction), 29:rolled(.75, direction),
                   37:tuck, 42:idle}
             for slot,direction in [('ROLL_F', -1), ('ROLL_B', 1)]}
    return {
        'FALL_SPECIAL': {0: fall_a, 10: fall_b, 20: fall_a, 30: fall_b, 40: fall_a},
        'LANDING_SPECIAL': {0: land, 5: land, 14: blend_pose(land, idle, .75), 24: idle},
        'ENTRY': {0: present, 10: present, 26: bow_deep, 35: bow,
                  50: idle, 60: idle},
        'CSS': {0: present, 30: present_soft, 60: present,
                90: present_soft, 120: present},
        'VICTORY': {0: idle, 18: present, 36: present, 59: bow_deep,
                    74: bow, 98: present, 120: present},
        'CLAP': {0: clap_open, 10: clap_closed, 20: clap_open,
                 28: clap_open, 38: clap_closed, 48: clap_open},
        'CROUCH': {0:idle, 8:crouch},
        'CROUCH_IDLE': {0:crouch, 40:crouch_breath, 80:crouch,
                        120:crouch_breath, 160:crouch},
        'CROUCH_END': {0:crouch, 10:idle},
        'SHIELD_ON': {0:idle, 4:shield},
        'SHIELD': {0:shield, 10:shield_breath, 20:shield,
                   30:shield_breath, 40:shield},
        'SHIELD_OFF': {0:shield, 12:idle},
        'SHIELD_STUN': {0:shield, 3:shield_hit, 8:shield},
        **rolls,
    }


def bake(rig, profile, slot, keys, duration, markers, note):
    name = 'SKELLINGTON_' + slot
    if name in bpy.data.actions:
        raise ValueError('Refuse to replace an existing Action: ' + name)
    rig.animation_data.action = None
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action['skellington_slot'] = slot
    action['authoring_note'] = note
    action['polish_starter'] = True
    rig.animation_data.action = action
    ordered, previous = sorted(keys), {}
    for frame in range(duration + 1):
        a, b = max(k for k in ordered if k <= frame), min(k for k in ordered if k >= frame)
        t = 0 if a == b else smooth((frame-a)/(b-a))
        bpy.context.scene.frame_set(frame)
        apply_pose(rig, blend_pose(keys[a], keys[b], t))
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:
                continue
            bone = rig.pose.bones[joint['name']]
            angles = (bone.matrix_basis.to_euler('XYZ', previous[bone.name])
                      if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            bone.rotation_euler = angles
            previous[bone.name] = angles.copy()
            bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location', frame=frame, group=bone.name)
    for curve in _curves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    for name, frame in markers.items():
        action.pose_markers.new(name).frame = frame
    binding = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')[slot]
    timing = {field:binding[field] for field in ('start', 'end', 'duration_ticks') if field in binding}
    _, exported = export_action(profile, rig, action, loop=ANIMATION_SLOTS[slot], **timing)
    return dict(action=action.name, duration=duration, loop=ANIMATION_SLOTS[slot],
                markers=markers, brief=note, export=exported)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source, output = Path(bpy.data.filepath).resolve(), args.output.resolve()
    if output == source or output.exists():
        raise FileExistsError('Write a fresh candidate and preserve the source')
    before_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    before_actions = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    before_assets, before_materials = asset_fingerprints(), fingerprint_materials()
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    rig.animation_data_create()
    visibility = {obj: (obj.hide_get(), obj.hide_viewport)
                  for obj in bpy.context.scene.objects if obj.type == 'MESH'}
    try:
        for obj in visibility:
            obj.hide_set(True)
            obj.hide_viewport = True
        idle = sample(rig, 'IDLE', 0)
        fall = sample(rig, 'FALL', 8)
        land = sample(rig, 'LANDING', 0)
        keys = keys_for(rig, idle, fall, land)
        reports = {slot:bake(rig, profile, slot, keys[slot], duration, markers, note)
                   for slot,(duration,markers,note) in POLISH.items()}
    finally:
        for obj,(hidden,viewport) in visibility.items():
            obj.hide_set(hidden)
            obj.hide_viewport = viewport
    after_actions = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    assert all(after_actions[name] == value for name,value in before_actions.items())
    assert before_assets == asset_fingerprints()
    assert before_materials == fingerprint_materials()
    rig.animation_data.action = bpy.data.actions['SKELLINGTON_IDLE']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 160
    bpy.context.scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_sha
    report = dict(source_sha256=before_sha,
                  output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                  preserved_action_count=len(before_actions),
                  before_action_hashes=before_actions, after_action_hashes=after_actions,
                  assets_unchanged=True, before_assets=before_assets,
                  before_materials=before_materials, actions=reports)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(preserved_actions=len(before_actions), added_actions=len(reports),
                         assets_unchanged=True, output=str(output))))


if __name__ == '__main__':
    main()
