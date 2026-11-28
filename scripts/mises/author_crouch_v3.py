"""Prepare owned crouch transitions/hold without changing the frozen14 references.

The held pose uses this actual suit/book rig's Idle feet and leg lengths.
This study does not rewrite or bind DTilt: its original source-only Idle
endpoint remains an explicit unresolved contract until a separate matched pass.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import (PACKAGE, sha, scene_fingerprint,
    action_fingerprint, actual_book_contract, curves)
from scripts.mises.pose import copy_pose, apply_pose, blend
from scripts.mises.crouch_pose import CrouchPosing as Posing
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.mises.audit_packed_motion import worlds, decode_tracks

ATTACK_SCENE = '4f10f05c041e603cbb59e67f77998270b10445de1298b89ee05330731e25e1b2'
CLIPS = {'CROUCH_START': (18, False), 'CROUCH_WAIT': (60, True), 'CROUCH_END': (18, False)}


def smooth(value):
    return value * value * (3. - 2. * value)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attack-study', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    attack_study, output = args.attack_study.resolve(), args.output_dir.resolve()
    previous = json.loads((attack_study / 'authoring.json').read_text())
    source = Path(previous['candidate'])
    if previous['candidate_sha256'] != ATTACK_SCENE or sha(source) != ATTACK_SCENE or output.exists():
        raise ValueError('Use the exact frozen14-Action reference and fresh crouch output')
    if sha(PACKAGE / 'profile.json') != previous['profile_sha256']:
        raise ValueError('Actual original suit/book native profile changed')
    package_before = {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}
    references = json.loads((PACKAGE / 'animation_sources.json').read_text())
    expected = {row['action']: (PACKAGE / 'animations' / (slot + '.bin'), row['loop'])
                for slot, row in references.items()}
    expected.update({'MISES_' + slot: (attack_study / 'animations' / (slot + '.bin'), False)
                     for slot in previous['animation_reports']})
    if len(expected) != 14:
        raise ValueError('Preserve all original7 and seven frozen normal references')
    reference_bytes = {name: path.read_bytes() for name, (path, loop) in expected.items()}
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    assets = scene_fingerprint()
    fingerprints = {action.name: action_fingerprint(action) for action in bpy.data.actions}
    if set(fingerprints) != set(expected):
        raise ValueError('Actual complete14-Action source required')

    def references_exact():
        for name, (path, loop) in expected.items():
            data, _ = export_action(profile, rig, bpy.data.actions[name], loop=loop)
            if data != reference_bytes[name] or path.read_bytes() != reference_bytes[name]:
                raise ValueError('Frozen original/native reference changed: ' + name)

    references_exact()
    idle_action = bpy.data.actions['MISES_IDLE']
    rig.animation_data.action = idle_action
    rig.animation_data.action_slot = idle_action.slots[0]
    scene.frame_set(0)
    idle = copy_pose(rig)
    posing = Posing(rig, idle)
    measurements = {}
    for side in 'LR':
        thigh, shin, foot = (rig.pose.bones[name + '.' + side] for name in ('thigh', 'shin', 'foot'))
        lengths = [(shin.bone.head_local - thigh.bone.head_local).length,
                   (foot.bone.head_local - shin.bone.head_local).length]
        measurements[side] = dict(original_idle_foot_head=list(posing.feet[side]),
            original_idle_foot_rotation=list(posing.foot_rot[side]), actual_source_segment_lengths=lengths)
    depth = .16 * min(sum(row['actual_source_segment_lengths']) for row in measurements.values())
    if not 0 < depth < .25:
        raise ValueError('Actual own source leg measurement produced an invalid crouch depth')
    held = posing.pose(crouch=depth, lean=.04, head=.01)
    book = actual_book_contract(profile, (PACKAGE / 'character.bin').read_bytes())
    if json.loads(json.dumps(book)) != previous['actual_book']:
        raise ValueError('Actual original book surface/default size changed')
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    reports = {}
    hidden = {obj: (obj.hide_get(), obj.hide_viewport) for obj in scene.objects if obj.type == 'MESH'}
    try:
        for obj in hidden:
            obj.hide_set(True)
            obj.hide_viewport = True
        for slot, (duration, loop) in CLIPS.items():
            action = bpy.data.actions.new('MISES_' + slot)
            action.use_fake_user = True
            action['mises_owned_crouch'] = True
            action['historical_move_claim'] = False
            previous_rotation, maximum_foot_error = {}, 0.
            for frame in range(duration + 1):
                rig.animation_data.action = None
                scene.frame_set(frame)
                if slot == 'CROUCH_WAIT':
                    phase = math.sin(math.pi * frame / duration) ** 2
                    pose = held if frame in (0, duration) else posing.pose(
                        crouch=depth * (1. + .015 * phase), lean=.04 + .003 * phase, head=.01)
                else:
                    alpha = smooth(frame / duration)
                    pose = blend(idle, held, alpha) if slot == 'CROUCH_START' else blend(held, idle, alpha)
                apply_pose(rig, pose)
                if frame not in (0, duration):
                    posing.plant_feet()
                for side in 'LR':
                    maximum_foot_error = max(maximum_foot_error,
                        (rig.pose.bones['foot.' + side].head - posing.feet[side]).length)
                rig.animation_data.action = action
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:
                        continue
                    bone = rig.pose.bones[joint['name']]
                    bone.rotation_euler = bone.matrix_basis.to_euler('XYZ', previous_rotation[bone.name]) \
                        if bone.name in previous_rotation else bone.matrix_basis.to_euler('XYZ')
                    previous_rotation[bone.name] = bone.rotation_euler.copy()
                    bone.keyframe_insert('rotation_euler', frame=frame, group=bone.name)
                    if joint['index'] in profile['authoring']['translation_joints']:
                        bone.keyframe_insert('location', frame=frame, group=bone.name)
                rig.animation_data.action = None
            if maximum_foot_error > .00002:
                raise ValueError('Actual owned crouch moves the original Idle foot targets: ' + str(maximum_foot_error))
            for curve in curves(action):
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
            data, report = export_action(profile, rig, action, loop=loop)
            (output / 'animations' / (slot + '.bin')).write_bytes(data)
            reports[slot] = dict(report, grounded=True, markers={},
                original_Idle_foot_target_error_source=maximum_foot_error,
                native_status_binding_pending=True)
    finally:
        for obj, (invisible, viewport) in hidden.items():
            obj.hide_set(invisible)
            obj.hide_viewport = viewport
    if scene_fingerprint() != assets or any(action_fingerprint(bpy.data.actions[name]) != digest
                                            for name, digest in fingerprints.items()):
        raise ValueError('Original suit/book/rig/Idle or frozen14 Actions changed')
    references_exact()
    report = dict(original_attack_study_sha256=sha(attack_study / 'authoring.json'),
        baseline_scene_sha256=ATTACK_SCENE, preserved_assets=assets, preserved_actions=fingerprints,
        original14_native_reference_sha256={name: sha(path) for name, (path, loop) in expected.items()},
        original_package_RAW=package_before, actual_book=book, own_source_leg_measurements=measurements,
        reversible_crouch_depth_source=depth, depth_rule='0.16 times the shorter actual own leg chain',
        original_Idle_both_foot_targets_and_rotations_retained=True,
        measured_actual_joint_head_leg_solver_includes_locked_ankle_offset=True,
        original_frozen14_reference_posing_helper_unchanged=True,
        animation_reports=reports, fictional_game_design=True,
        original_source_body_book_Idle_and14references_exact=True,
        proposed_common_native_routes={'Crouch': 'CROUCH_START', 'CrouchIdle': 'CROUCH_WAIT', 'CrouchEnd': 'CROUCH_END'},
        DTilt_binding_withheld=True,
        unresolved_DTilt='Frozen DTILT reference still starts/ends at Idle. It must be separately revised to the measured saved own CROUCH_WAIT endpoint and requalified before binding.',
        native_source_packed_fractional_review_and_native_loading_pending=True,
        installed=False, live_gameplay_verified=False)
    rig.animation_data.action = idle_action
    rig.animation_data.action_slot = idle_action.slots[0]
    scene.frame_set(0)
    target = output / 'mises-crouch.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if scene_fingerprint() != assets or any(action_fingerprint(bpy.data.actions[name]) != digest
                                            for name, digest in fingerprints.items()):
        raise ValueError('Saved/read-back protected suit/book/rig or14 Actions changed')
    references_exact()
    for slot, (duration, loop) in CLIPS.items():
        data, _ = export_action(profile, rig, bpy.data.actions['MISES_' + slot], loop=loop)
        if data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved/read-back own crouch clip differs: ' + slot)
    tracks = {slot: decode_tracks((output / 'animations' / (slot + '.bin')).read_bytes(), 26) for slot in CLIPS}
    idle_tracks = decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26)
    joins = [('Idle-to-start', idle_tracks, 0, tracks['CROUCH_START'], 0),
        ('start-to-wait', tracks['CROUCH_START'], 18, tracks['CROUCH_WAIT'], 0),
        ('wait-loop', tracks['CROUCH_WAIT'], 60, tracks['CROUCH_WAIT'], 0),
        ('wait-to-end', tracks['CROUCH_WAIT'], 0, tracks['CROUCH_END'], 0),
        ('end-to-Idle', tracks['CROUCH_END'], 18, idle_tracks, 0)]
    endpoint_proof = {}
    for name, left, lf, right, rf in joins:
        a, b = worlds(left, lf, profile), worlds(right, rf, profile)
        error = max(float(abs(x - y).max()) for x, y in zip(a, b))
        if error > .00005:
            raise ValueError('Actual decoded own crouch endpoint contract differs: ' + str((name, error)))
        endpoint_proof[name] = error
    if any(sha(PACKAGE / name) != digest for name, digest in package_before.items()) or sha(source) != ATTACK_SCENE:
        raise ValueError('Protected original package or frozen attack source changed')
    report.update(candidate=str(target), candidate_sha256=sha(target), saved_readback_passed=True,
                  total_editable_Actions=len(bpy.data.actions), actual_decoded_endpoint_world_matrix_errors=endpoint_proof)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, source_Actions=len(bpy.data.actions), preserved_references=14,
                          own_crouch_clips=3, DTilt_binding_withheld=True, installed=False)))


if __name__ == '__main__':
    main()
