"""Explicit171-file quiet-menu layer; prior165-file taunt subject is immutable."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib,json
from pathlib import Path
from scripts.scorpion.source_contract import sha,content_sha
from scripts.scorpion.motion_contract import record,json_record
from scripts.scorpion.menu_data import MENU,MARKERS
from scripts.scorpion.menu_moves import integration,main_overlay,binding

SCHEMA='scorpion-mk4-matched-menus-v13'
PROOF_FILE='menu-source.json'
BASELINE_MANIFEST='d373fe00af18c98bc44a9e959d674fa0e7f66fb9bd43d391a9929899ad3b627f'
BASELINE_BLEND='88437455ac5707a35c3b1004040bd4b3d451e0227f9908fcb8fa0729558b5233'
REVIEWED_BLEND='8cd46e0b3fd9eef3ef61196a151167d13919237a81ae983ac84b26b396cda855'
AUTHOR_SHA='b1379f7bab2288e04574e38c2715fec9d5e4cef510b297ec478f865fba36dd52'
AUDIT_SHA='6bf34197fcc1d0f512948163638451e32e8ee3f7508bee14e3a606742ad8f7b7'
NATIVE_MENU_SHA='74eab97c24c7556566492ee60dd31d06ec88677f66326516c7e8f521329f87a8'
RECORD_SHA={'authoring':AUTHOR_SHA,'audit':AUDIT_SHA,'native_menu':NATIVE_MENU_SHA,
    'source_front':'dd352f9555ffad9b2f6434571fc5896b13a8aba9fda61c03fff93a0b6714f63f',
    'source_side':'f9af7020e0a04adbb79f5023b03de7645307aed21748b20754bb121bd0ffbf5d',
    'packed_front':'b8a7b70dbad40faae5a4e9e656c262b004dcfe0881544487e5e87dae4652c803',
    'source_full':'62560c3c5b3ee018de1320f32b7a12552fa784f32f1ea6fd155ff69b910fb841',
    'packed_full':'bc8b892e3b471db2d125b48e088622a7928061d5557b6a2d8c82db38986242b5',
    'timing':'81b2993af7b6c01d46c35e2eabb4a070e0575ef3c46c690ad0d13a75537f4d22',
    'visual_review':'85725f140752f05a60f5c30851a28f0ae296c8e441ccca3b7b52f83d5b5ff365'}
NATIVE_SHA={'MENU_VICTORY_1':'80eafc8f5146e5b1891a808e125671f2406d99b43accb97f30c19c592f7510aa',
    'MENU_VICTORY_2':'dda2ce5b4537776042e0e60617230439ebac14ce0756c6d6a2330bd20b390002',
    'MENU_SELECTED':'13f3e596941a1645682104efc0b6a72c8a953195e4fff08a649e99a70726333c',
    'MENU_LOSE':'7ba0b5fa888f0f14343ace6d9a7b84c4da97659cb336909d95965fba5ca9e929'}
OVERLAYS={'scorpion.blend','main.asm','animation_sources.json','source-manifest.json'}
ADDITIONS={'menus_data.asm',PROOF_FILE,*(f'animations/{s}.bin'for s in MENU)}


def authoring(proof):return json_record(proof,'authoring')


def collect_study(package,study):
    """Host-only once: actual reviewed bytes/images, then portable embedded proof."""
    from PIL import Image
    package=Path(package);study=Path(study)
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('First menu export requires the qualified165 taunt subject')
    paths=dict(authoring=study/'authoring.json',audit=study/'audit-v1/source-native-menu-audit.json',
        native_menu=study.parent.parent/'presentation-next-20261127/native-menu-v1.json',
        source_front=study/'source-contacts-front/preview-manifest.json',source_side=study/'source-contacts-side/preview-manifest.json',
        packed_front=study/'packed-front-contacts/preview-manifest.json',source_full=study/'source-side-full/preview-manifest.json',packed_full=study/'packed-side-full/preview-manifest.json',
        timing=study/'timed-review-v1/timed-preview-review.json',visual_review=study/'root-visual-review-v1.json')
    proof=dict(schema='scorpion-menu-source-v1',candidate_sha256=REVIEWED_BLEND,
        prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),prior_main_text=(package/'main.asm').read_bytes().decode('utf-8'),
        prior_bindings_text=(package/'animation_sources.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()})
    validate_proof(proof)
    for name in('source_front','source_side','packed_front','source_full','packed_full'):
        for r in json_record(proof,name)['records']:
            if sha(r['image'])!=r['sha256']:raise ValueError('Actual reviewed menu frame changed: '+name)
    for r in json_record(proof,'timing')['outputs']:
        if sha(r['gif_path'])!=r['gif_sha256']or sha(r['decoded_all_frames_sheet'])!=r['decoded_all_frames_sheet_sha256']:raise ValueError('Actual encoded menu review changed')
        with Image.open(r['gif_path'])as image:
            decoded=[]
            for i in range(image.n_frames):
                image.seek(i);decoded.append(dict(pixel_sha256=hashlib.sha256(image.convert('RGB').tobytes()).hexdigest(),duration_ms=image.info.get('duration',0)))
        if decoded!=r['actual_decoded_frames_pixel_time']:raise ValueError('Actual decoded menu pixels/timeline differ')
    return proof


def validate_proof(proof):
    if proof['schema']!='scorpion-menu-source-v1'or proof['candidate_sha256']!=REVIEWED_BLEND or set(proof['records'])!=set(RECORD_SHA):raise ValueError('Incomplete quiet-menu source evidence')
    for n,h in RECORD_SHA.items():
        if proof['records'][n]['sha256']!=h:raise ValueError('Pinned reviewed actual menu evidence differs: '+n)
    if hashlib.sha256(proof['prior_manifest_text'].encode('utf-8')).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Menu historical subject is not qualified165 taunt')
    prior=json.loads(proof['prior_manifest_text']);a=authoring(proof);audit=json_record(proof,'audit');native=json_record(proof,'native_menu');timing=json_record(proof,'timing');visual=json_record(proof,'visual_review')
    if prior['schema']!='scorpion-mk4-matched-taunt-v12'or prior['blend_sha256']!=BASELINE_BLEND or not prior['own_taunt']or len(prior['animations'])!=52:raise ValueError('Qualified52-clip taunt subject differs')
    inventory=a['canonical_package_sha256']
    if len(inventory)!=165 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_BLEND or a['candidate_sha256']!=REVIEWED_BLEND or len(a['preserved_actions'])!=55 or set(a['new_action_fingerprints'])!={r['action']for r in MENU.values()}or len(a['all52_original_action_reexports_exact'])!=52:raise ValueError('All165/55/52 preservation required')
    for n,field in(('main.asm','prior_main_text'),('animation_sources.json','prior_bindings_text')):
        if hashlib.sha256(proof[field].encode('utf-8')).hexdigest()!=inventory[n]:raise ValueError('Actual old menu subject byte identity differs: '+n)
    if any(a['all52_original_action_reexports_exact'][s]!=r['sha256']for s,r in prior['animations'].items()):raise ValueError('A preserved gameplay/taunt native clip changed')
    refine=a['idle_roll_refinement']
    if refine['reference_candidate_sha256']!='3a58347bddbdb4c44c674738064659e7dd7548fae182cbc580c24e2f922dd954'or len(refine['protected_other57_action_fingerprints'])!=57 or not refine['untouched_native_channels_exact_at_every_quarter']or not refine['changed_action_update_tag_called']or max(r['maximum_basis_error']for r in refine['new_source_integer1_construction_readback'])>2e-5:raise ValueError('Actual-Idle roll/non-arm/readback preservation missing')
    if not audit['pass_all']or audit['candidate_sha256']!=REVIEWED_BLEND or audit['source_native_quarter_samples']!=1588 or len(audit['samples'])!=1588 or len(audit['joins'])!=360 or audit['actual_source_attributed_native_faces']!=741 or audit['minimum_actual_arm_reach_reserve_m']<.020 or audit['maximum_fixed_link_error_native']>.1251 or audit['maximum_support_sole_difference_native']>2 or audit['minimum_body_floor_delta_native']< -2 or audit['maximum_body_horizontal_carry_native']>.25 or not audit['global_vertex_tolerance_not_added']or not audit['unchanged_lower_body_and_closed_hand_source_native_channels']:raise ValueError('Full actual741-face geometry/reach/sole/joins proof missing')
    if not native['pass_all']or native['actual_menu_count']!=15 or native['actual_selected_slot_from_current_config']!=4 or not native['aliased3_and4']:raise ValueError('Measured15-row/selected4/alias3&4 native contract differs')
    observed={r['slot']:r for r in native['rows']if'slot'in r}
    for slot,row in MENU.items():
        report=a['animation_reports'][slot]
        if report['sha256']!=NATIVE_SHA[slot]or report['duration_ticks']!=row['duration_ticks']or report['loop']!=row['loop']or report['markers']!=MARKERS[slot]:raise ValueError('Reviewed menu native bytes/clock/markers differ')
        for i in row['slots']:
            n=observed[i]
            if n['resource_parser_frames']!=row['duration_ticks']+1 or n['resource_parser_loop']!=row['loop']or n['first_native_clock_zero_update']!=row['duration_ticks']or not n['actual_screen_proc_update_is_NULL']:raise ValueError('Measured finite/loop/NULL/held contract differs')
    for name in('source_front','source_side','packed_front','source_full','packed_full'):
        r=json_record(proof,name);mode='packed'if name.startswith('packed')else'source';count=400 if name.endswith('full')else 25
        if r['source_sha256']!=REVIEWED_BLEND or r['mode']!=mode or len(r['records'])!=count or r['minimum_vertex_margin_pixels']<20 or r['maximum_repeated_pose_error_m']>1e-5 or r['source_saved']:raise ValueError('Complete framed/repeatable menu review differs: '+name)
        if mode=='packed'and(r['actual_native_faces']!=741 or r['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual native741-face preview reconstruction proof differs')
    if timing['candidate_sha256']!=REVIEWED_BLEND or not timing['raw_pngs_and_manifests_unchanged']or len(timing['outputs'])!=8:raise ValueError('Eight complete timed menu movies required')
    for r in timing['outputs']:
        row=MENU[r['slot']];end=row['duration_ticks'];total=end if row['loop']else end+1
        if r['native_clip_sha256']!=NATIVE_SHA[r['slot']]or r['native_animation_rate']!=1 or r['total_game_ticks']!=total or r['loop_duplicate_endpoint_omitted']!=(end if row['loop']else None)or[f['animation_tick']for f in r['frames']]!=list(range(total))or r['actual_encoded_duration_ms']!=round(total*100/60)*10 or not r['indexed_palette_decoded_pixel_timeline_exact']or not r['exact_decoded_pixel_time_equivalence_claimed']:raise ValueError('Actual indexed-pixel/timeline/endpoint proof differs')
    # The coordinator supplies this small actual full-review receipt after
    # inspecting source/packed PNGs and the decoded indexed GIF frame boards.
    if visual['candidate_sha256']!=REVIEWED_BLEND or not visual['source_and_packed_review_accepted']or visual['source_contact_frames_reviewed']!=50 or visual['packed_front_contact_frames_reviewed']!=25 or visual['full_source_and_packed_raw_frames_reviewed']!=800 or visual['actual_decoded_gifs_reviewed']!=8 or visual['audit_sha256']!=AUDIT_SHA or visual['timing_sha256']!=proof['records']['timing']['sha256']:raise ValueError('Coordinator actual full menu review missing')
    return prior,a


@historical_scope('menu')
def baseline_subject(package,manifest=None):
    """Validate all current bytes, then expose only the exact old taunt subject."""
    package=Path(package);actual=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=actual:raise ValueError('Supplied menu subject differs from actual manifest')
    current=actual
    if actual.get('own_source_portrait'):
        from scripts.scorpion.portrait_contract import baseline_subject as portrait_subject
        unused,current=portrait_subject(package,actual)
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,a=validate_proof(proof)
    from scripts.scorpion.entrance_contract import historical_view
    entry=historical_view(package);subject_bytes=entry['raw']if entry else lambda name:(package/name).read_bytes();subject_scene=entry['scene_sha256']if entry else sha(package/'scorpion.blend')
    if not current.get('own_menu_presentation')or current['schema']!=SCHEMA or current['blend_sha256']!=REVIEWED_BLEND or subject_scene!=REVIEWED_BLEND:raise ValueError('Current menu source/schema differs')
    for n,h in a['canonical_package_sha256'].items():
        if n not in OVERLAYS and content_sha(package/n)!=a['canonical_package_content_sha256'][n]:raise ValueError('Menu changed protected qualified input: '+n)
    if subject_bytes('main.asm')!=main_overlay(proof['prior_main_text'].encode('utf-8'))or(package/'menus_data.asm').read_bytes()!=integration():raise ValueError('Six-row menu main/event derivation differs')
    expected=json.loads(proof['prior_bindings_text']);expected['bindings'].update({s:binding(s)for s in MENU})
    if json.loads(subject_bytes('animation_sources.json').decode('utf-8'))!=expected or hashlib.sha256(subject_bytes('animation_sources.json')).hexdigest()!=current['bindings_sha256']:raise ValueError('Menu changed an unrelated binding')
    if set(current['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or current['reference_files']!=prior['reference_files']:raise ValueError('Incomplete171-file or changed reference inventory')
    unchanged=set(prior)-{'schema','blend_sha256','bindings_sha256','animations','matched_outputs','runtime_sources'}
    if set(current)!=set(prior)|{'own_menu_presentation'}or any(current[k]!=prior[k]for k in unchanged):raise ValueError('Menu rebased historical provenance')
    expected_anim=dict(prior['animations'],**{s:dict(sha256=NATIVE_SHA[s],duration_ticks=MENU[s]['duration_ticks'],markers=MARKERS[s])for s in MENU})
    if current['animations']!=expected_anim or any(sha(package/'animations'/f'{s}.bin')!=r['sha256']for s,r in expected_anim.items()):raise ValueError('Actual reviewed56 native clips differ')
    expected_runtime=dict(prior['runtime_sources'],**{'main.asm':hashlib.sha256(subject_bytes('main.asm').replace(b'\r\n',b'\n')).hexdigest(),'menus_data.asm':content_sha(package/'menus_data.asm')})
    if current['runtime_sources']!=expected_runtime or any(current['matched_outputs'][n]!=r for n,r in prior['matched_outputs'].items()if n not in OVERLAYS):raise ValueError('Menu changed old runtime/output ledger identities')
    for n,row in current['matched_outputs'].items():
        if entry is not None and n=='scorpion.blend':
            if row!=entry['scene_record']:raise ValueError('Menu changed protected qualified input historical scene')
            continue
        raw=subject_bytes(n);logical=raw.replace(b'\r\n',b'\n')if(package/n).suffix.lower()in{'.asm','.json','.txt','.yaml','.yml','.md'}else raw
        if hashlib.sha256(logical).hexdigest()!=row['sha256']or len(logical)!=row['bytes']:raise ValueError('Actual menu managed byte identity differs: '+n)
    return proof,prior
