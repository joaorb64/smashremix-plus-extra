"""Portable51-clip/161-file air layer; exact protected145+old41 native inputs."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,assert_preserved,action_fingerprint
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.air_contract import BASELINE_MANIFEST,REVIEWED_BLEND,SCHEMA,ADDITIONS,validate_proof,authoring,json_record
from scripts.scorpion.air_moves import integration,main_overlay,binding_rows
from scripts.scorpion.air_data import AIR_MOTIONS,action_name,markers
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--proof',type=Path);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve prior stage attempts')
    current=verify(PACKAGE);routine=current.get('own_air_motions',False)
    if routine:
        if study!=PACKAGE.resolve()or args.proof:raise ValueError('Installed air routine export uses canonical source only')
        proof=json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8'));source=PACKAGE/'scorpion.blend'
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST or not args.proof:raise ValueError('First air stage requires qualified149 subject and explicit collected proof')
        proof=json.loads(args.proof.read_text(encoding='utf-8'));source=Path(authoring(proof)['candidate'])
    prior,author=validate_proof(proof);audit=json_record(proof,'audit')
    if sha(source)!=REVIEWED_BLEND:raise ValueError('Reviewed saved air source differs')
    snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};managed=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(managed)!=(161 if routine else 149):raise ValueError('Incomplete current managed source set')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets'])
    for name,value in{**author['preserved_actions'],**author['new_action_fingerprints']}.items():
        if action_fingerprint(bpy.data.actions[name])!=value:raise ValueError('An original42/new10 editable Action changed')
    for kind,names in author['original_datablock_ids'].items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved original unused source IDs missing: '+kind)
    resources,donor_main,donor_model=read_donor(args.rom);main,model,model_report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or model_report['triangles']!=741:raise ValueError('Air motion export changed actual selected MK4 model/main/profile')
    old_bindings=json.loads(proof['prior_bindings_text']);dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    for slot,binding in old_bindings['bindings'].items():
        body,entry=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);data=dash_clip(body,dash_root)if slot=='DASH_ATTACK'else body
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes()or sha(PACKAGE/'animations'/f'{slot}.bin')!=prior['animations'][slot]['sha256']:raise ValueError('Air motion changed old41/native C0 bytes: '+slot)
    generated={}
    for slot,row in AIR_MOTIONS.items():
        body,entry=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop']);root=author['original_hidden_roots'].get(slot,{});data=native_clip(slot,body,bytes.fromhex(root.get('original_span_hex','')),bytes.fromhex(root.get('executed_program_hex','')));expected=audit['new_clips'][slot];actual_markers={m.name:m.frame for m in bpy.data.actions[action_name(slot)].pose_markers};reference=PACKAGE/'animations'/f'{slot}.bin'if routine else study/'animations'/f'{slot}.bin'
        if data!=reference.read_bytes()or entry['sha256']!=expected['strict_body_sha256']or entry['duration_ticks']!=row['duration']or actual_markers!=markers(slot):raise ValueError('Reviewed source/body/mixed-root export differs: '+slot)
        generated[slot]=data
    for name in managed:
        target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,target)
    shutil.copyfile(source,folder/'scorpion.blend')
    for slot,data in generated.items():(folder/'animations'/f'{slot}.bin').write_bytes(data)
    (folder/'ScorpionAirMotions.asm').write_bytes(integration());(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode('utf-8')));bindings=copy.deepcopy(old_bindings);bindings['bindings'].update(binding_rows());write_json(folder/'animation_sources.json',bindings)
    if not routine:write_json(folder/'air-source.json',proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_air_motions=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(folder/'animation_sources.json'))
    for slot,row in AIR_MOTIONS.items():manifest['animations'][slot]=dict(sha256=sha(folder/'animations'/f'{slot}.bin'),duration_ticks=row['duration'],markers=markers(slot))
    outputs=set(prior['matched_outputs'])|ADDITIONS;manifest['matched_outputs']={n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))for n in sorted(outputs)};manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'ScorpionAirMotions.asm':content_sha(folder/'ScorpionAirMotions.asm')});write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    if sha(source)!=REVIEWED_BLEND or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Authoritative air inputs changed during stage')
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},source_sha256=REVIEWED_BLEND,total_native_clips=51,new_native_clips=list(AIR_MOTIONS),new_native_parameter_rows=11,total_source_actions=52,native_triangles=741,native_body_bytes=len(model),original41_native_bytes_exact=True,original42_source_actions_exact=True,protected145_nonoverlay_inputs_RAW_exact=True,historical_proof_json_RAW_exact=True,native_movement_scripts_callbacks_inputs_physics_preserved=True,original_three_hidden_program_spans_RAW_exact=True,source_native_world_and_visual_proof_embedded=True,routine_export_requires_canonical_only=True,ignored_artifacts_required_for_routine=False,native_capture_and_heap_pending=True,live_gameplay_verified=False)
    write_json(folder/'report.json',report);print(json.dumps(dict(stage=str(folder),files=len(report['files']),references=len(report['reference_files']),clips=51,source_sha256=REVIEWED_BLEND)))


if __name__=='__main__':main()
