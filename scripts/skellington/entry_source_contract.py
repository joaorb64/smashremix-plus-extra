"""Prepare the selected secondary editable entry source without installing it."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import hashlib

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base


def profile_identity(path):
    raw=path.read_bytes();normal=raw.replace(b'\r\n',b'\n');value=json.loads(normal)
    semantic=json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    return dict(profile_sha256=hashlib.sha256(raw).hexdigest(),profile_content_sha256=hashlib.sha256(normal).hexdigest(),profile_json_sha256=hashlib.sha256(semantic).hexdigest(),profile_identity='LF-normalized text and exact JSON values; raw SHA retained as original provenance')


def verify_profile(path,contract):
    actual=profile_identity(path)
    if 'profile_content_sha256'not in contract:
        if actual['profile_sha256']!=contract['profile_sha256']:raise ValueError('Historical raw profile differs')
    elif any(actual[key]!=contract[key]for key in ('profile_content_sha256','profile_json_sha256')):raise ValueError('Profile content/values differ from the pinned selected contract')
    return actual


def prepare(study,output):
    if output.exists():raise FileExistsError('Use a fresh source preparation directory')
    manifest=json.loads((study/'study.json').read_text());author=json.loads((study/'authoring.json').read_text());base.verify(manifest)
    scene=study/'skellington-curled-hill-study.blend'
    if base.sha(scene)!=author['candidate_sha256']or base.sha(study/'ENTRY_STUDY.bin')!='71b69f295c5b4d9f8ec852b5757c30ddff72ad71143aed845b0fc9738b9b414a':raise ValueError('Selected source/body is not the reviewed option')
    result=dict(schema='skellington-secondary-entry-source-v1',source='entry_hill.blend',source_sha256=base.sha(scene),body_action=manifest['body_action'],hill_object='OriginalCurledHillStudy',
        original_source='skellington.blend',original_source_sha256=base.sha(base.SOURCE),**profile_identity(base.PACKAGE/'profile.json'),
        original_action_fingerprints=author['original_action_fingerprints'],original_assets=author['original_assets'],original_materials=author['original_materials'],
        body_native_sha256=base.sha(study/'ENTRY_STUDY.bin'),coordinate_prop_sha256=base.sha(study/'hill-native-feasibility.bin'),
        immutable_prop_sha256='64d5054ee973afbadbac0c9362f96a12534af81cc6de127361b4049e4c2a4398',
        duration_ticks=60,arrival_tick=46,hide_tick=54,unique_prop_faces=132,submitted_oriented_triangles=264,
        actual_selected_source_no_procedural_regeneration=True,ordinary_source_profile_body_and_menu_ENTRY_retained=True,
        original_prop_not_a_film_rip=True)
    output.mkdir(parents=True);shutil.copyfile(scene,output/'entry_hill.blend');(output/'entry_sources.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k not in ('original_action_fingerprints','original_assets','original_materials')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();prepare(a.study_dir.resolve(),a.output_dir.resolve())
