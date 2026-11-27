"""UNBOUND Blender-only exact84-file export of the accepted air source.

Called by the existing exporter after explicit reviewed-proof selection. Native
body/world acceptance pins in air_stage remain closed until coordinator review.
"""
import hashlib
import json
from pathlib import Path
import shutil
import bpy
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import native_clip, split_body
from scripts.subzero.air_moves import expected_main, expected_bindings, move_data
from scripts.subzero.air_stage import (SCHEMA, SOURCE, BASELINE_MANIFEST,
    CHANGED, ADDED, digest, proof_guard, outer_guard, expected_clip)
from scripts.subzero.source_contract import snapshot, compare


def select_proof(package, source, supplied):
    current = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_air_motions'):
        proof, prior = outer_guard(package)
        if supplied is not None:
            raise ValueError('Installed air exports use canonical embedded proof only')
    else:
        if supplied is None or digest(package / 'export-manifest.json') != BASELINE_MANIFEST:
            raise ValueError('First air stage requires explicit reviewed evidence and exact qualified72')
        proof = json.loads(Path(supplied).read_text(encoding='utf-8'))
    prior, author, reference = proof_guard(proof)
    if digest(source) != SOURCE:
        raise ValueError('Only exact reviewed saved28695 source may be exported')
    for name, expected in author['baseline72_files'].items():
        if name not in CHANGED and digest(package / name) != expected:
            raise ValueError('Protected old input differs before export: ' + name)
    if not current.get('own_air_motions') and any(digest(package / n) != h for n, h in author['baseline72_files'].items()):
        raise ValueError('First air export cannot rebase a canonical72 mutation')
    return proof, prior, author, reference


def export(package, donor_dir, output, profile, rig, supplied):
    package, donor_dir, output = Path(package), Path(donor_dir), Path(output)
    source = Path(bpy.data.filepath)
    proof, prior, author, reference = select_proof(package, source, supplied)
    scene = bpy.context.scene
    original = json.loads(scene['subzero_air_original_source_contract'])
    if hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest() != author['original_source_contract_sha256'] or len(original['actions']) != 43:
        raise ValueError('Exact43-Action original source contract required')
    differences = compare(original, snapshot())
    if differences:
        raise ValueError('Air export changed old source/art/rig/unused IDs: ' + json.dumps(differences[:3]))
    saved = json.loads(scene['subzero_air_authoring'])
    identity = {'candidate', 'candidate_sha256', 'saved_readback_passed', 'all43_original_actions_and43_original_clips_and72_files_exact'}
    if {k: v for k, v in saved.items() if k not in identity} != {k: v for k, v in author.items() if k not in identity}:
        raise ValueError('Saved source author report differs from reviewed report')
    if len(bpy.data.actions) != 53 or any([[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] != rows for n, rows in author['original43_pose_markers'].items()):
        raise ValueError('Exactly53 Actions and every old marker must remain exact')
    main, model, model_report = export_model(profile, rig,
        (donor_dir / 'main.bin').read_bytes(), (donor_dir / 'character.bin').read_bytes())
    main, requests, residency = append_bullet_dependency(profile, main)
    for name, data in (('main.bin', main), ('character.bin', model), ('main_reqlist.txt', requests)):
        if data != (package / name).read_bytes() or hashlib.sha256(data).hexdigest() != author['baseline72_files'][name]:
            raise ValueError('Actual selected native model/library bytes differ: ' + name)
    # Preserve the complete persisted JSON representation for both the compact
    # comparison and the final inline stage guard (integer joint keys -> strings).
    model_report = json.loads(json.dumps(model_report))
    compact_model = {k: v for k, v in model_report.items() if k != 'packed_triangles'}
    if compact_model != prior['model']:
        raise ValueError('Actual source-to-native model metadata changed')
    old_bindings = json.loads(proof['previous_binding_reference']['animation_sources.json'])
    binaries = {}
    for slot, expected in author['original_native_clips'].items():
        row = old_bindings[slot]
        body, detail = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            from scripts.subzero.dash_data import native_clip as dash_clip
            dash = prior['dash_authoring']
            data = dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        else:
            data = body
        if hashlib.sha256(data).hexdigest() != expected or data != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Actual old43 saved-source reexport differs: ' + slot)
        binaries[slot] = data
    clips = {}
    for slot in SLOTS:
        row = author['motion_tuning'][slot]
        action = bpy.data.actions[row['action_name']]
        body, detail = export_action(profile, rig, action, loop=row['loop'])
        data = native_clip(slot, body, reference)
        split_body(slot, data, body, reference)
        expected = author['actions'][slot]
        actual = dict(action=action.name, report=detail, markers=[[m.name, m.frame] for m in action.pose_markers])
        if body.hex() != proof['strict_body_hex'][slot] or hashlib.sha256(data).hexdigest() != expected['sha256'] or actual != expected_clip(author, slot):
            raise ValueError('Exact reviewed current source/native air channels differ: ' + slot)
        binaries[slot] = data
        clips[slot] = actual
    if output.exists():
        raise FileExistsError('First air output must be fresh; preserve all failed stages')
    output.mkdir(parents=True)
    for name in author['baseline72_files']:
        if name in CHANGED:
            continue
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(package / name, destination)
    (output / 'subzero.blend').write_bytes(source.read_bytes())
    # Use the newly exported actual bytes after exact equality, never substitute
    # another character/model or describe a copied old clip as a new reexport.
    (output / 'main.bin').write_bytes(main)
    (output / 'character.bin').write_bytes(model)
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    old_ref = proof['previous_binding_reference']
    (output / 'main.asm').write_text(expected_main(old_ref), encoding='utf-8', newline='\n')
    (output / 'animation_sources.json').write_text(json.dumps(expected_bindings(old_ref, author), indent=2) + '\n', encoding='utf-8', newline='\n')
    (output / 'air_data.asm').write_bytes(move_data(clips, author, reference))
    (output / 'air-source.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8', newline='\n')
    manifest = json.loads(proof['previous72_manifest_text'])
    manifest.update(schema=SCHEMA, own_air_motions=True, source_blend_sha256=SOURCE,
        air_authoring=author, air_source_proof_sha256=digest(output / 'air-source.json'),
        declared_original72_changes=sorted(CHANGED),
        original72_preserved_except_declared_source_and_bindings=True)
    manifest['animations'].update(clips)
    names = set(author['baseline72_files']) | ADDED
    if len(names) != 84:
        raise ValueError('Exact84 matched files required')
    manifest['files'] = {name: dict(bytes=(output / name).stat().st_size, sha256=digest(output / name))
                         for name in sorted(names) if name != 'export-manifest.json'}
    (output / 'export-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
    report = dict(manifest, model=model_report)
    report['files'] = {name: dict(bytes=(output / name).stat().st_size, sha256=digest(output / name)) for name in sorted(names)}
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    outer_guard(output, report)
    if digest(source) != SOURCE or any(digest(package / n) != h for n, h in author['baseline72_files'].items() if n not in CHANGED):
        raise ValueError('Read-only matched air export changed its source/canonical inputs')
    return report
