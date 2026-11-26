"""Export the saved Blitz scene into one complete, staged native package."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile, PROFILE_PATH, set_walk_animation_length, sha256
from scripts.blitz_humanoid.rig import RIG_NAME
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz.bindings import load_bindings, build_model_data, output_files
from scripts.blitz.moves import build_move_data


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile', type=Path, default=PROFILE_PATH)
    ap.add_argument('--donor-dir', type=Path, required=True)
    ap.add_argument('--output-dir', type=Path, required=True)
    ap.add_argument('--action')
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile = load_profile(args.profile)
    bindings = load_bindings(args.profile.parent/'animation_sources.json')
    main_data, model_data, model_report = export_model(
        profile, bpy.data.objects.get(RIG_NAME), (args.donor_dir/'main.bin').read_bytes(),
        (args.donor_dir/'character.bin').read_bytes())
    if len(model_data) > 256000:
        raise ValueError(f'Blitz exceeds the 256000-byte working model budget: {len(model_data)}')
    model_report['resource_budget'] = dict(bytes=len(model_data), target=256000,
        hard_limit=0x3FFFC, headroom=256000-len(model_data))
    files = {'main.bin': main_data, 'character.bin': model_data}
    animations = {}
    for slot, binding in bindings.items():
        action = bpy.data.actions.get(args.action or binding['action'])
        if action is None:
            raise ValueError(f"Missing saved Action for {slot}: {binding['action']}")
        timing = {} if args.action else {k:binding[k] for k in ('start','end','duration_ticks') if k in binding}
        data, report = export_action(profile, bpy.data.objects[RIG_NAME], action,
                                     loop=binding['loop'], **timing)
        from scripts.blitz.native_motion import MOTIONS, carry_native_tracks
        if slot in MOTIONS:
            data, report = carry_native_tracks(data, report, slot, args.donor_dir)
        markers = [(m.name,m.frame) for m in action.pose_markers]
        if len({n for n,f in markers}) != len(markers):
            raise ValueError(f'{slot} has duplicate event marker names')
        report['markers'] = dict(markers)
        files[f'animations/{slot}.bin'] = data
        animations[slot] = report
    files['main.bin'] = set_walk_animation_length(main_data,profile,animations['WALK']['duration_ticks'])
    if 'SHIELD' in bindings:
        from scripts.blitz.shield_pose import build_shield_pose
        files['main.bin'],files['shield_pose.bin'],shield_report = build_shield_pose(
            profile,args.donor_dir,files['animations/SHIELD.bin'],files['main.bin'])
        model_report['shield_pose'] = shield_report
    from scripts.blitz.uniform_scene import collect_costumes
    from scripts.blitz.uniforms import build_uniforms
    files['main.bin'],files['uniforms.bin'],files['main_reqlist.txt'],files['uniforms_reqlist.txt'],files['uniform_data.asm'],uniform_report = build_uniforms(
        profile,files['main.bin'],model_data,model_report,collect_costumes(),animations)
    files['uniforms.json']=(json.dumps(uniform_report,indent=2)+'\n').encode('utf-8')
    model_report['uniforms']=uniform_report
    model_report['main_sha256'] = sha256(files['main.bin'])
    files['model_data.asm'] = build_model_data(profile,model_report)
    files['moves_data.asm'] = build_move_data(animations,model_report)
    expected = output_files(bindings)
    if set(files) != set(expected):
        raise ValueError('Blitz export did not produce exactly its declared output set')
    report = dict(status='export_passed_runtime_unverified',blender_version=bpy.app.version_string,
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),bindings=bindings,
        model={k:v for k,v in model_report.items() if k!='packed_triangles'},animations=animations,
        files={n:dict(bytes=len(d),sha256=sha256(d)) for n,d in files.items()})
    for name,data in files.items():
        destination=args.output_dir/name;destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(data)
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
