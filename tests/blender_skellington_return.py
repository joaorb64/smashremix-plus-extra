"""Read-only returned-animation timing, loop and multi-turn export checks.

Run in Blender with the incoming or integrated Skellington .blend open.
Optional -- --report PATH writes a compact validation record. No source saves.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

import bpy
from mathutils import Matrix, Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.rig import runtime_world_matrices


def native_world(decoded, profile, frame):
    result = []
    for joint in profile['joints']:
        pose = unpack_pose(decoded[joint['index']].sample(frame))
        local = Matrix.LocRotScale(Vector(pose[3:6]), Euler(pose[:3], 'XYZ').to_quaternion(), Vector(pose[6:9]))
        parent = joint['parent']
        result.append(local if parent is None else result[parent] @ local)
    return result


def assert_two_turns(rig, action, binary, profile):
    """Compare source and native winding without relying on Euler aliases."""
    pelvis = next(j['index'] for j in profile['joints'] if j['name'] == 'pelvis')
    bind = runtime_world_matrices(profile)[pelvis]
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    to_authoring = conversion.inverted()
    inverse_rest = rig.data.bones['pelvis'].matrix_local.inverted()
    decoded = decode_tracks(binary, len(profile['joints']))
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    start, end = map(int, action.frame_range)
    source_world, native_samples, source_yaw = [], [], []
    max_error = 0.
    for sample in range((end-start)*4+1):
        frame = start + sample/4
        bpy.context.scene.frame_set(math.floor(frame), subframe=frame % 1)
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        target = conversion @ evaluated.pose.bones['pelvis'].matrix @ inverse_rest @ to_authoring @ bind
        native = native_world(decoded, profile, frame-start)[pelvis]
        angle = target.to_quaternion().rotation_difference(native.to_quaternion()).angle
        max_error = max(max_error, min(angle, abs(2*math.pi-angle)))
        if sample % 4 == 0:
            source_world.append(target)
            native_samples.append(native)
            source_yaw.append(rig.pose.bones['pelvis'].rotation_euler[1])
    axis = max(range(3), key=lambda a: min(math.hypot(m[0][a], m[2][a]) for m in source_world))

    def phase(matrices):
        angles = [math.atan2(m[0][axis], m[2][axis]) for m in matrices]
        steps = [(b-a+math.pi) % (2*math.pi)-math.pi for a, b in zip(angles, angles[1:])]
        return sum(steps)/(2*math.pi), max(map(abs, steps))

    source_turns, source_step = phase(source_world)
    native_turns, native_step = phase(native_samples)
    # Source authoring math has a 0.00017rad final rounding difference from4pi.
    assert abs(abs(source_yaw[-1]-source_yaw[0])-4*math.pi) < .004
    assert 1.9 < abs(source_turns) < 2.1
    assert abs(source_turns-native_turns) < .002
    assert native_step < math.pi/2, 'A frame jump would make the spin discontinuous'
    assert max_error < .02, 'Fractional native playback diverges from the source'
    return dict(source_turns=source_turns, native_turns=native_turns,
                max_source_step_degrees=math.degrees(source_step),
                max_native_step_degrees=math.degrees(native_step),
                max_fractional_error_radians=max_error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path)
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    args = parser.parse_args(argv)
    source = Path(bpy.data.filepath)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    profile = load_profile(ROOT/'extra_characters/Skellington/profile.json')
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    rig = bpy.data.objects['HumanoidRig']
    assert len(rig.data.bones) == 26
    assert bpy.context.scene.render.fps/bpy.context.scene.render.fps_base == 60
    expected = {
        'IDLE': (160, {}),
        'NSP_GROUND': (60, {'HEAD_TAKE':8,'HEAD_RELEASE':24,'HEAD_RETURN':46}),
        'NSP_AIR': (60, {'HEAD_TAKE':8,'HEAD_RELEASE':24,'HEAD_RETURN':46}),
        'TAUNT': (156, {'GESTURE':32,'HEAD_TAKE':20,'HEAD_RELEASE':112,'HEAD_RETURN':112}),
    }
    exports, spin = {}, {}
    for slot, binding in bindings.items():
        action = bpy.data.actions[binding['action']]
        assert action.use_fake_user
        markers = {m.name:m.frame for m in action.pose_markers}
        if slot in expected:
            duration, marker_contract = expected[slot]
            assert tuple(action.frame_range) == (0., float(duration)), slot
            assert markers == marker_contract, slot
        binary, report = export_action(profile, rig, action, loop=binding['loop'])
        report['markers'] = markers
        exports[slot] = report
        if slot.startswith('USP_'):
            spin[slot] = assert_two_turns(rig, action, binary, profile)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    report = dict(source_sha256=before, actions=len(exports), exports=exports, spin=spin,
                  source_unchanged=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(actions=len(exports), spin=spin, source_unchanged=True)))


if __name__ == '__main__':
    main()
