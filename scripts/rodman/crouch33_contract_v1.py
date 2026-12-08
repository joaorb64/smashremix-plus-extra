"""Named source33/active20 successor; legacy source29 authority stays immutable."""
import copy,json
from pathlib import Path
from scripts.rodman import crouch_contract as P
from scripts.rodman.crouch_moves import move_data,integration_source,native_parameter_contract
from scripts.rodman.signature_data import artifact_digest

T,V=P.T,P.V
sha,digest,encode,inventory,read,map_digest=P.sha,P.digest,P.encode,P.inventory,P.read,P.map_digest
SOURCE='495dce3795e4ad823d2f915e9346dca1959c5980c53971801dd79035d20dc6ca'
AUTHOR='ba2a7aa53262e95ba6849d14279534057f46683c6e05f1134739a9f5ae99dc07'
AUDIT='555bf56347dee04a941453309193cbd6098505dd913e1db2a5c4025f9765fb63'
REVIEW='ae846e537784852587ca0cb75038528281da0f3fe56170fa2efcac97905b7f86'
ENCODING='4953c0abfa659c0e10d8e4d4bc287835d3ca51df9d144e63f8e4ffc7539589c3'
COMPACT840='760e801b1b6b85e644ab9096a40c6b3b3023edc94d7e2bab673ba8e258302981'
PARENT_PROOF='bfd936c0ce094f9b90d29d6125456e7553bdec8c8c3f9e981e8fb67a1ed8ae62'
PARENT_EXPORT='eb65818071467303b4ef91887fbe5cc730d9f07e657cbc10fe6cd034883eda49'
LEGACY_CONTRACT='abe61d27fc3eba607e1b28d69fa4db83caf6e62021d3561ee0548505d319cb4c'
NATIVE_REFERENCE=P.NATIVE_REFERENCE
# These remain unset until their actual source33/native/public phases execute.
SOURCE_EXPORT=NATIVE=FIRST_MATCHED_PROOF=None
OVERLAYS=set(P.OVERLAYS);ADDITIONS=set(P.ADDITIONS);AUDIT_KEYS=P.AUDIT_KEYS
TAKES=copy.deepcopy(P.TAKES)
for row in TAKES.values():row['action']=row['action'].replace('_OWN_V1','_DEFENSIVE_CLOSEST_ANCHOR_ELBOW_V8')
SCHEMA='rodman-owned-defensive-crouch-source33-active20-v1'

def read_raw(raw):return json.loads(raw)

def parent(proof):
    if sha(P.__file__)!=LEGACY_CONTRACT or digest(proof['parent29_proof_RAW'].encode())!=PARENT_PROOF or digest(proof['source29_export_RAW'].encode())!=PARENT_EXPORT:raise ValueError('Literal legacy29 contract/proof/export identities required')
    previous=read_raw(proof['parent29_proof_RAW']);P.validate_base(previous);exported=read_raw(proof['source29_export_RAW'])
    if not exported['pass_all']or(exported['source_Actions'],exported['native_clips'])!=(29,20)or exported['source_sha256']!=P.SOURCE or exported['source_base_proof_sha256']!=PARENT_PROOF:raise ValueError('Actual historical29/native20 export required')
    return previous,exported

def validate_base(proof):
    if proof['schema']!=SCHEMA or proof['source_sha256']!=SOURCE:raise ValueError('Named actual source33 subject required')
    for key,wanted in(('author_RAW',AUTHOR),('accepted_review_RAW',REVIEW)):
        if digest(proof[key].encode())!=wanted:raise ValueError('Actual source33 author/visual review changed')
    previous,old_export=parent(proof);author=read_raw(proof['author_RAW']);review=read_raw(proof['accepted_review_RAW'])
    if not author['pass_all']or author['candidate_sha256']!=SOURCE or author['source_Actions']!=33 or author['all29_reference_Actions']!=previous['all29_Actions']or len(author['new4_Actions'])!=4 or set(author['new4_Actions'])&set(author['all29_reference_Actions']):raise ValueError('Protected29 plus exactly four unique appended Actions required')
    all33={**author['all29_reference_Actions'],**author['new4_Actions']}
    if len(all33)!=33 or proof['all33_Actions']!=all33 or author['protected20_native']!=previous['animations']:raise ValueError('Actual33 Actions and independent historical20 packet ledger required')
    if proof['predecessor63_RAW']!=previous['predecessor63_RAW']or author['canonical63_RAW']!=previous['predecessor63_RAW']or proof['source_asset_sha256']!=author['original_source_assets_sha256']or proof['source_asset_sha256']!=previous['source_asset_sha256']:raise ValueError('Protected photographic63/model/rig/assets changed')
    if proof['protected_old20_packets_RAW']!={s:r['sha256']for s,r in previous['animations'].items()}:raise ValueError('Historical old20 packet identity changed')
    if set(author['new_animation_reports'])!=set(TAKES):raise ValueError('Exactly the original four logical slots must be replaced')
    animations=copy.deepcopy(previous['animations'])
    for slot,row in author['new_animation_reports'].items():
        if slot not in TAKES or row['action']!=TAKES[slot]['action']:raise ValueError('Explicit new active Action map required; no native_slot discovery')
        animations[slot]=dict(action=row['action'],loop=TAKES[slot]['loop'],sha256=row['sha256'])
    if len(animations)!=20 or set(animations)!=set(previous['animations'])or proof['animations']!=animations or proof['active20_packets_RAW']!={s:r['sha256']for s,r in animations.items()}:raise ValueError('Active20 must retain16 references and select four new packets')
    if not review['accepted_for_matched_native_crouch_and_contact_preparation']or not review['visual_approved']or(review['source_sha256'],review['authoring_sha256'],review['audit_sha256'],review['encoding_sha256'])!=(SOURCE,AUTHOR,AUDIT,ENCODING)or(review['RAW_frames'],review['movies'],review['actual_decoded_frames'],review['personally_viewed_complete_nonWait_decoded_boards'],review['personally_viewed_unique_Wait_views'],review['Wait_constant_quarter_channels'])!=(852,16,518,12,4,641)or not review['all_indexed_decoded_timelines_exact']:raise ValueError('Actual unique-pose/full-timing source33 visual review required')
    evidence=proof['strict840_contact_evidence']
    if proof['strict_audit_sha256']!=AUDIT or map_digest(evidence)!=COMPACT840 or(evidence['source_sha256'],evidence['authoring_sha256'],evidence['quarter_rows'],evidence['hurt_rows_count'],evidence['join_rows'])!=(SOURCE,AUTHOR,840,9240,9)or not evidence['pass_all']or not evidence['constant_Wait641_channels_exact']:raise ValueError('Actual unchanged-bound complete840 source33 evidence required')
    commands,contacts=move_data(evidence)
    if proof['new_hand_contacts']!=contacts or proof['commands_sha256']!=digest(commands):raise ValueError('Actual source-fitted new low-hand commands differ')
    if proof['tilt_base_RAW']!=previous['tilt_base_RAW']or proof['native_reference_RAW']!=previous['native_reference_RAW']or proof['native_parameter_contract']!=native_parameter_contract(read_raw(previous['native_reference_RAW'])):raise ValueError('Historical tilt/native parameter/constructor clock provenance changed')
    if proof['overlays']!=sorted(OVERLAYS)or proof['additions']!=sorted(ADDITIONS):raise ValueError('Existing75 layout declaration changed')
    return author,commands

def prepare(package,study,audit,review,parent_export):
    package,study,parent_export=map(Path,(package,study,parent_export));V.guard(package);before=inventory(package)
    for path,wanted in((study/'authoring.json',AUTHOR),(Path(audit),AUDIT),(Path(review),REVIEW),(parent_export/'crouch-proof-base.json',PARENT_PROOF),(parent_export/'crouch-export.json',PARENT_EXPORT)):
        if sha(path)!=wanted:raise ValueError('Actual named source33/historical29 receipt required: '+str(path))
    author,measured=read(study/'authoring.json'),read(audit);previous=read(parent_export/'crouch-proof-base.json');old_export=read(parent_export/'crouch-export.json');P.validate_base(previous)
    if before!=author['canonical63_RAW']or before!=previous['predecessor63_RAW']or sha(author['candidate'])!=SOURCE:raise ValueError('Exact current63 and saved33 required')
    if any(sha(parent_export/n)!=v['sha256']for n,v in old_export['files'].items()):raise ValueError('Original actual source29/native20 export changed')
    if set(author['new_animation_reports'])!=set(TAKES):raise ValueError('Exactly the original four logical slots must be replaced')
    animations=copy.deepcopy(previous['animations'])
    for slot,row in author['new_animation_reports'].items():
        if sha(study/'animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Actual new source33 packet changed')
        animations[slot]=dict(action=row['action'],loop=TAKES[slot]['loop'],sha256=row['sha256'])
    evidence={k:measured[k]for k in AUDIT_KEYS};commands,contacts=move_data(evidence)
    proof=dict(schema=SCHEMA,source_sha256=SOURCE,strict_audit_sha256=AUDIT,author_RAW=(study/'authoring.json').read_bytes().decode(),accepted_review_RAW=Path(review).read_bytes().decode(),parent29_proof_RAW=(parent_export/'crouch-proof-base.json').read_bytes().decode(),source29_export_RAW=(parent_export/'crouch-export.json').read_bytes().decode(),tilt_base_RAW=previous['tilt_base_RAW'],native_reference_RAW=previous['native_reference_RAW'],native_parameter_contract=previous['native_parameter_contract'],predecessor63_RAW=before,source_asset_sha256=author['original_source_assets_sha256'],all33_Actions={**author['all29_reference_Actions'],**author['new4_Actions']},protected_old20_packets_RAW={s:r['sha256']for s,r in previous['animations'].items()},active20_packets_RAW={s:r['sha256']for s,r in animations.items()},animations=animations,strict840_contact_evidence=evidence,new_hand_contacts=contacts,commands_sha256=digest(commands),overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),native_source33_entry_stale_AV_full_and_compiled_gate_pending=True,installed=False,live_gameplay_verified=False)
    validate_base(proof);return proof

def complete_proof(base,exported,native):
    validate_base(base)
    if SOURCE_EXPORT is None or NATIVE is None or sha(exported)!=SOURCE_EXPORT or sha(native)!=NATIVE:raise ValueError('Source33 export and completed native subject must execute before75 staging')
    e,n=read(exported),read(native)
    if not e['pass_all']or(e['source_Actions'],e['native_clips'])!=(33,20)or e['source_sha256']!=SOURCE or not n['pass_all']or not n.get('complete_native_gate')or not n.get('physical_victim_contact_complete')or not n.get('all_new_tilt_and_crouch_bindings_executed')or n['source_sha256']!=SOURCE or n['source_export_sha256']!=SOURCE_EXPORT:raise ValueError('Actual complete current native proof required; no partial/old29 reuse')
    result=copy.deepcopy(base);result.update(source_export_RAW=Path(exported).read_bytes().decode(),native_proof_RAW=Path(native).read_bytes().decode());return result

def source_bindings(proof):
    validate_base(proof);value=read_raw(T.source_bindings(read_raw(proof['tilt_base_RAW'])))
    for slot,row in TAKES.items():value['bindings'][slot]=dict(action=row['action'],loop=row['loop'])
    value['gameplay']['custom_action_overrides']['Crouch / low A']='Own defensive8/160loop/10 bodies; original native0/1 clocks/callbacks; low-hand check10..14.'
    value['crouch_source']=dict(record='crouch-source.json',source_Actions=33,native_clips=20,protected29_reference_Actions=True,old20_reference_packets=True,active16plus4=True)
    return encode(value)

def main_source(proof):
    validate_base(proof);base=T.main_source(read_raw(proof['tilt_base_RAW']));return base+(b''if base.endswith(b'\n')else b'\n')+integration_source()

def manifest(package,proof):
    validate_base(proof);package=Path(package);value=T.manifest(package,read_raw(proof['tilt_base_RAW']));value.update(blend_sha256=SOURCE,editable_source_Action_count=33,own_crouch_low_hand=True,crouch_source='crouch-source.json');author=read_raw(proof['author_RAW'])
    for slot,row in TAKES.items():value['animations'][slot]=dict(action=row['action'],report=author['new_animation_reports'][slot]['report'],markers=list(row['markers'].items()))
    for name in sorted((OVERLAYS-{'source-manifest.json'})|ADDITIONS):value['generated_files'][name]=artifact_digest(name,(package/name).read_bytes())
    return value

def guard(package,require_first=True):
    package=Path(package);proof=read(package/'crouch-source.json');validate_base(proof);actual=inventory(package)
    if FIRST_MATCHED_PROOF is None or SOURCE_EXPORT is None or NATIVE is None:raise ValueError('Named source33 native/stage/install/repeat adoption remains unexecuted')
    if require_first and actual['crouch-source.json']!=FIRST_MATCHED_PROOF:raise ValueError('Actual first matched source33 proof required')
    if sha(package/'rodman.blend')!=SOURCE or(package/'main.asm').read_bytes()!=main_source(proof)or(package/'animation_sources.json').read_bytes()!=source_bindings(proof):raise ValueError('Canonical source33/active binding bytes changed')
    exported=read_raw(proof['source_export_RAW']);native=read_raw(proof['native_proof_RAW'])
    if digest(proof['source_export_RAW'].encode())!=SOURCE_EXPORT or digest(proof['native_proof_RAW'].encode())!=NATIVE or not exported['pass_all']or not native['pass_all']:raise ValueError('Actual adopted export/native records required')
    expected=(set(proof['predecessor63_RAW'])-OVERLAYS)|OVERLAYS|ADDITIONS
    if set(actual)!=expected or len(actual)!=75:raise ValueError('Complete exact75 inventory required')
    for name,h in proof['predecessor63_RAW'].items():
        if name not in OVERLAYS and actual[name]!=h:raise ValueError('Protected63 input changed '+name)
    for name,row in exported['files'].items():
        if actual[name]!=row['sha256']:raise ValueError('Actual matched exported resource differs '+name)
    return proof,actual
