"""Export the saved actual MK4 body and authored spear source as one set."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import RIG_NAME
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.scorpion.spear_data import build_events,build_projectile


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--donor-dir',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--blend',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile=load_profile(args.profile)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False)
    rig=bpy.data.objects.get(RIG_NAME)
    fit_report=json.loads(bpy.context.scene['scorpion_mk4_fit_report'])
    if fit_report['original_triangles_covered']!=621 or fit_report['missing_original_faces']:
        raise ValueError('MK4 body must represent every selected original source triangle')
    source_hash=hashlib.sha256(args.blend.read_bytes()).hexdigest()
    main_data,model_data,report=export_model(profile,rig,
        (args.donor_dir/'main.bin').read_bytes(),(args.donor_dir/'character.bin').read_bytes())
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/'main.bin').write_bytes(main_data)
    (args.output_dir/'character.bin').write_bytes(model_data)
    bindings=json.loads((ROOT/'extra_characters/Scorpion/animation_sources.json').read_text())['bindings']
    animations={}
    for slot,binding in bindings.items():
        action=bpy.data.actions.get(binding['action'])
        if action is None:raise ValueError(f'Missing saved Scorpion Action: {binding["action"]}')
        data,animation_report=export_action(profile,rig,action,loop=False)
        animation_report['markers']={marker.name:marker.frame for marker in action.pose_markers}
        destination=args.output_dir/'animations'/f'{slot}.bin';destination.parent.mkdir(exist_ok=True)
        destination.write_bytes(data);animations[slot]=animation_report
    (args.output_dir/'moves_data.asm').write_bytes(build_events(profile,animations))
    source_scene=bpy.data.scenes.get('ScorpionProjectileSource')
    if source_scene is None:raise ValueError('Missing editable projectile geometry scene')
    from mathutils import Matrix
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();geometry={}
    for obj in source_scene.objects:
        role=obj.get('scorpion_projectile_role')
        if role not in ('head','rope') or role in geometry:raise ValueError('Invalid or duplicate spear source role')
        geometry[role]=dict(vertices=[tuple(round(v) for v in conversion@vertex.co) for vertex in obj.data.vertices],
            faces=[tuple(poly.vertices) for poly in obj.data.polygons],
            color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    if set(geometry)!={'head','rope'}:raise ValueError('Both spearhead and rope source meshes required')
    (args.output_dir/'projectile_data.asm').write_bytes(build_projectile(geometry))
    (args.output_dir/'animation-report.json').write_text(json.dumps(animations,indent=2)+'\n')
    report.update(source_blend_sha256=source_hash,asset_origin='actual MK4 N64 Scorpion mesh and diffuse',
                  source_fit=fit_report,
                  custom_spear_implemented=True,live_gameplay_verified=False,animations=animations,
                  projectile_geometry=geometry)
    (args.output_dir/'model-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(args.blend.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('Export changed the authored scene')
    print(json.dumps({k:v for k,v in report.items() if k!='packed_triangles'}))


if __name__=='__main__': main()
