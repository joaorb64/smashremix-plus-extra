"""UNEXECUTED original quiet-menu acting proposal for the measured own rig.

No IK/rest-pole solving, fingers, lower-body movement, voice or ice. Importing
does not author Actions or a scene. Parent review/source contacts remain gates.
"""
import math
from pathlib import Path
import sys
import bpy
from mathutils import Quaternion, Vector

# Reuse accepted own-rig direct rigid rotation/measurement helpers unchanged.
# Their script-local import style requires only this source directory, never
# the incompatible host venv site-packages in Blender.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'taunt_source'))
from subzero_taunt_pose import restore, rotate, aim, guide as taunt_guide, scalar
from scripts.subzero.menu_data import MENU

CHANGED = {'head', 'upper_arm.L', 'forearm.L', 'upper_arm.R', 'forearm.R'}


def guide(rig, idle, profile):
    result = taunt_guide(rig, idle, profile)
    forward, up, right = (Vector(result[key]) for key in ('source_forward', 'source_up', 'source_right'))
    chest = Vector(result['chest_reference_source_m'])
    upper = rig.pose.bones['upper_arm.R']
    # A compact fist salute uses the actual chest and actual right links;
    # upper direction fixes the elbow, forearm is a direct rigid rotation.
    upper_direction = (.10 * right + .35 * forward - .93 * up).normalized()
    elbow = upper.head + result['upper_length_m'] * upper_direction
    lower_direction = (chest + .18 * forward + .08 * right - elbow).normalized()
    result['salute_upper_direction'] = list(upper_direction)
    result['salute_lower_direction'] = list(lower_direction)
    result['left_lengths'] = [(rig.pose.bones[b].head - rig.pose.bones[a].head).length
        for a, b in (('upper_arm.L', 'forearm.L'), ('forearm.L', 'hand.L'))]
    result['crossed_arm_directions'] = {
        'R': [list((-.35 * right + .50 * forward - .79 * up).normalized()),
            list(-math.sqrt(1 - .72 ** 2 - .20 ** 2) * right + .20 * forward + .72 * up)],
        'L': [list((.40 * right + .55 * forward - .73 * up).normalized()),
            list(math.sqrt(1 - .25 ** 2 - .20 ** 2) * right + .20 * forward + .25 * up)]}
    result['note'] = 'Private unexecuted acting targets; actual strict quarter/hurt/mesh/contact review required before source acceptance'
    return result


def pose(rig, idle, slot, tick, construction):
    row = MENU[slot]
    if not 0 <= tick <= row['duration']:
        raise ValueError('Actual measured menu resource clock required')
    restore(rig, idle)
    up, right = Vector(construction['source_up']), Vector(construction['source_right'])
    phase = 0. if tick in (0, row['duration']) else 2 * math.pi * tick / row['duration']
    if slot == 'MENU_WAIT':
        # Long275-tick near-neutral loop, not a new gameplay Idle clock.
        rotate(rig, 'head', Quaternion(up, .012 * math.sin(phase)), idle)
        rotate(rig, 'upper_arm.R', Quaternion(right, .008 * math.sin(phase)), idle)
        rotate(rig, 'forearm.R', Quaternion(up, .006 * math.sin(phase)), idle)
    elif slot == 'MENU_LOSE':
        # A restrained slumped hold;36 ticks are not called slow breathing.
        rotate(rig, 'head', Quaternion(right, -.08 + .002 * math.sin(phase)), idle)
        rotate(rig, 'upper_arm.R', Quaternion(up, -.025), idle)
        rotate(rig, 'upper_arm.L', Quaternion(up, .025), idle)
    elif slot == 'MENU_WIN1':
        weight = scalar(tick, [(0, 0), (16, .25), (32, 1), (72, 1), (96, .45), (114, .15), (120, .15)])
        aim(rig, 'upper_arm.R', 'forearm.R', construction['salute_upper_direction'], weight, idle)
        aim(rig, 'forearm.R', 'hand.R', construction['salute_lower_direction'], weight, idle)
        rotate(rig, 'head', Quaternion(right, -.045 * weight), idle)
    elif slot == 'MENU_WIN2':
        weight = scalar(tick, [(0, 0), (18, .2), (42, 1), (72, 1), (120, 1)])
        for side in ('R', 'L'):
            upper, lower = construction['crossed_arm_directions'][side]
            aim(rig, 'upper_arm.' + side, 'forearm.' + side, upper, weight, idle)
            aim(rig, 'forearm.' + side, 'hand.' + side, lower, weight, idle)
        rotate(rig, 'head', Quaternion(up, -.035 * weight), idle)
    elif slot == 'MENU_WIN3':
        weight = scalar(tick, [(0, 0), (12, .35), (28, 1), (56, 1), (80, .5), (106, .25), (120, .25)])
        aim(rig, 'upper_arm.R', 'forearm.R', construction['upper_direction_source'], weight, idle)
        aim(rig, 'forearm.R', 'hand.R', construction['lower_direction_source'], weight, idle)
        rotate(rig, 'head', Quaternion(up, -.06 * weight), idle)
    else:
        raise ValueError('No arbitrary demo/gameplay slot')
    bpy.context.view_layer.update()
    if any(max(abs(rig.pose.bones[name].matrix_basis[r][c] - basis[r][c]) for r in range(4) for c in range(4)) > 2e-5 for name, basis in idle.items() if name not in CHANGED):
        raise ValueError('Keep original closed-hand/lower/feet/root basis channels exact')
    return dict(slot=slot, resource_tick=tick, measured_duration=row['duration'], loop=row['loop'],
        terminal='same-source-loop-pose' if row['loop'] else 'authored final body held by native NULL callback; no automatic Idle',
        source_pose_targets_unaccepted=True, no_source_game_motion_or_finger_claim=True)
