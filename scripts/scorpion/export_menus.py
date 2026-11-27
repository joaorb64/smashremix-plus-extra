"""Portable171-file quiet-menu overlay; all52 old source/native clips exact."""
import argparse,copy,json,os,shutil,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,assert_preserved,action_fingerprint
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.menu_contract import SCHEMA,PROOF_FILE,BASELINE_MANIFEST,REVIEWED_BLEND,NATIVE_SHA,OVERLAYS,ADDITIONS,authoring,validate_proof
from scripts.scorpion.menu_data import MENU,MARKERS
from scripts.scorpion.menu_moves import integration,main_overlay,binding
from scripts.scorpion.air_data import AIR_MOTIONS
from scripts.scorpion.air_layout import native_clip
from scripts.scorpion.air_contract import json_record
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def clear(rig):
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing outer lease')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--proof',type=Path);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64');args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Keep every preceding stage')
    current=verify(PACKAGE);routine=current.get('own_menu_presentation',False)
    if routine:
        if study!=PACKAGE.resolve()or args.proof:raise ValueError('Installed menu routine uses canonical source only')
        proof=json.loads((PACKAGE/PROOF_FILE).read_text(encoding='utf-8'));source=PACKAGE/'scorpion.blend'
    else:
        if sha(PACKAGE/'source-manifest.json')!=BASELINE_MANIFEST or not args.proof:raise ValueError('First menu stage requires qualified165 subject and actual reviewed proof')
        proof=json.loads(args.proof.read_text(encoding='utf-8'));source=Path(authoring(proof)['candidate'])
    prior,author=validate_proof(proof)
    if sha(source)!=REVIEWED_BLEND:raise ValueError('Reviewed8cd4 source differs')
    baseline={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};managed=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(managed)!=(171 if routine else 165):raise ValueError('Complete current matched inventory required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(author['preserved_assets'])
    for name,h in{**author['preserved_actions'],**author['new_action_fingerprints']}.items():
        if action_fingerprint(bpy.data.actions[name])!=h:raise ValueError('Original55/new4 saved source Action changed: '+name)
    for kind,names in author['original_datablock_ids'].items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Original unused source datablock purged: '+kind)
    unused,donor_main,donor_model=read_donor(args.rom);main,model,report=export_model(profile,rig,donor_main,donor_model)
    if main!=(PACKAGE/'main.bin').read_bytes()or model!=(PACKAGE/'character.bin').read_bytes()or report['triangles']!=741:raise ValueError('Menu changed selected native model/main/profile')
    old_bindings=json.loads(proof['prior_bindings_text']);air_author=json_record(json.loads((PACKAGE/'air-source.json').read_text(encoding='utf-8')),'authoring');root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    for slot,row in old_bindings['bindings'].items():
        clear(rig);body,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':body=dash_clip(body,root)
        elif slot in AIR_MOTIONS:
            r=air_author['original_hidden_roots'].get(slot,{});body=native_clip(slot,body,bytes.fromhex(r.get('original_span_hex','')),bytes.fromhex(r.get('executed_program_hex','')))
        if body!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes()or sha(PACKAGE/'animations'/f'{slot}.bin')!=prior['animations'][slot]['sha256']:raise ValueError('Menu changed old52 source/native clip: '+slot)
    new={}
    for slot,row in MENU.items():
        clear(rig);data,entry=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);path=PACKAGE/'animations'/f'{slot}.bin'if routine else study/'animations'/f'{slot}.bin'
        if data!=path.read_bytes()or entry['sha256']!=NATIVE_SHA[slot]or entry['duration_ticks']!=row['duration_ticks']or{m.name:m.frame for m in bpy.data.actions[row['action']].pose_markers}!=MARKERS[slot]:raise ValueError('Reviewed menu native/clock/markers differ: '+slot)
        new[slot]=data
    for name in managed:
        dst=folder/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)
    shutil.copyfile(source,folder/'scorpion.blend');(folder/'menus_data.asm').write_bytes(integration());(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode('utf-8')))
    for slot,data in new.items():(folder/'animations'/f'{slot}.bin').write_bytes(data)
    bindings=copy.deepcopy(old_bindings);bindings['bindings'].update({s:binding(s)for s in MENU});write_json(folder/'animation_sources.json',bindings)
    if not routine:write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_menu_presentation=True,blend_sha256=REVIEWED_BLEND,bindings_sha256=sha(folder/'animation_sources.json'))
    manifest['animations'].update({s:dict(sha256=NATIVE_SHA[s],duration_ticks=MENU[s]['duration_ticks'],markers=MARKERS[s])for s in MENU});outputs=set(prior['matched_outputs'])|ADDITIONS
    manifest['matched_outputs']={n:(dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))if n in OVERLAYS|ADDITIONS else prior['matched_outputs'][n])for n in sorted(outputs)}
    manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'menus_data.asm':content_sha(folder/'menus_data.asm')});write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    protected=author['canonical_package_sha256']
    if len(set(protected)-OVERLAYS)!=161 or any(sha(folder/n)!=h for n,h in protected.items()if n not in OVERLAYS):raise ValueError('First qualified161 protected RAW inputs changed in menu stage')
    if sha(source)!=REVIEWED_BLEND or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only menu export changed canonical inputs')
    result=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs|{'source-manifest.json'})},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in prior['reference_files']},
        source_sha256=REVIEWED_BLEND,total_native_clips=56,total_source_actions=59,new_native_clips=list(MENU),new_native_parameter_rows=list(range(6)),native_triangles=741,
        protected161_prior_files_RAW_exact=True,all52_old_source_native_reexports_exact=True,all55_original_source_fingerprints_exact=True,old_gameplay_callbacks_inputs_physics_voice_profile_roots_and_other9menu_rows_unchanged=True,
        menu0_reuses_owned275_idle=True,menu3and4_share_selected=True,menu1to5_quiet_END_events=True,measured_finite120_and_loop36_NULL_terminal_semantics_preserved=True,
        historical_subjects_explicit_and_unmodified=True,routine_requires_canonical_source_only=True,ignored_artifacts_required_for_routine=False,fresh_compiled_menu_resource_heap_and_boot_pending=True,live_gameplay_verified=False)
    write_json(folder/'report.json',result);print(json.dumps(dict(stage=str(folder),managed=len(result['files']),references=len(result['reference_files']),clips=56,source_sha256=REVIEWED_BLEND)))


if __name__=='__main__':main()
