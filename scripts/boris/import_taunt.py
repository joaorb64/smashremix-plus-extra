"""Append and time Boris's supplied taunt without replacing accepted source data.

One-time authoring operation. Open the current Boris source in Blender and
write a fresh candidate; routine builds export the installed authored source.
Only the supplied Action is appended. Never execute scripts from the handoff.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.export_animation import export_action, _curves
from scripts.humanoid.profile import load_profile

ORIGINAL_MARKERS = {'FISTS_UP': 32, 'VOICE_START': 32, 'VOICE_PEAK': 70,
                    'VOICE_END': 116, 'FISTS_DOWN': 124}
VOICE_END = 123
END_FRAME = 157
MARKERS = {'FISTS_UP': 32, 'VOICE_START': 32, 'VOICE_PEAK': 73,
           'VOICE_END': VOICE_END, 'FISTS_DOWN': 131}


def retimed_frame(frame, voice_end=VOICE_END):
    """Preserve startup/recovery speed, expanding only the speaking gestures."""
    if voice_end < ORIGINAL_MARKERS['VOICE_END']:
        raise ValueError('Taunt import expands the voice window; it does not speed up audio')
    if frame <= 32:
        return frame
    if frame <= 116:
        return 32 + (frame - 32) * (voice_end - 32) / 84
    return frame + voice_end - 116


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() in (current, args.source.resolve()):
        raise FileExistsError('Write a fresh candidate; preserve both existing sources')
    if any(bpy.data.actions.get(name) for name in ('BORIS_TAUNT', 'BORIS_TAUNT_ORIGINAL')):
        raise ValueError('Taunt Actions already exist; edit the authored source')
    scene = bpy.context.scene
    if scene.render.fps / scene.render.fps_base != 60:
        raise ValueError('Boris taunt requires the established 60 FPS scene')
    before = snapshot()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    with bpy.data.libraries.load(str(args.source.resolve()), link=False) as (available, loaded):
        if 'BORIS_TAUNT' not in available.actions:
            raise ValueError('Handoff must contain BORIS_TAUNT')
        loaded.actions = ['BORIS_TAUNT']
    original = loaded.actions[0]
    if tuple(original.frame_range) != (0., 150.):
        raise ValueError('Unexpected supplied taunt range')
    if {m.name: m.frame for m in original.pose_markers} != ORIGINAL_MARKERS:
        raise ValueError('Unexpected supplied taunt markers')
    incoming_fingerprint = snapshot()['actions'][original.name]
    original.name = 'BORIS_TAUNT_ORIGINAL'
    original.use_fake_user = True
    action = original.copy()
    action.name = 'BORIS_TAUNT'
    action.use_fake_user = True
    for curve in _curves(action):
        # The supplied motion is linear and has keys at both piecewise joins.
        # Refuse a different handoff rather than silently change Bezier timing.
        if any(key.interpolation != 'LINEAR' for key in curve.keyframe_points):
            raise ValueError('Supplied taunt must use linear interpolation')
        times = {key.co.x for key in curve.keyframe_points}
        if not {0, 32, 116, 150}.issubset(times):
            raise ValueError('Taunt curve lacks required piecewise boundary keys')
        for key in curve.keyframe_points:
            positions = [tuple(key.co), tuple(key.handle_left), tuple(key.handle_right)]
            key.co = (retimed_frame(positions[0][0]), positions[0][1])
            key.handle_left = (retimed_frame(positions[1][0]), positions[1][1])
            key.handle_right = (retimed_frame(positions[2][0]), positions[2][1])
        curve.update()
    for marker in action.pose_markers:
        marker.frame = round(retimed_frame(marker.frame))
    assert {m.name: m.frame for m in action.pose_markers} == MARKERS

    # The incoming taunt has a +/-2 degree thigh-X offset at both endpoints.
    # Native taunt entry/exit has no crossfade: blend that tiny offset through
    # the existing first/last 12-frame segments, leaving every interior key
    # and every other channel unchanged. Idle and the preserved original stay
    # intact. This gives an exact USER_IDLE pose at both action boundaries.
    idle_curves = {(c.data_path, c.array_index): c for c in _curves(bpy.data.actions['USER_IDLE'])}
    eased = []
    for curve in _curves(action):
        if curve.data_path not in ('pose.bones["thigh.L"].rotation_euler',
                                   'pose.bones["thigh.R"].rotation_euler') or curve.array_index != 0:
            continue
        idle_curve = idle_curves.get((curve.data_path, curve.array_index))
        idle = idle_curve.evaluate(0) if idle_curve is not None else 0.0
        for key in (curve.keyframe_points[0], curve.keyframe_points[-1]):
            eased.append({'channel': curve.data_path, 'frame': key.co.x,
                          'original_value': key.co.y, 'idle_value': idle})
            key.co.y = idle
        curve.update()
    if len(eased) != 4:
        raise ValueError('Expected two thigh endpoint channels')
    action['boris_taunt_timing'] = '60 FPS; voice start 32, end 123; speaking segment expanded by 7 ticks; natural-speed shorter recording.'
    action['boris_taunt_endpoint_join'] = 'Thigh X only: USER_IDLE at frames 0/157, original offsets at frames 12/145; linear 12-tick joins.'
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    reports = {clip.name: export_action(profile, rig, clip, loop=False)[1]
               for clip in (original, action)}
    after = snapshot()
    compare(before, after)
    assert after['actions']['BORIS_TAUNT_ORIGINAL'] == incoming_fingerprint
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Current source file changed during import')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash,
        incoming_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
        incoming_action_fingerprint=incoming_fingerprint,
        candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_blocks={kind: len(blocks) for kind, blocks in before.items()},
        imported_actions=['BORIS_TAUNT_ORIGINAL', 'BORIS_TAUNT'],
        markers=MARKERS, source_range=[0, END_FRAME], endpoint_joins=eased, exports=reports)
    (args.evidence_dir / 'import-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
