"""UNBOUND UI-only88 stage; untouched matched source87 is copied RAW.

No Blender/native replay or install. First physical87 must pass its real guard;
routine UI88 must pass the whole outer guard before historical metadata is used.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.head_ui_contract import (SCHEMA, PROOF_FILE, OVERLAYS,
    ADDED, RECORD_SHA256, SELECTED_VIEW, PNG_SHA256, BASELINE_MANIFEST,
    sha, read, raw_record, json_bytes, image_pixels, proof_guard,
    outer_guard, expected_manifest)

PACKAGE = ROOT / 'extra_characters/SubZero'


def collect(package, capture, head_study, derived_study, review, native):
    from scripts.subzero.taunt_stage import outer_guard as actual87_guard
    package = Path(package)
    if sha(package / 'export-manifest.json') != BASELINE_MANIFEST:
        raise ValueError('First reviewed UI proof requires exact physical qualified87')
    actual87_guard(package)
    paths = dict(qualified87=Path(capture) / 'taunt-qualification.json',
        source_head=Path(head_study) / 'head-source-study.json',
        source_head_after=Path(head_study).parent / 'head-ui-source-attempt-v1/after-helper-certificate.json',
        derived_UI=Path(derived_study) / 'derived-native-UI.json',
        selected_native_UI_review=Path(review), native_draw_prototype=Path(native))
    proof = dict(schema=SCHEMA, selected_view=SELECTED_VIEW,
        previous87_manifest_text=(package / 'export-manifest.json').read_bytes().decode('utf-8'),
        records={name: raw_record(path) for name, path in paths.items()})
    previous, records, selected = proof_guard(proof)
    for name in PNG_SHA256:
        image_pixels(name, (Path(derived_study) / SELECTED_VIEW / name).read_bytes())
    return proof


def stage(args, package=PACKAGE):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    blocked = ('create', 'source_blend', 'author_attacks', 'author_combat', 'author_grabs', 'author_taunt',
        'author_motions', 'author_air', 'taunt_evidence', 'air_evidence',
        'taunt_input', 'grab_runtime', 'motion_source', 'motion_audit', 'runtime_reference')
    if any(getattr(args, name, None) for name in blocked):
        raise ValueError('UI-only layer has no source/runtime/authoring override')
    package, output = Path(package), args.output_dir.resolve()
    allowed = (ROOT / 'artifacts/subzero').resolve()
    if not output.is_relative_to(allowed) or output.exists():
        raise ValueError('One fresh ignored Sub-Zero stage; no canonical overwrite')
    current = read(package / 'export-manifest.json')
    if current.get('own_original_menus'):
        from scripts.subzero.menu_contract import outer_guard as menu_guard
        menu_guard(package)
        raise ValueError('UI-only export cannot discard current95 source/menu overlay; use canonical menu pipeline')
    installed = current.get('own_source_head_UI') is True
    if installed:
        view = outer_guard(package)
        if args.evidence is not None or args.ui_dir is not None:
            raise ValueError('Installed UI exports are canonical-only; no external evidence/images')
        proof, previous = view['proof'], view['historical87_manifest']
        image_root = package
    else:
        if args.evidence is None or args.ui_dir is None or sha(package / 'export-manifest.json') != BASELINE_MANIFEST:
            raise ValueError('First UI stage needs exact reviewed proof/images and qualified87')
        from scripts.subzero.taunt_stage import outer_guard as actual87_guard
        actual87_guard(package)
        proof = read(args.evidence)
        previous, unused, unused = proof_guard(proof)
        image_root = args.ui_dir
    original_names = set(current['files']) | {'export-manifest.json'}
    before = {name: sha(package / name) for name in original_names}
    if len(before) != (88 if installed else 87):
        raise ValueError('Exact current matched87/88 subject required')
    for name in PNG_SHA256:
        image_pixels(name, (image_root / name).read_bytes())
    output.mkdir(parents=True)
    for name in set(previous['files']) | {'export-manifest.json'}:
        if name in OVERLAYS:
            continue
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(package / name, destination)
    for name in PNG_SHA256:
        shutil.copyfile(image_root / name, output / name)
    (output / PROOF_FILE).write_bytes(json_bytes(proof))
    manifest = expected_manifest(previous, proof, output)
    (output / 'export-manifest.json').write_bytes(json_bytes(manifest))
    names = set(manifest['files']) | {'export-manifest.json'}
    report = dict(manifest, files={name: dict(bytes=(output / name).stat().st_size, sha256=sha(output / name)) for name in sorted(names)})
    (output / 'report.json').write_bytes(json_bytes(report))
    outer_guard(output, report)
    if any(sha(package / name) != value for name, value in before.items()):
        raise ValueError('Read-only UI stage changed a canonical matched input')
    if installed and any((output / name).read_bytes() != (package / name).read_bytes() for name in names):
        raise ValueError('Canonical-only UI repeat must reproduce every88 physical byte')
    receipt = dict(pass_all=True, managed_files=88, protected_predecessor_RAW_files=84,
        all54_source_Actions_and_native_clips_unchanged=True, source_scene_main_model_and_ASM_RAW_exact=True,
        only_PNGs_manifest_and_proof_changed=True, declared_overlays=sorted(OVERLAYS), declared_additions=sorted(ADDED),
        canonical_inputs_unchanged=True, no_Blender_or_native_replay=True,
        canonical_only_repeat=installed, all88_RAW_exact_on_repeat=installed,
        actual_physical_bytes={name: sha(output / name) for name in sorted(names)},
        current_inputs_before_after_SHA=before, native_UI_capture_qualification_pending=True)
    (output.parent / (output.name + '-UI-stage-receipt.json')).write_bytes(json_bytes(receipt))
    print(__import__('json').dumps(dict(pass_all=True, stage=str(output), managed_files=88, installed=False)), flush=True)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--ui-dir', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    stage(parser.parse_args())


if __name__ == '__main__':
    main()
