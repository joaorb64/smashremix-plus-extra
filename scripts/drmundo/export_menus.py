"""Source-authoritative255 to261 menu stage using the existing outer lease.

The complete accepted source/visual/native subjects precede export. Routine
exports use canonical embedded subjects and the actual saved scene only.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess

from scripts.drmundo.menu_contract import (
    SOURCE, RECORD_SHA, PROOF, ADDED, OVERLAYS, sha, encode, inventory,
    proof_guard, outer_guard, expected_bindings, expected_integration,
    expected_manifest, validate_stage,
)
from scripts.drmundo.menu_data import MENU
from scripts.drmundo.menu_moves import move_data, main_overlay

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/DrMundo'


def first_proof(study, native, package):
    study, native, package = Path(study), Path(native), Path(package)
    paths = dict(authoring=study / 'authoring.json', geometry=study / 'audit-v1/source-native-menu-audit.json',
        contact_review=study / 'root-contact-review-v1.json', full_movie_review=study / 'root-full-visual-review-v1.json',
        qualified133=ROOT / 'artifacts/drmundo/builds/20261127-220717-011058/hud-qualification.json', native_menu=native)
    proof = dict(schema='drmundo-reviewed-original-menus-v1',
        subjects={name: path.read_bytes().decode('utf-8') for name, path in paths.items()},
        previous255_manifest_text=(package / 'source-manifest.json').read_bytes().decode('utf-8'),
        previous255_sources={name: (package / name).read_bytes().decode('utf-8')
            for name in ('main.asm', 'animation_sources.json', 'classic-integration.json')})
    records, _ = proof_guard(proof)
    if inventory(package) != records['authoring']['baseline255_RAW']:
        raise ValueError('First menu stage requires every exact qualified255 physical input')
    source = study / 'drmundo-menus.blend'
    if sha(source) != SOURCE:
        raise ValueError('Exact reviewed saved menu source required')
    return source, proof


def run(args, package=PACKAGE):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    package = Path(package)
    current = json.loads((package / 'source-manifest.json').read_text(encoding='utf-8'))
    installed = bool(current.get('own_menu_acting'))
    blocked = ('create', 'source_blend', 'author_signatures', 'refine_bonesaw', 'runtime_reference',
        'grab_runtime', 'motion_audit', 'air_evidence', 'taunt_evidence', 'hud_evidence', 'hud_input')
    if any(getattr(args, name, None) for name in blocked):
        raise ValueError('Menu export is canonical-only; reject unrelated source/runtime/HUD overrides before donor or Blender')
    study, native = getattr(args, 'menu_study', None), getattr(args, 'menu_native_proof', None)
    if installed:
        if study is not None or native is not None:
            raise ValueError('Installed menu export rejects external proof/study overrides')
        outer_guard(package)
        source, proof = package / 'drmundo.blend', json.loads((package / PROOF).read_text(encoding='utf-8'))
    else:
        if study is None or native is None or not getattr(args, 'stage_only', False):
            raise ValueError('First menu export requires explicit reviewed study/native proof and --stage-only')
        source, proof = first_proof(study, native, package)
    records, _ = proof_guard(proof)
    before, baseline = inventory(package), records['authoring']['baseline255_RAW']
    from scripts.blitz_humanoid.profile import read_donor, derive_profile
    from scripts.drmundo.classic_bundle import validated_profile
    resources, main, model = read_donor(args.rom)
    profile = validated_profile(derive_profile(resources, main, model), package)
    if json.loads((package / 'profile.json').read_text(encoding='utf-8')) != profile:
        raise ValueError('Menu export preserves actual classic native calibration')
    if not Path(args.blender).is_file():
        raise FileNotFoundError(args.blender)
    folder = ROOT / 'artifacts/drmundo/exports' / datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor = folder / 'donor'
    donor.mkdir(parents=True)
    (donor / 'main.bin').write_bytes(main)
    (donor / 'character.bin').write_bytes(model)
    evidence = folder / 'menu-proof.json'
    evidence.write_bytes(encode(proof))
    export = folder / 'actual-source-export'
    argv = [str(args.blender), '--background', '--threads', '2', '--disable-autoexec',
        '--python-exit-code', '1', '--python', str(ROOT / 'scripts/drmundo/export_menu_body.py'), '--',
        '--source', str(source), '--evidence', str(evidence), '--evidence-sha256', sha(evidence),
        '--profile', str(package / 'profile.json'), '--package', str(package), '--donor', str(donor), '--output-dir', str(export)]
    with (folder / 'source-export.stdout.log').open('w', encoding='utf-8') as out, (folder / 'source-export.stderr.log').open('w', encoding='utf-8') as err:
        completed = subprocess.run(argv, cwd=ROOT, stdout=out, stderr=err, timeout=600,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if completed.returncode:
        raise RuntimeError('Actual menu source export failed; preserve ' + str(folder))
    result = json.loads((export / 'source-export.json').read_text(encoding='utf-8'))
    if not result['pass_all'] or result['source_sha256'] != SOURCE or not result['actual5295_model_reexport_RAW_exact'] or not result['all54_old_native_reexports_exact'] or len(result['actual58_source_exports']) != 58 or result['scene_saved'] or result['historical_ignored_source_paths_opened']:
        raise ValueError('Actual saved source/model/all58 exports required')
    if inventory(package) != before or sha(source) != SOURCE:
        raise ValueError('Read-only actual menu export changed canonical inputs or source')
    stage = folder / 'package'
    shutil.copytree(package, stage)
    shutil.copyfile(source, stage / 'drmundo.blend')
    for slot in result['actual58_source_exports']:
        target = stage / 'animations' / (slot + '.bin')
        shutil.copyfile(export / 'animations' / target.name, target)
    (stage / PROOF).write_bytes(encode(proof))
    (stage / 'menus_data.asm').write_bytes(move_data())
    (stage / 'main.asm').write_bytes(main_overlay(proof['previous255_sources']['main.asm'].encode('utf-8')))
    (stage / 'animation_sources.json').write_bytes(encode(expected_bindings(proof)))
    (stage / 'classic-integration.json').write_bytes(encode(expected_integration(proof, sha(stage / PROOF))))
    manifest = expected_manifest(proof, stage)
    (stage / 'source-manifest.json').write_bytes(encode(manifest))
    actual = inventory(stage)
    if len(actual) != 261 or set(actual) != set(baseline) | ADDED or any(actual[n] != h for n, h in baseline.items() if n not in OVERLAYS):
        raise ValueError('Complete261 and all250 protected physical predecessor files required')
    report = dict(manifest, files={n: dict(bytes=(stage / n).stat().st_size, sha256=h) for n, h in actual.items()})
    (stage / 'report.json').write_bytes(encode(report))
    validate_stage(stage)
    if installed and actual != before:
        raise ValueError('Canonical-only menu repeat differs from installed261 RAW inputs')
    if inventory(package) != before:
        raise ValueError('Menu stage changed canonical inputs')
    receipt = dict(pass_all=True, managed_files=261, protected250_RAW_exact=True,
        actual5295_model_and_all58_exports=True, source_sha256=SOURCE,
        routine_canonical_only=installed, canonical_inputs_unchanged=True,
        source_export_sha256=sha(export / 'source-export.json'), files=actual, live_gameplay_verified=False)
    (folder / 'menu-fresh-raw-proof.json').write_bytes(encode(receipt))
    if not getattr(args, 'stage_only', False):
        from scripts.blitz_pipeline import install_outputs
        install_outputs(stage, package, tuple(actual))
        outer_guard(package)
        if inventory(package) != actual:
            raise ValueError('Installed menu inputs differ from matched stage')
    answer = dict(character='DrMundo', stage=str(stage), evidence=str(folder), installed=not getattr(args, 'stage_only', False),
        files=261, native_clips=58, live_gameplay_verified=False)
    print(json.dumps(answer, indent=2))
    return answer
