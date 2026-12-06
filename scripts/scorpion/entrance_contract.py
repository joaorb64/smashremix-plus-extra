"""Explicit181-file entry derivation over the qualified177 icon subject."""
from scripts.scorpion.spear_damage_contract import historical_scope
import copy,hashlib,json
from pathlib import Path
from scripts.scorpion.source_contract import sha,content_sha
from scripts.scorpion.motion_contract import record,json_record
from scripts.scorpion.entrance_data import ENTRY,MARKERS,NATIVE_FLAGS
from scripts.scorpion.entrance_native16 import native_clip
from scripts.scorpion.entrance_moves import integration,main_overlay,binding

SCHEMA='scorpion-mk4-matched-entry-v16'
PROOF_FILE='entrance-source.json'
BASELINE_MANIFEST='992472d5be631c595e0eb1000f533bb8b3f74ef1999d0c50ccc3983ee2067278'
BASELINE_SOURCE='8cd46e0b3fd9eef3ef61196a151167d13919237a81ae983ac84b26b396cda855'
SOURCE_SHA='6265a1ba1ea81d6b591b22f40946c3820b6c656922b0faadad26fa8e3dace191'
OVERLAYS={'scorpion.blend','main.asm','animation_sources.json','source-manifest.json'}
ADDITIONS={'animations/ENTRY_START.bin','animations/ENTRY_END.bin','ScorpionEntrance.asm',PROOF_FILE}
NATIVE_SHA={'ENTRY_START':'ff0d6d570e6d942394ed1eb63aa2c726fe6edb5294073c918f11c2a14efa21dd','ENTRY_END':'fba9708774076c1db66ac9a2f238c559b8a959882afdcceb2e52a6606b2782ff'}
RECORD_SHA={
    'authoring':'9bc4eb5f5d058b4393a945ae1017c2ba9b6ce6a1baa63f6a8be9c92374a474d3',
    'geometry':'c0379661ff397ad42717b493dd4a60beb84a53e67e57a3e2f00393d1d250dc8f',
    'root_format':'6d1637e10be0894f0917f246c4f11b0895d6ee2690b4f5208a894891babe8716',
    'own_begin':'d4aca2c23d267605c4f545f976671f6045ff321d29c04ab4510954ae72807ce3',
    'timing':'37200441c092b4b55c370472969fadda4b570644aff88824c860b48974d938bf',
    'visual':'e0a30fb6c7aaa93bde5f12b7f9f66698f75790b52ad03cebe41fa7c39b91cd2e',
    'source_contact_review':'3c582da1068e90bde8142b8cccf9f9a10e230733562f1f5887be8d0fe222695b',
    'qualified_inputs':'f9a89631a8b05c0fc07690bbc3e867ab725dfc45b36f897b905a610814b9dbf4',
    'qualification':'88d1afbea9ffc2ffd589ca69a43562ea5a4086b48459ef845d22f74ce05a885f',
    'native_union':'bf5dfdbb5c78157bbd20704efc3d7184895e3303f5301f29f3ce0c3183934f99'}


def logical(data,name):return data.replace(b'\r\n',b'\n')if Path(name).suffix.lower()in{'.asm','.json','.txt','.yaml','.yml','.md'}else data


def validate_proof(proof):
    fields={'schema','source_sha256','prior_manifest_text','prior_main_text','prior_bindings_text','strict_body_hex','records'}
    if set(proof)not in(fields,fields|{'transaction_fixture_note'})or not isinstance(proof.get('transaction_fixture_note',''),str)or proof.get('schema')!='scorpion-entry-source-v1'or proof.get('source_sha256')!=SOURCE_SHA or set(proof['records'])!=set(RECORD_SHA):raise ValueError('Incomplete entry source proof')
    if any(proof['records'][n]['sha256']!=h for n,h in RECORD_SHA.items()):raise ValueError('Pinned reviewed entry evidence differs')
    r={n:json_record(proof,n)for n in RECORD_SHA};prior=json.loads(proof['prior_manifest_text']);inputs=r['qualified_inputs'];a=r['authoring'];g=r['geometry'];root=r['root_format'];native=r['own_begin'];visual=r['visual'];q=r['qualification']
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST or prior['schema']!='scorpion-mk4-matched-stock-hud-v15'or not prior.get('own_stock_hud_icons')or prior['blend_sha256']!=BASELINE_SOURCE:raise ValueError('Entry historical subject is not the exact qualified177 icon set')
    names=set(prior['matched_outputs'])|set(prior['reference_files'])|{'source-manifest.json'}
    if len(names)!=177 or set(inputs)!=names or inputs['source-manifest.json']!=BASELINE_MANIFEST or inputs!=a['canonical_package_sha256']:raise ValueError('Complete177 prior RAW inventory required')
    if not q['pass_all']or(q['unique_checks'],q['data_checks'],q['native_checks'],q['source_actions'],q['owned_native_clips'],q['exact_resources'])!=(184,78,106,59,56,58)or not q['all177_RAW_exact']or q['RAW_exceptions']:raise ValueError('Actual184 predecessor qualification required')
    for name,field in(('main.asm','prior_main_text'),('animation_sources.json','prior_bindings_text')):
        if hashlib.sha256(proof[field].encode('utf-8')).hexdigest()!=inputs[name]:raise ValueError('Entry historical protected qualified input text differs: '+name)
    if a['candidate_sha256']!=SOURCE_SHA or a['baseline_scene_sha256']!=BASELINE_SOURCE or len(a['preserved_actions'])!=59 or len(a['all56_original_action_reexports_exact'])!=56 or set(a['new_action_fingerprints'])!={v['action']for v in ENTRY.values()}or a['entry_tuning']!=ENTRY or not a['source_saved_reload_verified']:raise ValueError('Source61/59-old/56-old exact preservation required')
    if not g['pass_all']or g['candidate_sha256']!=SOURCE_SHA or(g['source_native_quarter_samples'],g['actual_source_attributed_native_faces'])!=(482,741)or g['maximum_default_Size_source_native_vertex_error']>2 or not g['unchanged_lower_body_and_closed_hand_source_native_channels']:raise ValueError('Actual strict482/741 source-body geometry proof required')
    if not root['pass_all']or root['root_format_version']!=1 or not root['explicit_neutral16_root_program']or root['original_body_geometry_audit_sha256']!=RECORD_SHA['geometry']or root['native_body_source_geometry_rerun']or not root['source_native_body_geometry_reused_by_exact_scene_and_strict_body_identities']or len(root['root_format_parser_rows'])!=122 or any(not row['root_identity_exact']or row['maximum_body_channel_error']>1e-5 for row in root['root_format_parser_rows']):raise ValueError('Corrected native16 root/unchanged body bridge required')
    if not native['pass_all']or native['source_sha256']!=SOURCE_SHA or native['actual_body_rows']!=242 or len(native['controls'])!=5 or native['root_format_proof_sha256']!=RECORD_SHA['root_format']or native['body_geometry_proof_sha256']!=RECORD_SHA['geometry']or not native['all177_RAW_unchanged']or not native['prospective_resource_boundary']or native['fresh_compiled_new_File_qualification']:raise ValueError('Actual prospective begin/body/ownership boundary proof required')
    if{row['facing']for row in native['rows']}!={-1,1}:raise ValueError('Both saved facings required')
    for row in native['rows']:
        right=row['facing']==1;first=0xE0 if right else 0xE1;last=0xE2 if right else 0xE3
        if row['transitions']!=[[90,first,last],[120,last,10]]or[x['update']for x in row['updates']]!=list(range(121))or any(x['maximum_native_body_TRS_error']>=.0001 or x['entry_rotate']!=0 or x['lr']!=row['facing']for x in row['updates']):raise ValueError('Native90/30/facing/body continuity differs')
    if not visual['source_and_packed_visuals_accepted']or not visual['accepted_for_matched_staging']or visual['own_native_proof_sha256']!=RECORD_SHA['own_begin']or(visual['reviewed_RAW_movie_samples_per_mode'],visual['reviewed_actual_decoded_samples_per_mode'],visual['reviewed_packed_front_contacts'])!=(121,121,14)or visual['live_gameplay_and_GPU_or_stage_acceptance_claimed']:raise ValueError('Actual timed source/packed visual review required')
    timing=r['timing']
    if timing['source_sha256']!=SOURCE_SHA or len(timing['outputs'])!=2 or{v['mode']for v in timing['outputs']}!={'source','packed'}or any(v['actual_duration_ms']!=2020 or not v['indexed_palette_decoded_pixel_timeline_exact']or v['total_game_ticks_with_endpoint_sample']!=121 or len(v['frames'])!=121 or not v['no_artificial_terminal_hold_added']for v in timing['outputs']):raise ValueError('Exact decoded121-sample source/packed timelines required')
    if set(proof['strict_body_hex'])!=set(ENTRY):raise ValueError('Both strict source bodies required')
    for slot,row in ENTRY.items():
        body=bytes.fromhex(proof['strict_body_hex'][slot]);report=a['animation_reports'][slot]
        if hashlib.sha256(body).hexdigest()!=report['strict_body_sha256']or hashlib.sha256(native_clip(body,row['duration_ticks'])).hexdigest()!=NATIVE_SHA[slot]or report['native_sha256']!=NATIVE_SHA[slot]or report['native_flags']!=NATIVE_FLAGS:raise ValueError('Exact native16 roots/body/source clips differ: '+slot)
    return prior,r


def collect_study(package,study,capture):
    package=Path(package);study=Path(study);capture=Path(capture);base=study.parent
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('First entry stage requires qualified177 icons')
    paths=dict(authoring=study/'authoring.json',geometry=base/'v2/audit-v1/source-native-entry-audit.json',root_format=study/'root-format-proof.json',own_begin=base/'own-begin-native16-v5/own-begin-proof.json',timing=study/'timed-preview-v1/timed-preview-review.json',visual=study/'root-visual-review-v1.json',source_contact_review=base/'v2/root-source-contact-review-v1.json',qualified_inputs=capture/'source-inputs.json',qualification=capture/'icons-qualification.json',native_union=base/'native-contract-union-v1.json')
    proof=dict(schema='scorpion-entry-source-v1',source_sha256=SOURCE_SHA,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_main_text=(package/'main.asm').read_bytes().decode('utf-8'),prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),strict_body_hex={s:(study/'strict-body'/f'{s}.bin').read_bytes().hex()for s in ENTRY},records={n:record(p)for n,p in paths.items()});prior,r=validate_proof(proof)
    if any(sha(package/n)!=h for n,h in r['qualified_inputs'].items())or sha(Path(r['authoring']['candidate']))!=SOURCE_SHA:raise ValueError('Actual source/qualified177 bytes changed')
    # These checks concern the actual reviewed artifacts, not only their ledgers.
    for name,h in r['visual']['reviewed_boards'].items():
        if sha(name)!=h:raise ValueError('Reviewed actual source/native board changed')
    for output in r['timing']['outputs']:
        if sha(output['gif_path'])!=output['gif_sha256']:raise ValueError('Reviewed encoded entry GIF changed')
    return proof


@historical_scope('entrance')
def baseline_subject(package,manifest=None):
    """Validate181 current bytes before exposing only pinned177 historical input."""
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=current:raise ValueError('Supplied entry subject differs from actual manifest')
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,r=validate_proof(proof);inputs=r['qualified_inputs'];protected=set(inputs)-OVERLAYS
    if logical((package/PROOF_FILE).read_bytes(),PROOF_FILE)!=(json.dumps(proof,indent=2)+'\n').encode('utf-8'):raise ValueError('Entry changed protected qualified input source-proof serialization')
    if len(protected)!=173 or any(sha(package/n)!=inputs[n]for n in protected):raise ValueError('Entry changed protected qualified input RAW bytes')
    if any((package/f'stock_icon_{i}.png').exists()for i in range(1,6)):raise ValueError('Undeclared stock costume variants would change accepted six-yellow native processing')
    expected=copy.deepcopy(prior);expected.update(schema=SCHEMA,own_grounded_entry=True,blend_sha256=SOURCE_SHA,bindings_sha256=sha(package/'animation_sources.json'))
    expected['animations'].update({slot:dict(sha256=NATIVE_SHA[slot],duration_ticks=row['duration_ticks'],markers=MARKERS[slot])for slot,row in ENTRY.items()})
    changed=(OVERLAYS-{'source-manifest.json'})|ADDITIONS
    expected['matched_outputs'].update({n:dict(sha256=content_sha(package/n),raw_stage_sha256=sha(package/n),bytes=len(logical((package/n).read_bytes(),n)))for n in changed})
    expected['runtime_sources'].update({'main.asm':content_sha(package/'main.asm'),'ScorpionEntrance.asm':content_sha(package/'ScorpionEntrance.asm')})
    if current!=expected:raise ValueError('Entry changed protected qualified input identities/metadata outside explicit181 derivation')
    if sha(package/'scorpion.blend')!=SOURCE_SHA or(package/'main.asm').read_bytes()!=main_overlay(proof['prior_main_text'].encode('utf-8'))or(package/'ScorpionEntrance.asm').read_bytes()!=integration():raise ValueError('Entry changed protected qualified input source/main/event derivation')
    bindings=json.loads(proof['prior_bindings_text']);bindings['bindings'].update({s:binding(s)for s in ENTRY})
    if json.loads((package/'animation_sources.json').read_text(encoding='utf-8'))!=bindings:raise ValueError('Entry changed protected qualified input binding metadata')
    for slot,row in ENTRY.items():
        if(package/'animations'/f'{slot}.bin').read_bytes()!=native_clip(bytes.fromhex(proof['strict_body_hex'][slot]),row['duration_ticks']):raise ValueError('Reviewed native16 entry/source wrapper differs')
    names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(names)!=181 or set(p.relative_to(package).as_posix()for p in package.rglob('*')if p.is_file())-{'report.json'}!=names:raise ValueError('Incomplete/unexpected181 entry package inventory')
    return proof,prior


@historical_scope('entrance')
def historical_view(package):
    """Typed old scene identity plus only the two explicit historical text files."""
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if not current.get('own_grounded_entry'):return None
    proof,prior=baseline_subject(package,current)
    fields={'main.asm':'prior_main_text','animation_sources.json':'prior_bindings_text'}
    def raw(name):return proof[fields[name]].encode('utf-8')if name in fields else(package/name).read_bytes()
    return dict(prior=prior,raw=raw,scene_record=prior['matched_outputs']['scorpion.blend'],scene_sha256=BASELINE_SOURCE)
