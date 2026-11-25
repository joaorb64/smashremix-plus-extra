"""Author Skellington's four theatrical presentation Actions in memory.

Call ``polish_personality(rig=None, profile=None)`` from a loaded canonical
scene. It writes no files, invokes no render/export/build and preserves every
other Action, the skeleton and all assets. The caller owns saving and review.
"""
from __future__ import annotations

from pathlib import Path
import math
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.export_animation import _curves
from scripts.skellington.create_actions import Choreography, apply_pose, blend_pose, copy_pose, smooth
from scripts.skellington.prepare_polish_actions import sample
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials

CONTRACTS = {'ENTRY': (60, False), 'CSS': (120, True),
             'VICTORY': (120, False), 'CLAP': (48, True)}


def _hand(position, fingers=(0, -.2, -1), palm=None):
    return position, fingers, palm


def _pose(choreo, base, *, waist=0., twist=0., side=0., curl=0.,
          head=(0., 0., 0.), right=None, left=None):
    """A planted, full-waist gesture, with hands defined in upright body space."""
    rig = choreo.rig
    rig.animation_data.action = None
    apply_pose(rig, base)
    feet = {s: rig.pose.bones['foot.'+s].matrix.copy() for s in 'LR'}
    pelvis = rig.pose.bones['pelvis']
    original = pelvis.matrix.copy()
    # A visible waist hinge affects pelvis-owned coat/torso regions too. The
    # slight knee yield leaves enough leg reach to keep both feet stationary.
    position = original.translation + Vector((0, 0, -.025-.14*abs(waist)))
    pelvis.matrix = (Matrix.Translation(position) @ Matrix.Rotation(twist, 4, 'Z') @
                     Matrix.Rotation(waist, 4, 'X') @ Matrix.Rotation(side, 4, 'Y') @
                     original.to_quaternion().to_matrix().to_4x4())
    bpy.context.view_layer.update()
    body_delta = pelvis.matrix @ original.inverted()
    rig.pose.bones['spine'].rotation_euler.x += curl
    rig.pose.bones['neck'].rotation_euler.x -= waist*.18+curl*.25
    for axis, value in enumerate(head):
        rig.pose.bones['head'].rotation_euler[axis] += value
    bpy.context.view_layer.update()
    for s in 'LR':
        choreo.leg(s, feet[s].translation)
        foot = rig.pose.bones['foot.'+s]
        foot.matrix = Matrix.LocRotScale(foot.head, feet[s].to_quaternion(), (1, 1, 1))
        foot.location, foot.scale = (0, 0, 0), (1, 1, 1)
    rotation = body_delta.to_quaternion()
    for s, hand in (('R', right), ('L', left)):
        if hand is None:
            continue
        target, fingers, palm = hand
        choreo.arm(s, body_delta @ Vector(target), rotation @ Vector(fingers),
                   None if palm is None else rotation @ Vector(palm))
    bpy.context.view_layer.update()
    return copy_pose(rig)


def _key_poses(choreo, idle):
    """Pose-to-pose acting: body leads, then skull, wrist and coat settle."""
    right_chest = _hand((-.11, -.24, 1.46), (.25, -.1, -1), (0, 1, .1))
    left_behind = _hand((.40, .14, 1.09), (.15, -.05, -1), (-1, 0, 0))
    left_hip = _hand((.24, .015, 1.17), (0, -.1, -1), (-1, 0, 0))
    invite = _hand((-.63, -.22, 1.47), (-.65, -.1, .6), (0, -1, .1))
    invite_high = _hand((-.70, -.17, 1.65), (-.85, -.1, .40), (0, -1, .15))
    signature = _pose(choreo, idle, waist=-.025, twist=-.055, side=.025,
                      head=(-.015, -.045, -.085), right=invite, left=left_hip)
    gather = _pose(choreo, idle, waist=.10, twist=.035,
                   head=(.05, .025, -.045), right=right_chest, left=left_behind)
    gather_look = _pose(choreo, idle, waist=.07, twist=.025,
                        head=(-.04, -.11, -.07), right=right_chest, left=left_behind)
    unfold = _pose(choreo, idle, waist=-.055, twist=-.10,
                   head=(-.02, -.10, -.065), right=invite, left=left_hip)
    unfold_head = _pose(choreo, idle, waist=-.045, twist=-.10,
                        head=(-.075, -.025, -.035), right=invite, left=left_hip)
    bow_entry = _pose(choreo, idle, waist=.68, twist=.02, curl=.06,
                      head=(-.02, -.025, -.04), right=right_chest, left=left_behind)
    bow_entry_nod = _pose(choreo, idle, waist=.72, twist=.02, curl=.065,
                          head=(.16, -.025, -.025), right=right_chest, left=left_behind)
    rise = _pose(choreo, idle, waist=.20, twist=-.015,
                 head=(.15, -.025, -.045), right=right_chest, left=left_behind)
    rise_head = _pose(choreo, idle, waist=.035, twist=-.025,
                      head=(.035, -.03, -.07), right=right_chest, left=left_hip)
    settle = blend_pose(signature, idle, .65)

    curious = _pose(choreo, idle, waist=-.015, twist=-.045, side=.035,
                    head=(-.02, -.15, -.13), right=invite, left=left_hip)
    wrist_question = _pose(choreo, idle, waist=-.015, twist=-.06, side=.025,
        head=(-.025, -.15, -.10),
        right=_hand((-.62, -.23, 1.54), (-.20, -.10, 1), (0, -.9, .25)), left=left_hip)
    open_question = _pose(choreo, idle, waist=-.065, twist=-.11, side=.02,
                          head=(-.04, -.085, -.10), right=invite_high, left=left_hip)
    pleased = _pose(choreo, idle, waist=-.025, twist=-.055, side=.02,
                    head=(.035, .035, .055), right=invite, left=left_hip)
    pleased_nod = _pose(choreo, idle, waist=.025, twist=-.03,
                        head=(.095, .02, .015), right=invite, left=left_hip)

    grand = _pose(choreo, idle, waist=-.085, twist=.09, side=-.025,
        head=(-.075, -.02, .025),
        right=_hand((-.73, -.13, 1.58), (-.9, -.15, .32), (0, -1, 0)),
        left=_hand((.62, -.10, 1.52), (.8, -.1, .32), (0, -1, 0)))
    grand_look = _pose(choreo, idle, waist=-.075, twist=.09, side=-.025,
        head=(-.12, -.09, -.045),
        right=_hand((-.73, -.13, 1.58), (-.9, -.15, .32), (0, -1, 0)),
        left=_hand((.62, -.10, 1.52), (.8, -.1, .32), (0, -1, 0)))
    flourish_fold = _pose(choreo, idle, waist=-.04, twist=-.075,
        head=(-.025, -.15, -.07),
        right=_hand((-.27, -.34, 1.69), (-.15, -.1, 1), (0, -1, .05)),
        left=_hand((.63, -.08, 1.38), (.65, -.1, -.55), (0, -1, .1)))
    flourish = _pose(choreo, idle, waist=-.065, twist=-.10, side=.03,
        head=(-.055, -.15, -.085),
        right=_hand((-.57, -.25, 1.78), (-.85, -.05, .45), (0, -.55, .8)),
        left=_hand((.64, -.08, 1.36), (.65, -.1, -.55), (0, -1, .1)))
    flourish_audience = _pose(choreo, idle, waist=-.055, twist=-.08, side=.025,
        head=(-.035, .015, -.055),
        right=_hand((-.58, -.24, 1.75), (-.95, -.1, .3), (0, -1, .15)),
        left=_hand((.62, -.07, 1.34), (.60, -.1, -.65), (0, -1, .1)))
    bow_deep = _pose(choreo, idle, waist=.80, twist=.025, curl=.075,
                     head=(.015, -.015, -.035), right=right_chest, left=left_behind)
    bow_deep_nod = _pose(choreo, idle, waist=.82, twist=.025, curl=.075,
                         head=(.17, -.015, -.02), right=right_chest, left=left_behind)
    victorious = _pose(choreo, idle, waist=-.04, twist=-.065, side=.025,
                       head=(-.035, -.025, -.075), right=invite, left=left_hip)

    # Upright fingers and opposing palms give a chest-height clap. Mesh
    # measurements confirm the fingertips finish above the wrists at contact.
    # The contact is brief, followed by wrist recoil and a polite pause.
    def clap(width, height, nod, fingers=(0, 0, 1)):
        return _pose(choreo, idle, waist=.035, twist=.015,
                     head=(nod, .025, .025),
                     right=_hand((-width, -.43, height), fingers, (1, 0, 0)),
                     left=_hand((width, -.43, height), fingers, (-1, 0, 0)))
    clap_open = clap(.19, 1.35, .015)
    clap_prepare = clap(.13, 1.38, .015)
    clap_touch = clap(.012, 1.40, .015)
    clap_recoil = clap(.075, 1.395, .035, (0, -.08, 1))
    clap_acknowledge = clap(.18, 1.35, .10)
    return {
        'ENTRY': {0:gather, 5:gather_look, 14:unfold, 19:unfold_head,
                  23:gather_look, 30:bow_entry, 35:bow_entry_nod,
                  40:bow_entry_nod, 47:rise, 52:rise_head, 56:settle, 60:idle},
        'CSS': {0:signature, 14:signature, 25:curious, 36:wrist_question,
                49:open_question, 61:pleased, 76:pleased_nod,
                88:pleased, 105:signature, 120:signature},
        'VICTORY': {0:idle, 8:gather_look, 23:grand, 31:grand_look,
                    41:flourish_fold, 51:flourish, 58:flourish_audience,
                    66:gather_look, 77:bow_deep, 83:bow_deep_nod,
                    89:bow_deep_nod, 99:rise, 107:rise_head,
                    115:victorious, 120:victorious},
        'CLAP': {0:clap_open, 10:clap_prepare, 16:clap_touch, 18:clap_touch,
                 21:clap_recoil, 29:clap_acknowledge,
                 37:clap_acknowledge, 48:clap_open},
    }


def _replace_action(rig, profile, slot, keys, duration, markers, loop):
    name = 'SKELLINGTON_'+slot
    rig.animation_data.action = None
    bpy.data.actions.remove(bpy.data.actions[name], do_unlink=True)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action['skellington_slot'] = slot
    action['polish_starter'] = False
    action['polish_pass'] = 'theatrical-personality-v1'
    action['authoring_note'] = ('Authored presentation performance: planted waist hinge, '
        'asymmetric long-arm silhouettes and delayed skull/wrist settle. Head stays attached.')
    rig.animation_data.action = action
    ordered, previous = sorted(keys), {}
    if loop:
        keys[duration] = keys[0]
    for frame in range(duration+1):
        low = max(key for key in ordered if key <= frame)
        high = min(key for key in ordered if key >= frame)
        weight = 0. if low == high else smooth((frame-low)/(high-low))
        bpy.context.scene.frame_set(frame)
        apply_pose(rig, blend_pose(keys[low], keys[high], weight))
        # Small upper-body breathing preserves the planted legs and closes
        # exactly at loop boundaries. Acting beats carry the larger motion.
        breath = 0. if frame in (0, duration) else .008*math.sin(math.tau*frame/duration)**2
        rig.pose.bones['spine'].rotation_euler.x += breath
        rig.pose.bones['neck'].rotation_euler.x -= breath*.4
        rig.pose.bones['head'].rotation_euler.x -= breath*.3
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
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'
    for name, frame in markers:
        action.pose_markers.new(name).frame = frame
    return dict(action=action.name, duration=duration, loop=loop,
                markers=dict(markers), acting_beats=ordered,
                fingerprint=action_fingerprint(action), polish_starter=False)


def polish_personality(rig=None, profile=None):
    """Replace ENTRY/CSS/VICTORY/CLAP performances; return a plain JSON report."""
    rig = rig or bpy.data.objects['HumanoidRig']
    profile = profile or load_profile()
    before = {action.name:action_fingerprint(action) for action in bpy.data.actions}
    assets, materials = asset_fingerprints(), fingerprint_materials()
    contracts = {}
    for slot,(duration,loop) in CONTRACTS.items():
        action = bpy.data.actions['SKELLINGTON_'+slot]
        if tuple(action.frame_range) != (0.,float(duration)):
            raise ValueError(f'{action.name}: expected unchanged 0..{duration} source timing')
        contracts[slot] = (duration, loop, [(m.name,m.frame) for m in action.pose_markers])
    if dict(contracts['ENTRY'][2]).get('APPEAR') != 0:
        raise ValueError('The entry APPEAR marker must remain at frame 0')
    old_name = rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
    old_frame, old_subframe = bpy.context.scene.frame_current, bpy.context.scene.frame_subframe
    visibility = {obj:(obj.hide_get(),obj.hide_viewport)
                  for obj in bpy.context.scene.objects if obj.type == 'MESH'}
    reports = {}
    try:
        for obj in visibility:
            obj.hide_set(True)
            obj.hide_viewport = True
        rig.animation_data_create()
        rig.animation_data.action = None
        choreo = Choreography(rig)
        idle = sample(rig, 'IDLE', 0)
        keys = _key_poses(choreo, idle)
        for slot,(duration,loop,markers) in contracts.items():
            reports[slot] = _replace_action(rig, profile, slot, keys[slot], duration, markers, loop)
    finally:
        for obj,(hidden,viewport) in visibility.items():
            obj.hide_viewport = viewport
            obj.hide_set(hidden)
        rig.animation_data.action = bpy.data.actions.get(old_name) if old_name else None
        if rig.animation_data.action:
            rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(old_frame, subframe=old_subframe)
    after = {action.name:action_fingerprint(action) for action in bpy.data.actions}
    changed = sorted(name for name in before if before[name] != after.get(name))
    expected = sorted('SKELLINGTON_'+slot for slot in CONTRACTS)
    if set(before) != set(after) or changed != expected:
        raise AssertionError(f'Presentation authoring changed unexpected Actions: {changed}')
    if asset_fingerprints() != assets or fingerprint_materials() != materials:
        raise AssertionError('Presentation authoring changed rig/assets/materials')
    return dict(status='personality_authored_in_memory', source_saved=False,
                actions=reports, changed_actions=changed,
                preserved_action_count=len(before)-len(changed),
                assets_unchanged=True, materials_unchanged=True, head_attached=True,
                native_timing_and_markers_preserved=True)
