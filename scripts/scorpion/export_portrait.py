"""Host-only174-file portrait stage; source and all gameplay files stay RAW exact."""
import argparse
import copy
import json
import os
import shutil
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.portrait_contract import SCHEMA,PROOF_FILE,BASELINE_MANIFEST,SOURCE_SHA,ADDITIONS,collect_study,validate_proof,validate_png
from scripts.scorpion.verify_specials import verify,logical_bytes


def write_json(path,value):Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def export(package,folder,*,study=None,capture=None):
    package=Path(package).resolve();folder=Path(folder).resolve()
    if folder.exists():raise FileExistsError('Preserve every previous portrait stage')
    current=verify(package);routine=current.get('own_source_portrait',False)
    if routine:
        if study is not None or capture is not None:raise ValueError('Portrait routine export uses canonical PNG/proof only')
        proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));png=package/'portrait.png'
    else:
        if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or study is None or capture is None:raise ValueError('First portrait stage requires accepted source/native review and actual menu qualification')
        proof,png=collect_study(package,study,capture)
    prior,records=validate_proof(proof);validate_png(png.read_bytes())
    names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(names)!=(174 if routine else 171):raise ValueError('Incomplete current portrait/menu inventory')
    baseline={n:sha(package/n)for n in names}
    for name in names:
        target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
    if not routine:
        shutil.copyfile(png,folder/'portrait.png');shutil.copyfile(png,folder/'portrait_flash.png');write_json(folder/PROOF_FILE,proof)
    manifest=copy.deepcopy(prior);manifest.update(schema=SCHEMA,own_source_portrait=True)
    manifest['matched_outputs'].update({n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n)))for n in sorted(ADDITIONS)})
    write_json(folder/'source-manifest.json',manifest);verify(folder,stage=True)
    protected=set(records['qualified_inputs'])-{'source-manifest.json'}
    if len(protected)!=170 or any(sha(folder/n)!=baseline[n]for n in protected)or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Read-only portrait stage changed one of170 prior physical inputs')
    files=set(manifest['matched_outputs'])|{'source-manifest.json'}
    report=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in sorted(files)},reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size)for n in manifest['reference_files']},source_sha256=SOURCE_SHA,total_native_clips=56,total_source_actions=59,native_triangles=741,
        portrait_and_flash_exact_same_reviewed_PNG=True,protected170_prior_files_RAW_exact=True,overlays=['source-manifest.json'],additions=sorted(ADDITIONS),routine_requires_canonical_PNG_and_embedded_proof_only=True,
        source_model_profile_all56_clips_all59_Actions_runtime_config_and_voice_unchanged=True,fresh_compiled_actual_0A05_CSS_flash_resource_heap_boot_pending=True,live_UI_GPU_verified=False)
    write_json(folder/'report.json',report);return report


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--study',type=Path);p.add_argument('--capture',type=Path);a=p.parse_args()
    r=export(a.package,a.output_dir,study=a.study,capture=a.capture);print(json.dumps(dict(stage=str(a.output_dir.resolve()),managed=len(r['files']),references=len(r['reference_files']),clips=56)))


if __name__=='__main__':main()
