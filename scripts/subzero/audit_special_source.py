"""Audit actual saved candidate versus selected source, including all shader data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero.source_contract import snapshot,compare
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.source=args.source.resolve();args.candidate=args.candidate.resolve();args.output=args.output.resolve()
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in (args.source,args.candidate)};package=ROOT/'extra_characters/SubZero';profile=load_profile(package/'profile.json')
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False);before=snapshot();zero={k:[v.name for v in getattr(bpy.data,k)if v.users==0]for k in before['ids']}
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate),load_ui=False);after=snapshot();diff=compare(before,after);rig=bpy.data.objects['HumanoidRig'];native={}
    for slot in ('IDLE','ICE_SHOT_GROUND','ICE_SHOT_AIR'):
        data,unused=export_action(profile,rig,bpy.data.actions['SUBZERO_'+slot],loop=slot=='IDLE');expected=(package/'animations'/(slot+'.bin')).read_bytes()
        native[slot]=dict(sha256=hashlib.sha256(data).hexdigest(),exact=data==expected)
    report=dict(source=str(args.source),candidate=str(args.candidate),hashes=hashes,source_zero_user_ids=zero,differences=diff,original_native_clips=native,
        material_and_node_defaults_including_unlinked_inputs=True,nodeless_material_rgba_included=True,all_original_datablocks_present=not diff)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    if any(hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h for p,h in hashes.items()):raise ValueError('Read-only source audit changed a scene')
    if diff or any(not r['exact']for r in native.values()):raise ValueError('Saved source candidate differs from originals: '+json.dumps(diff))
    print(json.dumps(dict(status='saved_originals_exact',materials=len(before['materials']),images=len(before['images']),old_actions=len(before['actions']))))


if __name__=='__main__':main()
