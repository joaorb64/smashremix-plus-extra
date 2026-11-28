"""Exact reviewed quiet-taunt layer and its qualified250 historical subject.

Only five named predecessor files may change. Historical readers must first
validate the actual253 physical set, then use this one pinned250 subject.
No external provenance path is opened by routine validation/export.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.taunt_data import ACTION, DURATION, tuning
from scripts.drmundo.taunt_moves import expected_main, expected_bindings, move_data

SOURCE_SHA='c06f28c016d802104fb8acde292295cb91fa25416131a7d14b2061a1453ea595'
NATIVE_SHA='fcc70fdf307b3c6e43d12b8f0fad2f8a3a86d4e707a0c6a21f97555f845baf2f'
PREVIOUS_MANIFEST_SHA='baeee88db50ba17de6a471e6706b7a8059cd02dcd9838ba38c5b67d51dea312b'
PREVIOUS_MANIFEST_STABLE='2d4046202ee5d0f61a3acf293d60266002a8bb9c763a177884735eb9a137f6ae'
PREVIOUS_RECORD_SHA='8e93fd6514106ccfd9bb3b855ca4a9e2af945d7b0558068c24b50db3aa8e43fb'
PREVIOUS_RECORD_STABLE='bc3d7abebbae52c5fdb6344df856f98078d29df63a648bb1f0377b001ce17205'
QUALIFICATION_SHA='0ec6b630632461e6b2c143f68c70a5a1cf1bee1ef482e6d96b57117b90dd0b9f'
OVERLAYS={'drmundo.blend','main.asm','animation_sources.json','classic-integration.json','source-manifest.json'}
ADDITIONS={'animations/TAUNT.bin','taunt_data.asm','taunt-source.json'}
PROOF_PINS={
    'authoring':'caea6cc79e5cf6375d1b15b13de274df8065e5b0e233fdba4b353a2ffab6b071',
    'geometry':'61ad54452bb1fa1238c1b6bddfa53819eae966e773ab8d69fa060cba833fde85',
    'reference':'ec4273e5e3e34f74c2e95c157c684654392a0c0e8966f521c597c4cf748e2d73',
    'finish_reference':'7fcb578df5a0a684a09112166b8fea743c3eab540c0f03aa075eeaaaa418637b',
    'visual_review':'af7eec5c083f7be47d3f93fc2f4778a943e99e7394e82396835b639c87af9cde',
    'encoding':'2444beac0152a922b02db73799d6b1cf5ff6ae6518a14f5fbf212590a8065c87',
    'full_render':'23e85ba7c655729a049b4ac7b2ae02714fd269e89959c27033ed3a831fb657fd',
    'encode_capture':'29b788be32d143cb5db536cf5b107a0bbfa99139062793d759fe3a9588ef1379',
    'qualified117':QUALIFICATION_SHA,
    # Replaced only after the coordinator reviews the closed prospective
    # native run. A draft cannot stage while this accepted identity is absent.
    'native_prototype':'2793ee13ebc83012ee11d5e01e0e0d489f8e66fab652c0ed3509bcc3d77d4a59',
}


def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def sha(path):return sha_bytes(Path(path).read_bytes())
def stable(value):return sha_bytes(json.dumps(value,sort_keys=True,separators=(',',':')).encode('utf-8'))
def json_bytes(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')
def subject(proof,name):return json.loads(proof['subjects'][name])


def proof_guard(proof):
    if proof.get('schema')!='drmundo-reviewed-quiet-taunt-v1' or set(proof['subjects'])!=set(PROOF_PINS):
        raise ValueError('Exact reviewed quiet-taunt evidence inventory required')
    for name,expected in PROOF_PINS.items():
        if sha_bytes(proof['subjects'][name].encode('utf-8'))!=expected:
            raise ValueError('Pinned accepted taunt proof changed: '+name)
    author=subject(proof,'authoring');audit=subject(proof,'geometry');visual=subject(proof,'visual_review');encoding=subject(proof,'encoding')
    old=proof['qualified250_manifest'];raw=author['baseline250_RAW']
    if stable(old)!=PREVIOUS_MANIFEST_STABLE or sha_bytes(json_bytes(old).replace(b'\n',b'\r\n'))!=PREVIOUS_MANIFEST_SHA:
        raise ValueError('Taunt changed protected qualified input manifest identities')
    if len(raw)!=250 or set(raw)!=set(old['generated_files'])|{'source-manifest.json'} or raw['source-manifest.json']!=PREVIOUS_MANIFEST_SHA or raw['classic-integration.json']!=PREVIOUS_RECORD_SHA:
        raise ValueError('Exact qualified250 RAW subject required')
    qualified=subject(proof,'qualified117')
    if not qualified['all_gates_passed'] or (qualified['unique_checks'],qualified['data_checks'],qualified['native_checks'],qualified['resources'],qualified['registered_animations'],qualified['routes'],qualified['source_actions'],qualified['native_clips'])!=(117,55,62,216,212,214,54,53) or qualified['raw_captured_input_hashes']!=raw:
        raise ValueError('Exact117-case captured250 qualification required')
    refs=proof['qualified250_bindings']
    if set(refs)!={'main.asm','animation_sources.json'} or any(sha_bytes(text.encode('utf-8'))!=raw[n] for n,text in refs.items()):
        raise ValueError('Taunt changed protected qualified input binding reference')
    if author['candidate_sha256']!=SOURCE_SHA or author['native_animation_sha256']!=NATIVE_SHA or author['native_animation_bytes']!=2020 or author['taunt_tuning']!=tuning() or not author['saved_reload_passed'] or len(author['old53_native_reexports'])!=53 or len(author['old54_markers'])!=54:
        raise ValueError('Exact saved55Action/54clip original acting source required')
    if not audit['pass_all'] or audit['source_sha256']!=SOURCE_SHA or audit['native_animation_sha256']!=NATIVE_SHA or audit['quarter_count']!=241 or audit['hurtbox_rows']!=2651 or audit['actual_native_faces']!=5295 or audit['actual_held_cleaver_faces']!=104:
        raise ValueError('Complete241quarter/11hurtbox/actual5295+104 proof required')
    # Mundo's established policy separates motion<=2 from independent integer
    # model rounding plus measured skin. Do not claim evaluated total<=2.
    if audit['maximum_source_native_vertex_default_native']>2 or audit['maximum_hurtbox_outside_native']>0 or audit['minimum_body_floor_delta_native']< -2:
        raise ValueError('Unchanged Mundo motion/hurt/floor limits required')
    if not visual['source_and_packed_full_timed_visuals_accepted'] or visual['source_sha256']!=SOURCE_SHA or visual['audit_sha256']!=PROOF_PINS['geometry'] or visual['encoding_proof_sha256']!=PROOF_PINS['encoding'] or visual['full_render_receipt_sha256']!=PROOF_PINS['full_render']:
        raise ValueError('Actual source/native full timed review required')
    if not encoding['pass_all'] or encoding['source_sha256']!=SOURCE_SHA or encoding['native_animation_sha256']!=NATIVE_SHA or len(encoding['rows'])!=2 or any(row['actual_total_ms']!=1020 or not row['indexed_decoded_timeline_exact'] for row in visual['movies'].values()):
        raise ValueError('Exact indexed decoded1020ms review required')
    native=subject(proof,'native_prototype')
    if not native['pass_all'] or native['source_sha256']!=SOURCE_SHA or native['native_payload_sha256']!=NATIVE_SHA or len(native['body_rows'])!=122 or len(native['input_rows'])!=372 or len(native['size_initial_rows'])!=4 or not native['actual_native_ordinary25_reset_load_play'] or not native['quiet_actual_event_parser_and_native_input_predicates'] or not native['actual_finite60_main_requests_Wait']:
        raise ValueError('Actual prospective native25/quiet60/finite/input proof required')
    return proof


def baseline_guard(package,proof):
    """First stage accepts the actual qualified250 bytes, not rehashed edits."""
    proof_guard(proof);package=Path(package);raw=subject(proof,'authoring')['baseline250_RAW']
    for name,expected in raw.items():
        if sha(package/name)!=expected:raise ValueError('Taunt changed protected qualified input RAW: '+name)
    return proof


def previous_record(record,proof):
    """Reconstruct exactly one historical semantic record; never ignore fields."""
    result=copy.deepcopy(record)
    overlay=result.pop('taunt_overlay',None)
    if overlay is not None:
        expected=dict(schema='drmundo-quiet-taunt-overlay-v1',reviewed_proof_sha256=stable(proof),previous250_record_raw_sha256=PREVIOUS_RECORD_SHA,
                      all245_protected_RAW_exact=True,old54_Actions53_native_clips_exact=True,original_callbacks_and_physics=True,quiet_owned_events=True)
        if overlay!=expected:raise ValueError('Taunt changed protected qualified input integration overlay')
        for name,text in proof['qualified250_bindings'].items():result['carried_files'][name]=sha_bytes(text.encode('utf-8'))
    if stable(result)!=PREVIOUS_RECORD_STABLE or sha_bytes(json_bytes(result).replace(b'\n',b'\r\n'))!=PREVIOUS_RECORD_SHA:
        raise ValueError('Taunt changed protected qualified input metadata/runtime identities')
    return result


def expected_manifest(proof,current_record_sha):
    old=copy.deepcopy(proof['qualified250_manifest']);author=subject(proof,'authoring')
    old.update(schema='drmundo-classic-quiet-taunt-source-v1',own_taunt=True,blend_sha256=SOURCE_SHA,
               taunt_source_sha256=stable(proof),taunt_authoring=author,classic_integration_sha256=current_record_sha,
               declared_original250_changes=sorted(OVERLAYS),protected245_RAW_exact=True)
    old['animations']['TAUNT']=dict(action=ACTION,report=copy.deepcopy(author['source_export']),markers=[[n,t] for n,t in author['markers'].items()])
    return old


def outer_guard(package,manifest=None):
    package=Path(package);manifest=manifest if manifest is not None else json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if json.loads((package/'source-manifest.json').read_text(encoding='utf-8')).get('own_menu_acting'):
        from scripts.drmundo.menu_contract import outer_guard as menu_guard,hud_view
        menu_guard(package,manifest)
        return hud_view(package)['taunt_proof']
    if manifest.get('own_source_hud'):
        from scripts.drmundo.hud_contract import guard
        return guard(package,manifest)['taunt_proof']
    proof=proof_guard(json.loads((package/'taunt-source.json').read_text(encoding='utf-8')));author=subject(proof,'authoring');raw=author['baseline250_RAW']
    if (package/'taunt-source.json').read_bytes()!=json_bytes(proof):raise ValueError('Exact deterministic reviewed taunt proof serialization required')
    if not manifest.get('own_taunt') or len(manifest['generated_files'])!=252 or set(manifest['generated_files'])|{'source-manifest.json'}!=set(raw)|ADDITIONS:
        raise ValueError('Exact253 matched taunt inventory required')
    for name in sorted(set(raw)-OVERLAYS):
        if sha(package/name)!=raw[name]:raise ValueError('Taunt changed protected qualified input RAW: '+name)
    if sha(package/'drmundo.blend')!=SOURCE_SHA or sha(package/'animations/TAUNT.bin')!=NATIVE_SHA or (package/'animations/TAUNT.bin').stat().st_size!=2020:
        raise ValueError('Exact accepted source/native taunt bytes required')
    refs=proof['qualified250_bindings']
    if (package/'main.asm').read_bytes()!=expected_main(refs['main.asm']).encode('utf-8') or (package/'animation_sources.json').read_bytes()!=json_bytes(expected_bindings(refs['animation_sources.json'],ACTION)) or (package/'taunt_data.asm').read_bytes()!=move_data():
        raise ValueError('Taunt generated bindings/quiet events changed protected qualified input')
    record=json.loads((package/'classic-integration.json').read_text(encoding='utf-8'));previous_record(record,proof)
    for name in refs:
        if record['carried_files'][name]!=sha(package/name):raise ValueError('Taunt actual carried binding hashes differ')
    expected=expected_manifest(proof,sha(package/'classic-integration.json'));expected['generated_files']=copy.deepcopy(manifest['generated_files'])
    if manifest!=expected:raise ValueError('Taunt changed protected qualified input manifest metadata/config/runtime')
    for name,identity in manifest['generated_files'].items():
        if artifact_digest(name,(package/name).read_bytes())!=identity:raise ValueError('Taunt physical matched ledger differs: '+name)
    return proof


def qualified250_view(package,manifest):
    """Typed adapter after full outer validation; only these five overlays differ."""
    proof=outer_guard(package,manifest)
    current=json.loads((Path(package)/'source-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_menu_acting'):
        from scripts.drmundo.menu_contract import previous_bytes
        record=previous_record(json.loads(previous_bytes(package,'classic-integration.json')),proof)
    else:
        record=previous_record(json.loads((Path(package)/'classic-integration.json').read_text(encoding='utf-8')),proof)
    return dict(manifest=proof['qualified250_manifest'],record=record,bindings=proof['qualified250_bindings'],raw=subject(proof,'authoring')['baseline250_RAW'])


def canonical_request(package,args,current):
    if current.get('own_menu_acting'):
        from scripts.drmundo.menu_contract import canonical_request as menu_request
        return menu_request(package,args)
    if not current.get('own_taunt'):return False
    outer_guard(package,current)
    names=('create','source_blend','author_signatures','refine_bonesaw','runtime_reference','grab_runtime','motion_audit','air_evidence','taunt_evidence','hud_evidence','hud_input')
    supplied=[n for n in names if getattr(args,n,None)]
    if supplied:raise ValueError('Installed taunt export is canonical-only; reject external overrides: '+', '.join(supplied))
    return True
