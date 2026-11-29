"""Complete63-to75 source29/native20 contract; source25/16 is history, not69 adoption."""
import copy
import json
from pathlib import Path
from scripts.rodman import tilt_contract as T
from scripts.rodman import visual_contract as V
from scripts.rodman.crouch_motion_data import TAKES
from scripts.rodman.crouch_moves import move_data,integration_source,native_parameter_contract
from scripts.rodman.signature_data import artifact_digest

SOURCE='20620a5249e8a88569b0b4fb417c951f605369ee1fe7a3bea5fb100450948161'
AUTHOR='2f272cc22bb627a26709515dd7f0038fb1822fe417e4a5dc94c61eb50c550183'
AUDIT='f328b96897f251a6fd1c8743a000fa659fd01082aa1c379b181aef2a2b0fb9e1'
REVIEW='4716f031d2d6fe31dc61c36ed02dea1e20f42d966237e1a47360ccb8bb0dd6da'
ENCODING='e3243dd84ac3088dcdde8a525bf3652b8eb4b2b3eb86e806fe4c5e47a77997fe'
BASE_EXPORT16='f7b43115549ef040b4c3bc6c79981fd213ac896c0e8215042ef4b627538a76e4'
BASE_PROOF25='b451da4f25ea82fe08f4e65cdde7445ac778758b65516664732bf064e0c804b1'
COMPACT840='ff45b7cb495e03a9ae8003f7cd215bae6da5f02a7ea3b6c763126453557beac1'
NATIVE_REFERENCE='ae1b86b7ae634f58aa7123830d5c5bcb79e3ac00ca626ebf323028da280df33e'
SOURCE_EXPORT=NATIVE=FIRST_MATCHED_PROOF=None
OVERLAYS=set(T.OVERLAYS)
ADDITIONS=set(T.ADDITIONS)|{'crouch_data.asm','crouch-source.json'}|{'animations/'+s+'.bin'for s in TAKES}
AUDIT_KEYS=('pass_all','source_sha256','authoring_sha256','default_size_applied_once','quarter_rows','hurt_rows_count','join_rows',
    'joins','active_hand_surface_rows','maximum_TOTAL','maximum_motion','maximum_rigid_skin','maximum_absolute_sole',
    'maximum_sole_delta','maximum_source_shoulder_gap','maximum_native_shoulder_gap','minimum_body_floor',
    'constant_Wait641_channels_exact','native_binary_sha256','retained1780_geometry_sha256','retained_V5_524_sha256',
    'actual_constructor_contract_pending')
sha,digest,encode,inventory,read,map_digest=V.sha,V.digest,V.encode,V.inventory,T.read,T.map_digest


def validate_base(proof):
    if proof['schema']!='rodman-owned-crouch-low-hand-source29-layer-v1' or proof['source_sha256']!=SOURCE:
        raise ValueError('Actual reviewed source29 layer required')
    for key,pin in (('author_RAW',AUTHOR),('accepted_review_RAW',REVIEW),('tilt_base_RAW',BASE_PROOF25),('source25_export_RAW',BASE_EXPORT16),('native_reference_RAW',NATIVE_REFERENCE)):
        if digest(proof[key].encode())!=pin:raise ValueError('Immutable source29/source25 history changed: '+key)
    base=read_raw(proof['tilt_base_RAW']);T.validate_base(base)
    if proof['native_parameter_contract']!=native_parameter_contract(read_raw(proof['native_reference_RAW'])):
        raise ValueError('Actual native rows/callbacks/constructor clock contract changed')
    author=read_raw(proof['author_RAW']);old_export=read_raw(proof['source25_export_RAW']);review=read_raw(proof['accepted_review_RAW'])
    if (not author['pass_all'] or author['candidate_sha256']!=SOURCE or author['source_Actions']!=29
            or author['all25_reference_Actions']!=base['all25_Actions'] or len(author['new4_Actions'])!=4
            or proof['predecessor63_RAW']!=base['predecessor63_RAW'] or author['canonical63_RAW']!=base['predecessor63_RAW']
            or not old_export['pass_all'] or (old_export['source_Actions'],old_export['native_clips'])!=(25,16)
            or old_export['source_sha256']!=T.SOURCE or old_export['source_base_proof_sha256']!=BASE_PROOF25):
        raise ValueError('Actual qualified63, exact25 references and actual source25/native16 export required; no69 adoption claim')
    if (not review['accepted_for_matched_native_crouch_and_contact_preparation'] or review['source_sha256']!=SOURCE
            or review['authoring_sha256']!=AUTHOR or review['audit_sha256']!=AUDIT or review['encoding_sha256']!=ENCODING
            or (review['personally_viewed_complete_boards'],review['RAW_frames'],review['decoded_frames'])!=(32,852,518)):
        raise ValueError('Actual full32-board/852RAW/518decoded source29 review required')
    evidence=proof['strict840_contact_evidence']
    if (map_digest(evidence)!=COMPACT840 or evidence['source_sha256']!=SOURCE or evidence['authoring_sha256']!=AUTHOR
            or proof['strict_audit_sha256']!=AUDIT):raise ValueError('Immutable exact840 contact/geometry evidence changed')
    commands,contacts=move_data(evidence)
    if proof['new_hand_contacts']!=contacts or proof['commands_sha256']!=digest(commands):
        raise ValueError('Actual source-derived low-hand contact/events changed')
    animations=copy.deepcopy(base['animations'])
    for slot,row in author['new_animation_reports'].items():
        animations[slot]=dict(action=row['action'],loop=TAKES[slot]['loop'],sha256=row['sha256'])
    if (proof['animations']!=animations or len(animations)!=20 or proof['all29_Actions']!={**author['all25_reference_Actions'],**author['new4_Actions']}
            or proof['source_asset_sha256']!=author['original_source_assets_sha256'] or proof['source_asset_sha256']!=base['source_asset_sha256']
            or proof['overlays']!=sorted(OVERLAYS) or proof['additions']!=sorted(ADDITIONS)):
        raise ValueError('Complete29 Actions/20 clips/source assets/minimal75 declaration changed')
    for slot,row in base['animations'].items():
        if old_export['files']['animations/'+slot+'.bin']['sha256']!=row['sha256']:
            raise ValueError('Actual source25 native16 baseline changed: '+slot)
    return author,commands


def read_raw(value):return json.loads(value)


def prepare(package,study,audit,review,base_export):
    package,study,base_export=map(Path,(package,study,base_export));V.guard(package);before=inventory(package)
    for path,pin in ((study/'authoring.json',AUTHOR),(Path(audit),AUDIT),(Path(review),REVIEW),
        (base_export/'tilt-export.json',BASE_EXPORT16),(base_export/'tilt-proof-base.json',BASE_PROOF25)):
        if sha(path)!=pin:raise ValueError('Actual immutable source29/source25 receipt required: '+str(path))
    author,measured,base,old_export=read(study/'authoring.json'),read(audit),read(base_export/'tilt-proof-base.json'),read(base_export/'tilt-export.json')
    reference=Path(__file__).resolve().parents[2]/'artifacts/rodman/tilts-20261128/contract-v1/regular-A-contract.json'
    if sha(reference)!=NATIVE_REFERENCE:raise ValueError('Actual qualified63 native metadata required')
    T.validate_base(base)
    if before!=author['canonical63_RAW'] or before!=base['predecessor63_RAW'] or sha(author['candidate'])!=SOURCE:
        raise ValueError('Canonical63 and actual saved source29 must remain exact')
    if any(sha(base_export/name)!=row['sha256']for name,row in old_export['files'].items()):
        raise ValueError('Actual previously executed source25/native16 export changed')
    animations=copy.deepcopy(base['animations'])
    for slot,row in author['new_animation_reports'].items():
        if sha(study/'animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Actual new source29 native clip changed')
        animations[slot]=dict(action=row['action'],loop=TAKES[slot]['loop'],sha256=row['sha256'])
    evidence={key:measured[key]for key in AUDIT_KEYS};commands,contacts=move_data(evidence)
    proof=dict(schema='rodman-owned-crouch-low-hand-source29-layer-v1',source_sha256=SOURCE,strict_audit_sha256=AUDIT,
        author_RAW=(study/'authoring.json').read_bytes().decode(),accepted_review_RAW=Path(review).read_bytes().decode(),
        tilt_base_RAW=(base_export/'tilt-proof-base.json').read_bytes().decode(),source25_export_RAW=(base_export/'tilt-export.json').read_bytes().decode(),
        native_reference_RAW=reference.read_bytes().decode(),native_parameter_contract=native_parameter_contract(read(reference)),
        predecessor63_RAW=before,strict840_contact_evidence=evidence,overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),
        all29_Actions={**author['all25_reference_Actions'],**author['new4_Actions']},source_asset_sha256=author['original_source_assets_sha256'],
        animations=animations,new_hand_contacts=contacts,commands_sha256=digest(commands),
        ordinary0_callbacks_input_and_original_crouch_events_preserved=True,
        predecessor69_not_installed_or_separately_native_qualified=True,
        tuning='Reversible original7-damage angle30 low right-hand check10..14; actual source-fitted volume. No Hangtime tuning claim.',
        full_combined_tilt_crouch_native_gate_pending=True,live_gameplay_verified=False)
    validate_base(proof);return proof


def complete_proof(base,exported,native):
    validate_base(base)
    if SOURCE_EXPORT is None or NATIVE is None or sha(exported)!=SOURCE_EXPORT or sha(native)!=NATIVE:
        raise ValueError('Actual source29/native20 export and complete combined native proof must be pinned before75 staging')
    e,n=read(exported),read(native)
    if (not e['pass_all'] or (e['source_Actions'],e['native_clips'])!=(29,20) or e['source_sha256']!=SOURCE
            or not n['pass_all'] or not n.get('complete_native_gate') or not n.get('physical_victim_contact_complete')
            or not n.get('all_new_tilt_and_crouch_bindings_executed') or n['source_sha256']!=SOURCE or n['source_export_sha256']!=SOURCE_EXPORT):
        raise ValueError('Partial/old69 native proof cannot authorize the complete75 subject')
    proof=copy.deepcopy(base);proof.update(source_export_RAW=Path(exported).read_bytes().decode(),native_proof_RAW=Path(native).read_bytes().decode());return proof


def source_bindings(proof):
    value=read_raw(T.source_bindings(read_raw(proof['tilt_base_RAW'])))
    for slot,row in TAKES.items():value['bindings'][slot]=dict(action=row['action'],loop=row['loop'])
    value['gameplay']['custom_action_overrides']['Crouch / low A']='Owned8/160loop/10 crouch bodies with original native callbacks and0/1 clocks; original31 low-hand check10..14, no ball/new input.'
    value['crouch_source']=dict(record='crouch-source.json',source_Actions=29,native_clips=20,all25_reference_Actions_and16_prior_clips_exact=True)
    return encode(value)


def main_source(proof):
    original=T.main_source(read_raw(proof['tilt_base_RAW']))
    return original+(b''if original.endswith(b'\n')else b'\n')+integration_source()


def manifest(package,proof):
    package=Path(package);value=T.manifest(package,read_raw(proof['tilt_base_RAW']))
    value.update(blend_sha256=SOURCE,editable_source_Action_count=29,own_crouch_low_hand=True,crouch_source='crouch-source.json')
    author=read_raw(proof['author_RAW'])
    for slot,row in TAKES.items():value['animations'][slot]=dict(action=row['action'],report=author['new_animation_reports'][slot]['report'],markers=list(row['markers'].items()))
    for name in sorted((OVERLAYS-{'source-manifest.json'})|ADDITIONS):value['generated_files'][name]=artifact_digest(name,(package/name).read_bytes())
    return value


def guard(package,require_first=True):
    package=Path(package);actual=inventory(package);proof=read(package/'crouch-source.json');validate_base(proof)
    if require_first and (FIRST_MATCHED_PROOF is None or actual['crouch-source.json']!=FIRST_MATCHED_PROOF):
        raise ValueError('Pin actual first complete75 proof before adoption')
    if SOURCE_EXPORT is None or NATIVE is None or digest(proof['source_export_RAW'].encode())!=SOURCE_EXPORT or digest(proof['native_proof_RAW'].encode())!=NATIVE:
        raise ValueError('Immutable actual source29/native receipts required')
    before=proof['predecessor63_RAW']
    if len(actual)!=75 or set(actual)!=set(before)|ADDITIONS or any(actual[n]!=h for n,h in before.items()if n not in OVERLAYS):
        raise ValueError('Complete75/full63 history/protected59 inputs required')
    if (actual['rodman.blend']!=SOURCE or (package/'main.asm').read_bytes()!=main_source(proof)
            or (package/'animation_sources.json').read_bytes()!=source_bindings(proof)
            or (package/'crouch_data.asm').read_bytes()!=validate_base(proof)[1]
            or (package/'tilt-source.json').read_bytes()!=proof['tilt_base_RAW'].encode()):raise ValueError('Actual source29/callback/event/binding layer changed')
    for slot,row in proof['animations'].items():
        if actual['animations/'+slot+'.bin']!=row['sha256']:raise ValueError('One of the complete20 clips changed: '+slot)
    e=read_raw(proof['source_export_RAW']);n=read_raw(proof['native_proof_RAW'])
    if (not e['pass_all'] or (e['source_Actions'],e['native_clips'])!=(29,20) or e['source_sha256']!=SOURCE
            or any(actual[name]!=r['sha256']for name,r in e['files'].items())
            or not n['pass_all'] or not n.get('complete_native_gate') or not n.get('physical_victim_contact_complete')
            or n['source_sha256']!=SOURCE or n['source_export_sha256']!=SOURCE_EXPORT
            or not n.get('all_new_tilt_and_crouch_bindings_executed')):raise ValueError('Actual full75 source/native gate incomplete')
    if (package/'source-manifest.json').read_bytes()!=encode(manifest(package,proof)):raise ValueError('Matched75 manifest differs')
    return proof,actual
