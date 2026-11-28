"""Strict72-file motion overlay on the fully preserved64-file Sub-Zero set."""
import hashlib
import json
from pathlib import Path
from scripts.subzero.dash_data import content_digest
from scripts.subzero.motion_data import SLOTS
from scripts.subzero.motion_moves import expected_main, expected_bindings, move_data

CHANGED = {'subzero.blend', 'animation_sources.json', 'main.asm', 'export-manifest.json'}
ADDED = {'motions_data.asm', *('animations/' + slot + '.bin' for slot in SLOTS)}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def reference(package, author):
    current = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    result = current['motion_binding_reference'] if current.get('own_motions') else {
        name: (package / name).read_bytes().decode('utf-8') for name in ('main.asm', 'animation_sources.json')}
    if set(result) != {'main.asm', 'animation_sources.json'}:
        raise ValueError('Retain both exact qualified64-file source bindings')
    for name, text in result.items():
        if content_digest(name, text.encode('utf-8')) != author['baseline64_content_sha256'][name]:
            raise ValueError('Qualified motion binding reference changed: ' + name)
    return result


def proof_guard(author, proof):
    if not proof.get('pass_all') or proof['source_sha256'] != author['candidate_sha256']:
        raise ValueError('Require this exact saved-source full motion audit')
    if proof['model_sha256'] != author['model_sha256'] or proof['actual_native_faces'] != 741:
        raise ValueError('Keep actual selected blue MK4 body/pixels')
    if len(proof['integer_samples']) != 342 or len(proof['quarter_samples']) != 1347 or len(proof['hurtbox_coverage']) != 3762 or len(proof['joins']) != 7:
        raise ValueError('Complete source/native/quarter/regional/join proof required')
    if {r['slot'] for r in proof['joins']} != set(SLOTS) or len(proof['native_fractional_dash_run_joins']) != 5:
        raise ValueError('All exact loops/Idle joins and fractional Dash hold required')
    if not proof['source_old36_actions_exact'] or not proof['owned_idle_byte_exact']:
        raise ValueError('Old36 source/native Actions must stay exact')
    for key, maximum in (
        ('maximum_direct_source_native_vertex_default', 2),
        ('maximum_actual_evaluated_source_packed_vertex_default', 2),
        ('maximum_actual_source_rigid_skin_error_native', .002),
        ('maximum_fixed_link_error_native', .1251),
        ('maximum_support_sole_error_native', 2),
        ('maximum_body_horizontal_carry_native', .25),
        ('maximum_pelvis_horizontal_carry_native', .25)):
        if proof[key] > maximum:
            raise ValueError('Unchanged actual motion geometry limit failed: ' + key)
    if min(proof['minimum_body_floor_delta_native'], proof['minimum_boot_floor_delta_native']) < -2 or proof['maximum_quarter_leg_angle_radians'] >= .5:
        raise ValueError('Unchanged whole-body floor/quarter continuity limit failed')
    if not proof['inherited_exposure_not_full_skin_coverage'] or not proof['all_quarter_frames']:
        raise ValueError('Preserve honest inherited hurt exposure and complete fractional coverage')
    for row in proof['hurtbox_coverage']:
        maximum = row['inherited_maximum_outside_native']
        bound = row['derived_source_packed_local_operator_bound_native']
        if row['actual_source_packed_local_point_delta_native'] > bound + 1e-6:
            raise ValueError('Actual regional point delta exceeds derived operator bound')
        if row['new_source_outside_native'] > maximum + 1e-6 or row['new_packed_outside_native'] > maximum + bound + 1e-6:
            raise ValueError('Acting extends the preserved inherited regional exposure envelope')


def finalize(stage, package, author, clips, proof, audit_raw_sha256):
    report = json.loads((stage / 'report.json').read_text(encoding='utf-8'))
    baseline = author['baseline64_content_sha256']
    if len(baseline) != 64 or len(author['original_native_clips']) != 36 or len(report['animations']) != 36:
        raise ValueError('Start from the complete64-file/36-clip qualified export')
    if set(report['files']) != set(baseline) or set(clips) != set(SLOTS):
        raise ValueError('Unexpected baseline or incomplete new motion family')
    proof_guard(author, proof)
    original = reference(package, author)
    for name, expected in baseline.items():
        if name in CHANGED:
            continue
        if content_digest(name, (package / name).read_bytes()) != expected or content_digest(name, (stage / name).read_bytes()) != expected:
            raise ValueError('Protected original source/runtime changed: ' + name)
    for slot, row in clips.items():
        if digest(stage / 'animations' / (slot + '.bin')) != author['actions'][slot]['sha256']:
            raise ValueError('Reviewed saved-source motion bytes changed: ' + slot)
    (stage / 'motions_data.asm').write_bytes(move_data(clips, author))
    (stage / 'main.asm').write_text(expected_main(original), encoding='utf-8', newline='\n')
    (stage / 'animation_sources.json').write_text(json.dumps(expected_bindings(original, author), indent=2) + '\n', encoding='utf-8', newline='\n')
    report.update(schema='subzero-full-original-ground-motions-v1', own_motions=True,
                  motion_authoring=author, motion_geometry=proof, motion_binding_reference=original,
                  motion_audit_raw_sha256=audit_raw_sha256,
                  declared_original64_changes=sorted(CHANGED),
                  original64_preserved_except_declared_source_and_bindings=True)
    report['animations'].update(clips)
    report = json.loads(json.dumps(report))  # Persisted tuple/list representation is authoritative.
    names = set(baseline) | ADDED
    if len(names) != 72:
        raise ValueError('The complete72-file matched motion inventory differs')
    compact = {k: v for k, v in report.items() if k != 'files'}
    compact['model'] = {k: v for k, v in report['model'].items() if k != 'packed_triangles'}
    compact['files'] = {name: dict(bytes=(stage / name).stat().st_size, sha256=digest(stage / name))
                        for name in sorted(names) if name != 'export-manifest.json'}
    (stage / 'export-manifest.json').write_text(json.dumps(compact, indent=2) + '\n', encoding='utf-8', newline='\n')
    report['files'] = {name: dict(bytes=(stage / name).stat().st_size, sha256=digest(stage / name)) for name in sorted(names)}
    (stage / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    guard(stage, report)
    return report


def guard(stage, report):
    ui_history = None
    if report.get('own_source_head_UI'):
        from scripts.subzero.head_ui_subject import historical87_view
        ui_history = historical87_view(stage, report)
        report = ui_history['report']

    air_proof = None
    if report.get('own_air_motions'):
        from scripts.subzero.air_stage import outer_guard
        air_proof, prior72 = outer_guard(stage, None if ui_history is not None else report)
    author = report['motion_authoring']
    baseline = author['baseline64_content_sha256']
    if len(baseline) != 64 or len(author['original_native_clips']) != 36 or len(report['animations']) != (54 if report.get('own_taunt') else 53 if air_proof is not None else 43):
        raise ValueError('Complete original64/36 and matched43-clip ledger required')
    expected_inventory = set(baseline) | ADDED
    if air_proof is not None:
        from scripts.subzero.air_stage import ADDED as AIR_ADDED
        expected_inventory |= AIR_ADDED
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import ADDED as TAUNT_ADDED
        expected_inventory |= TAUNT_ADDED
    if set(report['files']) != expected_inventory or len(report['files']) != (87 if report.get('own_taunt') else 84 if air_proof is not None else 72):
        raise ValueError('Exactly eight additions; no undeclared output/removal')
    if set(report['declared_original64_changes']) != CHANGED:
        raise ValueError('Only the four declared source/binding/metadata overlays are allowed')
    for name, expected in baseline.items():
        if ui_history is not None and name in ('portrait.png', 'stock_icon_0.png'):
            from scripts.subzero.head_ui_subject import historical_UI_record
            if historical_UI_record(ui_history, name)['sha256'] != expected:
                raise ValueError('Exact historical87 UI baseline differs: ' + name)
        elif name not in CHANGED and content_digest(name, (stage / name).read_bytes()) != expected:
            raise ValueError('Protected original source/runtime changed: ' + name)
    current_source = report['taunt_authoring']['candidate_sha256'] if report.get('own_taunt') else report['air_authoring']['candidate_sha256'] if air_proof is not None else author['candidate_sha256']
    if ui_history is not None and ui_history.get('current95_already_validated'):
        from scripts.subzero.menu_subject import require_actual_current_source, historical_record
        require_actual_current_source(ui_history, stage)
        previous_source = historical_record(ui_history, 'subzero.blend')['sha256']
    else:
        previous_source = digest(stage / 'subzero.blend')
    if previous_source != current_source or digest(stage / 'character.bin') != author['model_sha256']:
        raise ValueError('Matched actual saved source/model differs')
    original = report['motion_binding_reference']
    if set(original) != {'main.asm', 'animation_sources.json'}:
        raise ValueError('Full qualified64 source binding reference required')
    for name, text in original.items():
        if content_digest(name, text.encode('utf-8')) != baseline[name]:
            raise ValueError('Original64 binding reference changed: ' + name)
    main, sources = expected_main(original), expected_bindings(original, author)
    if air_proof is not None:
        from scripts.subzero.air_moves import expected_main as air_main, expected_bindings as air_bindings
        main = air_main(air_proof['previous_binding_reference'])
        sources = air_bindings(air_proof['previous_binding_reference'], report['air_authoring'])
    actual_main = (stage / 'main.asm').read_text(encoding='utf-8')
    actual_sources = json.loads((stage / 'animation_sources.json').read_text(encoding='utf-8'))
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import previous_bytes
        actual_main = previous_bytes(stage, 'main.asm').decode('utf-8')
        actual_sources = json.loads(previous_bytes(stage, 'animation_sources.json'))
    if actual_main != main or actual_sources != sources:
        raise ValueError('Unexpected seven-motion native source-binding overlay')
    for slot, expected in author['original_native_clips'].items():
        if digest(stage / 'animations' / (slot + '.bin')) != expected:
            raise ValueError('Original36 native clips changed: ' + slot)
    for slot in SLOTS:
        if digest(stage / 'animations' / (slot + '.bin')) != author['actions'][slot]['sha256']:
            raise ValueError('Reviewed motion bytes changed: ' + slot)
    clips = {slot: report['animations'][slot] for slot in SLOTS}
    if (stage / 'motions_data.asm').read_bytes() != move_data(clips, author):
        raise ValueError('Exact parameter-only flags/commands/bindings differ')
    proof_guard(author, report['motion_geometry'])
    installed = ui_history['manifest'] if ui_history is not None else json.loads((stage / 'export-manifest.json').read_text(encoding='utf-8'))
    if {k: v for k, v in report.items() if k not in ('model', 'files')} != {k: v for k, v in installed.items() if k not in ('model', 'files')}:
        raise ValueError('Installed motion metadata/report differ')
    if {n: r for n, r in report['files'].items() if n != 'export-manifest.json'} != installed['files']:
        raise ValueError('Motion report/installed file ledger differs')
    if {k: v for k, v in report['model'].items() if k != 'packed_triangles'} != installed['model']:
        raise ValueError('Actual selected model report differs')
