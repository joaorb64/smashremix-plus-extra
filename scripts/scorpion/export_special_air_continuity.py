"""Portable162-file two-clip overlay; old source Actions remain reexportable."""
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
from scripts.scorpion.special_air_contract import BASELINE_MANIFEST,REVIEWED_BLEND,SCHEMA,ADDITIONS,OVERLAYS,PROOF_FILE,validate_proof,authoring,json_record,NATIVE_SHA
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def clear_pose(rig):
    rig.animation_data_clear()
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--proof',type=Path);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve prior matched stages')
    current=verify(PACKAGE);routine=current.get('own_special_air_continuity',False)
    if routine:
        if study!=PACKAGE.resolve()or args.proof:raise ValueError('Installed special-air export requires canonical source only')
        proof=json.loads((PACKAGE/PROOF_FILE).read_text(encoding='utf-8'));source=PACKAGE/'scorpion.blend'
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST or not args.proof:raise ValueError('First continuity stage requires qualified161 subject and explicit collected proof')
        proof=json.loads(args.proof.read_text(encoding='utf-8'));source=Path(authoring(proof)['candidate'])
    prior,author=validate_proof(proof)
    if sha(source)!=REVIEWED_BLEND:raise ValueError('Reviewed b914 source differs')
    snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};managed=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(managed)!=(162 if routine else 161):raise ValueError('Incomplete current matched set')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=v for n,v in{**author['preserved_actions'],**author['new_action_fingerprints']}.items()):raise ValueError('Original52/new2 Action changed')
    for kind,names in author['original_datablock_ids'].items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original unused source IDs missing: '+kind)
    resources,donor_main,donor_model=read_donor(args.rom);main,model,model_report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or model_report['triangles']!=741:raise ValueError('Continuity export changed selected model/main/profile')
    old_bindings=json.loads(proof['prior_bindings_text']);air_proof=json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8'));air_author=json_record(air_proof,'authoring');dash_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    for slot,binding in old_bindings['bindings'].items():
        clear_pose(rig)
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if slot=='DASH_ATTACK':data=dash_clip(data,dash_root)
        elif slot in AIR_MOTIONS:
            r=air_author['original_hidden_roots'].get(slot,{});data=native_clip(slot,data,bytes.fromhex(r.get('original_span_hex','')),bytes.fromhex(r.get('executed_program_hex','')))
        expected=bytes.fromhex(proof['prior_clip_hex'][slot])if slot in SPECIAL_AIR else(PACKAGE/'animations'/f'{slot}.bin').read_bytes()
        if data!=expected:raise ValueError('An original51 source reexport changed: '+slot)
    generated={}
    for slot,row in SPECIAL_AIR.items():
        clear_pose(rig)
        data,entry=export_action(profile,rig,bpy.data.actions[row['action']],loop=False);reference=PACKAGE/'animations'/f'{slot}.bin'if routine else study/'animations'/f'{slot}.bin'
        if data!=reference.read_bytes()or entry['sha256']!=NATIVE_SHA[slot]or entry['duration_ticks']!=row['duration']or{m.name:m.frame for m in bpy.data.actions[row['action']].pose_markers}!=row['markers']:raise ValueError('Reviewed new continuity clip/markers differ: '+slot)
        generated[slot]=data
    for name in managed:
        dst=folder/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)
    shutil.copyfile(source,folder/'scorpion.blend')
    for slot,data in generated.items():(folder/'animations'/f'{slot}.bin').write_bytes(data)
    bindings=copy.deepcopy(old_bindings)
    for slot,row in SPECIAL_AIR.items():bindings['bindings'][slot]['action']=row['action']
    write_json(folder/'animation_sources.json',bindings)
    if not routine:write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_special_air_continuity=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(folder/'animation_sources.json'))
    for slot,row in SPECIAL_AIR.items():manifest['animations'][slot]=dict(sha256=NATIVE_SHA[slot],duration_ticks=row['duration'],markers=row['markers'])
    outputs=set(prior['matched_outputs'])|ADDITIONS;manifest['matched_outputs']={n:(dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))if n in OVERLAYS|ADDITIONS else prior['matched_outputs'][n])for n in sorted(outputs)};write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    if sha(source)!=REVIEWED_BLEND or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only export changed authoritative source inputs')
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},source_sha256=REVIEWED_BLEND,total_native_clips=51,total_source_actions=54,replaced_native_clips=list(SPECIAL_AIR),native_parameter_rows_unchanged=True,model_triangles=741,protected156_prior_files_RAW_exact=True,all49_other_native_clips_exact=True,all52_original_source_actions_and51_reexports_exact=True,main_and_all_runtimes_data_physics_voice_profile_RAW_exact=True,qualified_old_two_BINs_embedded=True,routine_export_requires_canonical_source_only=True,ignored_artifacts_required_for_routine=False,fresh_native_capture_and_portability_pending=True,live_gameplay_verified=False)
    write_json(folder/'report.json',report);print(json.dumps(dict(stage=str(folder),matched=len(report['files']),references=len(report['reference_files']),clips=51,source_sha256=REVIEWED_BLEND)))


if __name__=='__main__':main()
