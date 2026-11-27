"""Host-only177-file icon overlay; existing174 source and gameplay bytes exact."""
import argparse,copy,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.icon_contract import SCHEMA,PROOF_FILE,BASELINE_MANIFEST,SOURCE_SHA,ADDITIONS,PNG_SHA,collect_study,validate_proof,validate_image
from scripts.scorpion.verify_specials import verify,logical_bytes


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def export(package,folder,*,study=None,capture=None):
    package=Path(package).resolve();folder=Path(folder).resolve()
    if folder.exists():raise FileExistsError('Preserve every previous icon stage')
    current=verify(package);routine=current.get('own_stock_hud_icons',False)
    if routine:
        if study is not None or capture is not None:raise ValueError('Stock/HUD routine export uses canonical source only: PNGs and embedded proof')
        proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));images={n:package/n for n in PNG_SHA}
    else:
        if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or study is None or capture is None:raise ValueError('First icon stage requires accepted source/native/prototype review and qualified174 portraits')
        proof,images=collect_study(package,study,capture)
    prior,r=validate_proof(proof)
    for n,path in images.items():validate_image(n,path.read_bytes())
    names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(names)!=(177 if routine else 174):raise ValueError('Incomplete current stock/HUD or portrait inventory')
    baseline={n:sha(package/n)for n in names}
    for n in names:
        target=folder/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/n,target)
    if not routine:
        for n,path in images.items():shutil.copyfile(path,folder/n)
        write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_stock_hud_icons=True)
    manifest['matched_outputs'].update({n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))for n in sorted(ADDITIONS)})
    write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    protected=set(r['qualified_inputs'])-{'source-manifest.json'}
    if len(protected)!=173 or any(sha(folder/n)!=baseline[n]for n in protected)or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Read-only icon export changed one of173 prior physical inputs')
    files=set(manifest['matched_outputs'])|{'source-manifest.json'}
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(files)},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in manifest['reference_files']},source_sha256=SOURCE_SHA,total_native_clips=56,total_source_actions=59,native_triangles=741,
        source_derived_stock_CI4_file_dimensions=[8,10],source_derived_HUD_I4_file_dimensions=[30,20],six_stock_palettes_same_original_yellow=True,distinct_body_costumes_claimed=False,official_dragon_logo_claimed=False,
        protected173_prior_files_RAW_exact=True,overlays=['source-manifest.json'],additions=sorted(ADDITIONS),routine_requires_canonical_PNG_and_embedded_proof_only=True,source_model_profile_clips_Actions_runtime_config_README_portrait_and_voice_unchanged=True,
        temporary_native_draw_prototype_accepted=True,actual_processed_Main_model_reqlist_File_loading_fresh_resource_heap_boot_pending=True,live_UI_GPU_verified=False)
    write_json(folder/'report.json',report);return report


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--study',type=Path);p.add_argument('--capture',type=Path);a=p.parse_args();r=export(a.package,a.output_dir,study=a.study,capture=a.capture);print(json.dumps(dict(stage=str(a.output_dir.resolve()),managed=len(r['files']),references=len(r['reference_files']),clips=56)))


if __name__=='__main__':main()
