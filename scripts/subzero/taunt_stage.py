"""Unbound87-file quiet-taunt layer over the exact qualified84 subject.

Current physical source/BIN/event/main bytes are independently pinned. Historical
84 metadata is exposed only after this whole outer layer has passed. No ignored
path, Pillow, Blender or native execution is needed by a routine guard.
"""
import hashlib
import json
from pathlib import Path
from scripts.subzero.taunt_data import (ACTION, DURATION, RETURN, MARKERS,
    BASELINE_SOURCE, BASELINE_MANIFEST, SOURCE, NATIVE, binding)
from scripts.subzero.taunt_moves import move_data, main_overlay

SCHEMA = 'subzero-original-quiet-taunt-v1'
PROOF_FILE = 'taunt-source.json'
OVERLAYS = {'subzero.blend', 'main.asm', 'animation_sources.json', 'export-manifest.json'}
ADDED = {'animations/TAUNT.bin', 'taunt_data.asm', PROOF_FILE}
RECORD_SHA = {
    'authoring': 'b6bcb7d37fbb52b326042ed22353922bc2c07bf510949676a3e789728d60d0e5',
    'audit': '4907c9e18220560e6eea8c0ea6858459ab2bfedde9000e742b34dc195955a298',
    'native_reference': '512d69d82e63b60575037440d84af7e44ac285663557a280d414248e933b6225',
    'visual': 'bfad4adc4e3c074dd7534c04b511022030aaffc00e48508fa22324900e40c145',
    'source_front': '272735b277a9dd29195a9233a03a635e880686990085e256cccd8feed3fb9df4',
    'source_side': '609ae062e2d0bdf393fbace06211293af2589a2a79c7de173c3e00d55e23c84c',
    'source_full': '7d6fd2df1b42e1eae8342673d6223cbf58f4e7ba738945376dab8d1111fee6e7',
    'packed_front': '2e0c3ddf6650525695a3836d755b5faa2fe77bd2952b7b8df4ba90ad6c013cc6',
    'packed_full': 'fd46eb6253a2df7d817cb10a2300cc39cc195556aef900a59c5dd1f3aa0e586e',
    'timing': '1060f99ceb5fb6df946a8c18d51a3854bff1fb636c8a8ba0f262020c1ff2b4f2',
    'full_receipt': '368e4c39ad65ea100ce0db3b24f037fcc3e16c752697af3b6586002ceb05d980',
    'native_quiet': 'ab79c703450e676e44acdecd067bfa82fca16ef14fdbbbf55f3f0f99ff77fd99',
    'native_quiet_receipt': 'ec73b5ae5cb07b61da70f7a11c4b10cd8500aa5b86f63795f3a5fa4f201437f2',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def raw_record(path):
    data = Path(path).read_bytes()
    return dict(sha256=hashlib.sha256(data).hexdigest(), text=data.decode('utf-8'))


def record_json(proof, name):
    row = proof['records'][name]
    if hashlib.sha256(row['text'].encode('utf-8')).hexdigest() != row['sha256']:
        raise ValueError('Embedded taunt proof RAW identity differs: ' + name)
    return json.loads(row['text'])


def expected_clip(author):
    row = author['actions']['TAUNT']
    return dict(action=ACTION, report=row['report'], markers=[[n, t] for n, t in MARKERS.items()])


def expected_bindings(proof):
    result = json.loads(proof['previous84_binding_reference']['animation_sources.json'])
    if len([r for r in result.values() if isinstance(r, dict) and 'action' in r]) != 53 or 'TAUNT' in result:
        raise ValueError('Exact prior53 binding subject required')
    result['TAUNT'] = binding()
    result['_status'] = ('Fifty-four owned clips; original quiet closed-fist challenge, native60 '
        'duration/cancel, no donor taunt voice/hand swaps; original53/blue MK4/Freeze/physics '
        'preserved; live gameplay acceptance pending.')
    return result


def proof_guard(proof):
    if any(value is None for value in RECORD_SHA.values()):
        raise ValueError('Prospective quiet native proof has not been reviewed and pinned')
    if proof['schema'] != 'subzero-reviewed-quiet-taunt-evidence-v1' or proof['source_sha256'] != SOURCE or set(proof['records']) != set(RECORD_SHA):
        raise ValueError('Exact reviewed V2 proof family required')
    for name, expected in RECORD_SHA.items():
        if proof['records'][name]['sha256'] != expected:
            raise ValueError('Reviewed immutable taunt record differs: ' + name)
        record_json(proof, name)
    raw = proof['previous84_manifest_text'].encode('utf-8')
    if hashlib.sha256(raw).hexdigest() != BASELINE_MANIFEST:
        raise ValueError('Taunt cannot rebase its qualified104/84 subject')
    prior, author = json.loads(raw), record_json(proof, 'authoring')
    baseline = author['baseline84_files']
    if len(baseline) != 84 or len(prior['files']) != 83 or len(prior['animations']) != 53 or not prior['own_air_motions'] or prior['source_blend_sha256'] != BASELINE_SOURCE or baseline['export-manifest.json'] != BASELINE_MANIFEST or baseline['subzero.blend'] != BASELINE_SOURCE:
        raise ValueError('Complete exact84/53/qualified source subject required')
    if author['candidate_sha256'] != SOURCE or not author['saved_readback_passed'] or not author['all53_original_source_actions_and_native_clips_and84_files_exact'] or len(author['original53_pose_markers']) != 53 or set(author['original53_native_clips']) != set(prior['animations']) or author['acting_study_version'] != 2:
        raise ValueError('Actual V2 save/readback/all53 source/native preservation required')
    for name, row in prior['files'].items():
        if row['sha256'] != baseline[name]:
            raise ValueError('Qualified prior physical ledger differs: ' + name)
    for slot, expected in author['original53_native_clips'].items():
        if prior['files']['animations/' + slot + '.bin']['sha256'] != expected:
            raise ValueError('An old53 source/native reexport differs: ' + slot)
    if set(proof['previous84_binding_reference']) != {'main.asm', 'animation_sources.json'}:
        raise ValueError('Complete prior binding/main texts required')
    for name, text in proof['previous84_binding_reference'].items():
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != baseline[name]:
            raise ValueError('Only exact original main/binding texts may form historical subjects')
    entry = author['actions']['TAUNT']['report']
    if set(author['actions']) != {'TAUNT'} or entry['action'] != ACTION or entry['sha256'] != NATIVE or (entry['duration_ticks'], entry['samples'], entry['pointer_count'], entry['loop']) != (60, 61, 26, False) or author['actions']['TAUNT']['markers'] != MARKERS or not author['quiet_no_new_audio']:
        raise ValueError('Actual reviewed finite60/new native/markers differ')
    audit, native = record_json(proof, 'audit'), record_json(proof, 'native_reference')
    if not audit['pass_all'] or audit['candidate_sha256'] != SOURCE or audit['quarter_pose_count'] != 241 or audit['hurtbox_rows'] != 2651 or len(audit['quarter_samples']) != 241 or len(audit['hurtbox_coverage']) != 2651 or len(audit['neutral_joins']) != 26 or audit['actual_native_faces'] != 741 or audit['violations']:
        raise ValueError('Complete strict evaluated741/241/2651/26 audit required')
    maxima = audit['maxima']
    for key, limit in (('motion', 2), ('evaluated', 2), ('skin', .002), ('fixed', .1251), ('carry', .25), ('support', 2)):
        if maxima[key] > limit:
            raise ValueError('Unchanged Sub-Zero proof bound failed: ' + key)
    if audit['minimum_ground_floor_native'] < -2 or any(not row['within_unchanged_inherited_envelope'] for row in audit['hurtbox_coverage']) or any(row['actual_evaluated_source_delta_native'] > .003 or row['actual_packed_delta_native'] > 1e-7 for row in audit['neutral_joins']):
        raise ValueError('Floor/inherited regions/exact Idle joins differ')
    if not native['pass_all'] or native['natural_end_update'] != 60 or len(native['clock_rows']) != 61 or len(native['input_rows']) != 186 or native['original_route']['flags'] != 0:
        raise ValueError('Actual own finite60/cancel native reference required')
    visual = record_json(proof, 'visual')
    if not visual['accepted_for_matched_stage'] or visual['source_sha256'] != SOURCE or not visual['coordinator_reviewed_all61_RAW_source_and_packed'] or not visual['coordinator_reviewed_all61_actual_decoded_source_and_packed'] or not visual['coordinator_reviewed_all11_packed_front_contacts'] or not visual['no_RAW_lossless_claim']:
        raise ValueError('Complete actual coordinator source/packed visual acceptance required')
    for name, mode, count in (('source_front', 'source', 11), ('source_side', 'source', 11),
            ('source_full', 'source', 61), ('packed_front', 'packed', 11), ('packed_full', 'packed', 61)):
        row = record_json(proof, name)
        if not row['pass_all'] or row['source_sha256'] != SOURCE or row.get('mode', 'source') != mode or len(row['records']) != count or row['minimum_margin_pixels'] < 40 or row['full_family_camera_pose_count'] != 61:
            raise ValueError('Actual complete fixed-camera preview differs: ' + name)
        if mode == 'packed' and (row['actual_native_faces'] != 741 or len(row['original_rgba16_tiles']) != 32 or not row['repeated_pose_clouds_exact'] or not row['conservative_early_z_matches_full_first_frame']):
            raise ValueError('Actual packed741/32tile/raster proof differs')
    timing = record_json(proof, 'timing')
    if not timing['pass_all'] or timing['source_sha256'] != SOURCE or len(timing['outputs']) != 2 or not timing['raw_PNGs_and_manifests_unchanged']:
        raise ValueError('Both actual timed source/packed movies required')
    if {row['mode'] for row in timing['outputs']} != {'source', 'packed'}:
        raise ValueError('Both renderer modes required')
    for row in timing['outputs']:
        if row['native_taunt_sha256'] != NATIVE or row['raw_frame_count'] != 61 or [r['animation_tick'] for r in row['frames']] != list(range(61)) or row['total_game_ticks'] != 61 or row['native_rate'] != 1 or row['finite_terminal_GAME_ticks'] != 1 or row['actual_encoded_frame_count'] != 61 or row['actual_encoded_duration_ms'] != 1020 or not row['indexed_palette_timeline_exact_after_decoding'] or not row['no_raw_png_to_GIF_pixel_equivalence_claim']:
            raise ValueError('Actual decoded61/native1x/one terminalGAMEtick/1020ms differs')
    quiet, receipt = record_json(proof, 'native_quiet'), record_json(proof, 'native_quiet_receipt')
    if not quiet['pass_all'] or not receipt['pass_all'] or receipt['result_sha256'] != RECORD_SHA['native_quiet'] or quiet['source_sha256'] != SOURCE or quiet['native_TAUNT_sha256'] != NATIVE or quiet['actual_installed_new_binding_claimed'] or (quiet['actual_native_body_frames'], quiet['actual_native_predicate_rows'], quiet['actual_native_reset_ownership_controls']) != (61, 186, 3) or quiet['natural_end_update'] != 60 or not receipt['native_AFTER60_driven_by_each_actual_player_call']:
        raise ValueError('Actual bounded prospective quiet native/reset/ownership proof required')
    if not quiet['honest_retained61_and181_plus_target5_and_two_controls'] or quiet['homogeneous186_predicate_rerun_claimed'] or quiet['body_requalification_claimed'] or (receipt['retained_predicate_rows'], receipt['actual_new_predicate_rows'], receipt['retained_ICE_control'], receipt['actual_pending_controls']) != (181, 5, 1, 2) or not receipt['all84_helpers_ROM_and_existing_V1_V2_and_native_counterexamples_unchanged']:
        raise ValueError('Retained61/181/ICE plus actual five/two controls must stay explicitly distinct')
    if [row['resource_tick'] for row in quiet['body_rows']] != list(range(61)) or max(row['actual741_FK_error_native'] for row in quiet['body_rows']) > .03 or not quiet['unchanged_source_TOTAL2']:
        raise ValueError('Complete retained actual741 body proof and unchanged source limits required')
    rows = quiet['input_rows']
    if len(rows) != 186 or {(row['native_player_update'], row['input']) for row in rows} != {(tick, name) for tick in range(62) for name in ('none', 'guard', 'catch')} or len(quiet['reset_ownership_rows']) != 3:
        raise ValueError('Complete disjoint named predicate and ownership union required')
    for row in rows:
        tick, name = row['native_player_update'], row['input']
        expected = [] if tick < 60 or name == 'none' else [name]
        if row['actual_requests'] != expected or row['flag1'] != int(tick >= 60):
            raise ValueError('Native event flag/catch/guard observation differs')
        if expected and row.get('shield_health') != 55:
            raise ValueError('Positive requests use actual constructor shield55')
    if quiet['zero_health_rows'] != [dict(native_player_update=60, shield_health=0, held_guard=True, flag1=1, actual_requests=[], actual_native_and_Stamina_broken_shield_rejection=True)] or not quiet['reset_ownership_rows'][1]['full_FP_C00_unchanged'] or not quiet['reset_ownership_rows'][2]['cold_entry_prefix_exact']:
        raise ValueError('Broken-shield negative/NULL-dispatch/reentry controls required')
    return prior, author


def outer_guard(package, report=None):
    """Validate all current87 physical inputs before exposing historical84."""
    package = Path(package)
    manifest = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    ui_history = None
    if manifest.get('own_source_head_UI'):
        from scripts.subzero.head_ui_subject import historical87_view
        ui_history = historical87_view(package, report)
        manifest = ui_history['manifest']
        if report is not None:
            report = ui_history['report']
    proof = json.loads((package / PROOF_FILE).read_text(encoding='utf-8'))
    prior, author = proof_guard(proof)
    baseline = author['baseline84_files']
    names = set(baseline) | ADDED
    if len(names) != 87 or not manifest.get('own_taunt') or manifest['schema'] != SCHEMA or manifest['source_blend_sha256'] != SOURCE or set(manifest['files']) != names - {'export-manifest.json'}:
        raise ValueError('Complete actual87/new source/taunt ledger required')
    menu_history = ui_history if ui_history is not None and ui_history.get('current95_already_validated') else None
    for name, row in manifest['files'].items():
        path = package / name
        if menu_history is not None and name in ('subzero.blend', 'main.asm', 'animation_sources.json'):
            from scripts.subzero.menu_subject import historical_record
            if historical_record(menu_history, name) != row:
                raise ValueError('Explicit historical87 source/binding ledger differs: ' + name)
        elif ui_history is not None and name in ('portrait.png', 'stock_icon_0.png'):
            from scripts.subzero.head_ui_subject import historical_UI_record
            if historical_UI_record(ui_history, name) != row:
                raise ValueError('Exact historical87 UI ledger differs: ' + name)
        elif not path.is_file() or path.stat().st_size != row['bytes'] or digest(path) != row['sha256']:
            raise ValueError('Current physical taunt-managed bytes differ: ' + name)
    for name, expected in baseline.items():
        if ui_history is not None and name in ('portrait.png', 'stock_icon_0.png'):
            from scripts.subzero.head_ui_subject import historical_UI_record
            if historical_UI_record(ui_history, name)['sha256'] != expected:
                raise ValueError('Exact historical87 image baseline differs: ' + name)
        elif name not in OVERLAYS and digest(package / name) != expected:
            raise ValueError('A protected prior80 RAW input changed: ' + name)
    extras = {'own_taunt', 'taunt_authoring', 'taunt_source_proof_sha256',
        'declared_original84_changes', 'original84_preserved_except_declared_source_and_bindings'}
    if set(manifest) != set(prior) | extras or manifest['taunt_authoring'] != author or manifest['declared_original84_changes'] != sorted(OVERLAYS) or manifest['original84_preserved_except_declared_source_and_bindings'] is not True or manifest['taunt_source_proof_sha256'] != digest(package / PROOF_FILE):
        raise ValueError('Only declared taunt derivation metadata is allowed')
    changed = {'schema', 'source_blend_sha256', 'animations', 'files'}
    if any(manifest[key] != value for key, value in prior.items() if key not in changed):
        raise ValueError('Taunt rebased historical metadata')
    if menu_history is not None:
        from scripts.subzero.menu_subject import require_actual_current_source, historical_record, previous_binding_bytes
        require_actual_current_source(menu_history, package)
        historical_scene = historical_record(menu_history, 'subzero.blend')['sha256']
        previous_main = previous_binding_bytes(menu_history, 'main.asm')
        previous_bindings = json.loads(previous_binding_bytes(menu_history, 'animation_sources.json'))
    else:
        historical_scene = digest(package / 'subzero.blend')
        previous_main = (package / 'main.asm').read_bytes()
        previous_bindings = json.loads((package / 'animation_sources.json').read_text(encoding='utf-8'))
    if historical_scene != SOURCE or previous_main != main_overlay(proof['previous84_binding_reference']['main.asm'].encode('utf-8')) or (package / 'taunt_data.asm').read_bytes() != move_data():
        raise ValueError('Actual new scene/main/event source differs')
    if previous_bindings != expected_bindings(proof):
        raise ValueError('Actual new binding/unrelated metadata differs')
    if set(manifest['animations']) != set(prior['animations']) | {'TAUNT'}:
        raise ValueError('Exactly53 old plus one new native clip required')
    for slot, row in prior['animations'].items():
        if manifest['animations'][slot] != row or digest(package / 'animations' / (slot + '.bin')) != author['original53_native_clips'][slot]:
            raise ValueError('Actual prior53 clip/metadata changed: ' + slot)
    if manifest['animations']['TAUNT'] != expected_clip(author) or digest(package / 'animations/TAUNT.bin') != NATIVE:
        raise ValueError('Actual reviewed new TAUNT bytes/report differ')
    for name, row in prior['files'].items():
        if name not in OVERLAYS and manifest['files'][name] != row:
            raise ValueError('An old protected file ledger changed: ' + name)
    if report is not None:
        if set(report) - {'files', 'model'} != set(manifest) - {'files', 'model'} or set(report['files']) != names or any(report[key] != value for key, value in manifest.items() if key not in ('files', 'model')):
            raise ValueError('Current stage report differs from current87 manifest')
        if {k: v for k, v in report['model'].items() if k != 'packed_triangles'} != manifest['model']:
            raise ValueError('Actual full selected model metadata differs')
        for name, row in report['files'].items():
            if menu_history is not None and name in ('subzero.blend', 'main.asm', 'animation_sources.json'):
                from scripts.subzero.menu_subject import historical_record
                if row != historical_record(menu_history, name):
                    raise ValueError('Explicit historical87 stage source/binding ledger differs: ' + name)
            elif ui_history is not None and name in ('portrait.png', 'stock_icon_0.png', 'export-manifest.json'):
                from scripts.subzero.head_ui_subject import historical_UI_record
                if row != historical_UI_record(ui_history, name):
                    raise ValueError('Exact historical87 stage ledger differs: ' + name)
            elif row['sha256'] != digest(package / name) or row['bytes'] != (package / name).stat().st_size:
                raise ValueError('Actual stage87 RAW receipt differs: ' + name)
    return proof, prior


def prior_subject(package, report=None):
    """Historical84 metadata only, after full current physical87 validation."""
    proof, prior = outer_guard(package, report)
    result = json.loads(json.dumps(prior))
    raw = proof['previous84_manifest_text'].encode('utf-8')
    result['files']['export-manifest.json'] = dict(bytes=len(raw), sha256=BASELINE_MANIFEST)
    return result


def previous_bytes(package, name):
    """Only exact historical main/binding text; never an arbitrary RAW reader."""
    proof, unused = outer_guard(package)
    if name not in ('main.asm', 'animation_sources.json'):
        raise ValueError('No arbitrary physical-byte override is permitted')
    return proof['previous84_binding_reference'][name].encode('utf-8')


def collect(package, study):
    """Host-only reviewed PNG/GIF collection; routine guards need no Pillow."""
    from PIL import Image
    package, study = Path(package), Path(study)
    if digest(package / 'export-manifest.json') != BASELINE_MANIFEST:
        raise ValueError('First taunt proof requires exact qualified84 subject')
    base = study.parent
    paths = dict(authoring=study / 'authoring.json', audit=study / 'audit-v1/source-native-taunt-audit.json',
        native_reference=base / 'native-taunt-reference-v1.json', visual=study / 'root-full-visual-review-v1.json',
        source_front=study / 'source-front-v1/preview-manifest.json', source_side=study / 'source-side-v1/preview-manifest.json',
        source_full=study / 'source-side-full-v1/preview-manifest.json', packed_front=study / 'packed-front-v1/preview-manifest.json',
        packed_full=study / 'packed-side-full-v1/preview-manifest.json', timing=study / 'timed-review-v1/timed-taunt-preview-review.json',
        full_receipt=base / 'full-preview-source-v2-attempt-v1/receipt.json',
        native_quiet=base / 'native-quiet-union-v1.json', native_quiet_receipt=base / 'native-quiet-target-attempt-v1/receipt.json')
    proof = dict(schema='subzero-reviewed-quiet-taunt-evidence-v1', source_sha256=SOURCE,
        previous84_manifest_text=(package / 'export-manifest.json').read_bytes().decode('utf-8'),
        previous84_binding_reference={n: (package / n).read_bytes().decode('utf-8') for n in ('main.asm', 'animation_sources.json')},
        records={name: raw_record(path) for name, path in paths.items()})
    prior, author = proof_guard(proof)
    if digest(author['candidate']) != SOURCE or any(digest(package / n) != expected for n, expected in author['baseline84_files'].items()):
        raise ValueError('Exact reviewed saved source and all84 prior physical files required')
    for name in ('source_front', 'source_side', 'source_full', 'packed_front', 'packed_full'):
        if any(digest(row['image']) != row['sha256'] for row in record_json(proof, name)['records']):
            raise ValueError('A reviewed actual PNG changed: ' + name)
    for row in record_json(proof, 'timing')['outputs']:
        for path, expected in ((row['gif_path'], row['gif_sha256']), (row['raw_all_frames_sheet'], row['raw_all_frames_sheet_sha256']), (row['decoded_all_frames_sheet'], row['decoded_all_frames_sheet_sha256'])):
            if digest(path) != expected:
                raise ValueError('Actual reviewed encoded/RAW/decoded artifact changed')
        with Image.open(row['gif_path']) as image:
            durations = []
            for i in range(image.n_frames):
                image.seek(i)
                durations.append(image.info.get('duration', 0))
        if durations != row['actual_encoded_durations_ms']:
            raise ValueError('Actual decoded GIF timeline changed')
    return proof
