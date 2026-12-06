"""Draft250-file air overlay; first reviewed evidence then canonical-only export.

No pipeline calls this module until the full packed review is accepted. Each
historical binding reader validates the current physical outer subject first.
"""
import hashlib
import json
from pathlib import Path
from scripts.drmundo.dash_data import content_digest
from scripts.drmundo.air_data import SLOTS
from scripts.drmundo.air_layout import split_body
from scripts.drmundo.air_moves import move_data,expected_main,expected_bindings

SOURCE_SHA='4381cd310a0ef2ae29ab565e85a21ef369aa750597c17545520f9f9f9373be0a'
MODEL_SHA='bde6c95f545527b9f45b25ce667a67c55acebc517a03923196a1b0c4a6727d35'
PROFILE_SHA='a743a99ba425f331d023a68f8772f999a8831365a67667c6cfb36e561ee79ea1'
BASELINE_CONTENT_SHA='d820efccce36c102811723f42fc41d6582061be97ffaf99d864affe001f1915e'
OVERLAYS={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}
PROOF_PINS={'reference':'29ccabb0ac0ba506456486684fc86955ab3e36fb3da83e34a0c8936769140ff6','phase':'9dcb05ac924074e82dbacc7a82427e6e5e5134a012e48a9b25bb2fd6efd7b363','geometry':'909168d657bd0a4662889ec78a13cdbbafb6d6baffe2d705b5c6dee1536bc29b','native_body_world':'e601814864815438d2867d3823bbdd78d2509482946c74cd856cce8a5bf6398a','source_review':'bfe35ef73d75e07925470156e645075300decf8e516181d35a82e1fa53a4dad4'}
# Set only after the coordinator has inspected the complete packed movies.
PACKED_REVIEW_STABLE='ccee752553b812f6e168d16a452e685c05c8f10d7d3cd510ea8d68dc0a22c867'
AUTHOR_STABLE='6861930b0915d548a876d3145b24b7f0d08f50c939673cf327c45b5024e5f65f'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def stable(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()


def proof_guard(evidence):
    if evidence.get('schema')!='drmundo-air-reviewed-evidence-v1'or evidence.get('source_sha256')!=SOURCE_SHA:raise ValueError('Exact reviewed classic air source required')
    for name,expected in PROOF_PINS.items():
        if stable(evidence[name])!=expected:raise ValueError('Pinned accepted air proof differs: '+name)
    if stable(evidence['packed_review'])!=PACKED_REVIEW_STABLE or not evidence['packed_review']['source_and_packed_review_accepted']:raise ValueError('Complete packed-family visual review is still required')
    baseline=evidence['baseline239_content_sha256']
    if len(baseline)!=239 or stable(baseline)!=BASELINE_CONTENT_SHA:raise ValueError('Qualified239 content preservation subject differs')
    reference=evidence['previous_binding_reference']
    if set(reference)!={'main.asm','animation_sources.json'}or any(content_digest(n,text.encode('utf-8'))!=baseline[n]for n,text in reference.items()):raise ValueError('Exact old239 binding subject required')
    geometry=evidence['geometry'];native=evidence['native_body_world'];phase=evidence['phase']
    if not geometry['pass_all']or geometry['quarter_pose_count']!=958 or geometry['hurtbox_rows']!=10538 or len(geometry['actual_skin_and_composed_mesh_joins'])!=22 or geometry['actual_native_faces']!=5295 or geometry['actual_held_cleaver_faces']!=104:raise ValueError('All958/10538/22/5295/104 source-native proof required')
    if geometry['maximum_source_native_vertex_default_native']>2 or geometry['maximum_hurtbox_outside_native']>0 or geometry['maximum_source_hurtbox_outside_native']>0 or geometry['maximum_ground_support_sole_delta_native']>2 or geometry['maximum_actual_evaluated_source_ground_support_sole_native']>2 or geometry['minimum_ground_body_floor_delta_native']< -2 or geometry['minimum_ground_boot_floor_delta_native']< -2:raise ValueError('Unchanged source/body/hurt/floor limits required')
    if not native['pass_all']or len(native['load_rows'])!=22 or len(native['body_rows'])!=247 or len(native['rows'])!=328 or not native['actual25_native_reset_load_parse_play']or not native['common_air_and_position_stores_executed']or not native['all_resource_body_clocks_executed']or native['source_sha256']!=SOURCE_SHA:raise ValueError('Complete actual25-body/nominal-world proof required')
    if not phase['pass_all']or len(phase['root_rows'])!=212 or len(phase['phase_rows'])!=32:raise ValueError('Own native root/phase reference required')
    author=evidence['authoring']
    if stable(author)!=AUTHOR_STABLE or author['candidate_sha256']!=SOURCE_SHA or set(author['actions'])!=set(SLOTS)or any(author['actions'][s]['sha256']!=NATIVE_SHA[s]or author['actions'][s]['body_sha256']!=BODY_SHA[s]for s in SLOTS)or author['placeholder_Fall_holds']:raise ValueError('Reviewed ten native/body clips and real Fall acting required')
    fingerprint=evidence['source_action_fingerprint']
    if fingerprint['curves']!=geometry['new_saved_action_curves']or set(fingerprint['curves'])!={author['motion_tuning'][s]['action_name']for s in SLOTS}:raise ValueError('Exact reviewed new source curves required')
    expected_markers={author['motion_tuning'][s]['action_name']:[[n,t]for n,t in author['actions'][s]['markers'].items()]for s in SLOTS}
    if fingerprint['markers']!=expected_markers:raise ValueError('Exact reviewed source markers required')
    return evidence


def select_proof(package,source,scene_author,snapshot,markers,explicit=None):
    current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    installed=current.get('own_air_motions',False)
    previous=json.loads((package/'classic-integration.json').read_text(encoding='utf-8')).get('air_motion_overlay')if installed else None
    if installed:outer_guard(package,current)
    if explicit:
        selected=proof_guard(json.loads(Path(explicit).read_text(encoding='utf-8')))
        if installed and stable(selected)!=stable(proof_guard(previous['reviewed_evidence'])):raise ValueError('Explicit evidence cannot requalify or launder installed air source')
    else:
        if not installed or previous is None:raise ValueError('First air export requires explicit complete reviewed evidence')
        selected=proof_guard(previous['reviewed_evidence'])
    if not installed:
        baseline=selected['baseline239_content_sha256']
        if set(current['generated_files'])|{'source-manifest.json'}!=set(baseline)or any(content_digest(n,(package/n).read_bytes())!=h for n,h in baseline.items()):raise ValueError('First air export may not rebase an unreviewed canonical239 mutation')
    expected_source=SOURCE_SHA
    if current.get('own_original_arrival'):
        # outer_guard above validates actual269 and unchanged old58 source packets.
        from scripts.drmundo.arrival_package_v1 import SOURCE as ARRIVAL_SOURCE_SHA
        expected_source=ARRIVAL_SOURCE_SHA
    elif current.get('own_menu_acting'):
        from scripts.drmundo.menu_contract import SOURCE as MENU_SOURCE_SHA
        expected_source=MENU_SOURCE_SHA
    elif current.get('own_taunt'):
        # outer_guard above already validates the complete actual253 source
        # and its exact original54 Action records before this old air subject.
        from scripts.drmundo.taunt_contract import SOURCE_SHA as TAUNT_SOURCE_SHA
        expected_source=TAUNT_SOURCE_SHA
    if sha(source)!=expected_source:raise ValueError('Air source physical bytes changed')
    names={scene_author['motion_tuning'][s]['action_name']for s in SLOTS};actual=dict(curves={n:snapshot['actions'][n]for n in sorted(names)},markers=markers)
    if actual!=selected['source_action_fingerprint']:raise ValueError('Reviewed air curves/markers changed')
    expected=selected['authoring']
    # Scene metadata cannot contain its own eventual save-file hash. These
    # exact semantic fields precede SaveAs; raw source identity is pinned above.
    for key in('motion_tuning','actions','original_native_clips','original44_pose_markers','baseline239_files','reference_sha256','native_phase_sha256','placeholder_Fall_holds','fall_acting_refinement'):
        if scene_author[key]!=expected[key]:raise ValueError('Saved source air authoring contract differs: '+key)
    return selected


def overlay(stage,manifest,record):
    evidence=proof_guard(manifest.pop('air_reviewed_evidence'));author=manifest['air_authoring'];reference=evidence['previous_binding_reference']
    (stage/'main.asm').write_text(expected_main(reference),encoding='utf-8');(stage/'animation_sources.json').write_text(json.dumps(expected_bindings(reference,author),indent=2)+'\n',encoding='utf-8')
    record['air_motion_overlay']=dict(reviewed_evidence=evidence,reviewed_evidence_sha256=stable(evidence),protected_previous239_except_five_overlays=True,old43_native_clips_and44_actions_exact=True,all159_bank214_routes11_hurtboxes_preserved=True,native_callbacks_commands_physics_unchanged=True)
    for name in reference:record['carried_files'][name]=sha(stage/name)
    manifest.update(own_air_motions=True,schema='drmundo-classic-air-motions-source-v1',declared_original239_changes=sorted(OVERLAYS),air_reviewed_evidence_sha256=stable(evidence))


def outer_guard(stage,manifest):
    """Current physical bytes first; no historical reader can bypass this."""
    historical=None
    if manifest.get('own_taunt'):
        from scripts.drmundo.taunt_contract import qualified250_view
        historical=qualified250_view(stage,manifest);manifest=historical['manifest']
    record=historical['record'] if historical else json.loads((stage/'classic-integration.json').read_text(encoding='utf-8'));overlay=record['air_motion_overlay'];evidence=proof_guard(overlay['reviewed_evidence']);author=manifest['air_authoring'];baseline=evidence['baseline239_content_sha256'];reference=evidence['previous_binding_reference']
    if author!=evidence['authoring']:raise ValueError('Current air authoring identity differs')
    if not manifest.get('own_air_motions')or stable(evidence)!=overlay['reviewed_evidence_sha256']or stable(evidence)!=manifest['air_reviewed_evidence_sha256']:raise ValueError('Outer air evidence identity differs')
    source_sha=historical['raw']['drmundo.blend'] if historical else sha(stage/'drmundo.blend')
    if source_sha!=SOURCE_SHA or sha(stage/'profile.json')!=PROFILE_SHA or sha(stage/'character.bin')!=MODEL_SHA:raise ValueError('Actual selected scene/profile/5295 model changed')
    for name,expected in baseline.items():
        if name not in OVERLAYS and content_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Protected239 input changed: '+name)
    current_main=historical['bindings']['main.asm'].replace('\r\n','\n') if historical else (stage/'main.asm').read_text(encoding='utf-8')
    current_bindings=json.loads(historical['bindings']['animation_sources.json']) if historical else json.loads((stage/'animation_sources.json').read_text(encoding='utf-8'))
    if current_main!=expected_main(reference)or current_bindings!=expected_bindings(reference,author):raise ValueError('Actual current air main/bindings differ')
    bodies=manifest['air_body_animation_hex'];clips=manifest['animations']
    if set(clips)!=set(author['original_native_clips'])|set(SLOTS)or len(clips)!=53 or set(bodies)!=set(SLOTS):raise ValueError('Exact53 native clips and ten strict bodies required')
    for slot in SLOTS:
        native=(stage/'animations'/f'{slot}.bin').read_bytes();body=bytes.fromhex(bodies[slot])
        if hashlib.sha256(native).hexdigest()!=NATIVE_SHA[slot]or hashlib.sha256(body).hexdigest()!=BODY_SHA[slot]:raise ValueError('Actual reviewed new native/body bytes changed: '+slot)
        split_body(slot,native,body,evidence['reference'])
    if content_digest('air_motions_data.asm',(stage/'air_motions_data.asm').read_bytes())!=content_digest('air_motions_data.asm',move_data(clips,author,evidence['reference'])):raise ValueError('Actual physical air parameter source changed')
    if len(manifest['generated_files'])!=249 or set(manifest['generated_files'])|{'source-manifest.json'}!=set(baseline)|{'air_motions_data.asm',*('animations/'+s+'.bin'for s in SLOTS)}:raise ValueError('Complete250-file air managed inventory required')
    for name,expected in manifest['generated_files'].items():
        from scripts.drmundo.signature_data import artifact_digest
        # Only the exact five named taunt overlays use the pinned historical
        # subject. Every actual253 byte was already checked before projection.
        if historical and name in OVERLAYS:
            actual=artifact_digest(name,historical['bindings'][name].encode('utf-8')) if name in historical['bindings'] else historical['raw'][name]
        else:actual=artifact_digest(name,(stage/name).read_bytes())
        if actual!=expected:raise ValueError('Air managed physical file differs: '+name)
    return evidence


def historical_bindings(stage,manifest):
    return outer_guard(stage,manifest)['previous_binding_reference']


def historical_inventory(stage,manifest):
    return set(outer_guard(stage,manifest)['baseline239_content_sha256'])


def check_fresh_raw(stage,package,manifest):
    evidence=outer_guard(stage,manifest);protected=set(evidence['reference']['canonical239_files'])-OVERLAYS
    if len(protected)!=234:raise ValueError('Exact234 protected RAW files required')
    for name in protected:
        if(stage/name).read_bytes()!=(package/name).read_bytes():raise ValueError('Fresh air export changed protected RAW file: '+name)
    return dict(protected234_RAW_exact=True,declared_overlays=sorted(OVERLAYS),old43_native_exact=True,new_files=11,total_managed=250)
NATIVE_SHA={'RUN_TURN': '77e80080fbdadcf59e79e1e7c2720120cf98f9aaa134286a8132bc1cb4f90ca7', 'JUMP_SQUAT': 'c30dce12747db9ff64b2162197be87e77b15e7ff44e1f798801c93406a249781', 'JUMP_F': 'd1498aa172f4f5fa19b513a63b5cbf84a29f4233d106b1c944f36a705ac6fdd7', 'JUMP_B': '0a8236560f2dbe741aabd199bb8734705c773e2a0fd50757f0ab3ef6a347f6cf', 'AIR_JUMP_F': '1ad52c3135e88687ea91c61eb3e015093110460633ca34390c04472a93a71e64', 'AIR_JUMP_B': '5ea16d35c27543f6d592ee5034a4cf61d059f780ebc492f0f421757dd4019cd5', 'FALL': 'eec46804656a7ca125cbfb1826c0e7fcb699350b074ffc0811e7590493fcd865', 'FALL_AERIAL': '4caea9a3f16ce8b66bbe9ad7d3b25ce6fef6198c88a25fa4f88b5db3e4df1a92', 'LANDING_LIGHT': 'bc096841b151e381bd1ed7e29c55d3dcb36f6dec0250820e2d5d4d6fbe6c82b9', 'LANDING_HEAVY': '13ded5af58927d802f351d0dbea6799465dddb7ab054ebd42017d0b4780e8b0f'}
BODY_SHA={'RUN_TURN': '3732b9dac85c5947958764bf4fe0c5ad4418c18dd19fd5268fbfc63e772f4cca', 'JUMP_SQUAT': 'c30dce12747db9ff64b2162197be87e77b15e7ff44e1f798801c93406a249781', 'JUMP_F': 'd1498aa172f4f5fa19b513a63b5cbf84a29f4233d106b1c944f36a705ac6fdd7', 'JUMP_B': '20c8fd91f5eef8bbb850860298db6f02491074acf11917b320ccf1c215b53e4e', 'AIR_JUMP_F': '1ad52c3135e88687ea91c61eb3e015093110460633ca34390c04472a93a71e64', 'AIR_JUMP_B': 'd19343bdceb07a57c446c766263048a8ebe46bb8655b8fa17274fce43795545f', 'FALL': 'eec46804656a7ca125cbfb1826c0e7fcb699350b074ffc0811e7590493fcd865', 'FALL_AERIAL': '4caea9a3f16ce8b66bbe9ad7d3b25ce6fef6198c88a25fa4f88b5db3e4df1a92', 'LANDING_LIGHT': 'bc096841b151e381bd1ed7e29c55d3dcb36f6dec0250820e2d5d4d6fbe6c82b9', 'LANDING_HEAVY': '13ded5af58927d802f351d0dbea6799465dddb7ab054ebd42017d0b4780e8b0f'}
