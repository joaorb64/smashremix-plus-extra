"""Portable33-clip dash overlay; retain historical32-clip evidence byte-for-byte."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages')]
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,assert_preserved,action_fingerprint
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.dash_contract import BASELINE_MANIFEST,OVERLAYS,ADDITIONS
from scripts.scorpion.dash_layout import native_clip,FLAGS,DASH,markers
from scripts.scorpion.dash_moves import moves,integration,main_overlay
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Choose a fresh matched stage')
    current=verify(PACKAGE);routine=current.get('own_native_dash',False)
    if routine:
        if study!=PACKAGE.resolve():raise ValueError('Installed dash routine export uses canonical source only')
        proof=json.loads((PACKAGE/'dash-source.json').read_text());author=proof['authoring'];prior=json.loads(proof['prior_manifest_text']);source=PACKAGE/'scorpion.blend';body=bytes.fromhex(proof['body_animation_hex']);root=bytes.fromhex(proof['root_script_hex'])
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('Explicit qualified32-clip baseline required')
        author=json.loads((study/'authoring.json').read_text());source=Path(author['candidate']);prior=current;body=(study/'body-animation.bin').read_bytes();data=(study/'animations/DASH_ATTACK.bin').read_bytes()
        offsets=[(int.from_bytes(data[i*4:i*4+4],'big')&65535)*4 for i in range(2)];root=data[offsets[0]:offsets[1]]
        proof=dict(schema='scorpion-dash-source-bridge-v1',candidate='scorpion.blend',candidate_sha256=author['candidate_sha256'],authoring=author,
            prior_manifest_text=(PACKAGE/'source-manifest.json').read_bytes().decode(),prior_main_text=(PACKAGE/'main.asm').read_bytes().decode(),prior_bindings_text=(PACKAGE/'animation_sources.json').read_bytes().decode(),
            body_animation_hex=body.hex(),root_script_hex=root.hex(),packed_dash_audit=json.loads((study/'packed-dash-audit.json').read_text()),dash_tuning=DASH)
    if sha(source)!=author['candidate_sha256']:raise ValueError('Reviewed dash scene differs')
    snapshot={str(p.relative_to(PACKAGE)).replace('\\','/'):sha(p)for p in PACKAGE.rglob('*')if p.is_file()}
    for name,h in author['canonical_package_sha256'].items():
        if (not routine or name not in OVERLAYS)and snapshot[name]!=h:raise ValueError('Dash baseline reference changed: '+name)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in author['preserved_actions'].items()):raise ValueError('Dash changed one of33 prior source Actions')
    resources,donor_main,donor_model=read_donor(args.rom);main,model,model_report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or model_report['triangles']!=741:raise ValueError('Dash changed actual MK4 model/main/profile')
    bindings=json.loads(proof['prior_bindings_text'])
    for slot,binding in bindings['bindings'].items():
        data,report=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Dash re-export changed accepted32 native clips: '+slot)
    exported,report=export_action(profile,rig,bpy.data.actions['SCORPION_DASH_ATTACK'],loop=False)
    report['markers']={m.name:m.frame for m in bpy.data.actions['SCORPION_DASH_ATTACK'].pose_markers}
    if exported!=body or report['markers']!=markers()or report['duration_ticks']!=40:raise ValueError('Dash actual source/native body or finite timing differs')
    native=native_clip(exported,root)
    if not routine and native!=(study/'animations/DASH_ATTACK.bin').read_bytes():raise ValueError('Reviewed mixed26 payload differs')
    for name in snapshot:
        target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,target)
    shutil.copyfile(source,folder/'scorpion.blend');(folder/'animations/DASH_ATTACK.bin').write_bytes(native)
    (folder/'ScorpionDash.asm').write_bytes(integration());(folder/'dash_data.asm').write_bytes(moves(proof['packed_dash_audit']));(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode()))
    bindings['bindings']['DASH_ATTACK']=dict(action='SCORPION_DASH_ATTACK',loop=False,native_flags=FLAGS,native_roles=[1,*range(4,29)])
    (folder/'animation_sources.json').write_text(json.dumps(bindings,indent=2)+'\n');(folder/'dash-source.json').write_text(json.dumps(proof,indent=2)+'\n')
    manifest=copy.deepcopy(prior);manifest.update(schema='scorpion-mk4-matched-dash-v8',own_native_dash=True,blend_sha256=sha(source),bindings_sha256=sha(folder/'animation_sources.json'))
    manifest['animations']['DASH_ATTACK']=dict(sha256=sha(folder/'animations/DASH_ATTACK.bin'),duration_ticks=40,markers=markers())
    outputs=set(prior['matched_outputs'])|ADDITIONS
    manifest['matched_outputs']={n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))for n in sorted(outputs)}
    manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'ScorpionDash.asm':content_sha(folder/'ScorpionDash.asm')})
    (folder/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');verify(folder,stage=True)
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Dash input changed during stage')
    result=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},
        reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},
        source_sha256=sha(source),total_native_clips=33,new_native_clips=['DASH_ATTACK'],native_triangles=741,native_body_bytes=len(model),native_flags=FLAGS,
        root_copy_exact=True,body_root_carry_baked=False,original32_native_bytes_exact=True,original33_source_actions_exact=True,old_proof_json_raw_exact=True,original_body_spears_callout_exact=True,live_gameplay_verified=False)
    (folder/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(stage=str(folder),files=len(result['files']),references=len(result['reference_files']),clips=33,source_sha256=sha(source))))


if __name__=='__main__':main()
