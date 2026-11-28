"""UNBOUND source-authoritative95 export; five menu resources, no reauthoring.

Every59 native clip and the selected741/32 model are regenerated from the
actual saved07b scene. Qualified88 UI remains physical. Pending qualification,
full visual and prospective native pins keep first export closed.
"""
import hashlib
import json
import os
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
from scripts.subzero.menu_data import MENU
from scripts.subzero.menu_moves import main_overlay, integration
from scripts.subzero.menu_contract import (SOURCE, OVERLAYS, ADDED, PROOF_FILE,
    sha, read, json_bytes, proof_guard, predecessor_guard, outer_guard,
    expected_bindings, expected_clip, expected_manifest, expanded95_migration_guard)

ROOT = Path(__file__).resolve().parents[2]


def select_proof(package, source, supplied):
    current = read(package / 'export-manifest.json')
    installed = current.get('own_original_menus') is True
    migration = installed and current.get('schema') == 'subzero-five-original-menu-resources-v1'
    if migration:
        expanded95_migration_guard(package)
        if supplied is None or source.resolve() != (package / 'subzero.blend').resolve():
            raise ValueError('Representation migration requires exact compact proof and canonical saved source')
        proof = read(supplied)
        previous, records = proof_guard(proof)
    elif installed:
        view = outer_guard(package)
        if supplied is not None or source.resolve() != (package / 'subzero.blend').resolve():
            raise ValueError('Installed compact menu export uses only canonical saved source/embedded proof')
        proof, previous, records = view['proof'], view['historical88_manifest'], view['records']
    else:
        if supplied is None:
            raise ValueError('First menu stage requires explicit reviewed compact proof over qualifiedUI88')
        proof = read(supplied)
        previous, records = predecessor_guard(package, proof)
    if sha(source) != SOURCE:
        raise ValueError('Only the actual reviewed07b menu scene may be exported')
    # Explicitly run the complete proof guard in both branches. No caller may
    # pass an unchecked historical metadata object to the exporter.
    checked_previous, checked_records = proof_guard(proof)
    if (previous, records) != (checked_previous, checked_records):
        raise ValueError('Menu subject/proof identity differs')
    return installed, proof, previous, records['authoring'], migration


def export(package, donor_dir, output, profile, rig, supplied):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    package, donor_dir, output = Path(package), Path(donor_dir), Path(output).resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('One fresh ignored Sub-Zero export; never overwrite canonical/old stages')
    source = Path(bpy.data.filepath)
    installed, proof, previous, author, migration = select_proof(package, source, supplied)
    current = read(package / 'export-manifest.json')
    names_before = set(current['files']) | {'export-manifest.json'}
    before = {name: sha(package / name) for name in names_before}
    if len(before) != (95 if installed else 88):
        raise ValueError('Exact actual current88/95 matched subject required')
    scene = bpy.context.scene
    original = json.loads(scene['subzero_menu_original_source_contract'])
    if len(original['actions']) != 54 or hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest() != author['original54_source_contract_sha256'] or compare(original, snapshot()) or len(bpy.data.actions) != 59:
        raise ValueError('All54 original Actions/art/rig/pixels/shaders/unused IDs must remain exact')
    saved = json.loads(scene['subzero_menu_authoring'])
    identity = {'candidate', 'candidate_sha256', 'saved_readback_passed',
        'all54_old_source_Actions_native_reexports_and87_RAW_exact'}
    actual_authoring = hashlib.sha256(json.dumps(
        {key: value for key, value in saved.items() if key not in identity}, sort_keys=True).encode()).hexdigest()
    if actual_authoring != author['complete_saved_scene_authoring_contract_sha256']:
        raise ValueError('Actual complete saved menu authoring contract differs from reviewed07b')

    markers = {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers]
        for name in author['original54_pose_markers']}
    if markers != author['original54_pose_markers']:
        raise ValueError('Original54 Action markers changed')
    main, model, model_report = export_model(profile, rig,
        (donor_dir / 'main.bin').read_bytes(), (donor_dir / 'character.bin').read_bytes())
    main, requests, unused = append_bullet_dependency(profile, main)
    for name, data in (('main.bin', main), ('character.bin', model), ('main_reqlist.txt', requests)):
        if data != (package / name).read_bytes() or hashlib.sha256(data).hexdigest() != author['baseline87_files'][name]:
            raise ValueError('Actual selected741/32 model/native dependency RAW differs: ' + name)
    # Normalize the complete persisted JSON model representation, preserving
    # every value (including keys that originate as integer display offsets).
    model_report = json.loads(json.dumps(model_report))
    if {key: value for key, value in model_report.items() if key != 'packed_triangles'} != previous['model'] or model_report['triangles'] != 741 or len(model_report['textures']) != 32:
        raise ValueError('Complete actual selected model/32 texture metadata changed')
    old_bindings = json.loads(proof['previous88_binding_reference']['animation_sources.json'])
    air_reference = air_record(read(package / 'air-source.json'), 'reference')
    binaries, new_clips = {}, {}
    for slot, expected in author['original54_native_clips'].items():
        row = old_bindings[slot]
        body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = previous['dash_authoring']
            binary = dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        else:
            binary = air_clip(slot, body, air_reference) if slot in AIR else body
        if hashlib.sha256(binary).hexdigest() != expected or binary != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Actual preserved54 source/native reexport differs: ' + slot)
        binaries[slot] = binary
    for slot, spec in MENU.items():
        row = author['actions'][slot]
        action = bpy.data.actions[row['action']]
        binary, detail = export_action(profile, rig, action, loop=spec['loop'])
        actual = dict(action=action.name, report=detail,
            markers=[[marker.name, marker.frame] for marker in action.pose_markers])
        if hashlib.sha256(binary).hexdigest() != row['sha256'] or actual != expected_clip(author, slot):
            raise ValueError('Actual reviewed menu Action/native/markers/report differ: ' + slot)
        binaries[slot], new_clips[slot] = binary, actual
    if len(binaries) != 59 or len(new_clips) != 5:
        raise ValueError('Every59 actual source/native export is required')
    output.mkdir(parents=True)
    # The selected UI proof/PNGs and all old54 native bytes are real files.
    # Neither the old source5ea nor an old picture is exposed as physical.
    for name in set(previous['files']) | {'export-manifest.json'}:
        if name in OVERLAYS:
            continue
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(package / name, destination)
    (output / 'subzero.blend').write_bytes(source.read_bytes())
    (output / 'main.bin').write_bytes(main)
    (output / 'character.bin').write_bytes(model)
    for slot, binary in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(binary)
    (output / 'main.asm').write_bytes(main_overlay(proof['previous88_binding_reference']['main.asm'].encode('utf-8')))
    (output / 'animation_sources.json').write_bytes(json_bytes(expected_bindings(proof)))
    (output / 'menus_data.asm').write_bytes(integration())
    (output / PROOF_FILE).write_bytes(json_bytes(proof))
    manifest = expected_manifest(previous, proof, output)
    names = set(manifest['files']) | {'export-manifest.json'}
    if len(names) != 95 or len((set(previous['files']) | {'export-manifest.json'}) - OVERLAYS) != 84:
        raise ValueError('Exact95 matched files/protected84 required')
    (output / 'export-manifest.json').write_bytes(json_bytes(manifest))
    report = dict(manifest, model=model_report, files={name: dict(bytes=(output / name).stat().st_size,
        sha256=sha(output / name)) for name in sorted(names)})
    (output / 'report.json').write_bytes(json_bytes(report))
    outer_guard(output, report)
    if sha(source) != SOURCE or any(sha(package / name) != expected for name, expected in before.items()):
        raise ValueError('Read-only source-authoritative menu export changed canonical/source inputs')
    if installed:
        differences = {name for name in names if (output / name).read_bytes() != (package / name).read_bytes()}
        if (migration and differences != {PROOF_FILE, 'export-manifest.json'}) or (not migration and differences):
            raise ValueError('Only reviewed proof/manifest representation may migrate; routine95 RAW must reproduce exactly')
    return report
