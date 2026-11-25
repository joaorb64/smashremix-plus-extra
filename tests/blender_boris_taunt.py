"""Actual-source taunt timing, preserved handoff, idle joins and native export."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.boris.import_taunt import END_FRAME, ORIGINAL_MARKERS, retimed_frame
from scripts.boris.revise_taunt import FINAL_MARKERS as MARKERS, TURN_RADIANS, yaw_envelope
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.animation import decode_tracks
from scripts.humanoid.export_animation import export_action, _curves
from scripts.humanoid.profile import load_profile

PELVIS_CHANNELS = {'pose.bones["pelvis"].rotation_euler', 'pose.bones["pelvis"].location'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--import-report', type=Path, required=True)
    parser.add_argument('--package-dir', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    before = snapshot()
    baseline = json.loads(args.baseline.read_text())
    compare(baseline, before)
    assert set(before['actions']) - set(baseline['actions']) == {'BORIS_TAUNT', 'BORIS_TAUNT_ORIGINAL'}
    imported = json.loads(args.import_report.read_text())
    assert before['actions']['BORIS_TAUNT_ORIGINAL'] == imported['incoming_action_fingerprint']
    action = bpy.data.actions['BORIS_TAUNT']
    original = bpy.data.actions['BORIS_TAUNT_ORIGINAL']
    assert original.use_fake_user and action.use_fake_user
    assert tuple(original.frame_range) == (0., 150.)
    assert tuple(action.frame_range) == (0., float(END_FRAME))
    assert {m.name: m.frame for m in original.pose_markers} == ORIGINAL_MARKERS
    assert {m.name: m.frame for m in action.pose_markers} == MARKERS
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    assert scene.render.fps / scene.render.fps_base == 60
    profile = load_profile()
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}

    def matrices(clip, frame):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = clip
        rig.animation_data.action_slot = clip.slots[0]
        scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
        bpy.context.view_layer.update()
        return {bone.name: bone.matrix.copy() for bone in rig.pose.bones}

    joins = []
    try:
        idle = matrices(bpy.data.actions['USER_IDLE'], 0)
        for frame in (0, END_FRAME):
            actual = matrices(action, frame)
            delta = max(abs(actual[name][r][c] - idle[name][r][c])
                        for name in idle for r in range(4) for c in range(4))
            assert delta < 2e-5, (frame, delta)
            joins.append({'frame': frame, 'maximum_idle_world_matrix_delta': delta})
        # Retiming must preserve supplied choreography, including fractional
        # frames; only the known thigh joins in the first/last 12 ticks and
        # the revised pelvis turn channels differ.
        actual_curves = {(c.data_path, c.array_index): c for c in _curves(action)}
        max_curve_delta = 0
        for curve in _curves(original):
            final = actual_curves[(curve.data_path, curve.array_index)]
            eased = curve.array_index == 0 and curve.data_path in (
                'pose.bones["thigh.L"].rotation_euler', 'pose.bones["thigh.R"].rotation_euler')
            if curve.data_path in PELVIS_CHANNELS:
                # The authored turn revises pelvis motion outright; the world
                # yaw is verified below instead of curve parity.
                continue
            for half_tick in range(301):
                frame = half_tick / 2
                if eased and (frame < 12 or frame > 138):
                    continue
                delta = abs(curve.evaluate(frame) - final.evaluate(retimed_frame(frame)))
                max_curve_delta = max(max_curve_delta, delta)
                assert delta < 2e-6, (curve.data_path, curve.array_index, frame, delta)
        # The turn yaws the pelvis about world-up by the envelope: identical
        # poses before/after the turn, full yaw during the spoken line.
        for frame in (0, END_FRAME):
            assert yaw_envelope(frame) == 0
        # Revised frame 96 (mid-hold) is supplied frame 91.08 via the inverse
        # of the installed piecewise retime (32 + (96-32)*84/91).
        supplied = 32 + (96 - 32) * 84 / 91
        turned = matrices(action, 96)
        reference = matrices(original, supplied)
        rotation = (turned['pelvis'] @ reference['pelvis'].inverted()).to_quaternion()
        assert abs(abs(rotation.angle) - abs(TURN_RADIANS)) < 0.02, rotation.angle
        assert rotation.axis.z * TURN_RADIANS > 0.99 * abs(TURN_RADIANS), rotation.axis
        binary, export = export_action(profile, rig, action, loop=False)
        tracks = decode_tracks(binary, len(profile['joints']))
        assert set(tracks) == set(range(26))
        assert all(track.duration == END_FRAME and not track.loop for track in tracks.values())
        for index in profile['authoring']['immutable_joints']:
            assert all(tracks[index].sample(frame) == tracks[index].initial for frame in range(END_FRAME + 1))
        if args.package_dir:
            assert binary == (args.package_dir / 'animations/TAUNT.bin').read_bytes()
    finally:
        rig.animation_data.action = saved_action
        if saved_action is not None:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0], subframe=saved_frame[1])
        for name, matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    after = snapshot()
    compare(before, after)
    compare(after, before)
    assert source_hash == hashlib.sha256(source.read_bytes()).hexdigest()
    result = dict(status='offline_taunt_source_passed', source_sha256=source_hash,
        preserved_original_blocks={kind: len(value) for kind, value in baseline.items()},
        original_action_unchanged=True, markers=MARKERS, animation=export,
        pose_joins=joins, maximum_retimed_curve_delta=max_curve_delta,
        package_matched=bool(args.package_dir), live_gameplay_verified=False)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
