"""Strict64file dash overlay; original62file source/runtime remains pinned."""
import hashlib
import json
from pathlib import Path
from scripts.subzero.dash_data import content_digest, native_clip
from scripts.subzero.dash_moves import expected_main, expected_bindings, move_data

CHANGED = {'subzero.blend', 'animation_sources.json', 'main.asm', 'export-manifest.json'}
ADDED = {'animations/DASH_ATTACK.bin', 'dash_data.asm'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def binding_reference(package, author):
    current = json.loads((package/'export-manifest.json').read_text())
    if current.get('own_dash'):
        reference = current['dash_binding_reference']
    else:
        reference = {n: (package/n).read_bytes().decode('utf-8') for n in ('main.asm', 'animation_sources.json')}
    if set(reference) != {'main.asm', 'animation_sources.json'}:
        raise ValueError('Complete original dash binding reference required')
    for name, text in reference.items():
        if content_digest(name, text.encode()) != author['baseline62_content_sha256'][name]:
            raise ValueError('Original35clip source binding reference changed')
    return reference


def finalize(stage, package, author, body, native, clip, geometry):
    report = json.loads((stage/'report.json').read_text())
    baseline = author['baseline62_content_sha256']
    if len(baseline) != 62 or len(author['original_native_clips']) != 35:
        raise ValueError('Full62file/35clip baseline required')
    reference = binding_reference(package, author)
    for name, expected in baseline.items():
        if name in CHANGED:
            continue
        if content_digest(name, (package/name).read_bytes()) != expected or content_digest(name, (stage/name).read_bytes()) != expected:
            raise ValueError('Protected original source/runtime differs: '+name)
    (stage/'animations/DASH_ATTACK.bin').write_bytes(native)
    (stage/'dash_data.asm').write_bytes(move_data(clip, geometry, author['native_reference']))
    (stage/'main.asm').write_text(expected_main(reference))
    (stage/'animation_sources.json').write_text(json.dumps(expected_bindings(reference), indent=2)+'\n')
    report.update(schema='subzero-full-original-native-dash-v1', own_dash=True, dash_authoring=author,
                  dash_geometry=geometry, dash_binding_reference=reference, dash_body_animation_hex=body.hex(),
                  declared_original62_changes=sorted(CHANGED), original62_preserved_except_declared_source_and_bindings=True)
    report['animations']['DASH_ATTACK'] = clip
    names = set(baseline)|ADDED
    if len(names) != 64:
        raise ValueError('Complete64file matched dash inventory differs')
    manifest = {k: v for k, v in report.items() if k != 'files'}
    manifest['model'] = {k: v for k, v in report['model'].items() if k != 'packed_triangles'}
    manifest['files'] = {name: dict(bytes=(stage/name).stat().st_size, sha256=digest(stage/name))
                         for name in sorted(names) if name != 'export-manifest.json'}
    (stage/'export-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    report['files'] = {name: dict(bytes=(stage/name).stat().st_size, sha256=digest(stage/name)) for name in sorted(names)}
    (stage/'report.json').write_text(json.dumps(report, indent=2)+'\n')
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
    author = report['dash_authoring']; baseline = author['baseline62_content_sha256']
    if len(baseline) != 62 or len(author['original_native_clips']) != 35 or len(report['animations']) != (54 if report.get('own_taunt') else 53 if air_proof is not None else 43 if report.get('own_motions') else 36):
        raise ValueError('Complete original62/35clip dash ledger differs')
    reference = report['dash_binding_reference']
    for name, expected in baseline.items():
        if ui_history is not None and name in ('portrait.png', 'stock_icon_0.png'):
            from scripts.subzero.head_ui_subject import historical_UI_record
            if historical_UI_record(ui_history, name)['sha256'] != expected:
                raise ValueError('Exact historical87 UI baseline differs: ' + name)
        elif name not in CHANGED and content_digest(name, (stage/name).read_bytes()) != expected:
            raise ValueError('Protected original source/runtime differs: '+name)
    for name, text in reference.items():
        if content_digest(name, text.encode()) != baseline[name]:
            raise ValueError('Original source binding reference changed')
    main,sources=expected_main(reference),expected_bindings(reference)
    if report.get('own_motions'):
        from scripts.subzero.motion_moves import expected_main as full_main,expected_bindings as full_bindings
        main=full_main(report['motion_binding_reference']);sources=full_bindings(report['motion_binding_reference'],report['motion_authoring'])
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
        raise ValueError('Unexpected dash source binding overlay')
    for slot, expected in author['original_native_clips'].items():
        if digest(stage/'animations'/(slot+'.bin')) != expected:
            raise ValueError('Original35 native clips changed: '+slot)
    body = bytes.fromhex(report['dash_body_animation_hex']); native = (stage/'animations/DASH_ATTACK.bin').read_bytes()
    if native_clip(body, bytes.fromhex(author['original_root_script_hex']), author['native_reference']) != native:
        raise ValueError('Exact original root/new body correspondence differs')
    if hashlib.sha256(body).hexdigest() != author['actions']['DASH_ATTACK']['body_sha256'] or digest(stage/'animations/DASH_ATTACK.bin') != author['actions']['DASH_ATTACK']['sha256']:
        raise ValueError('Saved new source/native payload differs')
    geometry = report['dash_geometry']
    if geometry['actual_native_faces'] != 741 or geometry['maximum_contact_outside_native'] > 0 or geometry['maximum_support_sole_delta_native'] > 2 or geometry['minimum_body_floor_delta_native'] < -2 or geometry['maximum_direct_source_native_vertex_delta_native'] > 2:
        raise ValueError('Strict actual dash geometry/source proof failed')
    if geometry['maximum_body_pelvis_forward_change_native'] > .25 or geometry['maximum_rest_join_rotation'] > .004 or geometry['maximum_rest_join_translation'] > .25:
        raise ValueError('Dash body carrier/finite stance join differs')
    expected = move_data(report['animations']['DASH_ATTACK'], geometry, author['native_reference'])
    if content_digest('dash_data.asm', (stage/'dash_data.asm').read_bytes()) != content_digest('dash_data.asm', expected):
        raise ValueError('Generated finite dash events/binding differs')
    names=set(baseline)|ADDED
    if report.get('own_motions'):
        from scripts.subzero.motion_stage import ADDED as MOTION_ADDED
        names|=MOTION_ADDED
    if air_proof is not None:
        from scripts.subzero.air_stage import ADDED as AIR_ADDED
        names |= AIR_ADDED
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import ADDED as TAUNT_ADDED
        names |= TAUNT_ADDED
    if set(report['files']) != names:
        raise ValueError('Incomplete64file dash ledger')
    manifest = ui_history['manifest'] if ui_history is not None else json.loads((stage/'export-manifest.json').read_text())
    if {k: v for k, v in report.items() if k not in ('model', 'files')} != {k: v for k, v in manifest.items() if k not in ('model', 'files')}:
        raise ValueError('Dash installed metadata/report differ')
    if {n: r for n, r in report['files'].items() if n != 'export-manifest.json'} != manifest['files']:
        raise ValueError('Dash report/manifest file ledger differs')
    if {k: v for k, v in report['model'].items() if k != 'packed_triangles'} != manifest['model']:
        raise ValueError('Dash actual body report differs')
