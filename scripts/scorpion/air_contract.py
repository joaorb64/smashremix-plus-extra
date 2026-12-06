"""Explicit161-file air layer on the qualified149-file/41-clip subject."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib
import json
from pathlib import Path
from scripts.scorpion.source_contract import sha
from scripts.scorpion.air_data import AIR_MOTIONS,ROOT_PROGRAM_SHA,action_name,markers
from scripts.scorpion.air_layout import split_body
from scripts.scorpion.air_moves import integration,main_overlay,binding_rows
from scripts.scorpion.motion_contract import record,json_record

BASELINE_MANIFEST='907eb5463a2072592aeb0f01fc8847481f73b3d3fc48e527030766bef937d294'
BASELINE_BLEND='1c41debcc7bc2e0aa93a9abbb43b05c6f5931420143626f0a83f197d7e2b27a2'
REVIEWED_BLEND='728736e10a95ce141c9377eaeb07487b903c3da4985c1d3889bf7ecedaf45f88'
SCHEMA='scorpion-mk4-matched-air-motions-v10'
OVERLAYS={'source-manifest.json','scorpion.blend','main.asm','animation_sources.json'}
ADDITIONS={'ScorpionAirMotions.asm','air-source.json',*(f'animations/{s}.bin'for s in AIR_MOTIONS)}
# Explicit ecf4a1d reviewed evidence. A self-consistent rewritten ledger may
# not invent different native timing/world/visual results for the same scene.
REVIEWED_RECORD_SHA256={
    'authoring':'d4dd71014931d593388208684ea1fd6f4bd1a30c844cc3627798550aa6437c4b',
    'audit':'29907f43c9ecf09364aa9d674aec6bfe73315c6c324741bf130b4639c3133a04',
    'native_phase':'11b306557064873c57440d4fe7045cfeb4be6cb18303f1fb393cd795da4d81c8',
    'native_world':'4eef8196db07ced27062ef105faf25e1b6763936889625af1c371efb5bca4aea',
    'native_reference':'fc5a8ad2648bd1e7a25278fcbf5769cdb47b91f03172ed60c2eb1ec3555ff0b1',
    'air_seed':'81c33bfd9ee6d7c59b5700769140d1245a9f6ad60240cfb8649a00c519cfba35',
    'source_timing':'305e992224eb80160641e878a5f574d071fc1d0386b1fd3f3524ae1f52eff157',
    'packed_timing':'1f1e1d3fa173cde9724c3aae580e15a786aeac497b0d45de9d43af0911d8d62a',
    'decoded_review':'a6da30e6359596fac7776f312cdafd2e8b58b33236af3ce27cc6c00e7da65dda',
    'source_full':'f9cb8bcffdd6bd9f35cfee3c8970bbd4fd3c024cfe680b4ede4f60c00911e500',
    'packed_full':'2cc49df1572affcfb0b3da0eab7a9633009427f19d75743df343217dedc7e0c4',
    'source_front_contacts':'ca7d9c828501c6173247860e92d0a928edd85e24eb56215823a3b6135ce5cc34',
    'source_side_contacts':'351ae06f9a6742f7acfc81cb5efb72f8731c1c3b65400333018dc5a2a708e657',
    'packed_front_contacts':'5ab4d7a8d740b9f07543d1b7baaecb0b9ec5363e20494c98499a4e10dac54263',
    'packed_side_contacts':'267b53825c156a77c7731a78bd082e33cee651058dd7d6a61116c8b12a2ad4ef',
}


def authoring(proof):return json_record(proof,'authoring')


def collect_study(package,study):
    """First-stage disk proof only. Routine export uses embedded canonical data."""
    from PIL import Image
    package=Path(package);study=Path(study);author=json.loads((study/'authoring.json').read_text(encoding='utf-8'))
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or author['candidate_sha256']!=REVIEWED_BLEND or sha(author['candidate'])!=REVIEWED_BLEND:raise ValueError('Requires qualified149-file subject and reviewed728736 source')
    paths=dict(authoring=study/'authoring.json',audit=study/'audit-v1/source-native-air-audit.json',native_phase=Path(author['native_preflight_path']),native_world=study/'air-world-v1.json',native_reference=study.parent/'reference-v2/probe.json',air_seed=study.parent/'accepted-air-endpoint-bridge-v1.json',source_timing=study/'timed-review-source-v1/timed-preview-review.json',packed_timing=study/'timed-review-packed-v1/timed-preview-review.json',decoded_review=study/'decoded-review-v1/receipt.json',source_full=study/'source-side-full/preview-manifest.json',packed_full=study/'packed-side-full/preview-manifest.json')
    for mode in('source','packed'):
        for view in('front','side'):paths[f'{mode}_{view}_contacts']=study/f'{mode}-{view}-contacts/preview-manifest.json'
    proof=dict(schema='scorpion-air-motion-source-bridge-v1',candidate_sha256=REVIEWED_BLEND,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_main_text=(package/'main.asm').read_bytes().decode('utf-8'),prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()},strict_hidden_body_hex={s:(study/'body-animations'/f'{s}.bin').read_bytes().hex()for s in ROOT_PROGRAM_SHA},source_review=dict(coordinator_checkpoint='ecf4a1d',source_study_accepted=True,source_contacts_reviewed=118,packed_contacts_reviewed=118,source_full_raw_frames_reviewed=247,packed_full_raw_frames_reviewed=247,decoded_gifs_reviewed=20,exact_decoded_pixel_time_equivalence_claimed=False),loop_endpoint_pixel_proofs=[])
    for name in('source_full','packed_full','source_front_contacts','source_side_contacts','packed_front_contacts','packed_side_contacts'):
        raw=json_record(proof,name)
        for row in raw['records']:
            if sha(row['image'])!=row['sha256']:raise ValueError('Reviewed raw frame changed: '+name)
    for mode in('source','packed'):
        timed=json_record(proof,mode+'_timing')
        for row in timed['outputs']:
            if sha(row['gif_path'])!=row['gif_sha256']:raise ValueError('Actual reviewed GIF changed')
            for frame in row['frames']:
                if sha(frame['raw_image'])!=frame['raw_sha256']:raise ValueError('Timed GIF raw image changed')
        raw=json_record(proof,mode+'_full');endpoints={r['source_frame']:r for r in raw['records']if r['slot']=='FALL_AERIAL'and r['source_frame']in(0,8)}
        if set(endpoints)!={0,8}:raise ValueError('Raw FallAerial loop endpoints missing')
        data=[]
        for tick in(0,8):
            with Image.open(endpoints[tick]['image'])as im:data.append(im.convert('RGBA').tobytes())
        if data[0]!=data[1]:raise ValueError('Actual reviewed loop endpoint pixels differ')
        proof['loop_endpoint_pixel_proofs'].append(dict(mode=mode,first_png_sha256=endpoints[0]['sha256'],last_png_sha256=endpoints[8]['sha256'],rgba_sha256=hashlib.sha256(data[0]).hexdigest(),pixel_equality_exact=True))
    validate_proof(proof);return proof


def validate_proof(proof):
    from scripts.scorpion.motion_contract import SCHEMA as PRIOR_SCHEMA
    if proof['schema']!='scorpion-air-motion-source-bridge-v1'or proof['candidate_sha256']!=REVIEWED_BLEND:raise ValueError('Air source bridge/schema differs')
    if set(proof['records'])!=set(REVIEWED_RECORD_SHA256)or any(proof['records'][n]['sha256']!=h for n,h in REVIEWED_RECORD_SHA256.items()):raise ValueError('Pinned reviewed air evidence was rewritten')
    prior=json.loads(proof['prior_manifest_text']);author=authoring(proof);audit=json_record(proof,'audit');phase=json_record(proof,'native_phase');world=json_record(proof,'native_world');reference=json_record(proof,'native_reference');seed=json_record(proof,'air_seed');decoded=json_record(proof,'decoded_review');review=proof['source_review']
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST or prior['schema']!=PRIOR_SCHEMA or prior['blend_sha256']!=BASELINE_BLEND or len(prior['animations'])!=41 or not prior['own_major_motions']:raise ValueError('Air prior subject is not qualified149-file ground-motion set')
    inventory=author['canonical_package_sha256']
    if len(inventory)!=149 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_BLEND or author['candidate_sha256']!=REVIEWED_BLEND or len(author['preserved_actions'])!=42 or len(author['all41_original_native_clips_exact'])!=41 or len(author['new_action_fingerprints'])!=10 or len(author['source_guides'])!=247:raise ValueError('Incomplete original149/42Actions/41clips or new10 source preservation')
    for key,name in(('prior_main_text','main.asm'),('prior_bindings_text','animation_sources.json')):
        if hashlib.sha256(proof[key].encode('utf-8')).hexdigest()!=inventory[name]:raise ValueError('Historical air subject main/binding bytes differ')
    for slot,row in prior['animations'].items():
        if author['all41_original_native_clips_exact'][slot]!=row['sha256']:raise ValueError('Air source changed an old clip identity')
    if set(author['animation_reports'])!=set(AIR_MOTIONS)or set(audit['new_clips'])!=set(AIR_MOTIONS)or set(proof['strict_hidden_body_hex'])!=set(ROOT_PROGRAM_SHA):raise ValueError('Incomplete ten-clip body/native inventory')
    for slot,row in AIR_MOTIONS.items():
        entry=author['animation_reports'][slot];actual=audit['new_clips'][slot];roles=[1 if row['root']=='TransN'else 2,*range(4,29)]if row['root']else list(range(4,29))
        if entry['action']!=action_name(slot)or entry['duration_ticks']!=row['duration']or entry['loop']!=row['loop']or entry['markers']!=markers(slot)or actual['strict_body_sha256']!=entry['sha256']or actual['flags']!=row['flags']or actual['actual_native_tree']!=roles or actual['native_frames']!=row['duration']+1 or actual['loop']!=row['loop']:raise ValueError('New air source/native clock/tree differs: '+slot)
        if slot in ROOT_PROGRAM_SHA:
            record=author['original_hidden_roots'][slot];program=bytes.fromhex(record['executed_program_hex']);span=bytes.fromhex(record['original_span_hex']);body=bytes.fromhex(proof['strict_hidden_body_hex'][slot])
            if hashlib.sha256(program).hexdigest()!=ROOT_PROGRAM_SHA[slot]or span[:len(program)]!=program or hashlib.sha256(span).hexdigest()!=record['original_span_sha256']or hashlib.sha256(body).hexdigest()!=actual['strict_body_sha256']:raise ValueError('Original hidden cubic/body bytes differ: '+slot)
    if not audit['pass_all']or audit['candidate_sha256']!=REVIEWED_BLEND or audit['actual_source_attributed_native_faces']!=741 or len(audit['samples'])!=247 or len(audit['composed_pose_joins'])!=20 or not audit['global_vertex_tolerance_not_added']or audit['maximum_source_rigid_skinning_error_native']>.003 or audit['maximum_ground_support_sole_error_native']>2 or audit['minimum_ground_body_floor_delta_native']< -2 or audit['maximum_fixed_link_error_native']>.1251:raise ValueError('Actual741-face derived codec/floor/joins proof differs')
    if not phase['pass_all']or len(phase['root_rows'])!=212 or len(phase['phase_rows'])!=32 or phase['actual_native_model_faces']!=741 or phase['source_saved']or not phase['root_programs_preserved']or not world['pass_all']or world['candidate_sha256']!=REVIEWED_BLEND or len(world['rows'])!=328:raise ValueError('Actual native root/phase/world proof incomplete')
    if phase['rom_sha256']!=reference['capture_rom_sha256']or world['rom_sha256']!=phase['rom_sha256']or phase['reference_sha256']!=proof['records']['native_reference']['sha256']or author['native_preflight_sha256']!=proof['records']['native_phase']['sha256']or author['reference_sha256']!=proof['records']['native_reference']['sha256']or author['accepted_air_seed_audit_sha256']!=proof['records']['air_seed']['sha256']:raise ValueError('Actual source-author native/seed receipt links differ')
    if len(reference['routes'])!=11 or reference['canonical_package_sha256']!=inventory or not reference['pass_all']or seed['air_anchor']!='NAIR'or seed['air_anchor_sha256']!=inventory['animations/NAIR.bin']:raise ValueError('Measured actual common route/old air anchor differs')
    bridges=author['complete_old_source_local_world_vertex_air_bridges']
    if len(bridges)!=6 or any(r['maximum_actual_evaluated_source_vertex_difference_native']>.003 for r in bridges if r['joins_selected_air_anchor'])or sum(bool(r['joins_selected_air_anchor'])for r in bridges)!=5:raise ValueError('Complete old source air endpoint bridge differs')
    if review!=dict(coordinator_checkpoint='ecf4a1d',source_study_accepted=True,source_contacts_reviewed=118,packed_contacts_reviewed=118,source_full_raw_frames_reviewed=247,packed_full_raw_frames_reviewed=247,decoded_gifs_reviewed=20,exact_decoded_pixel_time_equivalence_claimed=False):raise ValueError('Recorded parent visual acceptance differs')
    if len(decoded)!=20 or{(r['mode'],r['slot'])for r in decoded}!={(m,s)for m in('source','packed')for s in AIR_MOTIONS}or not all(r['every_decoded_frame_in_sheet']for r in decoded):raise ValueError('Actual decoded20 GIF review missing')
    decoded_index={(r['mode'],r['slot']):r for r in decoded}
    for mode in('source','packed'):
        raw=json_record(proof,mode+'_full');timing=json_record(proof,mode+'_timing')
        if raw['source_sha256']!=REVIEWED_BLEND or len(raw['records'])!=247 or raw['contacts_only']or raw['minimum_vertex_margin_pixels']<20 or raw['maximum_repeated_pose_error_m']>1e-5 or timing['candidate_sha256']!=REVIEWED_BLEND or len(timing['outputs'])!=10 or not timing['raw_pngs_and_manifests_unchanged']:raise ValueError('Complete framed raw/encoded movie proof differs')
        if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual native packed movie reconstruction differs')
        for row in timing['outputs']:
            slot=row['slot'];config=AIR_MOTIONS[slot];rate=.5 if slot=='LANDING_HEAVY'else 1.;total=config['duration']/rate+(0 if config['loop']else 1);gif=decoded_index[mode,slot]
            if row['mode']!=mode or row['candidate_sha256']!=REVIEWED_BLEND or row['native_phase_proof_sha256']!=proof['records']['native_phase']['sha256']or row['geometry_audit_sha256']!=proof['records']['audit']['sha256']or row['raw_manifest_sha256']!=proof['records'][mode+'_full']['sha256']or row['native_animation_rate']!=rate or row['total_game_ticks']!=total or row['terminal_GAME_ticks']!=(0 if config['loop']else 1)or row['native_clip_sha256']!=audit['new_clips'][slot]['native_sha256']or row['gif_sha256']!=gif['sha256']or row['actual_encoded_durations_ms']!=gif['durations_ms']:raise ValueError('Native-rate/tick/GIF identity differs: '+slot)
        for view in('front','side'):
            contact=json_record(proof,f'{mode}_{view}_contacts')
            if contact['source_sha256']!=REVIEWED_BLEND or not contact['contacts_only']or contact['minimum_vertex_margin_pixels']<20:raise ValueError('Reviewed fitted contact source/framing differs')
    if len(proof['loop_endpoint_pixel_proofs'])!=2 or{r['mode']for r in proof['loop_endpoint_pixel_proofs']}!={'source','packed'}or not all(r['pixel_equality_exact']for r in proof['loop_endpoint_pixel_proofs']):raise ValueError('Raw reviewed FallAerial loop pixel identity missing')
    return prior,author


@historical_scope('air')
def baseline_subject(package,manifest):
    """Validate outer scope before any old-v9 verifier uses its old subject."""
    package=Path(package);continuity=None
    from scripts.scorpion.special_air_contract import historical_raw_reader
    if manifest.get('own_special_air_continuity'):
        from scripts.scorpion.special_air_contract import baseline_subject as continuity_subject
        continuity,manifest=continuity_subject(package,manifest)
    old_raw=historical_raw_reader(package);proof=json.loads((package/'air-source.json').read_text(encoding='utf-8'));prior,author=validate_proof(proof);subject_blend=manifest['blend_sha256']if continuity else sha(package/'scorpion.blend')
    if not manifest.get('own_air_motions')or manifest['schema']!=SCHEMA or manifest['blend_sha256']!=REVIEWED_BLEND or subject_blend!=REVIEWED_BLEND:raise ValueError('Current air source/schema differs')
    for name,value in author['canonical_package_sha256'].items():
        if name not in OVERLAYS and old_raw(name)!=value:raise ValueError('Air layer changed protected qualified input: '+name)
    from scripts.scorpion.taunt_contract import previous_bytes
    if previous_bytes(package,'main.asm')!=main_overlay(proof['prior_main_text'].encode('utf-8'))or(package/'ScorpionAirMotions.asm').read_bytes()!=integration():raise ValueError('Air native parameter-only derivation differs')
    expected=json.loads(proof['prior_bindings_text']);expected['bindings'].update(binding_rows())
    subject_bindings=json.loads(continuity['prior_bindings_text'])if continuity else json.loads((package/'animation_sources.json').read_text(encoding='utf-8'))
    if subject_bindings!=expected:raise ValueError('Air binding overlay changed an unrelated source entry')
    if set(manifest['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or manifest['reference_files']!=prior['reference_files']:raise ValueError('Incomplete81managed/80reference inventory')
    unchanged=set(prior)-{'schema','blend_sha256','bindings_sha256','animations','matched_outputs','runtime_sources'}
    if any(manifest[k]!=prior[k]for k in unchanged):raise ValueError('Air layer rebased historical metadata')
    for slot,row in prior['animations'].items():
        if manifest['animations'][slot]!=row or old_raw(f'animations/{slot}.bin')!=row['sha256']:raise ValueError('Air layer changed an old41 clip: '+slot)
    return proof,prior


@historical_scope('air')
def verify_air(package,manifest):
    package=Path(package);proof,prior=baseline_subject(package,manifest);author=authoring(proof);audit=json_record(proof,'audit')
    for slot,row in AIR_MOTIONS.items():
        path=package/'animations'/f'{slot}.bin';expected=audit['new_clips'][slot];actual=manifest['animations'][slot]
        if sha(path)!=expected['native_sha256']or actual!=dict(sha256=expected['native_sha256'],duration_ticks=row['duration'],markers=markers(slot)):raise ValueError('Reviewed native air BIN/clock metadata differs: '+slot)
        if slot in ROOT_PROGRAM_SHA:split_body(path.read_bytes(),bytes.fromhex(proof['strict_hidden_body_hex'][slot]),bytes.fromhex(author['original_hidden_roots'][slot]['original_span_hex']))
    return proof
