"""Author five dramatic Skellington smash Actions in the loaded scene.

Call ``polish_smashes(rig=None, profile=None)``. No save, render, export,
build, subprocess, mesh edit or gameplay-physics edit occurs here.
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
from scripts.skellington.create_actions import (Choreography, solve_chain,
    apply_pose, blend_pose, copy_pose, smooth)
from scripts.skellington.polish_airborne import _sample, _clear_curves
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials

CONTRACTS = {'FSMASH_HIGH':44, 'FSMASH':44, 'FSMASH_LOW':44,
             'USMASH':42, 'DSMASH':46}
CONTACTS = {'FSMASH_HIGH':(16,22), 'FSMASH':(16,22), 'FSMASH_LOW':(16,22),
            'USMASH':(13,21), 'DSMASH':(14,28)}
# A forward-only pole projects DOWN when a forward ankle rises above the hip.
# Add anatomical up so the chambered knee stays above the hip/ankle chord.
# This helper is local to these five moves; accepted locomotion is untouched.
KNEE_POLE = Vector((0.,-.45,1.))


def _at(keys, frame):
    frame = max(min(frame,max(keys)),min(keys))
    low,high = max(k for k in keys if k<=frame),min(k for k in keys if k>=frame)
    return blend_pose(keys[low],keys[high],0. if low==high else smooth((frame-low)/(high-low)))


def _spin_yaw(frame):
    if frame<8:
        return -.30*smooth(frame/8)
    if frame<12:
        return -.30
    if frame<14:
        return -.30*(1-smooth((frame-12)/2))
    return math.tau*min(1.,(frame-14)/16)


def _landmarks(rig, side, axis):
    hip = rig.pose.bones['thigh.'+side].head.copy()
    knee = rig.pose.bones['shin.'+side].head.copy()
    ankle = rig.pose.bones['foot.'+side].head.copy()
    thigh,shin = knee-hip,ankle-knee
    signed = thigh.cross(shin).dot(axis)
    angle = math.degrees(math.atan2(signed,thigh.dot(shin)))
    line = ankle-hip
    chord = hip+line*((knee-hip).dot(line)/max(line.length_squared,1e-10))
    return dict(hip=list(hip),knee=list(knee),ankle=list(ankle),
        hinge_axis=list(axis),signed_hinge_square_metres=signed,
        signed_hinge_degrees=angle,knee_above_chord_metres=(knee-chord).z)


def polish_smashes(rig=None, profile=None):
    rig = rig or bpy.data.objects['HumanoidRig']
    profile = profile or load_profile()
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    actions = {slot:bpy.data.actions[bindings[slot]['action']] for slot in CONTRACTS}
    before = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    assets,materials = asset_fingerprints(),fingerprint_materials()
    old_markers = {slot:[(m.name,m.frame) for m in a.pose_markers] for slot,a in actions.items()}
    for slot,action in actions.items():
        if tuple(action.frame_range)!=(0.,float(CONTRACTS[slot])) or bindings[slot]['loop']:
            raise ValueError(slot+': expected unchanged one-shot source duration')
        marker_map = dict(old_markers[slot])
        expected_off = 22 if slot=='DSMASH' else CONTACTS[slot][1]
        if (marker_map.get('HIT_1_ON'),marker_map.get('HIT_1_OFF')) != (CONTACTS[slot][0],expected_off):
            raise ValueError(slot+': existing hit schedule changed; review before authoring')
    idle_action = bpy.data.actions[bindings['IDLE']['action']]
    idle = _sample(rig,idle_action,0)
    feet = {s:rig.pose.bones['foot.'+s].matrix.copy() for s in 'RL'}
    idle_pelvis = rig.pose.bones['pelvis'].matrix.copy()
    natural = {s:_landmarks(rig,s,Vector((1,0,0))) for s in 'RL'}
    rig.animation_data.action = None
    choreo = Choreography(rig)

    def leg(side,target,pole=KNEE_POLE,rotation=None):
        solve_chain(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,pole)
        foot = rig.pose.bones['foot.'+side]
        foot.matrix = Matrix.LocRotScale(foot.head,
            rotation or feet[side].to_quaternion(),(1,1,1))
        foot.location,foot.scale = (0,0,0),(1,1,1)
        bpy.context.view_layer.update()

    def pose(*,crouch=0.,waist=0.,twist=0.,curl=0.,head=(0.,0.,0.),
             right=(-.38,-.16,1.36),left=(.34,-.20,1.43),
             kick=None,fingers=(0.,-.20,1.),toe=0.):
        apply_pose(rig,idle)
        pelvis = rig.pose.bones['pelvis']
        pelvis.matrix = (Matrix.Translation(idle_pelvis.translation+Vector((0,0,-crouch))) @
            Matrix.Rotation(twist,4,'Z') @ Matrix.Rotation(waist,4,'X') @
            idle_pelvis.to_quaternion().to_matrix().to_4x4())
        rig.pose.bones['spine'].rotation_euler.x += curl
        rig.pose.bones['neck'].rotation_euler.x -= waist*.25+curl*.20
        for axis,value in enumerate(head):
            rig.pose.bones['head'].rotation_euler[axis] += value
        bpy.context.view_layer.update()
        pole = Matrix.Rotation(twist,3,'Z') @ KNEE_POLE
        leg('L',feet['L'].translation,pole)
        right_target = feet['R'].translation if kick is None else Vector(kick)
        foot_q = Matrix.Rotation(toe,3,'X').to_quaternion() @ feet['R'].to_quaternion()
        leg('R',right_target,pole,foot_q)
        choreo.arm('R',right,fingers=fingers,palm=(1,0,0))
        choreo.arm('L',left,fingers=(0,-.45,.8),palm=(-1,0,0))
        return copy_pose(rig)

    all_keys = {}
    for slot,height in [('FSMASH_HIGH',1.32),('FSMASH',.97),('FSMASH_LOW',.62)]:
        wind = pose(crouch=.14,waist=-.10,twist=-.15,curl=.025,
            head=(-.025,-.10,-.06),kick=(-.18,.18,.61),
            right=(-.47,.21,1.18),left=(.28,-.29,1.55))
        chamber = pose(crouch=.13,waist=-.14,twist=-.21,curl=.035,
            head=(-.04,-.08,-.07),kick=(-.18,.12,.70),
            right=(-.54,.24,1.25),left=(.25,-.34,1.56))
        strike = pose(crouch=.055,waist=-.105,twist=.10,curl=.055,
            head=(.04,.04,-.025),kick=(-.18,-1.04,height),toe=-.055,
            right=(-.56,.26,1.25),left=(.41,-.39,1.55),fingers=(0,-.2,-1))
        through = pose(crouch=.07,waist=-.08,twist=.16,curl=.055,
            head=(.065,.07,.035),kick=(-.18,-1.08,height+.025),toe=-.08,
            right=(-.60,.20,1.35),left=(.48,-.35,1.47),fingers=(0,-.2,-1))
        recoil = pose(crouch=.10,waist=.035,twist=.05,curl=.07,
            head=(.07,.04,.055),kick=(-.17,-.25,.68),
            right=(-.37,.08,1.43),left=(.46,-.25,1.38))
        touch = pose(crouch=.07,waist=.055,curl=.035,
            head=(.04,-.025,.025),kick=tuple(feet['R'].translation+Vector((0,-.06,.035))),
            right=(-.40,-.10,1.32),left=(.38,-.15,1.32))
        all_keys[slot] = {0:idle,5:wind,10:chamber,13:chamber,
            16:strike,19:through,21:through,25:recoil,32:touch,
            38:blend_pose(touch,idle,.80),44:idle}

    # A low hand at first activation lets the uppercut pick up shorter foes;
    # its fast vertical rise and opposite-arm counterweight distinguish it
    # from the ordinary upward tilt and the jab chain.
    upper_wind = pose(crouch=.16,waist=.10,twist=-.12,curl=.06,
        head=(-.04,-.06,-.035),right=(-.16,.09,1.00),left=(.29,-.29,1.50))
    upper_load = pose(crouch=.235,waist=.14,twist=-.18,curl=.065,
        head=(-.075,-.045,-.045),right=(-.16,.12,.95),left=(.26,-.31,1.49))
    pickup = pose(crouch=.16,waist=.09,twist=-.08,curl=.045,
        head=(-.01,.025,-.02),right=(-.15,-.45,.97),left=(.35,-.20,1.40))
    rise = pose(crouch=.075,waist=.015,twist=.035,curl=.02,
        head=(.025,.045,.015),right=(-.15,-.49,1.40),left=(.44,.02,1.29))
    upper_hit = pose(crouch=.015,waist=-.075,twist=.105,curl=.025,
        head=(-.075,.07,.035),right=(-.17,-.25,2.04),left=(.46,.17,1.19))
    upper_top = pose(crouch=.005,waist=-.09,twist=.15,curl=.02,
        head=(-.11,.07,.035),right=(-.18,-.15,2.16),left=(.49,.20,1.18))
    upper_follow = pose(crouch=.035,waist=-.045,twist=.13,curl=.02,
        head=(-.055,.055,.035),right=(-.22,-.07,2.02),left=(.45,.17,1.25))
    upper_recoil = pose(crouch=.065,waist=.04,twist=.035,curl=.04,
        head=(.035,-.015,.045),right=(-.31,-.17,1.57),left=(.34,-.13,1.39))
    all_keys['USMASH'] = {0:idle,4:upper_wind,8:upper_load,10:upper_load,
        13:pickup,15:rise,17:upper_hit,19:upper_top,20:upper_top,
        24:upper_follow,30:upper_recoil,36:blend_pose(upper_recoil,idle,.75),42:idle}

    # Body pose is interpolated without yaw. The full revolution is written
    # separately each frame, never reduced to a shortest-path quaternion arc.
    spin_load = pose(crouch=.34,curl=.30,head=(.03,-.08,-.035),
        kick=(-.17,-.09,.43),right=(-.28,-.31,1.04),left=(.48,.17,1.11))
    spin_low = pose(crouch=.43,curl=.48,head=(.035,.045,-.035),
        kick=(-.18,-.91,.255),right=(-.42,-.20,1.12),left=(.53,.14,1.20),
        fingers=(0,-.15,-1),toe=-.025)
    spin_back = pose(crouch=.44,curl=.46,head=(.06,-.045,.025),
        kick=(-.18,-.94,.26),right=(-.46,-.16,1.17),left=(.49,.19,1.12),
        fingers=(0,-.15,-1),toe=-.025)
    spin_retract = pose(crouch=.27,curl=.24,head=(.07,.025,.045),
        kick=(-.17,-.25,.36),right=(-.34,-.13,1.34),left=(.41,-.11,1.31))
    spin_settle = pose(crouch=.09,waist=.055,curl=.035,head=(.04,0.,.025),
        right=(-.39,-.12,1.32),left=(.37,-.15,1.35))
    all_keys['DSMASH'] = {0:idle,6:spin_load,11:spin_load,14:spin_low,
        18:spin_low,22:spin_back,27:spin_back,30:spin_retract,
        36:spin_settle,41:blend_pose(spin_settle,idle,.8),46:idle}

    yaw_local = rig.data.bones['pelvis'].matrix_local.to_quaternion().inverted() @ Vector((0,0,1))
    if abs(yaw_local.y)<.999:
        raise ValueError('Pelvis vertical axis differs from the verified native local-Y yaw')
    yaw_sign = 1 if yaw_local.y>0 else -1
    report = {}
    for slot,action in actions.items():
        rig.animation_data.action = None
        _clear_curves(action)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        previous,geometry = {},[]
        duration = CONTRACTS[slot]
        for frame in range(duration+1):
            bpy.context.scene.frame_set(frame)
            apply_pose(rig,_at(all_keys[slot],frame))
            # Skull follows the body a fraction late; the striking limb keeps
            # its exact contact pose so hit windows align with the geometry.
            gain = max(0.,min(1.,frame/3.,(duration-frame)/4.))
            lag = _at(all_keys[slot],frame-.75*gain)
            for name in ('neck','head'):
                rig.pose.bones[name].matrix_basis = lag[name]
            yaw = _spin_yaw(frame) if slot=='DSMASH' else 0.
            if slot=='DSMASH':
                pelvis = rig.pose.bones['pelvis']
                pelvis.rotation_euler.y += yaw_sign*yaw
                bpy.context.view_layer.update()
                # Pivot on a planted support ankle rather than orbiting it
                # around the pelvis. The attacking foot rotates with the body.
                if 0 < frame < 30:
                    rz = Matrix.Rotation(yaw,3,'Z')
                    leg('L',feet['L'].translation,rz @ KNEE_POLE,
                        rz.to_quaternion() @ feet['L'].to_quaternion())
            bpy.context.view_layer.update()
            delta = rig.pose.bones['pelvis'].matrix @ idle_pelvis.inverted()
            hinge_axis = delta.to_quaternion() @ Vector((1,0,0))
            if CONTACTS[slot][0] <= frame < CONTACTS[slot][1]:
                point = _landmarks(rig,'R',hinge_axis)
                point.update(frame=frame,pelvis_yaw_radians=yaw,
                    hand_R=list(rig.pose.bones['hand.R'].head),
                    support_ankle=list(rig.pose.bones['foot.L'].head))
                geometry.append(point)
                if point['signed_hinge_square_metres'] < -.005:
                    raise AssertionError(f'{slot} frame{frame}: anatomical knee reversed')
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone = rig.pose.bones[joint['name']]
                if slot=='DSMASH' and bone.name=='pelvis':
                    angles = bone.rotation_euler.copy()  # retain explicit 0..2pi yaw
                else:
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
        if slot=='DSMASH':
            next(m for m in action.pose_markers if m.name=='HIT_1_OFF').frame = 28
        action['polish_pass'] = 'dramatic-smashes-v1'
        action['polish_starter'] = False
        action['authoring_note'] = ('Pose-to-pose smash: anatomical positive knee hinge, '
            'deliberate windup, fast strike, long follow-through and recovery.')
        expected_markers = [(n,28 if slot=='DSMASH' and n=='HIT_1_OFF' else f)
                            for n,f in old_markers[slot]]
        if [(m.name,m.frame) for m in action.pose_markers] != expected_markers:
            raise AssertionError(slot+': unrelated markers changed')
        if tuple(action.frame_range)!=(0.,float(duration)):
            raise AssertionError(slot+': duration changed')
        report[slot] = dict(action=action.name,duration=duration,
            markers=dict(expected_markers),acting_beats=sorted(all_keys[slot]),
            contact_geometry_authoring_metres=geometry,
            fingerprint=action_fingerprint(action))
    after = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    changed = sorted(name for name in before if before[name]!=after[name])
    if set(changed)!={a.name for a in actions.values()}:
        raise AssertionError('Only the5 smash Actions may change')
    if asset_fingerprints()!=assets or fingerprint_materials()!=materials:
        raise AssertionError('Smash authoring changed non-animation assets')
    rig.animation_data.action = idle_action
    rig.animation_data.action_slot = idle_action.slots[0]
    bpy.context.scene.frame_set(0)
    return dict(changed_actions=changed,preserved_actions=len(before)-5,
        assets_unchanged=True,materials_unchanged=True,source_saved=False,
        natural_stance_knee=natural,actions=report,
        intent={'forward':'Windup and chamber, then a long right-foot kick at16..21.',
                'up':'Right uppercut picks up low at13 and rises overhead at17..20.',
                'down':'Low full360 right-foot sweep; front14..17/rear22..25, one hit group14..27.'},
        coordinates='Authoringmetres; forward is-Y, up+Z; nativeconversion333.333units/metre.')


if __name__=='__main__':
    print(json.dumps(polish_smashes(),indent=2))
