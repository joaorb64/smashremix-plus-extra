"""Actual-source transition poses, native-facing joins and preservation checks."""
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
from scripts.boris.create_locomotion_transitions import DURATIONS, MARKERS
from scripts.boris.melee import MELEE_SLOTS
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.animation import decode_tracks
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--package-dir', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    before = snapshot()
    baseline = json.loads(args.baseline.read_text())
    compare(baseline, before)
    added = set(before['actions']) - set(baseline['actions'])
    # Later Slapper Actions coexist with these four preserved transitions.
    assert added - {'BORIS_' + slot for slot in MELEE_SLOTS} == {'BORIS_' + slot for slot in DURATIONS}
    profile = load_profile()
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    assert rig.matrix_world == Matrix.Identity(4)

    def matrices(name, frame):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        whole = math.floor(frame)
        scene.frame_set(whole, subframe=frame - whole)
        bpy.context.view_layer.update()
        return {bone.name: bone.matrix.copy() for bone in rig.pose.bones}

    joins = []
    try:
        idle = matrices('USER_IDLE', 0)
        run = matrices('BORIS_RUN', 0)
        # These are all visible body joints; compatibility nodes can be sibling
        # attachments whose engine-facing orientation is managed separately.
        visible = [j['name'] for j in profile['joints'] if j['index'] not in profile['authoring']['immutable_joints']]
        for slot, frame, destination, yaw in (
                ('DASH', 0, idle, 0), ('DASH', 16, run, 0), ('DASH', 29, idle, 0),
                ('RUN_BRAKE', 0, run, 0), ('RUN_BRAKE', 30, idle, 0),
                ('TURN', 0, idle, 0), ('TURN', 4, idle, math.pi), ('TURN', 12, idle, math.pi),
                ('TURN_RUN', 0, run, 0), ('TURN_RUN', 19, run, math.pi), ('TURN_RUN', 28, run, math.pi)):
            actual = matrices('BORIS_' + slot, frame)
            heading = Matrix.Rotation(yaw, 4, 'Z')
            maximum = max(abs(actual[name][r][c] - (heading @ destination[name])[r][c])
                          for name in visible for r in range(4) for c in range(4))
            assert maximum < 2e-5, (slot, frame, maximum)
            joins.append({'slot': slot, 'frame': frame, 'successor_world_heading': math.degrees(yaw),
                          'maximum_world_matrix_delta': maximum})
        exports = {}
        for slot, duration in DURATIONS.items():
            action = bpy.data.actions['BORIS_' + slot]
            assert tuple(action.frame_range) == (0., float(duration))
            assert {m.name: m.frame for m in action.pose_markers} == MARKERS[slot]
            binary, report = export_action(profile, rig, action)
            tracks = decode_tracks(binary, len(profile['joints']))
            assert set(tracks) == set(range(26))
            assert all(track.duration == duration and not track.loop for track in tracks.values())
            for index in profile['authoring']['immutable_joints']:
                assert all(tracks[index].sample(frame) == tracks[index].initial for frame in range(duration + 1))
            if args.package_dir:
                assert binary == (args.package_dir / f'animations/{slot}.bin').read_bytes()
            exports[slot] = report
        # A turn must visibly pass through its half-facing, not teleport from
        # front to back only because its gameplay flag flips.
        half = matrices('BORIS_TURN', 2)
        half_turn = Matrix.Rotation(math.pi / 2, 4, 'Z')
        assert max(abs(half['pelvis'][r][c] - (half_turn @ idle['pelvis'])[r][c])
                   for r in range(4) for c in range(4)) < 2e-5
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
    result = {'status': 'offline_transitions_passed_runtime_unverified', 'source_sha256': source_hash,
              'preserved_original_blocks': {kind: len(value) for kind, value in baseline.items()},
              'animations': exports, 'pose_joins': joins, 'package_matched': bool(args.package_dir),
              'limitation': 'Native status entry has no crossfade; arbitrary incoming run-foot phase can still change.'}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
