"""Unbound Blender87-file quiet-taunt export; all53 old reexports exact."""
import hashlib
import json
from pathlib import Path
import shutil
import bpy
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.air_stage import record_json as air_record
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.subzero.taunt_data import ACTION, BASELINE_MANIFEST, SOURCE, NATIVE, MARKERS
from scripts.subzero.taunt_stage import (SCHEMA, PROOF_FILE, OVERLAYS, ADDED,
    digest, proof_guard, outer_guard, expected_bindings, expected_clip)
from scripts.subzero.taunt_moves import move_data, main_overlay


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')


def select_proof(package, source, supplied):
    current = json.loads((package / 'export-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_taunt'):
        proof, prior = outer_guard(package)
        if supplied is not None or source.resolve() != (package / 'subzero.blend').resolve():
            raise ValueError('Installed taunt export is canonical-only with embedded evidence')
    else:
        if supplied is None or digest(package / 'export-manifest.json') != BASELINE_MANIFEST:
            raise ValueError('First taunt stage requires explicit reviewed proof and exact qualified84')
        from scripts.subzero.air_stage import outer_guard as air_guard
        air_guard(package)
        proof = json.loads(Path(supplied).read_text(encoding='utf-8'))
    prior, author = proof_guard(proof)
    if digest(source) != SOURCE:
        raise ValueError('Only the actual reviewed5ea88e source may be exported')
    for name, expected in author['baseline84_files'].items():
        if name not in OVERLAYS and digest(package / name) != expected:
            raise ValueError('Protected prior80 RAW input differs before export: ' + name)
    if not current.get('own_taunt') and any(digest(package / n) != h for n, h in author['baseline84_files'].items()):
        raise ValueError('First taunt stage may not rebase canonical84')
    return proof, prior, author


def export(package, donor_dir, output, profile, rig, supplied):
    package, donor_dir, output = Path(package), Path(donor_dir), Path(output)
    source = Path(bpy.data.filepath)
    proof, prior, author = select_proof(package, source, supplied)
    before = {p.relative_to(package).as_posix(): digest(p) for p in package.rglob('*') if p.is_file()}
    scene = bpy.context.scene
    original = json.loads(scene['subzero_taunt_original_source_contract'])
    if len(original['actions']) != 53 or hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest() != author['original_source_contract_sha256'] or compare(original, snapshot()) or len(bpy.data.actions) != 54:
        raise ValueError('All53 original Actions/art/rig/pixels/shaders/unused IDs must remain exact')
    saved = json.loads(scene['subzero_taunt_authoring'])
    identity = {'candidate', 'candidate_sha256', 'saved_readback_passed', 'all53_original_source_actions_and_native_clips_and84_files_exact'}
    if {k: v for k, v in saved.items() if k not in identity} != {k: v for k, v in author.items() if k not in identity}:
        raise ValueError('Actual saved source author report differs from reviewed V2')
    if author['original53_pose_markers'] != {name: [[m.name, m.frame] for m in bpy.data.actions[name].pose_markers] for name in author['original53_pose_markers']}:
        raise ValueError('Original53 source marker sets changed')
    main, model, model_report = export_model(profile, rig,
        (donor_dir / 'main.bin').read_bytes(), (donor_dir / 'character.bin').read_bytes())
    main, requests, unused = append_bullet_dependency(profile, main)
    for name, data in (('main.bin', main), ('character.bin', model), ('main_reqlist.txt', requests)):
        if data != (package / name).read_bytes() or hashlib.sha256(data).hexdigest() != author['baseline84_files'][name]:
            raise ValueError('Actual selected741 body/native-library RAW input differs: ' + name)
    # Preserve every value in the full persisted JSON representation, including
    # int-keyed display offsets, for compact AND final inline comparisons.
    model_report = json.loads(json.dumps(model_report))
    if {k: v for k, v in model_report.items() if k != 'packed_triangles'} != prior['model']:
        raise ValueError('Complete actual selected model metadata changed')
    old_bindings = json.loads(proof['previous84_binding_reference']['animation_sources.json'])
    air_proof = json.loads((package / 'air-source.json').read_text(encoding='utf-8'))
    air_reference = air_record(air_proof, 'reference')
    binaries = {}
    for slot, expected in author['original53_native_clips'].items():
        row = old_bindings[slot]
        body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = prior['dash_authoring']
            binary = dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        else:
            binary = air_clip(slot, body, air_reference) if slot in AIR else body
        if hashlib.sha256(binary).hexdigest() != expected or binary != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Actual preserved53 source/native reexport differs: ' + slot)
        binaries[slot] = binary
    action = bpy.data.actions[ACTION]
    binary, detail = export_action(profile, rig, action, loop=False)
    actual = dict(action=ACTION, report=detail, markers=[[m.name, m.frame] for m in action.pose_markers])
    if hashlib.sha256(binary).hexdigest() != NATIVE or actual != expected_clip(author) or {m.name: m.frame for m in action.pose_markers} != MARKERS:
        raise ValueError('Actual reviewed new TAUNT bytes/markers/report differ')
    binaries['TAUNT'] = binary
    if output.exists():
        raise FileExistsError('Preserve every previous stage')
    output.mkdir(parents=True)
    for name in author['baseline84_files']:
        if name in OVERLAYS:
            continue
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(package / name, destination)
    (output / 'subzero.blend').write_bytes(source.read_bytes())
    (output / 'main.bin').write_bytes(main)
    (output / 'character.bin').write_bytes(model)
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    (output / 'main.asm').write_bytes(main_overlay(proof['previous84_binding_reference']['main.asm'].encode('utf-8')))
    write_json(output / 'animation_sources.json', expected_bindings(proof))
    (output / 'taunt_data.asm').write_bytes(move_data())
    write_json(output / PROOF_FILE, proof)
    manifest = json.loads(proof['previous84_manifest_text'])
    manifest.update(schema=SCHEMA, own_taunt=True, source_blend_sha256=SOURCE,
        taunt_authoring=author, taunt_source_proof_sha256=digest(output / PROOF_FILE),
        declared_original84_changes=sorted(OVERLAYS), original84_preserved_except_declared_source_and_bindings=True)
    manifest['animations']['TAUNT'] = actual
    names = set(author['baseline84_files']) | ADDED
    if len(names) != 87:
        raise ValueError('Exact87 matched files required')
    manifest['files'] = {name: dict(bytes=(output / name).stat().st_size, sha256=digest(output / name))
        for name in sorted(names) if name != 'export-manifest.json'}
    write_json(output / 'export-manifest.json', manifest)
    report = dict(manifest, model=model_report)
    report['files'] = {name: dict(bytes=(output / name).stat().st_size, sha256=digest(output / name)) for name in sorted(names)}
    write_json(output / 'report.json', report)
    outer_guard(output, report)
    if digest(source) != SOURCE or any(digest(package / name) != value for name, value in before.items()):
        raise ValueError('Read-only matched taunt export changed source/canonical inputs')
    return report
