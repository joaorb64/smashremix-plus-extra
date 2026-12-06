"""Explicit149-file ground-motion layer on the qualified139-file dash subject."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib
import json
from pathlib import Path
from scripts.scorpion.source_contract import sha,digest
from scripts.scorpion.motion_data import MOTIONS,action_name
from scripts.scorpion.motion_moves import integration,main_overlay,binding_rows

BASELINE_MANIFEST='670e3279c1cffa2e7081156aeb2c5c6cb2cf5ec2d4480c13ca732733dd4af1fb'
BASELINE_BLEND='215b722faa72f7ef9fb3671c14d8fedf8dfe8ec743ec0b949baa09ef4919a749'
REVIEWED_BLEND='1c41debcc7bc2e0aa93a9abbb43b05c6f5931420143626f0a83f197d7e2b27a2'
SCHEMA='scorpion-mk4-matched-ground-motions-v9'
OVERLAYS={'source-manifest.json','scorpion.blend','main.asm','animation_sources.json'}
ADDITIONS={'ScorpionMotions.asm','motion-source.json',*(f'animations/{s}.bin'for s in MOTIONS)}


def record(path):
    data=Path(path).read_bytes();return dict(sha256=hashlib.sha256(data).hexdigest(),text=data.decode('utf-8'))


def json_record(proof,name):
    row=proof['records'][name]
    if hashlib.sha256(row['text'].encode('utf-8')).hexdigest()!=row['sha256']:raise ValueError('Embedded motion proof bytes differ: '+name)
    return json.loads(row['text'])


def authoring(proof):return json_record(proof,'authoring')


def collect_study(package,study):
    """First-stage only: retain actual reviewed bytes; routine export needs no artifacts."""
    package=Path(package);study=Path(study);author=json.loads((study/'authoring.json').read_text(encoding='utf-8'))
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or author['candidate_sha256']!=REVIEWED_BLEND or sha(author['candidate'])!=REVIEWED_BLEND:raise ValueError('Requires qualified139 baseline and reviewed v4 scene')
    v3=Path(author['dash_transition_refinement']['native_transition_proof']).parent;v1=Path(author['run_refinement']['native_world_trace']).parent
    paths=dict(authoring=study/'authoring.json',audit=study/'audit-v1/source-native-motion-audit.json',visual_review=study/'root-review.json',encoded_review=study/'transition-review-v1/review.json',
        native_world=Path(author['run_refinement']['native_world_trace']),native_transition=Path(author['dash_transition_refinement']['native_transition_proof']),native_walk_turn=v1/'native-walk-turn-v1.json',
        prior_run_visual_review=v3/'root-review.json',prior_base_visual_review=v1/'root-review.json')
    proof=dict(schema='scorpion-ground-motion-source-bridge-v1',candidate_sha256=REVIEWED_BLEND,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_main_text=(package/'main.asm').read_bytes().decode('utf-8'),prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()},ordinary_source_entries=26,actual_native_roles=list(range(4,29)),native_flags=1,source_clocks_and_physics_unchanged=True)
    receipt=json_record(proof,'encoded_review')
    for path,value in receipt['raw_manifest_hashes'].items():
        if sha(path)!=value:raise ValueError('Reviewed raw movie manifest changed')
    for output in receipt['outputs'].values():
        for row in output.values():
            if sha(row['gif'])!=row['gif_sha256']:raise ValueError('Reviewed encoded movie changed')
            for image in row['sources']:
                if sha(image['path'])!=image['sha256']:raise ValueError('Reviewed movie frame changed')
    for row in receipt['reused_seven_motion_visuals_by_action_native_art_rig_identity'].values():
        for image in row['gifs'].values():
            if sha(image['gif'])!=image['sha256']:raise ValueError('Reviewed carried movie changed')
    validate_proof(proof)
    return proof


def validate_proof(proof):
    if proof['schema']!='scorpion-ground-motion-source-bridge-v1'or proof['candidate_sha256']!=REVIEWED_BLEND or proof['ordinary_source_entries']!=26 or proof['actual_native_roles']!=list(range(4,29))or proof['native_flags']!=1 or not proof['source_clocks_and_physics_unchanged']:raise ValueError('Ground-motion source/native contract differs')
    prior=json.loads(proof['prior_manifest_text']);author=authoring(proof);audit=json_record(proof,'audit');visual=json_record(proof,'visual_review');encoded=json_record(proof,'encoded_review');world=json_record(proof,'native_world');transition=json_record(proof,'native_transition');walk=json_record(proof,'native_walk_turn')
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST or prior['schema']!='scorpion-mk4-matched-dash-v8'or prior['blend_sha256']!=BASELINE_BLEND or len(prior['animations'])!=33:raise ValueError('Motion layer prior subject is not qualified33-clip dash baseline')
    inventory=author['canonical_package_sha256']
    if len(inventory)!=139 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_BLEND or author['candidate_sha256']!=REVIEWED_BLEND or len(author['preserved_actions'])!=34 or len(author['old_native_clips_exact'])!=33 or not author['saved_reloaded_original_source_exact']:raise ValueError('Incomplete old139/34Action/33clip source preservation')
    for key,name in (('prior_main_text','main.asm'),('prior_bindings_text','animation_sources.json')):
        if hashlib.sha256(proof[key].encode('utf-8')).hexdigest()!=inventory[name]:raise ValueError('Historical movement main/binding bytes differ')
    if set(author['animation_reports'])!=set(MOTIONS)or len(author['actual_source_support_guides'])!=618 or author['native_action_flags']!=1:raise ValueError('Incomplete8-motion native-clock/source guide set')
    for slot,row in MOTIONS.items():
        actual=author['animation_reports'][slot]
        if actual['duration_ticks']!=row['duration']or actual['loop']!=row['loop']or actual['action']!=action_name(slot):raise ValueError('Native movement clock/source Action changed: '+slot)
    run=author['run_refinement'];dash=author['dash_transition_refinement']
    if dash['prior_run_refinement_digest']!=digest(run)or len(dash['preserved_other41_action_fingerprints'])!=41 or len(dash['preserved_other7_native_sha256'])!=7 or dash['actual_native_run_threshold']!=16. or dash['exact_native_join_samples']!=[16,16.25,16.5,16.75,17]or not dash['c0_dash_attack_and_transn_unchanged']:raise ValueError('Explicit reviewed DASH-only transition overlay differs')
    if run['maximum_quarter_tick_leg_rotation_radians']>=.5 or run['quarter_tick_leg_rotation_limit_radians']!=.5 or len(run['actual_source_quarter_tick_leg_guards'])!=80 or run['measured_native_run_speed']!=75. or run['contact_windows']!=[[0,2,'L'],[10,12,'R']]:raise ValueError('Measured RUN contact/closed-knee-cycle proof differs')
    if not audit['pass_all']or audit['candidate_sha256']!=REVIEWED_BLEND or audit['actual_native_faces']!=741 or len(audit['samples'])!=618 or audit['actual_native_tree']!=list(range(4,29))or not audit['run_refinement_preserved_except_explicit_dash']:raise ValueError('Actual741-face source/native pose proof incomplete')
    if audit['maximum_actual_native_and_source_support_sole_error_native']>2 or audit['minimum_actual_native_and_source_floor_delta_native']< -2 or audit['maximum_body_horizontal_carry_native']>.25 or audit['maximum_fixed_link_error_native']>.1251:raise ValueError('Unchanged motion support/floor/carrier/link limits exceeded')
    contact=audit['actual_native_world_contact_rows'];joins=audit['actual_source_native_dash_run_transition_joins']
    if len(contact)!=12 or any(r['actual_evaluated_source_world_foot_slip_native']>.02 or r['actual_packed_world_foot_slip_native']>r['derived_existing_codec_bound_native']for r in contact)or len(joins)!=5 or any(r['maximum_actual_source_vertex_difference_native']>.003 or not r['all26_native_nine_word_poses_equal_run0']for r in joins):raise ValueError('Actual world-plant or16..17 source/native join differs')
    if not world['pass_all']or not transition['pass_all']or not walk['pass_all']or world['rom_sha256']!=author['captured_native_baseline']['rom_sha256']or transition['rom_sha256']!=world['rom_sha256']or walk['rom_sha256']!=world['rom_sha256']or walk['source_manifest_sha256']!=BASELINE_MANIFEST:raise ValueError('Captured native service receipts differ')
    if run['native_world_trace_sha256']!=proof['records']['native_world']['sha256']or dash['native_transition_proof_sha256']!=proof['records']['native_transition']['sha256']:raise ValueError('Embedded native receipt is not the actual source-author input')
    if len(world['frames'])!=42 or len(transition['rows'])!=14 or sum(bool(r['requested_statuses'])for r in transition['rows'])!=6 or len(walk['walk_phase_rows'])!=72 or len(walk['turn_rows'])!=26:raise ValueError('Missing actual native threshold/clock/phase controls')
    if visual['candidate_sha256']!=REVIEWED_BLEND or not visual['source_study_accepted']or visual['contacts_reviewed']!=36 or visual['full_raw_frames_reviewed']!=134 or visual['encoded_gifs_reviewed']!=4 or visual['native_audit_sha256']!=proof['records']['audit']['sha256']or visual['encoded_review_sha256']!=proof['records']['encoded_review']['sha256']:raise ValueError('Accepted actual source/packed review identity differs')
    if encoded['candidate_sha256']!=REVIEWED_BLEND or encoded['author_sha256']!=proof['records']['authoring']['sha256']or set(encoded['reused_seven_motion_visuals_by_action_native_art_rig_identity'])!=set(MOTIONS)-{'DASH'}or set(encoded['outputs'])!={'source-dash','packed-dash','source-transition','packed-transition'}:raise ValueError('Complete eight-motion visual identity bridge required')
    for slot,row in encoded['reused_seven_motion_visuals_by_action_native_art_rig_identity'].items():
        if row['native_sha256']!=author['animation_reports'][slot]['sha256']or row['preserved_action_fingerprint']!=dash['preserved_other41_action_fingerprints'][action_name(slot)]:raise ValueError('Carried reviewed acting/native identity differs')
    for name in ('prior_run_visual_review','prior_base_visual_review'):json_record(proof,name)
    return prior,author


@historical_scope('motion')
def baseline_subject(package,manifest):
    """Verify outer derivation before historical dash checks use its old subject."""
    package=Path(package);air_proof=None
    from scripts.scorpion.special_air_contract import historical_raw_reader
    old_raw=historical_raw_reader(package)
    if manifest.get('own_air_motions'):
        # Only the explicitly verified outer51-clip layer may supply the
        # exact historical41-clip subject. No historical proof is rewritten.
        from scripts.scorpion.air_contract import baseline_subject as air_subject
        air_proof,manifest=air_subject(package,manifest)
    proof=json.loads((package/'motion-source.json').read_text(encoding='utf-8'));prior,author=validate_proof(proof)
    subject_blend=manifest['blend_sha256']if air_proof else sha(package/'scorpion.blend')
    if not manifest.get('own_major_motions')or manifest['schema']!=SCHEMA or manifest['blend_sha256']!=REVIEWED_BLEND or subject_blend!=REVIEWED_BLEND:raise ValueError('Current ground-motion source/schema differs')
    for name,value in author['canonical_package_sha256'].items():
        if name not in OVERLAYS and old_raw(name)!=value:raise ValueError('Motion layer changed protected qualified input: '+name)
    subject_main=air_proof['prior_main_text'].encode('utf-8')if air_proof else(package/'main.asm').read_bytes()
    if subject_main!=main_overlay(proof['prior_main_text'].encode('utf-8'))or (package/'ScorpionMotions.asm').read_bytes()!=integration():raise ValueError('Movement script/callback-preserving binding derivation differs')
    expected=json.loads(proof['prior_bindings_text']);expected['bindings'].update(binding_rows())
    subject_bindings=json.loads(air_proof['prior_bindings_text'])if air_proof else json.loads((package/'animation_sources.json').read_text(encoding='utf-8'))
    if subject_bindings!=expected:raise ValueError('Ground-motion binding overlay changed an unrelated entry')
    if set(manifest['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or manifest['reference_files']!=prior['reference_files']:raise ValueError('Incomplete69managed/80reference motion inventory')
    unchanged=set(prior)-{'schema','blend_sha256','bindings_sha256','animations','matched_outputs','runtime_sources'}
    if any(manifest[k]!=prior[k]for k in unchanged):raise ValueError('Motion layer rebased historical metadata')
    for slot,row in prior['animations'].items():
        if manifest['animations'][slot]!=row or old_raw(f'animations/{slot}.bin')!=row['sha256']:raise ValueError('Motion layer changed old33/C0 clip: '+slot)
    return proof,prior


@historical_scope('motion')
def verify_motions(package,manifest):
    package=Path(package);proof,prior=baseline_subject(package,manifest);author=authoring(proof)
    for slot,row in MOTIONS.items():
        path=package/'animations'/f'{slot}.bin';expected=author['animation_reports'][slot];actual=manifest['animations'][slot]
        if sha(path)!=expected['sha256']or actual!=dict(sha256=expected['sha256'],duration_ticks=row['duration'],markers=expected['markers']):raise ValueError('Reviewed movement BIN/timing metadata differs: '+slot)
    return proof
