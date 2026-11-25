"""Author Skellington's loose, theatrical airborne motion on the existing rig.

Call ``polish_airborne(rig=None, profile=None)`` with the source scene loaded.
This edits the selected Actions in memory and returns a preservation report;
it never saves, renders, exports, changes physics, or starts another process.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import _curves
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington.create_actions import Choreography, apply_pose, blend_pose, copy_pose, smooth
from scripts.skellington.create_scare_head import fingerprint_materials
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints

TARGETS = (
    'JUMP_SQUAT', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK',
    'FALL', 'LANDING', 'FALL_SPECIAL', 'LANDING_SPECIAL',
    'LANDING_AIR_N', 'LANDING_AIR_F', 'LANDING_AIR_B', 'LANDING_AIR_U', 'LANDING_AIR_D',
)
EXPECTED_DURATIONS = dict(JUMP_SQUAT=4, JUMP=35, JUMP_BACK=40,
    JUMP_AERIAL=50, JUMP_AERIAL_BACK=35, FALL=16, LANDING=11,
    FALL_SPECIAL=40, LANDING_SPECIAL=24,
    **{f'LANDING_AIR_{s}':12 for s in 'NFBUD'})


def _sample(rig, action, frame):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(frame), subframe=frame-int(frame))
    bpy.context.view_layer.update()
    return copy_pose(rig)


def _clear_curves(action):
    if action.is_action_legacy:
        for curve in list(action.fcurves):
            action.fcurves.remove(curve)
    else:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in list(bag.fcurves):
                        bag.fcurves.remove(curve)


def _pose_at(keys, frame, duration, loop):
    frame = frame % duration if loop else max(0., min(float(duration), frame))
    ordered = sorted(keys)
    left = max(k for k in ordered if k <= frame)
    right = min(k for k in ordered if k >= frame)
    t = 0. if left == right else smooth((frame-left)/(right-left))
    return blend_pose(keys[left], keys[right], t)


def _overlapped(keys, frame, duration, loop, landing=False):
    """Head and wrists arrive after the pelvis; planted feet stay planted."""
    result = _pose_at(keys, frame, duration, loop)
    # The final planted pose must join the accepted idle exactly. A short
    # anticipation keeps every action's first pose exact too.
    gain = (1. if loop else min(1., frame/2., (duration-frame)/max(2., duration*.12)))
    gain = max(0., gain)
    lagged = {
        'neck': .5 if landing else 1.,
        'head': 1.25 if landing else 2.,
        'forearm.R': .5, 'forearm.L': .9,
        'hand.R': 1. if landing else 1.4,
        'hand.L': 1.4 if landing else 2.,
    }
    if not landing:
        lagged.update({'foot.R':.65, 'foot.L':1.1})
    for name,lag in lagged.items():
        result[name] = _pose_at(keys, frame-lag*gain, duration, loop)[name]
    return result


def _bake(rig, profile, action, keys, duration, loop, landing):
    rig.animation_data.action = None
    _clear_curves(action)
    rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]
    previous = {}
    for frame in range(duration+1):
        pose = _overlapped(keys, frame, duration, loop, landing)
        bpy.context.scene.frame_set(frame)
        apply_pose(rig, pose)
        for joint in profile['joints']:
            if joint['index'] in profile['authoring']['immutable_joints']:
                continue
            bone = rig.pose.bones[joint['name']]
            angles = (bone.matrix_basis.to_euler('XYZ',previous[bone.name])
                      if bone.name in previous else bone.matrix_basis.to_euler('XYZ'))
            bone.rotation_euler = angles
            previous[bone.name] = angles.copy()
            bone.keyframe_insert('rotation_euler',frame=frame,group=bone.name)
            if joint['index'] in profile['authoring']['translation_joints']:
                bone.keyframe_insert('location',frame=frame,group=bone.name)
    for curve in _curves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    action['polish_starter'] = False
    action['polish_pass'] = 'Theatrical airborne v1: staged silhouettes and delayed head/wrists'


def polish_airborne(rig=None, profile=None):
    rig = rig or bpy.data.objects['HumanoidRig']
    profile = profile or load_profile()
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    actions = {slot:bpy.data.actions[bindings[slot]['action']] for slot in TARGETS}
    before = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    contracts = {slot:dict(range=tuple(a.frame_range),markers=[(m.name,m.frame) for m in a.pose_markers])
                 for slot,a in actions.items()}
    assets, materials = asset_fingerprints(), fingerprint_materials()
    for slot,action in actions.items():
        if tuple(action.frame_range) != (0.,float(EXPECTED_DURATIONS[slot])):
            raise ValueError(f'{slot}: source timeline changed; review before authoring')
    rig.animation_data_create()
    idle_action = bpy.data.actions[bindings['IDLE']['action']]
    idle = _sample(rig,idle_action,0)
    idle_feet = {s:rig.pose.bones['foot.'+s].matrix.translation.copy() for s in 'RL'}
    rig.animation_data.action = None
    choreo = Choreography(rig)

    def body(*, crouch=0., lean=0., twist=0., tilt=0., head=(0.,0.,0.),
             right=(-.43,-.08,1.24), left=(.43,-.08,1.24),
             rfoot=(0.,0.,.18), lfoot=(0.,0.,.18), toe=(0.,0.), direction=1):
        choreo.stance(crouch=crouch,lean=lean*direction)
        rig.pose.bones['spine'].rotation_euler.y += twist*direction
        rig.pose.bones['spine'].rotation_euler.z += tilt
        rig.pose.bones['head'].rotation_euler.x += head[0]
        rig.pose.bones['head'].rotation_euler.y += head[1]*direction
        rig.pose.bones['head'].rotation_euler.z += head[2]
        bpy.context.view_layer.update()
        for side,offset in [('R',rfoot),('L',lfoot)]:
            delta = Vector((offset[0],offset[1]*direction,offset[2]))
            choreo.leg(side,idle_feet[side]+delta)
        for side,target in [('R',right),('L',left)]:
            target = (target[0],target[1]*direction,target[2])
            sign = -1 if side == 'R' else 1
            choreo.arm(side,target,fingers=(sign*.12,-.25*direction,-1))
        rig.pose.bones['foot.R'].rotation_euler.z += toe[0]
        rig.pose.bones['foot.L'].rotation_euler.z += toe[1]
        return copy_pose(rig)

    # Every jump has anticipation, an explosive extension, a separate tuck,
    # a broad floating silhouette and an overlapping settle. The limbs move
    # in different sagittal planes so both remain readable from the game side.
    coil = body(crouch=.22,lean=.24,head=(-.08,0.,-.03),
        right=(-.41,.23,1.08),left=(.47,.10,1.19),rfoot=(0,0,0),lfoot=(0,0,0))
    ready = body(crouch=.035,lean=.035,twist=.045,head=(.045,-.04,-.06),
        right=(-.55,-.24,1.49),left=(.49,.15,1.66),
        rfoot=(-.015,-.18,.24),lfoot=(.025,.20,.36),toe=(.12,-.10))
    all_keys = {'JUMP_SQUAT':{
        0:idle,
        1:body(crouch=.065,lean=.09,head=(-.04,0.,0.),
            right=(-.42,.08,1.17),left=(.44,.015,1.25),rfoot=(0,0,0),lfoot=(0,0,0)),
        2:body(crouch=.18,lean=.21,head=(-.09,0.,-.02),
            right=(-.41,.18,1.08),left=(.47,.08,1.18),rfoot=(0,0,0),lfoot=(0,0,0)),
        3:coil,4:coil}}

    for slot,direction in [('JUMP',1),('JUMP_BACK',-1)]:
        duration = EXPECTED_DURATIONS[slot]
        stages = [
            (0.,coil),
            (.085,body(lean=-.10,twist=-.04,head=(.05,.03,.06),
                right=(-.31,-.08,2.06),left=(.57,.15,1.64),
                rfoot=(-.01,-.12,.09),lfoot=(.02,.22,.17),toe=(-.14,.17),direction=direction)),
            (.23,body(crouch=.045,lean=-.065,twist=.09,head=(.04,.10,.10),
                right=(-.62,-.21,1.98),left=(.40,.15,1.43),
                rfoot=(-.04,-.32,.54),lfoot=(.04,.25,.16),toe=(.18,-.12),direction=direction)),
            (.40,body(crouch=.075,lean=.045,twist=.10,head=(-.025,.10,-.08),
                right=(-.37,.05,1.83),left=(.61,-.19,1.60),
                rfoot=(-.025,-.27,.63),lfoot=(.025,.24,.30),toe=(.12,-.10),direction=direction)),
            (.65,body(crouch=.035,lean=.035,twist=-.06,head=(.035,-.08,-.10),
                right=(-.59,-.24,1.60),left=(.50,.14,1.88),
                rfoot=(-.025,-.13,.34),lfoot=(.035,.19,.48),toe=(-.10,.14),direction=direction)),
            (.86,body(crouch=.02,lean=.07,twist=.025,head=(.06,-.04,.03),
                right=(-.45,-.12,1.36),left=(.57,.11,1.71),
                rfoot=(-.01,-.19,.19),lfoot=(.02,.18,.31),toe=(.14,-.10),direction=direction)),
            (1.,ready),
        ]
        all_keys[slot] = {round(t*duration):pose for t,pose in stages}

    for slot,direction in [('JUMP_AERIAL',1),('JUMP_AERIAL_BACK',-1)]:
        duration = EXPECTED_DURATIONS[slot]
        stages = [
            (0.,ready),
            (.06,body(crouch=.115,lean=.16,twist=-.06,head=(-.07,.02,-.05),
                right=(-.33,.12,1.29),left=(.46,-.21,1.46),
                rfoot=(-.02,-.26,.63),lfoot=(.02,.22,.38),toe=(.18,-.16),direction=direction)),
            (.14,body(crouch=.015,lean=-.11,twist=.13,head=(.04,.10,.10),
                right=(-.46,-.20,2.08),left=(.56,.16,1.81),
                rfoot=(-.04,-.29,.72),lfoot=(.035,.27,.26),toe=(-.18,.17),direction=direction)),
            (.26,body(crouch=.045,lean=-.025,twist=-.10,head=(.025,-.08,.07),
                right=(-.61,.16,1.88),left=(.34,-.27,2.07),
                rfoot=(-.035,.24,.36),lfoot=(.035,-.29,.68),toe=(.17,-.18),direction=direction)),
            (.44,body(crouch=.02,lean=.045,twist=.12,head=(.06,.08,-.10),
                right=(-.57,-.22,1.56),left=(.56,.15,1.93),
                rfoot=(-.045,-.23,.34),lfoot=(.035,.26,.52),toe=(-.10,.16),direction=direction)),
            (.64,body(crouch=.055,lean=.075,twist=-.04,head=(.045,-.05,-.045),
                right=(-.40,.14,1.73),left=(.61,-.18,1.48),
                rfoot=(-.02,.19,.43),lfoot=(.035,-.21,.27),toe=(.15,-.08),direction=direction)),
            (.84,body(crouch=.025,lean=.035,twist=.045,head=(.015,.03,.045),
                right=(-.59,-.19,1.44),left=(.48,.14,1.73),
                rfoot=(-.02,-.15,.22),lfoot=(.025,.20,.36),toe=(.10,-.10),direction=direction)),
            (1.,ready),
        ]
        all_keys[slot] = {round(t*duration):pose for t,pose in stages}

    drift = body(crouch=.045,lean=.075,twist=-.06,head=(.035,-.08,.09),
        right=(-.45,.15,1.34),left=(.60,-.18,1.76),
        rfoot=(-.025,-.26,.39),lfoot=(.035,.16,.21),toe=(.17,-.12))
    hang = body(crouch=.065,lean=-.035,twist=.065,head=(.075,.05,-.10),
        right=(-.61,-.24,1.78),left=(.43,.16,1.40),
        rfoot=(-.035,.20,.25),lfoot=(.025,-.20,.51),toe=(-.12,.18))
    all_keys['FALL'] = {0:ready,3:drift,7:hang,11:blend_pose(hang,ready,.35),16:drift}
    # Exhausted, not a repeated reach back into the burst pose. Keep the arm
    # bases identical throughout this loop: a large closed IK wrist path can
    # wind the elbow's equivalent Euler representation by a full turn. The
    # arms still follow the swaying chest while head, knees and ankles lag.
    rag = body(crouch=.065,lean=.10,twist=.025,head=(.09,.025,.07),
        right=(-.43,-.08,1.37),left=(.50,.13,1.54),
        rfoot=(-.02,-.25,.38),lfoot=(.03,.20,.27),toe=(.12,-.09))
    fixed_arms = ('upper_arm.R','forearm.R','hand.R',
                  'upper_arm.L','forearm.L','hand.L')

    def exhausted(**kwargs):
        pose = body(**kwargs)
        for name in fixed_arms:
            pose[name] = rag[name].copy()
        return pose

    rag_soft = exhausted(crouch=.045,lean=.065,twist=-.015,head=(.065,-.02,-.035),
        rfoot=(-.015,-.22,.35),lfoot=(.025,.22,.30),toe=(.07,-.04))
    rag_dip = exhausted(crouch=.085,lean=.125,twist=.02,head=(.11,.035,.055),
        rfoot=(-.025,-.27,.42),lfoot=(.035,.18,.245),toe=(.15,-.08))
    rag_settle = exhausted(crouch=.055,lean=.085,twist=-.01,head=(.075,-.025,.005),
        rfoot=(-.015,-.23,.36),lfoot=(.025,.21,.285),toe=(.09,-.065))
    all_keys['FALL_SPECIAL'] = {0:rag,8:rag_soft,18:rag_dip,29:rag_settle,40:rag}

    def landing_keys(duration, variant='', deep=False):
        forward = -.06 if variant == 'F' else .055 if variant == 'B' else 0.
        rfoot = (0.,forward,0.)
        lfoot = (0.,-forward*.7,0.)
        raised = variant == 'U'
        contact = body(crouch=.055,lean=-.06 if variant == 'B' else .10,
            twist=.065 if variant == 'F' else -.06 if variant == 'B' else .025,
            head=(.045,-.04,-.045),
            right=(-.43,-.23,1.96 if raised else 1.52),
            left=(.54,.09,1.85 if raised else 1.39),rfoot=rfoot,lfoot=lfoot)
        compression = .33 if deep or variant == 'D' else .255
        compress = body(crouch=compression,lean=.31,twist=.04,head=(-.10,.02,-.03),
            right=(-.36,-.31,1.19),left=(.43,-.17,1.25),rfoot=rfoot,lfoot=lfoot)
        settle = body(crouch=compression*.92,lean=.30,twist=-.025,head=(.09,-.045,.055),
            right=(-.33,-.30,1.02),left=(.44,-.10,1.13),rfoot=rfoot,lfoot=lfoot)
        rebound = body(crouch=.065,lean=.075,twist=-.045,head=(.055,-.03,.025),
            right=(-.38,.11,1.13),left=(.46,.035,1.25),
            rfoot=(0,forward*.35,0),lfoot=(0,-forward*.25,0))
        return {0:contact,round(duration*.18):compress,round(duration*.36):settle,
                round(duration*.65):rebound,round(duration*.86):blend_pose(rebound,idle,.8),duration:idle}

    all_keys['LANDING'] = landing_keys(11)
    all_keys['LANDING_SPECIAL'] = landing_keys(24,deep=True)
    for variant in 'NFBUD':
        all_keys['LANDING_AIR_'+variant] = landing_keys(12,variant)

    results = {}
    for slot in TARGETS:
        action = actions[slot]
        _bake(rig,profile,action,all_keys[slot],EXPECTED_DURATIONS[slot],
              bindings[slot]['loop'],slot.startswith('LANDING') or slot=='JUMP_SQUAT')
        if tuple(action.frame_range) != contracts[slot]['range']:
            raise AssertionError(slot+': source duration changed')
        if [(m.name,m.frame) for m in action.pose_markers] != contracts[slot]['markers']:
            raise AssertionError(slot+': markers changed')
        results[slot] = dict(action=action.name,duration=EXPECTED_DURATIONS[slot],
            loop=bindings[slot]['loop'],source_pose_beats=sorted(all_keys[slot]),
            authored_hash=action_fingerprint(action))

    after = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    expected_names = {a.name for a in actions.values()}
    changed = sorted(name for name in before if before[name] != after[name])
    if set(changed) != expected_names:
        raise AssertionError('Only the14 selected airborne Actions may change: '+str(changed))
    if asset_fingerprints() != assets or fingerprint_materials() != materials:
        raise AssertionError('Airborne authoring changed non-animation assets')
    rig.animation_data.action = idle_action
    rig.animation_data.action_slot = idle_action.slots[0]
    bpy.context.scene.frame_set(0)
    return dict(changed_actions=changed,preserved_actions=len(before)-len(changed),
        assets_unchanged=True,materials_unchanged=True,source_saved=False,
        timing_physics_unchanged=True,actions=results,
        note='FALL keeps its existing16tick one-shot contract; FALL_SPECIAL is a closed40tick loop. '
             'LANDING_SPECIAL keeps24sourceframes and its existing12tick export/nativehalf-speed playback.')


if __name__ == '__main__':
    print(json.dumps(polish_airborne(),indent=2))
