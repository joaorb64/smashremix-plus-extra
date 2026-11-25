"""Verify the actual run/jump source, sampled clips and held fall; never save."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.animation import decode_tracks, unpack_pose
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_animation import _curves, export_action
from scripts.humanoid.locomotion import build_locomotion_data
from scripts.humanoid.profile import load_profile


EXPECTED = {
    'RUN': ('BORIS_RUN', 0, 46, 46, True),
    'JUMP_SQUAT': ('BORIS_JUMP', 0, 13, 4, False),
    'JUMP': ('BORIS_JUMP', 14, 40, 35, False),
    'JUMP_BACK': ('BORIS_JUMP', 14, 40, 40, False),
    'JUMP_AERIAL': ('BORIS_JUMP', 14, 40, 50, False),
    'JUMP_AERIAL_BACK': ('BORIS_JUMP', 14, 40, 35, False),
    'FALL': ('BORIS_JUMP', 40, 56, 16, False),
    'LANDING': ('BORIS_JUMP', 75, 84, 11, False),
}


def same_pose(left, right):
    # Equivalent Euler winding is legal; compare decoded rotations physically.
    a, b = unpack_pose(left), unpack_pose(right)
    qa, qb = Euler(a[:3], 'XYZ').to_quaternion(), Euler(b[:3], 'XYZ').to_quaternion()
    return abs(qa.dot(qb)) > .999999 and max(abs(x - y) for x, y in zip(a[3:], b[3:])) <= .125


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--package-dir', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original = snapshot()
    if args.baseline:
        compare(json.loads(args.baseline.read_text()), original)
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    scene = bpy.context.scene
    assert rig.matrix_world == Matrix.Identity(4)
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    bindings = load_bindings(ROOT / 'extra_characters/Boris/animation_sources.json')
    jump = bpy.data.actions['BORIS_JUMP']
    run = bpy.data.actions['BORIS_RUN']
    assert tuple(jump.frame_range) == (0., 84.)
    assert tuple(run.frame_range) == (0., 46.)
    assert {m.name: m.frame for m in jump.pose_markers} == {'TAKEOFF': 14, 'APEX': 40, 'LAND': 75}
    assert not any(c.data_path.startswith('pose.bones["item_light"]') for c in _curves(run))
    full_data, _ = export_action(profile, rig, jump)
    full = decode_tracks(full_data, len(profile['joints']))
    clips, reports = {}, {}
    for slot, (name, start, end, duration, loop) in EXPECTED.items():
        binding = bindings[slot]
        assert binding['action'] == name and binding['loop'] is loop
        timing = {key: binding[key] for key in ('start', 'end', 'duration_ticks') if key in binding}
        binary, report = export_action(profile, rig, bpy.data.actions[name], loop=loop, **timing)
        assert (report['source_start'], report['source_end'], report['duration_ticks']) == (start, end, duration)
        assert report['samples'] == duration + 1
        tracks = decode_tracks(binary, len(profile['joints']))
        assert set(tracks) == set(range(26))
        assert all(t.duration == duration and t.loop is loop for t in tracks.values())
        # No track can move a model-local compatibility joint, including root.
        for index in profile['authoring']['immutable_joints']:
            assert all(tracks[index].sample(tick) == tracks[index].initial for tick in range(duration + 1))
        if slot == 'RUN':
            assert all(t.initial == t.final for t in tracks.values())
            assert any(t.sample(11) != t.initial for t in tracks.values())
        else:
            for index, track in tracks.items():
                assert same_pose(track.initial, full[index].sample(start)), (slot, index, 'start')
                assert same_pose(track.final, full[index].sample(end)), (slot, index, 'end')
        if args.package_dir:
            assert binary == (args.package_dir / f'animations/{slot}.bin').read_bytes(), slot
        clips[slot], reports[slot] = tracks, report
    for index, track in clips['FALL'].items():
        assert same_pose(track.initial, clips['JUMP'][index].final)
        assert track.sample(track.duration + 10000) == track.final
    assert any(not same_pose(track.final, full[index].sample(74))
               for index, track in clips['FALL'].items()), 'Falling must not settle into the grounded preparation pose'
    assembly, run_timing = build_locomotion_data([(m.name, m.frame) for m in run.pose_markers], reports['RUN'])
    assert run_timing == {'RUN_STEP_LEFT': 0, 'RUN_STEP_RIGHT': 23, 'RUN_DURATION': 46}
    if args.package_dir:
        assert assembly == (args.package_dir / 'locomotion_data.asm').read_bytes()
    assert rig.animation_data.action == saved_action and rig.animation_data.action_slot == saved_slot
    assert (scene.frame_current, scene.frame_subframe) == saved_frame
    assert all(max(abs(b.matrix_basis[r][c] - saved_basis[b.name][r][c])
                   for r in range(4) for c in range(4)) < 2e-6 for b in rig.pose.bones)
    after = snapshot()
    compare(original, after)
    compare(after, original)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    result = {'status': 'offline_locomotion_passed_runtime_unverified', 'source_sha256': source_hash,
              'animations': reports, 'run_events': run_timing, 'saved_state_preserved': True,
              'all_authored_blocks_preserved': True, 'package_matched': bool(args.package_dir)}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
