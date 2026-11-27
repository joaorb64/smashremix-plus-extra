"""Host-only collection of completed source/native/visual evidence, never poses.

First qualification hashes actual completed PNG/GIF/decoded-sheet files. The
Blender exporter consumes the resulting JSON and canonical repeats consume its
embedded validated copy; neither needs PIL or old ignored paths in Blender.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.air_stage import SOURCE_SHA,proof_guard,sha
from scripts.drmundo.dash_data import content_digest
from scripts.drmundo.air_data import SLOTS


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();folder=a.study_dir.resolve();base=folder.parent;baseline=a.baseline.resolve()
    if a.output.exists():raise FileExistsError('Keep prior qualified proof collections')
    author=read(folder/'authoring.json');reference=read(base/'reference-v1/reference.json');native=read(folder/'native-body-world-v1-all.json');geometry=read(folder/'audit-v1/source-native-air-audit.json');phase=read(base/'native-phase-v2.json');source_review=read(folder/'root-source-visual-review-v1.json');packed_review=read(folder/'root-visual-review-v1.json')
    if sha(author['candidate'])!=SOURCE_SHA:raise ValueError('Exact reviewed source4381 required')
    files=reference['canonical239_files'];content={};raw_assets={}
    for name,expected in files.items():
        path=(baseline/name).resolve()
        if not path.is_relative_to(baseline)or sha(path)!=expected:raise ValueError('Immutable prior239 physical subject differs: '+name)
        content[name]=content_digest(name,path.read_bytes())
    def bind(path,expected=None):
        path=Path(path).resolve();actual=sha(path)
        if expected is not None and actual!=expected:raise ValueError('Reviewed evidence file changed: '+str(path))
        raw_assets[str(path)]=actual
    for name in('authoring.json','audit-v1/source-native-air-audit.json','native-body-world-v1-all.json','root-source-visual-review-v1.json','root-visual-review-v1.json'):bind(folder/name)
    bind(base/'reference-v1/reference.json');bind(base/'native-phase-v2.json')
    for mode in('source','packed'):
        side=folder/(mode+'-side-full')/'preview-manifest.json';front=folder/('contacts-'+mode+'-front')/'preview-manifest.json';sr=read(side);fr=read(front);timed=folder/('timed-review-'+mode+'-v1')/'timed-preview-review.json';tr=read(timed)
        for path in(side,front,timed):bind(path)
        if not sr['pass_all']or not fr['pass_all']or sr['source_sha256']!=SOURCE_SHA or fr['source_sha256']!=SOURCE_SHA or len(sr['records'])!=247 or len(fr['records'])!=44 or len(tr['outputs'])!=10 or {r['slot']for r in tr['outputs']}!=set(SLOTS):raise ValueError('Complete247+44/ten movies for each physical mode required')
        for record in[*sr['records'],*fr['records']]:bind(record['image'],record['sha256'])
        for receipt in tr['outputs']:
            if receipt['source_sha256']!=SOURCE_SHA or receipt['mode']!=mode or receipt['raw_manifest_sha256']!=sha(side)or not receipt['indexed_palette_timeline_exact_after_decoding']or receipt['actual_encoded_duration_ms']!=sum(receipt['actual_encoded_durations_ms']):raise ValueError('Actual decoded GIF/native timing receipt differs')
            if receipt['slot']=='LANDING_HEAVY'and(receipt['native_rate']!=.5 or receipt['total_game_ticks']!=23 or len(receipt['frames'])!=12):raise ValueError('Measured heavy12 integer poses/23game ticks required')
            bind(receipt['gif_path'],receipt['gif_sha256']);bind(receipt['raw_all_frames_sheet'],receipt['raw_all_frames_sheet_sha256']);bind(receipt['decoded_all_frames_sheet'],receipt['decoded_all_frames_sheet_sha256'])
    for path,expected in packed_review['raw_and_decoded_boards_reviewed'].items():bind(path,expected)
    fingerprint=dict(curves=geometry['new_saved_action_curves'],markers={author['motion_tuning'][s]['action_name']:[[name,tick]for name,tick in author['actions'][s]['markers'].items()]for s in SLOTS})
    evidence=dict(schema='drmundo-air-reviewed-evidence-v1',source_sha256=SOURCE_SHA,reference=reference,phase=phase,geometry=geometry,native_body_world=native,source_review=source_review,packed_review=packed_review,authoring=author,baseline239_content_sha256=content,previous_binding_reference={n:(baseline/n).read_text(encoding='utf-8')for n in('main.asm','animation_sources.json')},source_action_fingerprint=fingerprint,first_collection_actual_artifact_sha256=raw_assets,heavy_fractional_images_not_rendered=True,fresh_installed_ROM_qualification_pending=True)
    proof_guard(evidence);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(output=str(a.output),sha256=sha(a.output),actual_artifacts_hashed=len(raw_assets),source_sha256=SOURCE_SHA)))


if __name__=='__main__':main()
