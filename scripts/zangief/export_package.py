"""Read the saved Zangief scene and export a matched native baseline package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=ROOT/'extra_characters/Zangief'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    binding=json.loads((package/'animation_sources.json').read_text())['IDLE']
    animation,animation_report=export_action(profile,rig,bpy.data.actions[binding['action']],loop=True)
    if len(model_data)>=0x3FFFC:raise ValueError('Zangief model exceeds resource limit')
    files={'main.bin':main_data,'character.bin':model_data,'animations/IDLE.bin':animation}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(character='Zangief',status='native_baseline_offline_export',
        model_source_kind='acquired CadNav mesh, reduced and fitted',signature_spd_lariat='pending',
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        model=model,animation=animation_report,files={name:dict(bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(character='Zangief',model_bytes=len(model_data),
                         triangles=model['triangles'],idle_bytes=len(animation))))


if __name__=='__main__':main()
