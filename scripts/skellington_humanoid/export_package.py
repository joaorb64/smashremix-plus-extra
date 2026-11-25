"""Blender half of Skellington export: stage model, Actions and event data."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile, PROFILE_PATH, set_walk_animation_length, sha256
from scripts.skellington_humanoid.rig import RIG_NAME
from scripts.skellington_humanoid.bindings import load_bindings, build_model_data, OUTPUTS
from scripts.skellington_humanoid.export_model import export_model
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington.moves import build_move_data
from scripts.skellington.native_motion import carry_native_tracks
from scripts.skellington.shield_pose import build_shield_pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, default=PROFILE_PATH)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--action', help='Diagnostic override for every slot')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    profile = load_profile(args.profile)
    bindings = load_bindings(args.profile.parent / 'animation_sources.json')
    main_data, model_data, model_report = export_model(
        profile, bpy.data.objects.get(RIG_NAME), (args.donor_dir / 'main.bin').read_bytes(),
        (args.donor_dir / 'character.bin').read_bytes())
    if len(model_data) > 256000:
        raise ValueError(f'Skellington model exceeds the 256000-byte working budget: {len(model_data)}')
    model_report['resource_budget'] = dict(bytes=len(model_data), target=256000,
        hard_limit=0x3FFFC, headroom=256000 - len(model_data))
    files = {'main.bin': main_data, 'character.bin': model_data}
    animation_reports = {}
    for slot, binding in bindings.items():
        name = args.action or binding['action']
        action = bpy.data.actions.get(name)
        if action is None:
            raise ValueError(f'No Action named {name!r} in the source Blender file')
        timing = {} if args.action else {field: binding[field] for field in ('start', 'end', 'duration_ticks') if field in binding}
        data, report = export_action(profile, bpy.data.objects[RIG_NAME], action, loop=binding['loop'], **timing)
        data, report = carry_native_tracks(data, report, slot, args.donor_dir)
        markers = [(marker.name, marker.frame) for marker in action.pose_markers]
        if len({name for name, frame in markers}) != len(markers):
            raise ValueError(f'{slot} has duplicate event marker names')
        report['markers'] = dict(markers)
        files[f'animations/{slot}.bin'] = data
        animation_reports[slot] = report
    files['main.bin'] = set_walk_animation_length(main_data, profile, animation_reports['WALK']['duration_ticks'])
    files['main.bin'], files['shield_pose.bin'], shield_report = build_shield_pose(
        profile, args.donor_dir, files['animations/SHIELD.bin'], files['main.bin'])
    model_report['main_sha256'] = sha256(files['main.bin'])
    files['model_data.asm'] = build_model_data(profile, model_report)
    files['moves_data.asm'] = build_move_data(animation_reports, model_report)
    if set(files) != set(OUTPUTS):
        raise ValueError('Export did not generate the complete package')
    report = {
        'status': 'export_passed_runtime_unverified',
        'blender_version': bpy.app.version_string,
        'source_blend_sha256': hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        'profile_sha256': hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        'model': {key: value for key, value in model_report.items() if key != 'packed_triangles'},
        'animations': animation_reports,
        'shield_pose': shield_report,
        'files': {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in files.items()},
    }
    for name, data in files.items():
        destination = args.output_dir / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (args.output_dir / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
