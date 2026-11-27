"""Host-verified181 entry stage; canonical Blender source exports the new clips."""
import argparse,copy,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.entrance_contract import SCHEMA,PROOF_FILE,SOURCE_SHA,OVERLAYS,ADDITIONS,collect_study,validate_proof
from scripts.scorpion.entrance_data import ENTRY,MARKERS
from scripts.scorpion.entrance_moves import integration,main_overlay,binding


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def export(package,folder,*,study=None,capture=None,blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'):
    from scripts.scorpion.verify_specials import verify,logical_bytes
    package=Path(package).resolve();folder=Path(folder).resolve();work=folder.parent
    if folder.exists():raise FileExistsError('Preserve all previous entry stages')
    current=verify(package);routine=current.get('own_grounded_entry',False)
    if routine:
        if study is not None or capture is not None:raise ValueError('Entry routine export uses canonical source only')
        proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));source=package/'scorpion.blend'
    else:
        if study is None or capture is None:raise ValueError('First entry stage requires accepted source/native/visual and qualified177 capture')
        proof=collect_study(package,study,capture);source=Path(json.loads(proof['records']['authoring']['text'])['candidate'])
    prior,r=validate_proof(proof);names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'};baseline={n:sha(package/n)for n in names}
    if len(names)!=(181 if routine else 177)or sha(source)!=SOURCE_SHA:raise ValueError('Incomplete source-authoritative current package')
    work.mkdir(parents=True,exist_ok=True);host=work/'entry-host-preflight.json'
    write_json(host,dict(full_host_package_verification_passed=True,verified_manifest=current,package=str(package),package_RAW_sha256=baseline,source=str(source),source_sha256=SOURCE_SHA,entry_proof=proof));body_dir=work/'entry-source-export'
    command=[str(blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1','--python','scripts/scorpion/export_entrance_body.py','--','--host-preflight',str(host),'--host-preflight-sha256',sha(host),'--output-dir',str(body_dir)]
    with(work/'entry-source-export.stdout.log').open('w',encoding='utf-8')as stdout,(work/'entry-source-export.stderr.log').open('w',encoding='utf-8')as stderr:run=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
    if run.returncode:raise RuntimeError('Source-authoritative entry export failed; preserve body/log outputs')
    exported=json.loads((body_dir/'body-export.json').read_text(encoding='utf-8'))
    if exported['actual_Blender_reexported_Actions']!=2 or exported['source_sha256']!=SOURCE_SHA or exported['source_saved']:raise ValueError('Actual two-Action source reexport required')
    for n in names:
        target=folder/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/n,target)
    shutil.copyfile(source,folder/'scorpion.blend');(folder/'main.asm').write_bytes(main_overlay(proof['prior_main_text'].encode('utf-8')));(folder/'ScorpionEntrance.asm').write_bytes(integration())
    bindings=json.loads(proof['prior_bindings_text']);bindings['bindings'].update({s:binding(s)for s in ENTRY});write_json(folder/'animation_sources.json',bindings)
    for slot in ENTRY:shutil.copyfile(body_dir/(slot+'.bin'),folder/'animations'/f'{slot}.bin')
    if not routine:write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(current if routine else prior);manifest.update(schema=SCHEMA,own_grounded_entry=True,blend_sha256=SOURCE_SHA,bindings_sha256=sha(folder/'animation_sources.json'));manifest['animations'].update({s:dict(sha256=sha(folder/'animations'/f'{s}.bin'),duration_ticks=row['duration_ticks'],markers=MARKERS[s])for s,row in ENTRY.items()})
    for n in(OVERLAYS-{'source-manifest.json'})|ADDITIONS:manifest['matched_outputs'][n]=dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))
    manifest['runtime_sources'].update({'main.asm':content_sha(folder/'main.asm'),'ScorpionEntrance.asm':content_sha(folder/'ScorpionEntrance.asm')});write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    inputs=r['qualified_inputs'];protected=set(inputs)-OVERLAYS
    if len(protected)!=173 or any(sha(folder/n)!=inputs[n]for n in protected)or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Entry changed protected qualified input RAW or live source')
    outputs=set(manifest['matched_outputs'])|{'source-manifest.json'};report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(outputs)},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in manifest['reference_files']},source_sha256=SOURCE_SHA,total_native_clips=58,total_source_actions=61,protected173_prior_files_RAW_exact=True,all59_old_Actions_and56_native_clips_exact=True,actual_Blender_source_reexports=2,overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),native_triangles=741,original_entry_callbacks_physics_map_unchanged=True,quiet_owned_events=True,neutral16_root_source_authoritative=True,fresh_compiled_File_native_resource_heap_boot_pending=True,source_saved=False,live_gameplay_verified=False)
    write_json(folder/'report.json',report);return report


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--study',type=Path);p.add_argument('--capture',type=Path);args=p.parse_args();r=export(args.package,args.output_dir,study=args.study,capture=args.capture);print(json.dumps(dict(stage=str(args.output_dir),clips=r['total_native_clips'])))


if __name__=='__main__':main()
