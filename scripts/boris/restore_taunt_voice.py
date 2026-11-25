"""Restore Boris's taunt voice window to the original 1.50 s recording.

One-time authoring operation on the accepted source: the user rejected the
re-cut 1.66 s ending, so the installed voice returns to the original 1.50 s
cut (24065 samples, 90.24 ticks at 60 FPS). `VOICE_START` stays at the
accepted 28, so the recording ends at tick 118.24 and `VOICE_END` moves to
119 — the same 0.76-tick slack the original 32-to-123 window had. Only
`BORIS_TAUNT`'s marker frame and timing property change; every curve, other
marker, Action and authored block must fingerprint-match.
Open the current Boris source in Blender and write a fresh candidate; routine
builds export the installed authored source.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare, digest

CURRENT_MARKERS = {'FISTS_UP': 32, 'VOICE_START': 28, 'VOICE_PEAK': 73,
                   'VOICE_END': 129, 'FISTS_DOWN': 131}
RESTORED_MARKERS = {**CURRENT_MARKERS, 'VOICE_END': 119}
TIMING_PROPERTY = ('60 FPS; voice start 28, end 119; original 1.50 s cut at '
                   'natural speed (24065 samples, ending at tick 118.24).')


def action_parts(action):
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                curves.extend((c.data_path, c.array_index, [(list(k.co), list(k.handle_left),
                    list(k.handle_right), k.interpolation, k.handle_left_type, k.handle_right_type)
                    for k in c.keyframe_points]) for c in bag.fcurves)
    return curves, [(m.name, m.frame) for m in action.pose_markers]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == current:
        raise FileExistsError('Write a fresh candidate; preserve the installed source')
    action = bpy.data.actions.get('BORIS_TAUNT')
    if action is None:
        raise ValueError('Restore requires the installed BORIS_TAUNT action')
    if {m.name: m.frame for m in action.pose_markers} != CURRENT_MARKERS:
        raise ValueError('BORIS_TAUNT markers differ from the revised install')
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    before = snapshot()
    curves_before, _ = action_parts(action)
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')

    markers = {m.name: m for m in action.pose_markers}
    markers['VOICE_END'].frame = RESTORED_MARKERS['VOICE_END']
    action['boris_taunt_timing'] = TIMING_PROPERTY
    if {m.name: m.frame for m in action.pose_markers} != RESTORED_MARKERS:
        raise ValueError('Restored markers do not match the final schedule')
    curves_after, _ = action_parts(action)
    if digest(curves_after) != digest(curves_before):
        raise ValueError('Restore touched BORIS_TAUNT curves')

    after = snapshot()
    restored = after['actions'].pop('BORIS_TAUNT')
    baseline = dict(before)
    baseline['actions'] = {k: v for k, v in before['actions'].items() if k != 'BORIS_TAUNT'}
    compare(baseline, after)
    if restored == before['actions']['BORIS_TAUNT']:
        raise ValueError('Restore did not change BORIS_TAUNT')
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Installed source changed during restore')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    result = {'source_before_sha256': source_hash,
              'candidate_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'markers': RESTORED_MARKERS,
              'curves_unchanged': True}
    (args.evidence_dir / 'restore-report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
