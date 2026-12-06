"""Explicit two-clip continuity layer; historical proofs are never rebased."""
from scripts.scorpion.spear_damage_contract import historical_scope
import copy
import hashlib
import json
from pathlib import Path
from scripts.scorpion.source_contract import sha,content_sha
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.motion_contract import record,json_record

SCHEMA='scorpion-mk4-matched-special-air-continuity-v11'
BASELINE_MANIFEST='06b6689e3042b3dd71ad252d2e927323ac57a1a92762bd5b36e530693f3721dc'
BASELINE_BLEND='728736e10a95ce141c9377eaeb07487b903c3da4985c1d3889bf7ecedaf45f88'
REVIEWED_BLEND='b91446857ef0d7b307c73daefdf2d119d04acb6acdbbf1cb40b0b6ed36bb46a0'
PROOF_FILE='continuity-source.json'
OVERLAYS={'scorpion.blend','animation_sources.json','source-manifest.json',*(f'animations/{s}.bin'for s in SPECIAL_AIR)}
ADDITIONS={PROOF_FILE}
NATIVE_SHA={'NSP_AIR':'b48f2eb4711dfee0c34d9b4f67aed98e5576230e5233e41baea8e7ceb4440e93','DSP_AIR':'ae3b486a15dd7b08caebaf5ab8bd61abcb8f1845cc1d2583a91bb15d71756db0'}
RECORD_SHA={
 'authoring':'2bb6a317db0d0888be246633cbf903e305a01b9dd2a8bc986fd06b9e44de2d1c',
 'native_preflight':'43122dd34d46832b799b90e7ae59d8b6ad09a984c12fe7a9891fcf78475490dd',
 'audit':'ed193ed7302969b5c7b9bf625f22df4320b40ece6748757728c4697af88cc963',
 'source_front':'58356e8607d04e09ab5e34f0237700d590c7885cc2e31c4f5678cdea2be9410a',
 'source_side':'3bb8ce468dd7044e2a2b1a24aec8e589e79ece185f5e836e12802fe3d175d002',
 'packed_front':'c962549304c65265f8b974a133bba9586badf20ca952acaa5ba2a2acfadb3378',
 'packed_side':'ac10404fce5a38e02070b48742be2e10cd3f56551a15a898a365c3807095038e',
 'source_full':'46cf4465772261cf20769ebb2942469a0cb51c78377095c49ac0c9bb3ee1c05a',
 'packed_full':'16f32bc8409a519d01af384e8b9ca69abc19a5f4c5a00ac06eb9dffb5fbe57dd',
 'timing':'b3675100c7e3633da424f80fac308bd09fb5700d01a237ce75aa474aefcaf5f3',
 'decoded_review':'f6dd5c9aa8fcf7449872917be90d71f54eba267e413a6ab36c286d5d33347fdd',
}


def authoring(proof):return json_record(proof,'authoring')


def collect_study(package,study):
    """Host-only image/GIF collection. Routine validation needs no Pillow."""
    from PIL import Image
    package=Path(package);study=Path(study);author=json.loads((study/'authoring.json').read_text(encoding='utf-8'))
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or sha(author['candidate'])!=REVIEWED_BLEND:raise ValueError('Requires qualified161 source and reviewed b914 candidate')
    paths=dict(authoring=study/'authoring.json',native_preflight=Path(author['native_preflight_path']),audit=study/'audit-v1/source-native-special-air-audit.json',timing=study/'timed-review-v1/timed-preview-review.json',decoded_review=study/'decoded-review-v1/receipt.json')
    for mode in('source','packed'):
        for view in('front','side'):paths[mode+'_'+view]=study/f'{mode}-{view}-contacts/preview-manifest.json'
        paths[mode+'_full']=study/f'{mode}-side-full/preview-manifest.json'
    proof=dict(schema='scorpion-special-air-continuity-source-v1',candidate_sha256=REVIEWED_BLEND,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),prior_clip_hex={s:(package/'animations'/f'{s}.bin').read_bytes().hex()for s in SPECIAL_AIR},records={n:record(p)for n,p in paths.items()},source_review=dict(coordinator_checkpoint='62112d5',source_contacts=30,packed_contacts=30,source_full_frames=106,packed_full_frames=106,decoded_gifs=4,exact_decoded_pixel_time_equivalence_claimed=False))
    validate_proof(proof)
    for name in('source_front','source_side','packed_front','packed_side','source_full','packed_full'):
        for row in json_record(proof,name)['records']:
            if sha(row['image'])!=row['sha256']:raise ValueError('Actual reviewed raw image changed: '+name)
    for row in json_record(proof,'timing')['outputs']:
        if sha(row['gif_path'])!=row['gif_sha256']:raise ValueError('Actual reviewed GIF changed')
        with Image.open(row['gif_path'])as im:
            durations=[]
            for i in range(im.n_frames):im.seek(i);durations.append(im.info.get('duration',0))
        if durations!=row['actual_encoded_durations_ms']:raise ValueError('Actual decoded timing changed')
    return proof


def validate_proof(proof):
    if proof['schema']!='scorpion-special-air-continuity-source-v1'or proof['candidate_sha256']!=REVIEWED_BLEND or set(proof['records'])!=set(RECORD_SHA)or any(proof['records'][n]['sha256']!=h for n,h in RECORD_SHA.items()):raise ValueError('Pinned reviewed continuity evidence differs')
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Continuity prior subject is not qualified c562c9b')
    prior=json.loads(proof['prior_manifest_text']);author=authoring(proof);native=json_record(proof,'native_preflight');audit=json_record(proof,'audit');timing=json_record(proof,'timing');decoded=json_record(proof,'decoded_review')
    if prior['schema']!='scorpion-mk4-matched-air-motions-v10'or prior['blend_sha256']!=BASELINE_BLEND or not prior['own_air_motions']or len(prior['animations'])!=51:raise ValueError('Prior51-clip air subject differs')
    inventory=author['canonical_package_sha256']
    if len(inventory)!=161 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_BLEND or author['candidate_sha256']!=REVIEWED_BLEND or len(author['preserved_actions'])!=52 or len(author['new_action_fingerprints'])!=2 or len(author['all51_original_action_reexports_exact'])!=51:raise ValueError('Complete161/52/51 source preservation required')
    if hashlib.sha256(proof['prior_bindings_text'].encode('utf-8')).hexdigest()!=inventory['animation_sources.json']or set(proof['prior_clip_hex'])!=set(SPECIAL_AIR):raise ValueError('Qualified old binding/clip subject differs')
    for slot,row in prior['animations'].items():
        if author['all51_original_action_reexports_exact'][slot]!=row['sha256']:raise ValueError('Original Action reexport differs: '+slot)
    for slot,row in SPECIAL_AIR.items():
        if hashlib.sha256(bytes.fromhex(proof['prior_clip_hex'][slot])).hexdigest()!=prior['animations'][slot]['sha256']:raise ValueError('Embedded actual old special BIN differs: '+slot)
        entry=author['animation_reports'][slot];actual=audit['new_clips'][slot]
        if entry['sha256']!=NATIVE_SHA[slot]or entry['duration_ticks']!=row['duration']or entry['markers']!=row['markers']or actual['sha256']!=NATIVE_SHA[slot]or actual['flags']!=1 or actual['actual_native_tree']!=list(range(4,29))or actual['native_frames']!=row['duration']+1:raise ValueError('Reviewed new ordinary native clip differs: '+slot)
    checks=author['active_pose_checks']
    if len(checks)!=2 or any(r['maximum_active_source_matrix_error']or r['maximum_active_packed_channel_error']for r in checks)or sum(r['source_quarter_frame_count']for r in checks)!=262:raise ValueError('Complete original active source/packed preservation differs')
    if not native['pass_all']or len(native['rows'])!=4 or native['actual_model_faces']!=741 or native['source_saved']or native['production_code_changed']or author['native_preflight_sha256']!=RECORD_SHA['native_preflight']:raise ValueError('Actual captured old neutral-cut/cleanup proof differs')
    if not audit['pass_all']or audit['candidate_sha256']!=REVIEWED_BLEND or len(audit['samples'])!=106 or len(audit['neutral_joins'])!=4 or any(r['native_vertex_delta_native']for r in audit['neutral_joins'])or len(audit['active_attachment_rows'])!=30 or any(r['actual_attachment_difference_native']>1e-7 for r in audit['active_attachment_rows'])or audit['actual_source_attributed_native_faces']!=741 or not audit['global_vertex_tolerance_not_added']or audit['maximum_source_rigid_error_native']>.003 or audit['maximum_fixed_link_error_native']>.1251:raise ValueError('Direct741-face neutral/attachment/codec proof differs')
    if proof['source_review']!=dict(coordinator_checkpoint='62112d5',source_contacts=30,packed_contacts=30,source_full_frames=106,packed_full_frames=106,decoded_gifs=4,exact_decoded_pixel_time_equivalence_claimed=False):raise ValueError('Recorded actual source/packed acceptance differs')
    for mode in('source','packed'):
        for view in('front','side','full'):
            raw=json_record(proof,mode+'_'+view)
            if raw['source_sha256']!=REVIEWED_BLEND or raw['mode']!=mode or len(raw['records'])!=(106 if view=='full'else 15)or raw['maximum_repeated_pose_error_m']>1e-5 or raw['minimum_vertex_margin_pixels']<20 or raw['source_saved']:raise ValueError('Complete framed preview proof differs')
            if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual native preview reconstruction differs')
    if timing['candidate_sha256']!=REVIEWED_BLEND or len(timing['outputs'])!=4 or not timing['raw_pngs_and_manifests_unchanged']or len(decoded)!=4 or{(r['slot'],r['mode'])for r in decoded}!={(s,m)for s in SPECIAL_AIR for m in('source','packed')}:raise ValueError('Four complete decoded timed movies required')
    for r in timing['outputs']:
        row=SPECIAL_AIR[r['slot']];end=row['duration'];d=next(x for x in decoded if(x['slot'],x['mode'])==(r['slot'],r['mode']))
        if r['native_clip_sha256']!=NATIVE_SHA[r['slot']]or r['native_animation_rate']!=1 or r['total_game_ticks']!=end+1 or r['terminal_GAME_ticks']!=1 or[r['animation_tick']for r in r['frames']]!=list(range(end+1))or r['actual_encoded_duration_ms']!=round((end+1)*100/60)*10 or d['sha256']!=r['gif_sha256']or d['total_ms']!=r['actual_encoded_duration_ms']or not d['all_decoded_frames_in_sheet']or d['exact_decoded_pixel_time_equivalence_claimed']:raise ValueError('Actual finite1x/terminal tick/movie identity differs')
    return prior,author


@historical_scope('continuity')
def baseline_subject(package,manifest=None):
    """Validate every current byte before exposing the explicit old-v10 view."""
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=current:raise ValueError('Supplied continuity subject differs from actual current manifest')
    outer=None;manifest=current
    if current.get('own_taunt'):
        from scripts.scorpion.taunt_contract import baseline_subject as taunt_subject
        outer,manifest=taunt_subject(package,current)
    def subject_bytes(name):
        fields={'main.asm':'prior_main_text','animation_sources.json':'prior_bindings_text'}
        return outer[fields[name]].encode('utf-8')if outer is not None and name in fields else(package/name).read_bytes()
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,author=validate_proof(proof)
    subject_blend=manifest['blend_sha256']if outer is not None else sha(package/'scorpion.blend')
    if not manifest.get('own_special_air_continuity')or manifest['schema']!=SCHEMA or manifest['blend_sha256']!=REVIEWED_BLEND or subject_blend!=REVIEWED_BLEND:raise ValueError('Current continuity source/schema differs')
    for name,h in author['canonical_package_sha256'].items():
        if name not in OVERLAYS and hashlib.sha256(subject_bytes(name)).hexdigest()!=h:raise ValueError('Continuity layer changed protected qualified input: '+name)
    expected=json.loads(proof['prior_bindings_text'])
    for slot,row in SPECIAL_AIR.items():expected['bindings'][slot]['action']=row['action']
    if json.loads(subject_bytes('animation_sources.json').decode('utf-8'))!=expected or hashlib.sha256(subject_bytes('animation_sources.json')).hexdigest()!=manifest['bindings_sha256']:raise ValueError('Continuity binding overlay changed an unrelated entry')
    if set(manifest['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or manifest['reference_files']!=prior['reference_files']or manifest['runtime_sources']!=prior['runtime_sources']:raise ValueError('Incomplete162 inventory or changed runtime references')
    if any(manifest['matched_outputs'][n]!=r for n,r in prior['matched_outputs'].items()if n not in OVERLAYS):raise ValueError('Continuity rewrote protected historical output metadata')
    allowed={'schema','blend_sha256','bindings_sha256','animations','matched_outputs','own_special_air_continuity'}
    if set(manifest)!=set(prior)|{'own_special_air_continuity'}or any(manifest[k]!=v for k,v in prior.items()if k not in allowed):raise ValueError('Continuity layer rebased historical metadata')
    for slot,row in prior['animations'].items():
        if slot in SPECIAL_AIR:
            want=dict(sha256=NATIVE_SHA[slot],duration_ticks=SPECIAL_AIR[slot]['duration'],markers=SPECIAL_AIR[slot]['markers'])
            if manifest['animations'][slot]!=want or sha(package/'animations'/f'{slot}.bin')!=NATIVE_SHA[slot]:raise ValueError('Reviewed current continuity native differs: '+slot)
        elif manifest['animations'][slot]!=row or sha(package/'animations'/f'{slot}.bin')!=row['sha256']:raise ValueError('Continuity changed an unrelated49 native clip: '+slot)
    for name,row in manifest['matched_outputs'].items():
        if outer is not None and name=='scorpion.blend':
            # Explicit qualified-v11 scene subject, not today's physical
            # scene. The fully validated outer layer pins8843 and proves all
            # old54 curves/51 reexports/assets preserved. No old JSON changes.
            if row['sha256']!=REVIEWED_BLEND or row['raw_stage_sha256']!=REVIEWED_BLEND:raise ValueError('Qualified v11 scene subject differs')
        else:
            data=subject_bytes(name);logical=data.replace(b'\r\n',b'\n')if(package/name).suffix.lower()in{'.asm','.json','.txt','.yaml','.yml','.md'}else data
            if hashlib.sha256(logical).hexdigest()!=row['sha256']or len(logical)!=row['bytes']:raise ValueError('Continuity managed byte identity differs: '+name)
            if hashlib.sha256(data).hexdigest()!=row['raw_stage_sha256']:raise ValueError('Continuity managed RAW identity differs: '+name)
    return proof,prior


@historical_scope('continuity')
def historical_raw_reader(package):
    """Only past-preservation checks may read the two retained actual old BINs.

    No runtime, model, missing file or current-new-byte lookup is overridden.
    Every new current byte is independently validated above before this view.
    """
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if not current.get('own_special_air_continuity'):return lambda name:sha(package/name)
    proof=baseline_subject(package,current)[0]
    old={f'animations/{s}.bin':hashlib.sha256(bytes.fromhex(v)).hexdigest()for s,v in proof['prior_clip_hex'].items()}
    return lambda name:old[name]if name in old else sha(package/name)


def verify_continuity(package,manifest):
    return baseline_subject(package,manifest)[0]
