"""Blender-only source-authoritative export of the two accepted entry Actions.

Full package/Pillow verification happens on the host. Blender uses its own
NumPy and pinned host proof; it neither imports verification nor saves source.
"""
import argparse,json,os,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import sha,assert_preserved,action_fingerprint
from scripts.scorpion.entrance_data import ENTRY,MARKERS
from scripts.scorpion.entrance_native16 import native_clip
from scripts.blitz_humanoid.export_animation import export_action


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser();p.add_argument('--host-preflight',type=Path,required=True);p.add_argument('--host-preflight-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output_dir.exists():raise FileExistsError('Preserve every source export attempt')
    if sha(args.host_preflight)!=args.host_preflight_sha256:raise ValueError('Pinned host preflight changed')
    host=json.loads(args.host_preflight.read_text(encoding='utf-8'));source=Path(host['source']);package=Path(host['package']);proof=host['entry_proof'];author=json.loads(proof['records']['authoring']['text']);baseline=host['package_RAW_sha256']
    if not host['full_host_package_verification_passed']or sha(source)!=host['source_sha256']or host['source_sha256']!=author['candidate_sha256']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Verified host/source/package subject changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];assert_preserved(author['preserved_assets']);profile=json.loads((package/'profile.json').read_text(encoding='utf-8'))
    if len(author['preserved_actions'])!=59 or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in{**author['preserved_actions'],**author['new_action_fingerprints']}.items()):raise ValueError('Old59/new2 source curves differ')
    args.output_dir.mkdir(parents=True);rows={}
    for slot,row in ENTRY.items():
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions[row['action']];body,report=export_action(profile,rig,action,loop=False);native=native_clip(body,row['duration_ticks']);accepted=author['animation_reports'][slot]
        if body!=bytes.fromhex(proof['strict_body_hex'][slot])or report['sha256']!=accepted['strict_body_sha256']or report['duration_ticks']!=row['duration_ticks']or report['loop']or{m.name:m.frame for m in action.pose_markers}!=MARKERS[slot]:raise ValueError('Actual canonical Action export differs from accepted strict body: '+slot)
        body_path=args.output_dir/(slot+'.body.bin');path=args.output_dir/(slot+'.bin');body_path.write_bytes(body);path.write_bytes(native)
        if sha(path)!=accepted['native_sha256']:raise ValueError('Actual source/neutral16 native wrapper differs')
        rows[slot]=dict(source_action=row['action'],strict_body_sha256=sha(body_path),native_sha256=sha(path),body_bytes=len(body),native_bytes=len(native),source_export=report)
    assert_preserved(author['preserved_assets'])
    if sha(source)!=host['source_sha256']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Read-only entry source export changed source/package')
    (args.output_dir/'body-export.json').write_text(json.dumps(dict(source_sha256=sha(source),source_saved=False,actual_Blender_reexported_Actions=2,old59_and_new2_fingerprints_exact=True,full_package_Pillow_verification_on_host=True,Blender_stock_NumPy=True,host_preflight_sha256=sha(args.host_preflight),rows=rows),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(actual_source_Actions=2,source_saved=False)))


if __name__=='__main__':main()
