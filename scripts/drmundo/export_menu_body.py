"""Unexecuted source-authoritative model/all58-clip export for menu staging.

Full movie and prospective native menu reviews must be pinned before use.
The source argument is authoritative; historical study paths are not opened.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.drmundo.source_contract import snapshot, compare
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.menu_data import MENU, MARKERS
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.air_data import SLOTS as AIR
from scripts.drmundo.air_layout import native_clip as air_clip

SOURCE = 'cff058215f0431c0fed95fdcda064ca08d0d57e942867692bf7983c4678cabcf'
RECORD_SHA = dict(authoring='b38cbfe210268ae1a703e0a2f8d8e4374779dc4a6c31bb900f9d6182af1ffb66',
    geometry='f28e87f2f90fdfb89be4c5d02bf076965dba5c77cb9791a6dd46570be405a40a',
    contact_review='6c77b3035a0bbb761179d533493e692dc94f6f9042f4ccd94552dcd345710fab',
    qualified133='1929c691381379967a61b9232fc324aa20ee9fd713eaf1c0e052447f1b8470e5',
    full_movie_review=None, native_menu=None)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    if any(value is None for value in RECORD_SHA.values()):
        raise ValueError('Full movie and prospective native menu review are not yet qualified')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'evidence', 'profile', 'package', 'donor', 'output-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--evidence-sha256', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, output = args.source.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every menu body export attempt')
    if sha(source) != SOURCE or sha(args.evidence) != args.evidence_sha256:
        raise ValueError('Exact reviewed physical source/evidence required')
    evidence = json.loads(args.evidence.read_text(encoding='utf-8'))
    if evidence['schema'] != 'drmundo-reviewed-original-menus-v1' or set(evidence['subjects']) != set(RECORD_SHA):
        raise ValueError('Exact complete source/menu proof family required')
    for name, expected in RECORD_SHA.items():
        if hashlib.sha256(evidence['subjects'][name].encode('utf-8')).hexdigest() != expected:
            raise ValueError('An immutable accepted menu subject differs: ' + name)
    author, audit = (json.loads(evidence['subjects'][name]) for name in ('authoring', 'geometry'))
    if not author['pass_all'] or not audit['pass_all'] or (audit['quarter_count'], audit['hurtbox_rows'], audit['actual_faces'], audit['actual_held_faces']) != (1588, 17468, 5295, 104) or author['candidate_sha256'] != SOURCE or audit['source_sha256'] != SOURCE or sha(args.profile) != audit['profile_sha256']:
        raise ValueError('Actual59 source/full1588 geometry/locked profile required')
    old = json.loads(evidence['previous255_manifest_text'])
    previous = evidence['previous255_sources']
    bindings = json.loads(previous['animation_sources.json'])['bindings']
    integration = json.loads(previous['classic-integration.json'])
    if len(bindings) != 54 or len(old['animations']) != 54:
        raise ValueError('Exactly54 qualified previous bindings must reexport')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    actual = snapshot()
    original = json.loads(scene['drmundo_menu_original_source_contract'])
    if fingerprints(original) != author['preserved55_fingerprints'] or compare(original, actual) or len(actual['actions']) != 59:
        raise ValueError('Original55/59 total persistent source records differ')
    actual_ids = fingerprints(actual)
    for kind, rows in author['saved55_fingerprints'].items():
        if any(actual_ids[kind].get(name) != expected for name, expected in rows.items()):
            raise ValueError('Saved original source/art/rig/pixels differ: ' + kind)
    if author['old55_markers'] != {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers] for name in author['old55_markers']}:
        raise ValueError('An original55 Action marker set changed')
    profile = load_profile(args.profile)
    main, model, model_report = export_model(profile, rig, (args.donor / 'main.bin').read_bytes(), (args.donor / 'character.bin').read_bytes())
    main, requests, residency = append_bullet_dependency(profile, main)
    if model_report['triangles'] != 5295 or hashlib.sha256(model).hexdigest() != audit['model_sha256'] or model != (args.package / 'character.bin').read_bytes() or hashlib.sha256(main).hexdigest() != integration['base_export_main_sha256']:
        raise ValueError('Actual5295 model/base Main export differs')
    air_reference = integration['air_motion_overlay']['reviewed_evidence']['reference']
    binaries, reports = {}, {}
    for slot, row in bindings.items():
        data, detail = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            dash = old['dash_authoring']
            data = dash_clip(data, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
        elif slot in AIR:
            data = air_clip(slot, data, air_reference)
        if hashlib.sha256(data).hexdigest() != author['old54_native_reexports'][slot] or data != (args.package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Actual prior54 native reexport differs: ' + slot)
        binaries[slot] = data
    for slot, spec in MENU.items():
        action = bpy.data.actions[spec['action']]
        data, detail = export_action(profile, rig, action, loop=spec['loop'])
        if detail != author['new_animation_reports'][slot]['report'] or {marker.name: marker.frame for marker in action.pose_markers} != MARKERS[slot]:
            raise ValueError('Actual reviewed new source/menu export differs: ' + slot)
        binaries[slot], reports[slot] = data, detail
    if len(binaries) != 58 or sha(source) != SOURCE:
        raise ValueError('Exactly58 actual source exports and immutable scene required')
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    for slot, data in binaries.items():
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
    (output / 'character.bin').write_bytes(model)
    (output / 'main-before-classic.bin').write_bytes(main)
    result = dict(pass_all=True, source_sha256=SOURCE, reviewed_evidence_sha256=sha(args.evidence),
        actual5295_model_reexport_RAW_exact=True, actual_base_Main_reexport_sha256=sha(output / 'main-before-classic.bin'),
        all55_original_source_records_exact=True, all54_old_native_reexports_exact=True,
        actual58_source_exports={slot: hashlib.sha256(data).hexdigest() for slot, data in binaries.items()},
        new_source_export_reports=reports, historical_ignored_source_paths_opened=False, scene_saved=False)
    (output / 'source-export.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, actual_source_exports=58, actual_faces=5295)))


if __name__ == '__main__':
    main()

