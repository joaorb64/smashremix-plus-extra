"""Portable165-file parameter-only taunt overlay; old51 source/BINs exact."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,assert_preserved,action_fingerprint
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.taunt_contract import SCHEMA,REVIEWED_BLEND,NATIVE_SHA,PROOF_FILE,OVERLAYS,ADDITIONS,validate_proof,authoring,BASELINE_MANIFEST
from scripts.scorpion.taunt_data import ACTION,DURATION,MARKERS
from scripts.scorpion.taunt_moves import integration,main_overlay,binding
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def clear(rig):
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--proof',type=Path);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Keep all prior stages')
    current=verify(PACKAGE);routine=current.get('own_taunt',False)
    if routine:
        if study!=PACKAGE.resolve()or args.proof:raise ValueError('Installed taunt routine export uses canonical source only')
        proof=json.loads((PACKAGE/PROOF_FILE).read_text(encoding='utf-8'));source=PACKAGE/'scorpion.blend'
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST or not args.proof:raise ValueError('First taunt stage requires qualified162 subject and collected proof')
        proof=json.loads(args.proof.read_text(encoding='utf-8'));source=Path(authoring(proof)['candidate'])
    prior,author=validate_proof(proof)
    if sha(source)!=REVIEWED_BLEND:raise ValueError('Reviewed8843 source differs')
    snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};managed=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(managed)!=(165 if routine else 162):raise ValueError('Incomplete current matched source')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in{**author['preserved_actions'],**author['new_action_fingerprints']}.items()):raise ValueError('Original54/new1 Action changed')
    for kind,names in author['original_datablock_ids'].items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved unused source IDs missing: '+kind)
    resources,donor_main,donor_model=read_donor(args.rom);main,model,model_report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or model_report['triangles']!=741:raise ValueError('Taunt changed selected model/main/profile')
    old_bindings=json.loads(proof['prior_bindings_text']);air=json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8'));air_author=json_record(air,'authoring');root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    for slot,row in old_bindings['bindings'].items():
        clear(rig);body,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,root)
        elif slot in AIR_MOTIONS:
            r=air_author['original_hidden_roots'].get(slot,{});body=native_clip(slot,body,bytes.fromhex(r.get('original_span_hex','')),bytes.fromhex(r.get('executed_program_hex','')))
        if body!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes()or sha(PACKAGE/'animations'/f'{slot}.bin')!=prior['animations'][slot]['sha256']:raise ValueError('Taunt changed old51 source/native export: '+slot)
    clear(rig);data,entry=export_action(profile,rig,bpy.data.actions[ACTION],loop=False);reference=PACKAGE/'animations/TAUNT.bin'if routine else study/'animations/TAUNT.bin'
    if data!=reference.read_bytes()or entry['sha256']!=NATIVE_SHA or entry['duration_ticks']!=DURATION or {m.name:m.frame for m in bpy.data.actions[ACTION].pose_markers}!=MARKERS:raise ValueError('Reviewed new TAUNT/clock/markers differ')
    for name in managed:
        dst=folder/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)
    shutil.copyfile(source,folder/'scorpion.blend');(folder/'animations/TAUNT.bin').write_bytes(data);(folder/'ScorpionTaunt.asm').write_bytes(integration());(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode('utf-8')))
    bindings=copy.deepcopy(old_bindings);bindings['bindings']['TAUNT']=binding();write_json(folder/'animation_sources.json',bindings)
    if not routine:write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_taunt=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(folder/'animation_sources.json'));manifest['animations']['TAUNT']=dict(sha256=NATIVE_SHA,duration_ticks=DURATION,markers=MARKERS)
    outputs=set(prior['matched_outputs'])|ADDITIONS;manifest['matched_outputs']={n:(dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))if n in OVERLAYS|ADDITIONS else prior['matched_outputs'][n])for n in sorted(outputs)};manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'ScorpionTaunt.asm':content_sha(folder/'ScorpionTaunt.asm')});write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    if sha(source)!=REVIEWED_BLEND or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only taunt export changed canonical inputs')
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},source_sha256=REVIEWED_BLEND,total_native_clips=52,total_source_actions=55,new_native_clips=['TAUNT'],new_native_parameter_rows=1,native_triangles=741,protected158_prior_files_RAW_exact=True,all51_old_source_native_reexports_exact=True,all54_original_source_fingerprints_exact=True,old_callbacks_inputs_physics_voice_profile_and_root_programs_unchanged=True,taunt_command_nonloop_authentic_voice_at12_and_native_flag60=True,donor_voice_model_events_removed=True,historical_subjects_explicit_and_unmodified=True,routine_requires_canonical_source_only=True,ignored_artifacts_required_for_routine=False,fresh_compiled_voice_runtime_resource_heap_and_boot_pending=True,live_gameplay_verified=False)
    write_json(folder/'report.json',report);print(json.dumps(dict(stage=str(folder),managed=len(report['files']),references=len(report['reference_files']),clips=52,source_sha256=REVIEWED_BLEND)))


if __name__=='__main__':main()
