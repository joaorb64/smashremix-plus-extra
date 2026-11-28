"""UNBOUND95 menu layer: current95 FIRST, exact historical qualified88 next.

The07b scene is the real installed source after menu integration.5ea belongs
only to the historical UI/source87 subject. New physical UI PNGs stay real.
"""
import copy
import hashlib
import json
from pathlib import Path
from scripts.subzero.menu_data import MENU, bindings
from scripts.subzero.menu_moves import main_overlay, integration

SCHEMA = 'subzero-five-original-menu-resources-compact-v2'
from scripts.subzero.menu_compact import decode_history, summary_hash
COMPACT_PROOF_SHA256 = '637593ca33af9010c1c2fc633d8ea07ba0d048d0a8ce858ad7da7a2923518c16'
HISTORY_RAW_BYTES = 4507253
HISTORY_ZLIB_SHA256 = '05667a4c401f595baca643d2a83dd76afbebc563d7d7377b8fc96e490acc93eb'
SUMMARY_SHA256 = {'authoring': 'f61896cad4ed2e3d40c7a94dcb9befbd307894b5b41c6f7f30a3ebf9e45dbc66', 'strict_audit': 'cf41e373309f33f2db5080181f382f2f498a743a2a252bdd4cf758da0cca0cbd', 'native_reference': '9466ed90e05d27cb0f044a8275da32e14b76e875418b14c01def9d6679864018', 'qualified88': '3746fbf4b2a7266e2f2d1db273f5cc75adf9e9527a3e14a135d4280263822970', 'source_timing': '81e305db0a21a181e91c1f0ca50fb6d03c088254afa9628cb8dce87705c0198f', 'packed_timing': '6240d244870d7d52c0ccec1281169c0dd34801ba2d6c4cc2d0aa96e64392a6c9', 'full_source_packed_visual': 'aa7b7d16bdd43d7bb72ac000224dc00424b3b90441b3f899aba4a4d4160a80dc', 'owned_menu_native': '9490964a0bce090919fa52fef5d21ff399f1050d020761bde8f1c568e2e23f26'}
PREVIEW_SUMMARY_SHA256 = {'source': '0af3097ce3ef0fe5825e8784eddf34fd284db21276f300e5bf4e3699aecd4b85', 'packed': '0bac577805daa5c0bde0af9a35aadc95c65ce08db4a1aeb36a069eb162b13e26'}
EXPANDED95_MANIFEST_SHA256 = '997df4166da561d71fbf51513e0f2b5eb51f729607cd6aa581176df8206ab3f7'
EXPANDED95_PROOF_SHA256 = '3fa6faaeae94849f6491fb296d364b4ee2110a51651dfcc44a9af7db4e65f8fb'
PROOF_FILE = 'menu-source.json'
SOURCE = '07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e'
OLD_SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
QUALIFIED88_SHA256 = 'a0e21be5d0f1b4cea3e8f5e5eb47b977f39cade1e00a3d56b897297f155d912b'
BASELINE88_MANIFEST_SHA256 = '351ee5f4d63c14ad3f3e1a8d908ab8168dfc107043b89fc388cfeb3a31d8b034'
UI_PNG_SHA256 = {
    'portrait.png': '452272ceb478aca65dd24ee131cab03b8270af6bdeeeef10a0c2de90dd923650',
    'stock_icon_0.png': '6fc345402de8754f6b9f6f6fb011676daacf9786a197f5eb91963c363182169e',
}
OVERLAYS = {'subzero.blend', 'main.asm', 'animation_sources.json', 'export-manifest.json'}
ADDED = {PROOF_FILE, 'menus_data.asm', *(f'animations/{slot}.bin' for slot in MENU)}
RECORD_SHA256 = {
    'authoring': 'd2d727e36876342d60c6dde5781e08ce1a2f9be4fd1a16631288be70c30ab6a5',
    'strict_audit': '70b4a766a5ab6de9e88efc9de87b0471b47e7baaf4e9ce80c510f240943c3657',
    'native_reference': '508403eb0a0a4cb0318a0001a188e331828e9cd608efdda909ede255c2356c2c',
    'qualified88': 'a0e21be5d0f1b4cea3e8f5e5eb47b977f39cade1e00a3d56b897297f155d912b',
    'source_timing': '0ef98855d95c6c3a0fc8318071307670596cf0ab480d3e2097eb707ee4319b7b',
    'packed_timing': '22a1601890265ad3c4798b9bd7dc36f78f84d64234e913d812515a1fe5921076',
    'full_source_packed_visual': 'c326e8030d0aef23dafc46d85e5ff4c9dc0edfaf858a7ceb8c24e1ec9343e633',
    'owned_menu_native': '20609e0cccadc39838240b44bcf6b5edd8c0e6302e7a3ed31d9be51103fbf091',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def json_bytes(value):
    return (json.dumps(value, indent=2) + '\n').encode('utf-8')


def previous88_manifest_bytes(proof):
    return decode_history(proof, BASELINE88_MANIFEST_SHA256, HISTORY_RAW_BYTES, HISTORY_ZLIB_SHA256)


def compact_reference_guard(reference):
    """Keep the original reference conditions over a fixed approved summary."""
    if summary_hash(reference) != SUMMARY_SHA256['native_reference']:
        raise ValueError('Exact compact native reference required')
    if not reference['pass_all'] or reference['actual_menu_count'] != 15 or reference['actual_selected_slot'] != 4 or not reference['actual_aliased3_and4'] or not reference['actual_complete_unique_resource_clock_banks'] or not reference['actual_slot4_alias_initializer_plus3_updates']:
        raise ValueError('Measured15 rows/selected4/five complete resources/alias bridge required')
    rows = reference['rows']
    if len(rows) != 6:
        raise ValueError('Exactly measured0..5 native roles required')
    for spec in MENU.values():
        for slot in spec['slots']:
            row = rows[slot]
            if (row['slot'], row['native_file'], row['native_flags'], row['actual_parser_frames'], row['actual_parser_loop']) != (slot, spec['original_file'], 0, spec['duration'] + 1, spec['loop']) or row['actual_body_order'] != list(range(4, 29)) or not row['actual_generic_proc_update_is_NULL']:
                raise ValueError('Actual ordinary25 native reference contract differs')
            if slot != 4 and row['first_native_clock_zero_update'] != spec['duration']:
                raise ValueError('Measured native resource boundary differs')
    if rows[1]['finite_terminal_hold_summary'] != dict(observations=4, all_clock_zero=True,
            all_status_0x10001=True, all_proc_update_NULL=True, all_body_delta_from_initial48_25=True):
        raise ValueError('Actual finite-held native terminal witness differs')


def expanded95_migration_guard(package):
    """Only the exact already-exported95 state may enter representation migration."""
    package = Path(package)
    if sha(package / 'export-manifest.json') != EXPANDED95_MANIFEST_SHA256 or sha(package / PROOF_FILE) != EXPANDED95_PROOF_SHA256:
        raise ValueError('Only exact accepted expanded95 may migrate')
    manifest = read(package / 'export-manifest.json')
    names = set(manifest['files']) | {'export-manifest.json'}
    if len(names) != 95 or len(manifest['animations']) != 59 or manifest['source_blend_sha256'] != SOURCE or not manifest['own_original_menus']:
        raise ValueError('Complete exact expanded95/59 source required')
    for name, row in manifest['files'].items():
        if sha(package / name) != row['sha256'] or (package / name).stat().st_size != row['bytes']:
            raise ValueError('Expanded95 physical input changed: ' + name)
    return manifest


def proof_guard(proof):
    if QUALIFIED88_SHA256 is None or BASELINE88_MANIFEST_SHA256 is None or any(value is None for value in RECORD_SHA256.values()):
        raise ValueError('95 stage held for qualifiedUI88/full676 visuals/owned-native-menu proof')
    if proof.get('schema') != SCHEMA or set(proof.get('records', {})) != set(RECORD_SHA256):
        raise ValueError('Exact typed95 menu proof family required')
    if digest(json_bytes(proof)) != COMPACT_PROOF_SHA256:
        raise ValueError('Only exact reviewed compact menu provenance may be used')
    text = previous88_manifest_bytes(proof).decode('utf-8')
    if digest(text.encode('utf-8')) != BASELINE88_MANIFEST_SHA256:
        raise ValueError('Exact historically qualifiedUI88 manifest required')
    previous = json.loads(text)
    if not previous.get('own_source_head_UI') or previous['source_blend_sha256'] != OLD_SOURCE or len(previous['files']) + 1 != 88 or len(previous['animations']) != 54:
        raise ValueError('Typed historical88 is not the54-Action5ea UI predecessor')
    records = {}
    for name, expected in RECORD_SHA256.items():
        row = proof['records'][name]
        if (set(row) != {'full_evidence_sha256', 'full_evidence_bytes', 'summary_sha256', 'summary'} or
                row['full_evidence_sha256'] != expected or row['summary_sha256'] != SUMMARY_SHA256[name] or
                summary_hash(row['summary']) != SUMMARY_SHA256[name]):
            raise ValueError('Immutable full-evidence and compact-summary pins differ: ' + name)
        records[name] = row['summary']
    qualified = records['qualified88']
    if RECORD_SHA256['qualified88'] != QUALIFIED88_SHA256 or not qualified['pass_all'] or not qualified['all88_RAW_five_way_exact'] or qualified['RAW_exceptions'] or qualified['source_sha256'] != OLD_SOURCE or (qualified['unique_checks'], qualified['data_checks'], qualified['native_checks'], qualified['source_actions'], qualified['registered_clips'], qualified['resources'], qualified['bindings'], qualified['actual_body_tiles']) != (120, 44, 76, 54, 54, 57, 59, 32):
        raise ValueError('Actual fresh UI88 qualification required before composition')
    author, audit = records['authoring'], records['strict_audit']
    compact_reference_guard(records['native_reference'])
    if author['candidate_sha256'] != SOURCE or not author['saved_readback_passed'] or not author['all54_old_source_Actions_native_reexports_and87_RAW_exact'] or author['source_Actions'] != 59 or len(author['original54_native_clips']) != 54 or set(author['actions']) != set(MENU) or author['source_integer_poses'] != 676 or not author['hand_lower_feet_and_root_channels_unchanged']:
        raise ValueError('Exact already-saved59-Action07b author required; do not reauthor')
    for slot, spec in MENU.items():
        entry = author['actions'][slot]
        report = entry['report']
        if entry['action'] != 'SUBZERO_' + slot or report['action'] != entry['action'] or report['sha256'] != entry['sha256'] or (report['duration_ticks'], report['samples'], report['pointer_count'], report['loop']) != (spec['duration'], spec['duration'] + 1, 26, spec['loop']):
            raise ValueError('Actual saved five menu headers/quiet ordinary26 source contracts differ: ' + slot)
    if not audit['pass_all'] or audit['violations'] or audit['candidate_sha256'] != SOURCE or audit['quarter_pose_count'] != 2689 or audit['hurtbox_rows'] != 29579 or audit['quarter_samples_count'] != 2689 or audit['hurtbox_coverage_count'] != 29579 or audit['pose_joins_count'] != 79 or audit['actual_native_faces'] != 741 or audit['selected_diffuse_payloads'] != 32:
        raise ValueError('Actual unchanged Sub-Zero strict BOTH2 menu audit required')
    for key, limit in (('motion', 2), ('evaluated', 2), ('skin', .002), ('fixed', .1251), ('carry', .25), ('support', 2), ('foot_matrix', 2e-5)):
        if audit['maxima'][key] > limit:
            raise ValueError('Unchanged Sub-Zero menu bound failed: ' + key)
    if audit['minimum_ground_floor_native'] < -2 or not audit['all_hurtbox_rows_within_unchanged_inherited_envelope'] or audit['maximum_pose_join_actual_evaluated_source_delta_native'] > .003 or audit['maximum_pose_join_actual_packed_delta_native'] > 1e-7:
        raise ValueError('Floor/inherited region/loop or held-terminal source joins differ')
    # Menu author used historical87 with old UI PNGs. The actual incoming88
    # subject has new selected PNGs/proof. Only the shared source/kit files
    # must match the author baseline; never label the old pictures physical.
    old87 = author['baseline87_files']
    differences = {name for name in old87 if name != 'export-manifest.json' and previous['files'][name]['sha256'] != old87[name]}
    if len(old87) != 87 or differences != {'portrait.png', 'stock_icon_0.png'} or previous['files']['subzero.blend']['sha256'] != OLD_SOURCE:
        raise ValueError('Explicit historical87-author versus qualified88-UI composition differs')
    refs = proof['previous88_binding_reference']
    if set(refs) != {'main.asm', 'animation_sources.json'} or any(digest(value.encode('utf-8')) != previous['files'][name]['sha256'] for name, value in refs.items()):
        raise ValueError('Exact historical88 ASM/binding references required')
    visual, native = records['full_source_packed_visual'], records['owned_menu_native']
    if not visual['accepted_for_matched_menu_stage'] or visual['source_sha256'] != SOURCE:
        raise ValueError('Actual complete source/packed visual review required')
    if not native['pass_all'] or native['source_sha256'] != SOURCE or not native['all_five_actual_owned_body_clock_banks'] or not native['alias3_4_native_initializer_plus3_updates'] or not native['finite_NULL_final_body_hold_proved']:
        raise ValueError('Actual prospective owned File/flags/body/clocks/NULL/alias proof required')
    if (native['actual_source_resource_sample_labels'], native['actual_body_clock_rows']) != (676, 695) or not native['actual_native_741_mesh'] or not native['all_five_quiet_END_commands_execute'] or not native['original15_table_unchanged'] or native['actual_installed_new_File_claimed']:
        raise ValueError('Actual695 prospective body observations/676 ticks, not a fresh File claim, required')
    if native['single_cycle_timed_sample_count_omitting_two_loop_EOF_labels'] != 674 or not native['source_label_count_is_not_distinct_geometric_poses_or_native_clock_values'] or native['actual_serialized_passed_body_clock_rows'] != 695 or any(not row['complete'] or not row['all_body_and_clock_assertions_passed'] for row in native['rows']):
        raise ValueError('Persisted actual695 pass rows/676 RAW labels/674 timed samples required')
    expected_ticks = {(slot, tick) for slot, spec in MENU.items() for tick in range(spec['duration'] + 1)}
    actual_ticks = {(row['source_slot'], tick) for row in native['rows'] if row['full_resource_clock_bank']
                    for tick in range(row['source_tick_min'], row['source_tick_max'] + 1)}
    for row in native['rows']:
        ticks = list(range(row['source_tick_min'], row['source_tick_max'] + 1))
        if row['source_tick_distinct_count'] != len(ticks) or row['source_tick_set_sha256'] != summary_hash(ticks):
            raise ValueError('Exact complete compact native resource-clock coverage required')
    if len(native['rows']) != 6 or sum(row['clock_observations'] for row in native['rows']) != 695 or actual_ticks != expected_ticks:
        raise ValueError('Every actual owned menu body clock bank and exact alias bridge required')
    if set(proof.get('preview_manifests', {})) != {'source', 'packed'}:
        raise ValueError('Both complete immutable RAW render manifests required')
    for mode in ('source', 'packed'):
        timing = records[mode + '_timing']
        timing_guard(timing, mode)
        row = proof['preview_manifests'][mode]
        if (set(row) != {'full_evidence_sha256', 'full_evidence_bytes', 'summary_sha256', 'summary'} or row['summary_sha256'] != PREVIEW_SUMMARY_SHA256[mode] or summary_hash(row['summary']) != PREVIEW_SUMMARY_SHA256[mode] or list(timing['raw_manifests_sha256'].values()) != [row['full_evidence_sha256']]):
            raise ValueError('Exact timed-to-RAW render identity differs: ' + mode)
        raw = row['summary']
        if not raw['pass_all'] or raw['source_sha256'] != SOURCE or raw['view'] != 'side' or raw['sequence'] != 'all' or raw['source_fps'] != 60 or raw['full_family_camera_pose_count'] != 676 or raw['native_menu_screen_staging_claimed'] or raw['minimum_margin_pixels'] < 40 or raw['native_reference_sha256'] != RECORD_SHA256['native_reference']:
            raise ValueError('Complete actual fixed comparison-camera RAW proof required: ' + mode)
        if raw['audit_sha256' if mode == 'source' else 'source_audit_sha256'] != RECORD_SHA256['strict_audit'] or raw['RAW_record_count'] != 676 or not raw['exact_all676_slot_tick_coverage']:
            raise ValueError('Actual676 integer poses/unchanged strict audit differ: ' + mode)
        binaries = {slot: author['actions'][slot]['sha256'] for slot in MENU}
        if mode == 'source':
            if raw['actual_source_faces'] != 741 or raw['repeat_order_max_vertex_delta_source_m'] > 1e-6 or raw['native_clip_hashes'] != binaries or raw['maximum_evaluated_prefix_once_error_native'] > .003:
                raise ValueError('Actual source741/evaluated prefix once/native five differs')
        elif raw['actual_native_faces'] != 741 or not raw['repeated_pose_clouds_exact'] or not raw['conservative_early_z_matches_full_first_frame'] or raw['native_payload_sha256'] != binaries:
            raise ValueError('Actual packed741/native five/repeat/early-Z differs')
    return previous, records


def timing_guard(timing, mode):
    """Exact approved movie identities and aggregate native-rate decode checks."""
    if not timing['pass_all'] or timing['source_sha256'] != SOURCE or timing['audit_sha256'] != RECORD_SHA256['strict_audit'] or timing['authoring_sha256'] != RECORD_SHA256['authoring'] or timing['actual_RAW_images_unchanged'] != 676 or timing['actual_movies'] != 6 or timing['actual_native_rate'] != 1 or timing['source_packed_pixel_equivalence_claimed']:
        raise ValueError('Actual six native-rate saved movies required: ' + mode)
    expected = {(slot, 1) for slot in MENU} | {('MENU_LOSE', 8)}
    if len(timing['records']) != 6 or {(row['slot'], row['cycles']) for row in timing['records']} != expected:
        raise ValueError('Five complete resources plus actual8-cycle loss study required')
    for row in timing['records']:
        spec = MENU[row['slot']]
        observations = spec['duration'] * row['cycles'] if spec['loop'] else spec['duration'] + 1
        duration = round(observations * 100 / 60) * 10
        if (row['mode'] != mode or row['resource_duration'] != spec['duration'] or row['native_loop'] != spec['loop'] or
                row['actual_raw_resource_poses'] != spec['duration'] + 1 or row['visible_observations'] != observations or
                row['total_game_ticks'] != observations or not row['actual_resource_tick_observation_and_duration_schedule_exact']):
            raise ValueError('Actual native resource/loop/finite observation summary differs')
        if (row['finite_terminal_GAME_ticks'] != (0 if spec['loop'] else 1) or row['expected_duration_ms'] != duration or
                row['actual_encoded_duration_ms'] != duration or row['actual_decoded_duration_total_ms'] != duration or
                row['actual_encoded_frames'] != row['actual_decoded_durations_count'] or not row['indexed_timeline_exact_after_decode'] or
                row['raw_PNG_to_GIF_pixel_equivalence_claimed'] or not row['native_null_terminal_is_not_initial_pose_or_Idle'] or
                row['actual_menu_screen_or_native_scheduler_claimed'] or not row['actual_RAW_and_decoded_board_coverage_complete'] or
                min(row['actual_raw_review_pages'], row['actual_decoded_review_pages']) < 1):
            raise ValueError('Actual decoded10ms timeline/finite-held/complete board summary differs')


def expected_bindings(proof):
    rows = json.loads(proof['previous88_binding_reference']['animation_sources.json'])
    if set(rows) & set(MENU):
        raise ValueError('Menu Action name/slot collision')
    rows.update(bindings())
    rows['_status'] = ('Fifty-nine saved/native clips; original quiet menu Wait275, three finite120 '
        'gestures with native NULL final-body holds and Lose36 loop. Selected4 aliases3; '
        'all54 prior clips, selected actual-source UI, Freeze/physics preserved; live screen/gameplay pending.')
    return rows


def expected_clip(author, slot):
    row = author['actions'][slot]
    return dict(action=row['action'], report=row['report'], markers=row['markers'])


def predecessor_guard(package, proof):
    """Exact qualified physical88, without importing a host image decoder.

    Its whole manifest and proof are immutable qualified inputs. The current
    selected PNG bytes stay physical; no historical source/image substitution.
    This guard is also usable inside Blender's own Python installation.
    """
    package = Path(package)
    previous, records = proof_guard(proof)
    if sha(package / 'export-manifest.json') != BASELINE88_MANIFEST_SHA256 or read(package / 'export-manifest.json') != previous:
        raise ValueError('First menu export requires exact actual qualified88')
    for name, row in previous['files'].items():
        path = package / name
        if sha(path) != row['sha256'] or path.stat().st_size != row['bytes']:
            raise ValueError('Actual qualified88 physical input differs: ' + name)
    if any(sha(package / name) != expected for name, expected in UI_PNG_SHA256.items()) or sha(package / 'head-ui-source.json') != previous['head_UI_source_proof_sha256']:
        raise ValueError('Actual qualified selected UI images/proof changed')
    if sha(package / 'subzero.blend') != OLD_SOURCE:
        raise ValueError('The first menu predecessor must still contain physical5ea')
    return previous, records


LEGACY_OVERRIDES = ('create', 'create_if_missing', 'author_ice_shot', 'replace_ice_shot', 'grab_runtime',
    'motion_audit', 'air_evidence', 'taunt_evidence', 'author_attacks',
    'author_combat', 'author_grabs', 'author_motions', 'author_air',
    'author_taunt', 'source_blend', 'runtime_reference')


def preflight(package, args):
    """Public CLI gate BEFORE donor extraction, authoring or Blender launch."""
    package = Path(package)
    current = read(package / 'export-manifest.json')
    installed = current.get('own_original_menus') is True
    requested = installed or getattr(args, 'menu_evidence', None) is not None
    if not requested:
        return None
    if installed:
        if current.get('schema') == 'subzero-five-original-menu-resources-v1' and getattr(args, 'install_staged', None):
            if any(getattr(args, key, None) for key in (*LEGACY_OVERRIDES, 'source_candidate', 'menu_evidence')):
                raise ValueError('Compact installation cannot override source/runtime/evidence')
            expanded95_migration_guard(package)
            stage = getattr(args, 'install_staged')
            if not isinstance(stage, Path) or not stage.is_dir():
                raise ValueError('An actual reviewed compact95 stage is required')
            view = outer_guard(stage, read(stage / 'report.json'))
            names = set(view['current95_manifest']['files']) | {'export-manifest.json'}
            changed = {name for name in names if (stage / name).read_bytes() != (package / name).read_bytes()}
            if changed != {PROOF_FILE, 'export-manifest.json'}:
                raise ValueError('Compact installation may change only proof/manifest representation')
            return dict(first_compact95_install=True, validated_actual_stage=view)
        if current.get('schema') == 'subzero-five-original-menu-resources-v1' and getattr(args, 'menu_evidence', None):
            if any(getattr(args, key, None) for key in (*LEGACY_OVERRIDES, 'source_candidate')):
                raise ValueError('Compact representation migration cannot override source/runtime/authoring')
            evidence = getattr(args, 'menu_evidence')
            if not isinstance(evidence, Path) or not evidence.is_file():
                raise ValueError('Exact reviewed compact evidence path required')
            expanded95_migration_guard(package)
            proof = read(evidence)
            previous, records = proof_guard(proof)
            return dict(first_compact95_stage=True, historical88_manifest=previous, records=records, proof=proof)
        view = outer_guard(package)
        if any(getattr(args, key, None) for key in (*LEGACY_OVERRIDES, 'source_candidate', 'menu_evidence')):
            raise ValueError('Installed95 menus are canonical-only; no external authoring/source/evidence/runtime override')
        return view
    if any(getattr(args, key, None) for key in LEGACY_OVERRIDES):
        raise ValueError('First menu export allows only reviewed source_candidate and menu_evidence')
    evidence, source = getattr(args, 'menu_evidence', None), getattr(args, 'source_candidate', None)
    if evidence is None or source is None:
        raise ValueError('First menu export requires the actual reviewed07b source and proof')
    proof = read(evidence)
    previous, records = predecessor_guard(package, proof)
    if sha(source) != SOURCE:
        raise ValueError('Only the saved reviewed07b menu source is accepted')
    return dict(historical88_manifest=previous, records=records, proof=proof,
        first_menu_stage=True, actual_predecessor_is_physical88=True)


def expected_manifest(previous, proof, package):
    """The complete declared95 layer; unrelated88 metadata stays exact."""
    package = Path(package)
    author = proof_guard(proof)[1]['authoring']
    result = copy.deepcopy(previous)
    result.update(schema=SCHEMA, source_blend_sha256=SOURCE,
        own_original_menus=True, menu_authoring=author,
        menu_source_proof_sha256=sha(package / PROOF_FILE),
        declared_original88_changes=sorted(OVERLAYS),
        original88_preserved_except_declared_source_and_bindings=True,
        historical87_author_input_source_sha256=OLD_SOURCE,
        actual_physical_UI88_preserved=True)
    result['animations'].update({slot: expected_clip(author, slot) for slot in MENU})
    names = set(previous['files']) | {'export-manifest.json'} | ADDED
    result['files'] = {name: dict(bytes=(package / name).stat().st_size,
        sha256=sha(package / name)) for name in sorted(names) if name != 'export-manifest.json'}
    return result


def outer_guard(package, report=None):
    """All current95 physical bytes before ANY historical88 metadata view."""
    package = Path(package)
    manifest = read(package / 'export-manifest.json')
    if manifest.get('schema') != SCHEMA or manifest.get('own_original_menus') is not True:
        raise ValueError('Actual current95 menu subject required')
    names = set(manifest['files']) | {'export-manifest.json'}
    if len(names) != 95:
        raise ValueError('Complete current95 physical inventory required')
    for name, row in manifest['files'].items():
        path = package / name
        if sha(path) != row['sha256'] or path.stat().st_size != row['bytes']:
            raise ValueError('Actual current95 physical file differs: ' + name)
    if sha(package / PROOF_FILE) != manifest['menu_source_proof_sha256']:
        raise ValueError('Actual current menu proof changed')
    proof = read(package / PROOF_FILE)
    previous, records = proof_guard(proof)
    expected_names = set(previous['files']) | {'export-manifest.json'} | ADDED
    if names != expected_names or len((set(previous['files']) | {'export-manifest.json'}) - OVERLAYS) != 84:
        raise ValueError('Only explicit four overlays/seven additions to actual88 allowed')
    for name, row in previous['files'].items():
        if name not in OVERLAYS and (sha(package / name) != row['sha256'] or (package / name).stat().st_size != row['bytes']):
            raise ValueError('Protected84 actual UI88/source/kit file changed: ' + name)
    if sha(package / 'subzero.blend') != SOURCE or manifest['source_blend_sha256'] != SOURCE:
        raise ValueError('The actual current installed source must be07b, never historical5ea')
    # The physical images/proof are the new accepted UI, not the author's old
    # placeholder images. Validate portable UI evidence without calling an
    #88-physical guard against this95 source or replacing any file reader.
    # Exact qualified88 proof and PNG bytes already encode the selected pixel,
    # format/palette/native draw checks. No Pillow is imported into Blender.
    # This is preservation of accepted bytes, not a new pixel-decoding claim.
    for name, expected in UI_PNG_SHA256.items():
        if sha(package / name) != expected:
            raise ValueError('Actual selected physical UI PNG changed: ' + name)
    if sha(package / 'head-ui-source.json') != previous['head_UI_source_proof_sha256']:
        raise ValueError('Actual preserved UI proof differs from qualified88')
    author = records['authoring']
    if set(manifest['animations']) != set(previous['animations']) | set(MENU) or len(manifest['animations']) != 59:
        raise ValueError('All54 old plus five actual menu clips required')
    for slot, expected in author['original54_native_clips'].items():
        if sha(package / 'animations' / (slot + '.bin')) != expected or manifest['animations'][slot] != previous['animations'][slot]:
            raise ValueError('Original54 native/metadata changed: ' + slot)
    for slot in MENU:
        if sha(package / 'animations' / (slot + '.bin')) != author['actions'][slot]['sha256'] or manifest['animations'][slot] != expected_clip(author, slot):
            raise ValueError('Actual saved new menu bytes differ: ' + slot)
    if (package / 'main.asm').read_bytes() != main_overlay(proof['previous88_binding_reference']['main.asm'].encode('utf-8')) or (package / 'menus_data.asm').read_bytes() != integration() or read(package / 'animation_sources.json') != expected_bindings(proof):
        raise ValueError('Actual native menu parameter/event/source binding bytes differ')
    if manifest != expected_manifest(previous, proof, package):
        raise ValueError('Full physical95 metadata differs from declared source/UI/menu composition')
    if report is not None:
        if set(report['files']) != names or any(row['sha256'] != sha(package / name) or row['bytes'] != (package / name).stat().st_size for name, row in report['files'].items()):
            raise ValueError('Actual95 stage report differs from physical files')
        if {key: value for key, value in report.items() if key not in ('files', 'model')} != {key: value for key, value in manifest.items() if key not in ('files', 'model')}:
            raise ValueError('Actual95 stage metadata differs')
        if {key: value for key, value in report['model'].items() if key != 'packed_triangles'} != manifest['model']:
            raise ValueError('Actual95 full model report differs')
    return dict(current95_manifest=manifest, historical88_manifest=previous, proof=proof, records=records,
        real_installed_source_sha256=SOURCE, historical_UI_source_sha256=OLD_SOURCE,
        historical87_author_input_is_current_physical=False,
        physical_UI_images={name: sha(package / name) for name in ('portrait.png', 'stock_icon_0.png')})


def prior88_subject(package):
    view = outer_guard(package)
    return copy.deepcopy(view['historical88_manifest'])


def previous88_bytes(package, name):
    """Only pinned historical binding/main text after the full95 guard."""
    view = outer_guard(package)
    if name not in ('main.asm', 'animation_sources.json'):
        raise ValueError('No arbitrary historical physical-byte override')
    return view['proof']['previous88_binding_reference'][name].encode('utf-8')
