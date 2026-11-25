"""Append the supplied run/jump Actions while preserving existing Boris assets.

One-time authoring operation, never invoked by routine export/build. Run in
Blender opened on the current Boris source; write a candidate for validation.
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
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    current = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve() == current:
        raise FileExistsError('Write a fresh candidate; preserve the current source')
    names = ('BORIS_RUN', 'BORIS_JUMP')
    if any(bpy.data.actions.get(name) for name in names):
        raise ValueError('Locomotion Actions already exist; edit the authored source')
    scene = bpy.context.scene
    if scene.render.fps / scene.render.fps_base != 60:
        raise ValueError('Boris locomotion requires the established 60 FPS scene')
    before = snapshot()
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    source_hash = hashlib.sha256(current.read_bytes()).hexdigest()
    with bpy.data.libraries.load(str(args.source.resolve()), link=False) as (available, loaded):
        if not set(names).issubset(available.actions):
            raise ValueError('Handoff must contain both BORIS_RUN and BORIS_JUMP')
        loaded.actions = list(names)
    run, jump = (bpy.data.actions[name] for name in names)
    if tuple(run.frame_range) != (0., 46.) or tuple(jump.frame_range) != (0., 84.):
        raise ValueError('Unexpected handoff Action ranges')
    if {m.name: m.frame for m in jump.pose_markers} != {'TAKEOFF': 14, 'APEX': 40, 'LAND': 75}:
        raise ValueError('Unexpected jump phase markers')
    removed = []
    for layer in run.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in list(bag.fcurves):
                    if curve.data_path == 'pose.bones["item_light"].rotation_euler':
                        removed.append((curve.data_path, curve.array_index))
                        bag.fcurves.remove(curve)
    if len(removed) != 3:
        raise ValueError('Expected exactly three unsupported item_light rotation curves')
    # Native weapon presentation uses hand.R. Keep item_light at its immutable
    # compatibility rest pose instead of changing the rig or skeleton profile.
    run['boris_compatibility_note'] = 'Removed constant item_light rotation; hand.R weapon attachment and visible pose curves retained.'
    for name, frame in (('RUN_STEP_LEFT', 0), ('RUN_STEP_RIGHT', 23)):
        run.pose_markers.new(name).frame = frame
    for action in (run, jump):
        action.use_fake_user = True
    profile = load_profile()
    rig = bpy.data.objects['HumanoidRig']
    reports = {}
    for action, loop in ((run, True), (jump, False)):
        _, reports[action.name] = export_action(profile, rig, action, loop=loop)
    compare(before, snapshot())
    if hashlib.sha256(current.read_bytes()).hexdigest() != source_hash:
        raise RuntimeError('Source file changed during import')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(
        source_before_sha256=source_hash,
        incoming_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
        candidate_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_blocks={kind: len(blocks) for kind, blocks in before.items()},
        imported_actions=list(names), removed_curves=removed, exports=reports,
    )
    (args.evidence_dir / 'import-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
