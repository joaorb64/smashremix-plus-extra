"""Explicit165-file taunt derivation over qualified v11; no historical rebase."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib
import json
from pathlib import Path
from scripts.scorpion.source_contract import sha,content_sha
from scripts.scorpion.motion_contract import record,json_record
from scripts.scorpion.taunt_data import ACTION,DURATION,RETURN,MARKERS,BASELINE_SCENE,BASELINE_MANIFEST
from scripts.scorpion.taunt_moves import integration,main_overlay,binding

SCHEMA='scorpion-mk4-matched-taunt-v12'
REVIEWED_BLEND='88437455ac5707a35c3b1004040bd4b3d451e0227f9908fcb8fa0729558b5233'
NATIVE_SHA='1f0bb9f8db4d38138fdc685fd9df68ecb11481798d391c7cdade19c926045254'
PROOF_FILE='taunt-source.json'
OVERLAYS={'scorpion.blend','main.asm','animation_sources.json','source-manifest.json'}
ADDITIONS={'animations/TAUNT.bin','ScorpionTaunt.asm',PROOF_FILE}
RECORD_SHA={
    'authoring':'dc43fdd1516050c41f1f03c02acf6aa2bd7380766b3a945966748d46c3fa80b6',
    'audit':'44d278c6f88892ef7744460b92f16fc953a2bb5e9c343605442a0bc52c8cae59',
    'native_cancel':'d8b59d3104bdf0d73c7c469d4bef59770e58a83e08cb31d86311b425fb5fab4e',
    'native_clock':'f4ef3aebfd8aa78cd267bceb9b750cf8a4ef55bbd8eda9a9ba02327a15ed4010',
    'native_voice':'326e4b38703192c37f928446ced36ddadac431964867bdfaa8d418698ed70362',
    'source_front':'32641c4463ed531e1b91ca5e44b4e02591728dc235dda040cfc2f9e9f74efbc4',
    'source_side':'32909382513f6c4edb591855dbca61711c7b7527a41d802e1c0d475624bb801a',
    'packed_front':'c7bdacaeda1b8dec6c47239b9a4741c83cd66c5ef9461e48b5849ae5e529ab48',
    'packed_side':'9a4b2696aaccd04ad74decb921fcea1206bed1b2e24b72cc529ec034fc625d23',
    'source_full':'c23d07cf0f2dd0e2aba9e71a8f026a63c771891bcd8ff197ebd8c22f5f04685b',
    'packed_full':'1aa56ab0a70723a10b80afe9ee237dd5e7930beca300b62df81cd0bf3cd57b50',
    'timing':'74f34abbbf98a7ac00fd37a244166e91a9e32e16ef448fd17cda928b72dd0d52',
    'decoded_review':'ad87af2b9d18b713c35e70ed0b2d29d6b63ad8c9817dddac4beb6abffac27537',
}


def authoring(proof):return json_record(proof,'authoring')


def collect_study(package,study,voice):
    """Host-only collection checks actual reviewed PNG/GIF bytes; no Blender PIL."""
    from PIL import Image
    package=Path(package);study=Path(study);a=json.loads((study/'authoring.json').read_text(encoding='utf-8'))
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST or sha(a['candidate'])!=REVIEWED_BLEND:raise ValueError('First taunt stage requires qualified162 and reviewed8843 source')
    paths=dict(authoring=study/'authoring.json',audit=study/'audit-v1/source-native-taunt-audit.json',native_cancel=Path(a['native_cancel_path']),native_clock=Path(a['native_clock_path']),native_voice=Path(voice),timing=study/'timed-review-v1/timed-preview-review.json',decoded_review=study/'decoded-review-v1/receipt.json')
    for mode in('source','packed'):
        for view in('front','side'):paths[mode+'_'+view]=study/f'{mode}-{view}-contacts/preview-manifest.json'
        paths[mode+'_full']=study/f'{mode}-side-full/preview-manifest.json'
    proof=dict(schema='scorpion-taunt-source-v1',candidate_sha256=REVIEWED_BLEND,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_main_text=(package/'main.asm').read_bytes().decode('utf-8'),prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()},source_review=dict(coordinator_checkpoint='1d89955',source_contacts=22,packed_contacts=22,source_full_frames=61,packed_full_frames=61,decoded_gifs=2,exact_decoded_pixel_time_equivalence_claimed=False))
    validate_proof(proof)
    for name in('source_front','source_side','packed_front','packed_side','source_full','packed_full'):
        for r in json_record(proof,name)['records']:
            if sha(r['image'])!=r['sha256']:raise ValueError('Actual reviewed image changed: '+name)
    for r in json_record(proof,'timing')['outputs']:
        if sha(r['gif_path'])!=r['gif_sha256']:raise ValueError('Actual reviewed taunt GIF changed')
        with Image.open(r['gif_path'])as im:
            durations=[]
            for i in range(im.n_frames):im.seek(i);durations.append(im.info.get('duration',0))
        if durations!=r['actual_encoded_durations_ms']:raise ValueError('Actual decoded taunt timing changed')
    return proof


def validate_proof(proof):
    if proof['schema']!='scorpion-taunt-source-v1'or proof['candidate_sha256']!=REVIEWED_BLEND or set(proof['records'])!=set(RECORD_SHA)or any(proof['records'][n]['sha256']!=h for n,h in RECORD_SHA.items()):raise ValueError('Pinned reviewed taunt evidence differs')
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Taunt prior subject is not qualified e5e5f11')
    prior=json.loads(proof['prior_manifest_text']);a=authoring(proof);audit=json_record(proof,'audit');cancel=json_record(proof,'native_cancel');clock=json_record(proof,'native_clock');voice=json_record(proof,'native_voice')
    if prior['schema']!='scorpion-mk4-matched-special-air-continuity-v11'or prior['blend_sha256']!=BASELINE_SCENE or not prior['own_special_air_continuity']or len(prior['animations'])!=51:raise ValueError('Qualified v11 source51 subject differs')
    inventory=a['canonical_package_sha256']
    if len(inventory)!=162 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_SCENE or a['candidate_sha256']!=REVIEWED_BLEND or len(a['preserved_actions'])!=54 or set(a['new_action_fingerprints'])!={ACTION}or len(a['all51_original_action_reexports_exact'])!=51:raise ValueError('All162/54/51 source preservation required')
    for n,text in(('main.asm','prior_main_text'),('animation_sources.json','prior_bindings_text')):
        if hashlib.sha256(proof[text].encode('utf-8')).hexdigest()!=inventory[n]:raise ValueError('Actual retained old subject bytes differ: '+n)
    if any(a['all51_original_action_reexports_exact'][s]!=r['sha256']for s,r in prior['animations'].items()):raise ValueError('An original51 source reexport differs')
    entry=a['animation_reports']['TAUNT']
    if entry['sha256']!=NATIVE_SHA or entry['duration_ticks']!=DURATION or entry['markers']!=MARKERS or a['unchanged_native_duration']!=DURATION or a['unchanged_native_cancel_flag']!=60 or a['neutral_by_frame']!=RETURN:raise ValueError('Reviewed taunt clock/markers/byte identity differs')
    if not cancel['pass_all']or len(cancel['rows'])!=186 or not clock['pass_all']or clock['natural_end_update']!=DURATION or len(clock['rows'])!=61 or clock['actual_body_count']!=25 or clock['rows'][-1]['status_after']!=0xA:raise ValueError('Actual native60-clock/input evidence differs')
    if not voice['pass_all']or len(voice['rows'])!=3 or not voice['prototype_event_only_not_installed_taunt']or not voice['audible_playback_not_claimed']:raise ValueError('Bounded positive voice-handle proof differs')
    for row in voice['rows'][:2]:
        if row['actual_fgm_from_compiled_spear']!=1545 or row['actual_voice_command']!='0x44000609'or row['normal_status_voice_retained']['voice_id']!=1545 or not row['normal_status_voice_retained']['voice_handle']or row['damage_voice_pointer_after']or row['damage_voice_id_after']or not row['actual_onhit_and_peach_wrappers_executed']:raise ValueError('Actual nonloop voice/normal/damage behavior differs')
    if voice['rows'][-1]['stopped_handles']or not voice['rows'][-1]['voice_reference_cleared']:raise ValueError('Recycled native voice handle negative missing')
    if not audit['pass_all']or audit['candidate_sha256']!=REVIEWED_BLEND or audit['actual_source_attributed_native_faces']!=741 or audit['source_native_quarter_samples']!=241 or len(audit['samples'])!=241 or audit['minimum_actual_source_and_native_arm_reach_reserve_m']<.020 or audit['maximum_support_sole_difference_native']>2 or audit['minimum_body_floor_delta_native']< -2 or audit['maximum_body_horizontal_carry_native']>.25 or audit['maximum_fixed_link_error_native']>.1251 or not audit['global_vertex_tolerance_not_added']or not audit['unrelated_and_closed_hand_basis_and_native_channels_exact']:raise ValueError('Actual741-face/quarter/reach/floor/fixed-body proof differs')
    if len(audit['neutral_joins'])!=26 or any(r['native_vertex_delta_native']or r['source_vertex_delta_native']>.003 for r in audit['neutral_joins'])or len(audit['actual_native_whole_arm_pulls'])!=2:raise ValueError('Complete neutral interval and real hand draws required')
    if proof['source_review']!=dict(coordinator_checkpoint='1d89955',source_contacts=22,packed_contacts=22,source_full_frames=61,packed_full_frames=61,decoded_gifs=2,exact_decoded_pixel_time_equivalence_claimed=False):raise ValueError('Actual full source/packed review differs')
    for mode in('source','packed'):
        for view in('front','side','full'):
            r=json_record(proof,mode+'_'+view)
            if r['source_sha256']!=REVIEWED_BLEND or r['mode']!=mode or len(r['records'])!=(61 if view=='full'else 11)or r['maximum_repeated_pose_error_m']>1e-5 or r['minimum_vertex_margin_pixels']<20 or r['source_saved']:raise ValueError('Complete framed taunt preview differs')
            if mode=='packed'and(r['actual_native_faces']!=741 or r['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual packed741-face preview proof differs')
    timing=json_record(proof,'timing');decoded=json_record(proof,'decoded_review')
    if timing['candidate_sha256']!=REVIEWED_BLEND or len(timing['outputs'])!=2 or not timing['raw_pngs_and_manifests_unchanged']or len(decoded)!=2 or {r['mode']for r in decoded}!={'source','packed'}:raise ValueError('Two complete timed taunt previews required')
    for r in timing['outputs']:
        d=next(row for row in decoded if row['mode']==r['mode'])
        if r['slot']!='TAUNT'or r['native_clip_sha256']!=NATIVE_SHA or r['native_animation_rate']!=1 or r['total_game_ticks']!=61 or r['terminal_GAME_ticks']!=1 or [f['animation_tick']for f in r['frames']]!=list(range(61))or r['actual_encoded_duration_ms']!=1020 or d['sha256']!=r['gif_sha256']or d['total_ms']!=1020 or not d['all_decoded_frames_in_sheet']or d['exact_decoded_pixel_time_equivalence_claimed']:raise ValueError('Actual finite1x/terminal tick/decoded identity differs')
    return prior,a


@historical_scope('taunt')
def baseline_subject(package,manifest=None):
    """Validate every current byte and derivation before exposing old v11."""
    package=Path(package);actual=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=actual:raise ValueError('Supplied taunt subject differs from actual manifest')
    current=actual;outer=None
    if actual.get('own_menu_presentation'):
        from scripts.scorpion.menu_contract import baseline_subject as menu_subject
        outer,current=menu_subject(package,actual)
    def subject_bytes(name):
        fields={'main.asm':'prior_main_text','animation_sources.json':'prior_bindings_text'}
        return outer[fields[name]].encode('utf-8')if outer is not None and name in fields else(package/name).read_bytes()
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,a=validate_proof(proof)
    subject_blend=current['blend_sha256']if outer is not None else sha(package/'scorpion.blend')
    if not current.get('own_taunt')or current['schema']!=SCHEMA or current['blend_sha256']!=REVIEWED_BLEND or subject_blend!=REVIEWED_BLEND:raise ValueError('Current taunt scene/schema differs')
    for n,h in a['canonical_package_sha256'].items():
        if n not in OVERLAYS and sha(package/n)!=h:raise ValueError('Taunt layer changed protected qualified input: '+n)
    if subject_bytes('main.asm')!=main_overlay(proof['prior_main_text'].encode('utf-8'))or(package/'ScorpionTaunt.asm').read_bytes()!=integration():raise ValueError('Taunt parameter/event/main derivation differs')
    expected=json.loads(proof['prior_bindings_text']);expected['bindings']['TAUNT']=binding()
    if json.loads(subject_bytes('animation_sources.json').decode('utf-8'))!=expected or hashlib.sha256(subject_bytes('animation_sources.json')).hexdigest()!=current['bindings_sha256']:raise ValueError('Taunt changed unrelated binding metadata')
    if set(current['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or current['reference_files']!=prior['reference_files']:raise ValueError('Incomplete165-file or changed reference inventory')
    unchanged=set(prior)-{'schema','blend_sha256','bindings_sha256','animations','matched_outputs','runtime_sources'}
    if set(current)!=set(prior)|{'own_taunt'}or any(current[k]!=prior[k]for k in unchanged):raise ValueError('Taunt rebased historical metadata')
    if any(current['animations'][s]!=r or sha(package/'animations'/f'{s}.bin')!=r['sha256']for s,r in prior['animations'].items()):raise ValueError('Taunt changed an original51 native clip')
    expected_anim=dict(prior['animations'],TAUNT=dict(sha256=NATIVE_SHA,duration_ticks=DURATION,markers=MARKERS))
    if current['animations']!=expected_anim or sha(package/'animations/TAUNT.bin')!=NATIVE_SHA:raise ValueError('Actual reviewed TAUNT native/clock differs')
    expected_runtime=dict(prior['runtime_sources'],**{'main.asm':hashlib.sha256(subject_bytes('main.asm').replace(b'\r\n',b'\n')).hexdigest(),'ScorpionTaunt.asm':content_sha(package/'ScorpionTaunt.asm')})
    if current['runtime_sources']!=expected_runtime or any(current['matched_outputs'][n]!=r for n,r in prior['matched_outputs'].items()if n not in OVERLAYS):raise ValueError('Taunt changed old runtime/output ledger identities')
    for n,r in current['matched_outputs'].items():
        if outer is not None and n=='scorpion.blend':
            # The verified outer menu source retains all55 old Actions/assets
            # and all52 old reexports; it exposes this exact qualified scene
            # identity only to the historical taunt derivation.
            if r['sha256']!=REVIEWED_BLEND or r['raw_stage_sha256']!=REVIEWED_BLEND:raise ValueError('Qualified taunt scene subject differs')
            continue
        data=subject_bytes(n);logical=data.replace(b'\r\n',b'\n')if(package/n).suffix.lower()in{'.asm','.json','.txt','.yaml','.yml','.md'}else data
        if hashlib.sha256(logical).hexdigest()!=r['sha256']or len(logical)!=r['bytes']or hashlib.sha256(data).hexdigest()!=r['raw_stage_sha256']:raise ValueError('Actual taunt managed byte identity differs: '+n)
    return proof,prior


@historical_scope('taunt')
def previous_bytes(package,name):
    """Actual old main/binding bytes only, after full new-subject validation."""
    package=Path(package);m=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if not m.get('own_taunt'):return(package/name).read_bytes()
    proof,unused=baseline_subject(package,m)
    fields={'main.asm':'prior_main_text','animation_sources.json':'prior_bindings_text'}
    return proof[fields[name]].encode('utf-8')if name in fields else(package/name).read_bytes()
