"""Unbound84-file air layer with accepted source/body/world evidence.

The qualified72 subject remains explicit historical metadata. Current source,
all physical protected files, every new BIN/root span and parameter ASM are
checked independently. No physical reader may be replaced by historical data.
"""
import hashlib
import json
from pathlib import Path
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import split_body
from scripts.subzero.air_moves import expected_main, expected_bindings, move_data

SCHEMA = 'subzero-full-original-air-motions-v1'
SOURCE = '28695a28097e0a8d02bbe5be484aa363102e3799e36f2fe947542566f68d8efc'
BASELINE_MANIFEST = '126d9dc957536d126b1c1fe9af403b62929c19a3fd372e9d8e5c7f694b2cc31c'
CHANGED = {'subzero.blend', 'main.asm', 'animation_sources.json', 'export-manifest.json'}
ADDED = {'air_data.asm', 'air-source.json', *(f'animations/{s}.bin' for s in SLOTS)}
RECORD_SHA256 = {
    'authoring': '1ff4cd5013a3f7b44e887e5d94ba784f7aa49c3498863e93c0d1437a760fbd3f',
    'audit': 'd0d550b3cbaa49f4720ef93ba1ca0477f926cc2a09c0e2c3e811fad4df85021d',
    'reference': '3cb8a9d5ae1558729456ee503082ebace190f8fe00e9ef50e41f20f79fb47bbf',
    'native_phase': '3113afb832f4579014858b28c5363e2bf73aa1dad913966e4367c1b8d030f152',
    'visual_review': '9c86a22b8a07aa6fd83c7c4a8fc13c3e1ef7ceeeeffb79ae43bece9e3c654a54',
    'native_load_union': '6584faeefe9bca80a7eedc00e3597683ac88f2786d8f1dce17721081de2c124c',
    'source_full': 'ad266f4c47b8334afc2d6e3750f65b717721390d6f5a1ead2e5da878d84d86e6',
    'packed_full': 'fa8eb65779ce95745226bfac4bdf66099296cbeec95f8dc9731a3e13eaffa4bf',
    'source_timing': '8043ce9cceebf9a000faa52461559a747fe76e600bcf1940f1c66146405f006f',
    'packed_timing': '23665c5d10d0d6203671923b4ba1cb31de51b4ffb6de040f183d342306aa8ce7',
    # Deliberately unavailable: root must accept these independent executions.
    'native_body': '6ba64eed8b998c832c2104e609cfb3440fa88162b52f94b75df2d8a36bcfac73',
    'native_body_receipt': 'd39c07ba57d57166fe0ea57d7f0fd7359b1ee8bf11988acb7af9a84ee4f4110d',
    'native_world': '00d45f9bce48bf98732c587aa0f3c217212e1bf3de14ad6e6aa4d41d219b546b',
    'native_world_receipt': '819294f29247516df26c1d43dfdcf77db209ca6f28c7b3b33302d5da186dafb6',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def raw_record(path):
    data = Path(path).read_bytes()
    return dict(sha256=hashlib.sha256(data).hexdigest(), text=data.decode('utf-8'))


def record_json(proof, name):
    record = proof['records'][name]
    data = record['text'].encode('utf-8')
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('Embedded air evidence raw identity changed: ' + name)
    return json.loads(record['text'])


def proof_guard(proof):
    if any(value is None for value in RECORD_SHA256.values()):
        raise ValueError('Air native body/world evidence has not been accepted and pinned')
    if proof['schema'] != 'subzero-reviewed-air-evidence-v1' or proof['source_sha256'] != SOURCE:
        raise ValueError('Exact reviewed saved air source required')
    if set(proof['records']) != set(RECORD_SHA256):
        raise ValueError('Complete source/visual/independent-native record family required')
    for name, expected in RECORD_SHA256.items():
        if proof['records'][name]['sha256'] != expected:
            raise ValueError('Reviewed evidence cannot be rewritten: ' + name)
        record_json(proof, name)
    author = record_json(proof, 'authoring')
    audit = record_json(proof, 'audit')
    reference = record_json(proof, 'reference')
    raw = proof['previous72_manifest_text'].encode('utf-8')
    if hashlib.sha256(raw).hexdigest() != BASELINE_MANIFEST:
        raise ValueError('Previous72 raw subject is not the qualified112639 manifest')
    prior = json.loads(raw)
    baseline = author['baseline72_files']
    if len(baseline) != 72 or len(prior['files']) != 71 or len(prior['animations']) != 43 or not prior['own_motions']:
        raise ValueError('Complete qualified72/43 subject required')
    if baseline['export-manifest.json'] != BASELINE_MANIFEST or author['candidate_sha256'] != SOURCE or not author['saved_readback_passed'] or not author['all43_original_actions_and43_original_clips_and72_files_exact']:
        raise ValueError('Saved/readback old43/source/72 preservation differs')
    for name, row in prior['files'].items():
        if row['sha256'] != baseline[name]:
            raise ValueError('Previous native/source inventory differs: ' + name)
    for name in ('main.asm', 'animation_sources.json'):
        if hashlib.sha256(proof['previous_binding_reference'][name].encode('utf-8')).hexdigest() != baseline[name]:
            raise ValueError('Exact previous binding bytes required: ' + name)
    if set(author['original_native_clips']) != set(prior['animations']) or set(author['actions']) != set(SLOTS) or set(proof['strict_body_hex']) != set(SLOTS):
        raise ValueError('Preserve43 old plus exactly ten new native/body clips')
    for slot, expected in author['original_native_clips'].items():
        if prior['files'][f'animations/{slot}.bin']['sha256'] != expected:
            raise ValueError('Old clip proof identity differs: ' + slot)
    if not audit['pass_all'] or audit['source_sha256'] != SOURCE or audit['actual_native_faces'] != 741 or audit['quarter_pose_count'] != 958 or audit['hurtbox_rows'] != 10538 or len(audit['actual_skin_and_composed_mesh_joins']) != 22 or audit['violations']:
        raise ValueError('Complete strict958/10538/22 actual source/native proof required')
    for name, bound in (
        ('maximum_source_native_vertex_default_native', 2),
        ('maximum_actual_evaluated_source_to_native_vertex_default_native', 2),
        ('maximum_actual_source_skin_to_rigid_FK_native', .002),
        ('maximum_fixed_link_error_native', .1251),
        ('maximum_model_root_horizontal_carry_native', .25),
        ('maximum_ground_support_sole_delta_native', 2),
        ('maximum_actual_evaluated_source_ground_support_sole_native', 2)):
        if audit[name] > bound:
            raise ValueError('Unchanged air proof bound failed: ' + name)
    if min(audit['minimum_ground_body_floor_delta_native'], audit['minimum_ground_boot_floor_delta_native']) < -2 or audit['maximum_quarter_leg_angle_radians'] >= .5:
        raise ValueError('Unchanged floor/continuity bounds failed')
    for row in audit['hurtbox_coverage']:
        if not row['within_unchanged_inherited_envelope'] or row['actual_source_packed_local_point_delta_native'] > row['derived_source_packed_local_operator_bound_native'] + 1e-6:
            raise ValueError('Preserved inherited regional exposure bound failed')
    phase = record_json(proof, 'native_phase')
    union = record_json(proof, 'native_load_union')
    if not phase['pass_all'] or len(phase['root_rows']) != 212 or len(phase['phase_rows']) != 32 or not union['pass_all'] or union['actual_load_rows'] != 22:
        raise ValueError('Complete actual phase and22-route load union required')
    body = record_json(proof, 'native_body')
    world = record_json(proof, 'native_world')
    for name, result in (('native_body', body), ('native_world', world)):
        receipt = record_json(proof, name + '_receipt')
        if not result['pass_all'] or result['source_sha256'] != SOURCE or not receipt['pass_all'] or receipt['result_sha256'] != proof['records'][name]['sha256'] or not receipt['canonical72_RAW_unchanged']:
            raise ValueError('Independent body/world execution required: ' + name)
    expected = {(s, tick) for s, row in author['motion_tuning'].items() for tick in range(row['duration_ticks'] + 1)}
    if len(body['body_rows']) != 247 or {(r['slot'], r['resource_tick']) for r in body['body_rows']} != expected or body['load_rows'] or world['load_rows'] or len(world['ejection_rows']) != 8:
        raise ValueError('Do not count initial/root-only witnesses as full247 body/world proof')
    if not record_json(proof, 'visual_review')['source_and_packed_visuals_accepted']:
        raise ValueError('Actual source and packed visual review required')
    for mode in ('source', 'packed'):
        full = record_json(proof, mode + '_full')
        timed = record_json(proof, mode + '_timing')
        if not full['pass_all'] or full['source_sha256'] != SOURCE or len(full['records']) != 247 or not timed['raw_pngs_and_manifests_unchanged'] or timed['source_sha256'] != SOURCE or len(timed['outputs']) != 11:
            raise ValueError('Complete reviewed247 RAW and11 timed movies required')
        resources = [r for r in timed['outputs'] if r['variant'] == 'resource']
        cycles = [r for r in timed['outputs'] if r['variant'] != 'resource']
        if {r['slot'] for r in resources} != set(SLOTS) or len(resources) != 10 or len(cycles) != 1 or cycles[0]['slot'] != 'FALL_AERIAL' or cycles[0]['cycles'] != 8:
            raise ValueError('Exact ten resource movies and one8-cycle FallAerial study required')
        for row in timed['outputs']:
            slot = row['slot'];tuning = author['motion_tuning'][slot]
            rate = .5 if slot == 'LANDING_HEAVY' else 1.
            total = tuning['duration_ticks'] * row['cycles'] if tuning['loop'] else tuning['duration_ticks'] / rate + 1
            if row['mode'] != mode or row['native_rate'] != rate or row['total_game_ticks'] != total or row['finite_terminal_GAME_ticks'] != (0 if tuning['loop'] else 1) or row['raw_manifest_sha256'] != proof['records'][mode + '_full']['sha256'] or row['native_clip_sha256'] != author['actions'][slot]['sha256'] or row['source_geometry_audit_sha256'] != RECORD_SHA256['audit'] or row['native_phase_sha256'] != RECORD_SHA256['native_phase']:
                raise ValueError('Native rate/tail/terminal or exact source/native movie identity differs')
            if not row['indexed_palette_timeline_exact_after_decoding'] or not row['no_raw_png_to_GIF_pixel_equivalence_claim']:
                raise ValueError('Retain honest indexed timing and raw/raster distinction')
    return prior, author, reference


def expected_clip(author, slot):
    row = author['actions'][slot]
    return dict(action=row['action'], report=row['report'], markers=[[n, t] for n, t in row['markers'].items()])


def outer_guard(package, report=None):
    """Validate current physical84 files before exposing any historical subject."""
    package = Path(package)
    manifest = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('own_taunt'):
        from scripts.subzero.taunt_stage import outer_guard as taunt_guard
        taunt_guard(package, report)
        # Current87 physical bytes are validated first. Only the exact protected
        # embedded air proof supplies the historical72 metadata below.
        proof = json.loads((package / 'air-source.json').read_text(encoding='utf-8'))
        prior, author, reference = proof_guard(proof)
        return proof, prior
    proof = json.loads((package / 'air-source.json').read_text(encoding='utf-8'))
    prior, author, reference = proof_guard(proof)
    baseline = author['baseline72_files']
    names = set(baseline) | ADDED
    if not manifest.get('own_air_motions') or manifest['schema'] != SCHEMA or manifest['source_blend_sha256'] != SOURCE or len(names) != 84 or set(manifest['files']) != names - {'export-manifest.json'}:
        raise ValueError('Complete exact84-file air ledger required')
    for name, row in manifest['files'].items():
        path = package / name
        if not path.is_file() or path.stat().st_size != row['bytes'] or digest(path) != row['sha256']:
            raise ValueError('Current physical matched air file differs: ' + name)
    for name, expected in baseline.items():
        if name not in CHANGED and digest(package / name) != expected:
            raise ValueError('Protected prior68 RAW input differs: ' + name)
    if digest(package / 'subzero.blend') != SOURCE or manifest['air_authoring'] != author:
        raise ValueError('Current actual saved source/author identity differs')
    extra_keys = {'own_air_motions', 'air_authoring', 'air_source_proof_sha256',
                  'declared_original72_changes', 'original72_preserved_except_declared_source_and_bindings'}
    if set(manifest) != set(prior) | extra_keys or manifest['declared_original72_changes'] != sorted(CHANGED) or manifest['original72_preserved_except_declared_source_and_bindings'] is not True or digest(package / 'air-source.json') != manifest['air_source_proof_sha256']:
        raise ValueError('Only the declared air metadata and exact embedded proof are allowed')
    changed_keys = {'schema', 'source_blend_sha256', 'animations', 'files'}
    if any(manifest[key] != value for key, value in prior.items() if key not in changed_keys):
        raise ValueError('Air layer rebased historical metadata')
    if set(manifest['animations']) != set(prior['animations']) | set(SLOTS):
        raise ValueError('Exactly43 preserved plus ten new animations required')
    for slot, row in prior['animations'].items():
        if manifest['animations'][slot] != row or digest(package / 'animations' / (slot + '.bin')) != author['original_native_clips'][slot]:
            raise ValueError('Actual old native clip/metadata changed: ' + slot)
    for slot in SLOTS:
        body = bytes.fromhex(proof['strict_body_hex'][slot])
        binary = (package / 'animations' / (slot + '.bin')).read_bytes()
        row = author['actions'][slot]
        if hashlib.sha256(body).hexdigest() != row['body_sha256'] or hashlib.sha256(binary).hexdigest() != row['sha256'] or manifest['animations'][slot] != expected_clip(author, slot):
            raise ValueError('Actual current reviewed air channels changed: ' + slot)
        split_body(slot, binary, body, reference)
    ref = proof['previous_binding_reference']
    if (package / 'main.asm').read_text(encoding='utf-8') != expected_main(ref) or json.loads((package / 'animation_sources.json').read_text(encoding='utf-8')) != expected_bindings(ref, author):
        raise ValueError('Actual current main/bindings overlay differs')
    clips = {slot: manifest['animations'][slot] for slot in SLOTS}
    if (package / 'air_data.asm').read_bytes() != move_data(clips, author, reference):
        raise ValueError('Exact current native flags/commands/parameter source differs')
    if report is not None:
        if set(report) - {'files', 'model'} != set(manifest) - {'files', 'model'} or set(report['files']) != names or any(key not in ('files', 'model') and report[key] != value for key, value in manifest.items()):
            raise ValueError('Stage report/current installed metadata differs')
        if {k: v for k, v in report['model'].items() if k != 'packed_triangles'} != manifest['model']:
            raise ValueError('Actual selected model stage metadata differs')
        for name, row in report['files'].items():
            if row['sha256'] != digest(package / name) or row['bytes'] != (package / name).stat().st_size:
                raise ValueError('Stage physical file receipt differs: ' + name)
    return proof, prior


def prior_subject(package, report=None):
    """Exact prior72 metadata ONLY, after current84 physical validation.

    This never supplies old source bytes/digests as the current saved scene.
    """
    proof, prior = outer_guard(package, report)
    result = json.loads(json.dumps(prior))
    raw = proof['previous72_manifest_text'].encode('utf-8')
    result['files']['export-manifest.json'] = dict(bytes=len(raw), sha256=BASELINE_MANIFEST)
    return result


def collect(package, study):
    """Host-only first-stage proof collection; no Pillow or Blender imports.

    Routine installed exports consume only embedded canonical records. This
    collector must be run by the coordinator after body/world acceptance.
    """
    if any(value is None for value in RECORD_SHA256.values()):
        raise ValueError('Wait for accepted independent body/world execution pins')
    package, study = Path(package), Path(study)
    if digest(package / 'export-manifest.json') != BASELINE_MANIFEST:
        raise ValueError('First air collection may not rebase a changed canonical72')
    base = study.parent
    paths = dict(authoring=study / 'authoring.json',
                 audit=study / 'audit-v1/source-native-air-audit.json',
                 reference=base / 'reference-v1/reference.json',
                 native_phase=base / 'native-phase-v1.json',
                 visual_review=study / 'root-air-visual-review-v1.json',
                 native_load_union=base / 'native-load-union-v1.json',
                 native_body=study / 'prospective-native-body-v1.json',
                 native_body_receipt=base / 'native-body-attempt-v1/receipt.json',
                 native_world=study / 'prospective-native-flight-v1.json',
                 native_world_receipt=base / 'native-flight-attempt-v1/receipt.json',
                 source_full=study / 'source-full-side-v1/preview-manifest.json',
                 packed_full=study / 'packed-side-full-v1/preview-manifest.json',
                 source_timing=study / 'timed-review-source-v1/timed-preview-review.json',
                 packed_timing=study / 'timed-review-packed-v1/timed-preview-review.json')
    proof = dict(schema='subzero-reviewed-air-evidence-v1', source_sha256=SOURCE,
                 previous72_manifest_text=(package / 'export-manifest.json').read_bytes().decode('utf-8'),
                 previous_binding_reference={n: (package / n).read_bytes().decode('utf-8') for n in ('main.asm', 'animation_sources.json')},
                 strict_body_hex={s: (study / 'body-animations' / (s + '.bin')).read_bytes().hex() for s in SLOTS},
                 records={n: raw_record(p) for n, p in paths.items()})
    prior, author, reference = proof_guard(proof)
    if digest(author['candidate']) != SOURCE or any(digest(package / n) != h for n, h in author['baseline72_files'].items()):
        raise ValueError('Reviewed source and all original72 RAW files must remain exact')
    for mode in ('source', 'packed'):
        for row in record_json(proof, mode + '_full')['records']:
            if digest(row['image']) != row['sha256']:
                raise ValueError('Actual reviewed RAW pose changed')
        for row in record_json(proof, mode + '_timing')['outputs']:
            for path, pin in ((row['gif_path'], row['gif_sha256']), (row['raw_all_frames_sheet'], row['raw_all_frames_sheet_sha256']), (row['decoded_all_frames_sheet'], row['decoded_all_frames_sheet_sha256'])):
                if digest(path) != pin:
                    raise ValueError('Actual reviewed encoded/RAW/decoded artifact changed')
            if any(digest(f['raw_image']) != f['raw_sha256'] for f in row['frames']):
                raise ValueError('Timed actual raw frame changed')
    return proof
