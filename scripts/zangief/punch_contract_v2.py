"""Fail-closed43-to51 owned punch layer; old ground proof is immutable.

The actual full-movie, native source export and body/input/loop/contact receipts
must be pinned before a candidate can be installed. No acceptance is inferred
from the passed source author, strict522 or earlier dispatch scout alone.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.zangief import ground_kit_contract as G
from scripts.zangief import punch_receipts_v2 as E
from scripts.zangief.inspect_punch_match_v4 import SOURCE,AUTHOR,AUDIT,GROUND_REVIEW,ADDITIONS,OVERLAYS
from scripts.zangief.punch_data import PUNCHES,PASSED_DISPATCH_SHA256
from scripts.zangief.punch_moves import move_data,integration_source

BASE43='4219d38abc4d689d74a9dcc85d5156994c03cdaf359aaa0fefb1a95750ff4d58'
COMPACT522='4cb1881ec3992ed3c2e11d7bcd4f7f81261f498c79c75bac02907de9a4f87b44'
OPERANDS='324afb33fd3fc8152994489026c60ce62452e9c046d73b0efa4e1a85fade4247'
REVIEW='e1e8b05317bb52a4222d4d0069018ee126e588b1ad892285507e11a0ef8c34b8' # Actual accepted V4 full316/222/25-board coordinator review.
SOURCE_EXPORT=None # Actual source23/model/Main/23-clip exporter result only.
NATIVE=None # Actual full body/input/PauseScript-loop/contact result only.
FIRST_MATCHED_PROOF=None # Pin actual executed complete51 proof before install.
AUDIT_KEYS=('pass_all','source_sha256','authoring_sha256','quarter_rows','hurt_rows_count','join_rows','default_size_applied_once','maximum_TOTAL','maximum_motion','maximum_rigid_skin','maximum_grounded_sole','maximum_foot_plant_delta','minimum_body_floor','active_hand_surface_rows')


def encode(x):return(json.dumps(x,indent=2)+'\n').encode('utf-8')
def digest(x):return hashlib.sha256(x).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
def read(p):return json.loads(Path(p).read_bytes())
def inventory(p):return G.inventory(Path(p))
def raw_digest(x):return digest((json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode())


def validate_base(proof):
    if proof['schema']!='zangief-original-six-punch-layer-v1'or proof['source_sha256']!=SOURCE or proof['strict_audit_sha256']!=AUDIT:raise ValueError('Actual source23/strict522 punch layer required')
    if digest(proof['author_RAW'].encode())!=AUTHOR or digest(proof['ground_source_RAW'].encode())!=G.SOURCE_PROOF_SHA256 or digest(proof['qualified43_review_RAW'].encode())!=GROUND_REVIEW or digest(proof['operands_RAW'].encode())!=OPERANDS or digest(proof['dispatch_RAW'].encode())!=PASSED_DISPATCH_SHA256:raise ValueError('Actual immutable author/ground43/qualified26/operands/native dispatch provenance required')
    if digest(proof['preserved_rejected_V1_review_RAW'].encode())!='92d77456daa242adf941d06034d587e71189acb35610930314908c0bc4155c19'or json.loads(proof['preserved_rejected_V1_review_RAW'])['accepted_for_native_punch_kit']:raise ValueError('Preserved rejected V1 history cannot become current positive review')
    author=json.loads(proof['author_RAW']);before=proof['predecessor43_RAW']
    if len(before)!=43 or raw_digest(before)!=BASE43 or author['canonical43_RAW']!=before or proof['source_asset_sha256']!=author['source_asset_sha256']:raise ValueError('Original qualified43 history or selected assets changed')
    for field,name in(('predecessor_main_RAW','main.asm'),('predecessor_bindings_RAW','animation_sources.json'),('predecessor_manifest_RAW','export-manifest.json')):
        if digest(proof[field].encode())!=before[name]:raise ValueError('Exact original43 text history differs: '+name)
    if proof['overlays']!=sorted(OVERLAYS)or proof['additions']!=sorted(ADDITIONS)or digest(encode(proof['strict522_contact_evidence']))!=COMPACT522:raise ValueError('Minimal51 overlay/additions or actual strict contact summary changed')
    if REVIEW is None or digest(proof['accepted_review_RAW'].encode())!=REVIEW:raise ValueError('Pin actual completed full316 RAW/source+packed+decoded review before export')
    review=json.loads(proof['accepted_review_RAW']);commands,contacts=move_data(proof['strict522_contact_evidence'],review,json.loads(proof['operands_RAW']))
    if proof['new_hand_contacts']!=contacts or proof['commands_sha256']!=digest(commands):raise ValueError('Actual source-derived hand contacts or retained native controls changed')
    if len(author['preserved17_actions'])!=17 or len(author['new6_actions'])!=6 or len(author['preserved17_native'])!=17 or len(author['new_animation_reports'])!=6:raise ValueError('Preserve17 references/native clips and six new source takes')
    return author,commands


def prepare(package,study,audit,review,operands,dispatch,capture):
    package,study,capture=map(Path,(package,study,capture));ground,_=G.guard(package);before=inventory(package);author=read(study/'authoring.json');measured=read(audit)
    pins=((study/'authoring.json',AUTHOR),(audit,AUDIT),(operands,OPERANDS),(dispatch,PASSED_DISPATCH_SHA256),(capture/'root-fresh26-offline-review-v1.json',GROUND_REVIEW))
    if any(sha(path)!=wanted for path,wanted in pins)or REVIEW is None or sha(review)!=REVIEW:raise ValueError('Actual completed immutable source/geometry/dispatch/whole-movie proof required')
    if before!=author['canonical43_RAW']or raw_digest(before)!=BASE43 or sha(author['candidate'])!=SOURCE or not author['pass_all']or not measured['pass_all']:raise ValueError('Qualified43 and saved source23 required')
    animations=copy.deepcopy(author['preserved17_native'])
    for slot,row in author['new_animation_reports'].items():
        if sha(study/'animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Actual authored new native clip changed')
        animations[slot]=dict(action=row['action'],loop=PUNCHES[slot]['loop'],sha256=row['sha256'])
    commands,contacts=move_data(measured,read(review),read(operands))
    proof=dict(schema='zangief-original-six-punch-layer-v1',source_sha256=SOURCE,source_asset_sha256=author['source_asset_sha256'],strict_audit_sha256=AUDIT,strict522_contact_evidence={k:measured[k]for k in AUDIT_KEYS},
        preserved_rejected_V1_review_RAW=(study.parent/'source-v1/root-full-punch-visual-review-v1.json').read_bytes().decode(),author_RAW=(study/'authoring.json').read_bytes().decode(),ground_source_RAW=(package/'ground-kit-source.json').read_bytes().decode(),qualified43_review_RAW=(capture/'root-fresh26-offline-review-v1.json').read_bytes().decode(),operands_RAW=Path(operands).read_bytes().decode(),dispatch_RAW=Path(dispatch).read_bytes().decode(),accepted_review_RAW=Path(review).read_bytes().decode(),
        predecessor43_RAW=before,predecessor_main_RAW=(package/'main.asm').read_bytes().decode(),predecessor_bindings_RAW=(package/'animation_sources.json').read_bytes().decode(),predecessor_manifest_RAW=(package/'export-manifest.json').read_bytes().decode(),overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),all23_Actions={**author['preserved17_actions'],**author['new6_actions']},animations=animations,new_hand_contacts=contacts,commands_sha256=digest(commands),old_ground_SPD_lariat_model_profile_exact=True,new_compiled_native_qualification_pending=True,live_gameplay_verified=False)
    validate_base(proof);return proof


def complete_proof(base,source_export,native):
    validate_base(base)
    if SOURCE_EXPORT is None or NATIVE is None or sha(source_export)!=SOURCE_EXPORT or sha(native)!=NATIVE:raise ValueError('Actual source23 export and full new native body/input/loop/contact proofs required')
    export=E.verify_source(source_export);passed=E.verify_contact(native,NATIVE)
    if not export['pass_all']or(export['source_Actions'],export['native_clips'])!=(23,23)or export['source_sha256']!=SOURCE or not passed['pass_all']or not passed.get('complete_native_gate')or not passed.get('physical_victim_contact_complete')or passed['source_sha256']!=SOURCE or passed['source_export_sha256']!=SOURCE_EXPORT:raise ValueError('Actual matched same-source export/full native proof differs; a playback-only partial result cannot authorize staging')
    proof=copy.deepcopy(base);proof.update(source_export_RAW=Path(source_export).read_bytes().decode(),native_proof_RAW=Path(native).read_bytes().decode(),native_authority_schema='zangief-actual-current-context-A0C-stale24-v2',current_execution_ready_sha256=E.READY_SHA,current_context_short_sha256=E.SHORT,current_context_short_review_sha256=E.SHORT_REVIEW);return proof


def source_bindings(proof):
    result=json.loads(proof['predecessor_bindings_RAW'])
    for slot,row in PUNCHES.items():result[slot]=dict(action=row['action'],loop=row['loop'])
    result['_punch_kit_status']='Owned original six-punch source; native input/callbacks and old ground/SPD/lariat preserved; GPU/gameplay tracked separately.'
    return encode(result)


def main_source(proof):
    original=proof['predecessor_main_RAW'].encode();return original+(b''if original.endswith(b'\n')else b'\n')+integration_source()


def commands(proof):return validate_base(proof)[1]


def manifest(package,proof):
    package=Path(package);result=copy.deepcopy(json.loads(proof['predecessor_manifest_RAW']));result.update(source_blend_sha256=SOURCE,status='owned_six_punch_source_export_gameplay_unverified',punch_kit=dict(source='jab-source.json',source_Actions=23,native_clips=23,new6_clips=True,strict522_sha256=AUDIT,predecessor_ground_proof_RAW_sha256=G.SOURCE_PROOF_SHA256,predecessor43_history_sha256=BASE43,native_qualification_tracked_separately=True,live_gameplay_verified=False))
    for slot,row in PUNCHES.items():result['animations'][slot]=dict(action=row['action'],source_sha256=SOURCE,native_sha256=proof['animations'][slot]['sha256'],loop=row['loop'],duration_ticks=row['duration'])
    for name in sorted((OVERLAYS-{'export-manifest.json'})|ADDITIONS):result['files'][name]=G.record(name,(package/name).read_bytes())
    return result


def guard(package,require_first=True):
    package=Path(package);raw=inventory(package);proof=read(package/'jab-source.json');author,_=validate_base(proof)
    if require_first and(FIRST_MATCHED_PROOF is None or raw['jab-source.json']!=FIRST_MATCHED_PROOF):raise ValueError('Actual first complete51 source proof RAW must be pinned before adoption')
    if SOURCE_EXPORT is None or NATIVE is None or digest(proof['source_export_RAW'].encode())!=SOURCE_EXPORT or digest(proof['native_proof_RAW'].encode())!=NATIVE:raise ValueError('Actual completed source/native evidence cannot be replaced by self-rehashed metadata')
    if proof.get('native_authority_schema')!='zangief-actual-current-context-A0C-stale24-v2' or proof.get('current_execution_ready_sha256')!=E.READY_SHA or proof.get('current_context_short_sha256')!=E.SHORT or proof.get('current_context_short_review_sha256')!=E.SHORT_REVIEW:raise ValueError('Actual new current-context A0C/stale24 authority required; old fresh-stale/omitted initializer drafts cannot qualify')
    E.verify_source();E.verify_contact(E.CONTACT_PATH,NATIVE)
    native=json.loads(proof['native_proof_RAW'])
    if not native['pass_all']or not native.get('complete_native_gate')or not native.get('physical_victim_contact_complete'):raise ValueError('Retained playback-only/partial native evidence cannot become complete native authority')
    before=proof['predecessor43_RAW']
    if len(raw)!=51 or set(raw)!=set(before)|ADDITIONS or any(raw[n]!=h for n,h in before.items()if n not in OVERLAYS):raise ValueError('Complete51/protected39 matched set required')
    if raw['zangief.blend']!=SOURCE or(package/'main.asm').read_bytes()!=main_source(proof)or(package/'animation_sources.json').read_bytes()!=source_bindings(proof)or(package/'jab_data.asm').read_bytes()!=commands(proof):raise ValueError('Actual source/bindings/native event overlay differs')
    for slot,row in proof['animations'].items():
        if raw['animations/'+slot+'.bin']!=row['sha256']:raise ValueError('Actual preserved17/new6 native clip changed')
    export=json.loads(proof['source_export_RAW'])
    if not export['pass_all']or any(raw[n]!=r['sha256']for n,r in export['files'].items()):raise ValueError('Actual source23 model/Main/native23 export differs')
    if(package/'export-manifest.json').read_bytes()!=encode(manifest(package,proof)):raise ValueError('Complete51 source/export manifest differs')
    return proof,raw
