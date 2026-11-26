"""Measure native budget from the review candidate; never install or save it."""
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


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--donor',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath)
    before=hashlib.sha256(source.read_bytes()).hexdigest();profile=load_profile(ROOT/'extra_characters/SubZero/profile.json')
    main,body,report=export_model(profile,bpy.data.objects['HumanoidRig'],
        (args.donor/'main.bin').read_bytes(),(args.donor/'character.bin').read_bytes())
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Preflight changed reviewed scene')
    result=dict(candidate_sha256=before,native_body_bytes=len(body),resource_limit=0x3FFFC,
        triangles=report['triangles'],textures=report['textures'],
        texture_payload_count=len(report['textures']),texture_payload_bytes=sum(x['bytes'] for x in report['textures']),
        source_saved=False,installed=False,preflight_only=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
