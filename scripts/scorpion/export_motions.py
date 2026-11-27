"""Portable41-clip/149-file source layer; reproduce exact old33 assets and reviewed8 motions."""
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
from scripts.scorpion.motion_contract import BASELINE_MANIFEST,REVIEWED_BLEND,SCHEMA,ADDITIONS,collect_study,validate_proof
from scripts.scorpion.motion_moves import integration,main_overlay,binding_rows
from scripts.scorpion.motion_data import MOTIONS,action_name
from scripts.scorpion.dash_layout import native_clip
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve prior complete stage/evidence')
    current=verify(PACKAGE);routine=current.get('own_major_motions',False)
    if routine:
        if study!=PACKAGE.resolve():raise ValueError('Installed ground-motion routine export accepts canonical source only')
        proof=json.loads((PACKAGE/'motion-source.json').read_text(encoding='utf-8'));source=PACKAGE/'scorpion.blend'
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('First stage requires qualified139-file dash baseline')
        proof=collect_study(PACKAGE,study);source=Path(json.loads(proof['records']['authoring']['text'])['candidate'])
    prior,author=validate_proof(proof)
    if sha(source)!=REVIEWED_BLEND:raise ValueError('Reviewed saved source differs')
    snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};managed=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(managed)!=(149 if routine else 139):raise ValueError('Incomplete current managed source set')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets']);dash=author['dash_transition_refinement']
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in dash['preserved_other41_action_fingerprints'].items())or action_fingerprint(bpy.data.actions[action_name('DASH')])!=dash['dash_action_fingerprint']:raise ValueError('Reviewed42 editable Action curves differ')
    for kind,names in author['original_datablock_ids'].items():
        if set(names)-{x.name for x in getattr(bpy.data,kind)}:raise ValueError('Retained original source ID missing: '+kind)
    resources,donor_main,donor_model=read_donor(args.rom);main,model,model_report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or model_report['triangles']!=741:raise ValueError('Major motion export changed actual MK4 model/main/profile')
    old_bindings=json.loads(proof['prior_bindings_text']);root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text())['root_script_hex'])
    for slot,binding in old_bindings['bindings'].items():
        data,entry=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);data=native_clip(data,root)if slot=='DASH_ATTACK'else data
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes()or sha(PACKAGE/'animations'/f'{slot}.bin')!=prior['animations'][slot]['sha256']:raise ValueError('Major motion export changed accepted33/C0 clip: '+slot)
    generated={}
    for slot,row in MOTIONS.items():
        data,entry=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop']);expected=author['animation_reports'][slot];actual_markers={m.name:m.frame for m in bpy.data.actions[action_name(slot)].pose_markers}
        reference=PACKAGE/'animations'/f'{slot}.bin'if routine else study/'animations'/f'{slot}.bin'
        if data!=reference.read_bytes()or entry['sha256']!=expected['sha256']or entry['duration_ticks']!=row['duration']or actual_markers!=expected['markers']:raise ValueError('Reviewed source/native motion differs: '+slot)
        generated[slot]=data
    for name in managed:
        target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,target)
    shutil.copyfile(source,folder/'scorpion.blend')
    for slot,data in generated.items():(folder/'animations'/f'{slot}.bin').write_bytes(data)
    (folder/'ScorpionMotions.asm').write_bytes(integration());(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode('utf-8')))
    bindings=copy.deepcopy(old_bindings);bindings['bindings'].update(binding_rows());write_json(folder/'animation_sources.json',bindings)
    if not routine:write_json(folder/'motion-source.json',proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_major_motions=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(folder/'animation_sources.json'))
    for slot,row in MOTIONS.items():manifest['animations'][slot]=dict(sha256=sha(folder/'animations'/f'{slot}.bin'),duration_ticks=row['duration'],markers=author['animation_reports'][slot]['markers'])
    outputs=set(prior['matched_outputs'])|ADDITIONS;manifest['matched_outputs']={n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))for n in sorted(outputs)}
    manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'ScorpionMotions.asm':content_sha(folder/'ScorpionMotions.asm')});write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    if sha(source)!=REVIEWED_BLEND or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Authoritative inputs changed during ground-motion stage')
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},
        source_sha256=REVIEWED_BLEND,total_native_clips=41,new_native_clips=list(MOTIONS),native_triangles=741,native_body_bytes=len(model),original33_native_bytes_exact=True,original34_source_actions_exact=True,all_original139_inputs_protected_except_declared_overlays=True,
        historical_proof_json_raw_exact=True,native_movement_scripts_callbacks_physics_preserved=True,source_native_and_visual_proof_embedded=True,routine_export_requires_canonical_only=True,ignored_artifacts_required_for_routine=False,native_heap_runtime_capture_pending=True,live_gameplay_verified=False)
    write_json(folder/'report.json',report);print(json.dumps(dict(stage=str(folder),files=len(report['files']),references=len(report['reference_files']),clips=41,source_sha256=REVIEWED_BLEND)))


if __name__=='__main__':main()
