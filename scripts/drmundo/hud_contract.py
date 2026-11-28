"""Minimal source-derived HUD layer: two additions,252 protected predecessor RAW.

The historical253 manifest is reconstructed exactly from the layered manifest
and checked against the pinned actual qualification; it is never a substitute
for checking every physical predecessor file and the current HUD inputs.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.drmundo.taunt_contract import json_bytes,sha,stable,SOURCE_SHA
from scripts.drmundo.signature_data import artifact_digest

QUAL_SHA='3aa762f99f33e5dfd692a483cfcb276316b3ba5d4cef5c69274e25ea8c765b53'
FIT_SHA='e9d4c5625bbb6b1d1b5ceb2d5f9e04112807e6e832b8c573f92e4d0193502803'
NATIVE_SHA='986b4f7103d0173358a31d27ed3d52f695c054065a814bb776013ca62ee5faa2'
PNG_SHA='e343b9752ceaba7a52b1eb3c72b76ad4a5b372aa4cd91d19d95073c140ef3b19'
SUBJECTS={'qualified253':QUAL_SHA,'source_fit':FIT_SHA,'native_prototype':NATIVE_SHA}
ADDITIONS={'hud.png','hud-source.json'}
FIELDS=('own_source_hud','hud_source_sha256','protected252_predecessor_RAW_exact')
BASE_SCHEMA='drmundo-classic-quiet-taunt-source-v1'
SCHEMA='drmundo-classic-source-hud-v1'


def digest(data):return hashlib.sha256(data).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def subject(proof,name):return json.loads(proof['subjects'][name])


def proof_guard(proof):
    if set(proof)!={'schema','subjects'} or proof['schema']!='drmundo-reviewed-classic-source-hud-v1' or set(proof['subjects'])!=set(SUBJECTS):raise ValueError('Exact reviewed HUD proof inventory required')
    for name,expected in SUBJECTS.items():
        if digest(proof['subjects'][name].encode('utf-8'))!=expected:raise ValueError('Pinned HUD qualification/source/native history changed: '+name)
    q=subject(proof,'qualified253');fit=subject(proof,'source_fit');native=subject(proof,'native_prototype')
    if not q['all_gates_passed'] or (q['unique_checks'],q['data_checks'],q['native_checks'],q['resources'],q['registered_animations'],q['routes'],q['source_actions'],q['native_clips'])!=(129,61,68,217,213,214,55,54) or q['source_sha256']!=SOURCE_SHA or len(q['raw_captured_input_hashes'])!=253:raise ValueError('Exact actual129/253 classic qualification required')
    if not fit['source_and_native_I4_fit_accepted_for_integration'] or fit['selected']!='face-and-tongue' or fit['actual_target_dimensions']!=[30,20] or fit['uniform_face_fit']!=[14,20]:raise ValueError('Exact accepted source face/tongue fit required')
    if not native['pass_all'] or not native['prototype_only'] or native['canonical_changed'] or native['binary_file_written'] or native['qualified253_receipt_sha256']!=QUAL_SHA or native['input_png_sha256']!=PNG_SHA or native['HUD_buffer_start']!=50936 or native['HUD_buffer_bytes']!=320 or not native['Main_headers_pointers_reqlist_unchanged'] or not native['all_non_HUD_geometry_palette_bytes_exact']:raise ValueError('Exact bounded320-byte temporary native HUD proof required')
    rows=native['rows']
    if len(rows)!=6 or [r['port'] for r in rows[:4]]!=list(range(4)) or any(r['actual_SObj_dimensions']!=[30,20] or r['actual_native_scale']!=[1.,1.] or r['actual_native_copied_RGB']!=r['stage_RGB_fixture'] for r in rows[:4]) or rows[4]['actual_SObj_dimensions']!=[0,20] or not rows[5]['actual_native_NULL_guard']:raise ValueError('Four actual draws/hide/NULL required; no GPU acceptance implied')
    return proof


def base_manifest(manifest):
    result=copy.deepcopy(manifest)
    for name in FIELDS:
        if name not in result:raise ValueError('Incomplete255 HUD metadata')
        result.pop(name)
    result['schema']=BASE_SCHEMA
    for name in ADDITIONS:
        if name not in result['generated_files']:raise ValueError('Incomplete255 HUD inventory')
        result['generated_files'].pop(name)
    return result


def expected_manifest(old,proof,package):
    result=copy.deepcopy(old);result.update(schema=SCHEMA,own_source_hud=True,hud_source_sha256=stable(proof),protected252_predecessor_RAW_exact=True)
    result['generated_files'].update({n:artifact_digest(n,(Path(package)/n).read_bytes()) for n in sorted(ADDITIONS)})
    return result


def guard(package,manifest=None):
    package=Path(package);manifest=read(package/'source-manifest.json') if manifest is None else manifest
    if read(package/'source-manifest.json').get('own_menu_acting'):
        from scripts.drmundo.menu_contract import outer_guard,hud_view
        outer_guard(package,manifest)
        return hud_view(package)
    if not manifest.get('own_source_hud') or manifest.get('schema')!=SCHEMA or len(manifest['generated_files'])!=254:raise ValueError('Exact255 source-HUD inventory required')
    proof=proof_guard(read(package/'hud-source.json'));q=subject(proof,'qualified253');raw=q['raw_captured_input_hashes'];old=base_manifest(manifest)
    if digest(json_bytes(old))!=raw['source-manifest.json'] or set(manifest['generated_files'])|{'source-manifest.json'}!=set(raw)|ADDITIONS:raise ValueError('HUD changed protected qualified input253 manifest/history or255 inventory')
    for name in sorted(set(raw)-{'source-manifest.json'}):
        if sha(package/name)!=raw[name]:raise ValueError('HUD changed protected qualified input RAW: '+name)
    if sha(package/'hud.png')!=PNG_SHA or (package/'hud-source.json').read_bytes()!=json_bytes(proof):raise ValueError('Exact accepted HUD pixels/proof serialization required')
    if manifest!=expected_manifest(old,proof,package):raise ValueError('HUD changed protected qualified input metadata or generated ledger')
    from scripts.drmundo.taunt_contract import outer_guard
    taunt=outer_guard(package,old) # Full physical253 validation follows the outer255 checks.
    return dict(proof=proof,manifest=old,raw=raw,taunt_proof=taunt)


def validate_stage(stage):
    if read(Path(stage)/'source-manifest.json').get('own_menu_acting'):
        from scripts.drmundo.menu_contract import validate_stage as validate_menus
        return validate_menus(stage)
    stage=Path(stage);view=guard(stage);manifest=read(stage/'source-manifest.json');report=read(stage/'report.json')
    if set(report)!=set(manifest)|{'files'} or any(report[k]!=v for k,v in manifest.items()) or set(report['files'])!=set(manifest['generated_files'])|{'source-manifest.json'}:raise ValueError('Exact255 HUD report/manifest required')
    for name,row in report['files'].items():
        if row!=dict(bytes=(stage/name).stat().st_size,sha256=sha(stage/name)):raise ValueError('HUD physical report differs: '+name)
    return report
