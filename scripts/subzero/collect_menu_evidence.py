"""UNBOUND host-only collection of existing accepted menu/UI proofs.

No Blender, MIPS, test, render or encoder imports. This reads/hash-checks saved
evidence and existing images only. All missing acceptance pins fail closed.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.menu_contract import (SCHEMA, SOURCE, RECORD_SHA256, read, sha,
    digest, json_bytes, proof_guard, predecessor_guard)
from scripts.subzero.menu_compact import compact_full
COMPACT_PROVENANCE = {'expanded95_manifest_sha256': '997df4166da561d71fbf51513e0f2b5eb51f729607cd6aa581176df8206ab3f7', 'expanded95_menu_proof_sha256': '3fa6faaeae94849f6491fb296d364b4ee2110a51651dfcc44a9af7db4e65f8fb', 'expanded95_install_repeat_receipt_sha256': '4a6872c82ee59ee4d65307a05cdaa6a0c885a0800126cdbfd2bbc17e916df669', 'full_original_source_and_native_and_render_evidence_retained_in_ignored_artifacts': True, 'no_author_native695_render_or_test_replay': True, 'summary_derivation_from_exact_existing_full_proof_guard': True}


def raw_record(path):
    data = Path(path).read_bytes()
    return dict(sha256=digest(data), text=data.decode('utf-8'))


def collect(package, capture, study, visual, native, reference):
    package, capture, study = Path(package), Path(capture), Path(study)
    current = read(package / 'export-manifest.json')
    if current.get('own_original_menus'):
        raise ValueError('Installed95 exports consume embedded proof, not an external collector')
    if any(value is None for value in RECORD_SHA256.values()):
        raise ValueError('Hold for actual combined visual/owned695/fresh UI120 acceptance pins')
    paths = dict(authoring=study / 'authoring.json',
        strict_audit=study / 'audit-v1/source-native-menu-audit.json',
        native_reference=Path(reference), qualified88=capture / 'head-UI-qualification.json',
        source_timing=study / 'timed-menu-source-v1/timed-menu-preview-review.json',
        packed_timing=study / 'timed-menu-packed-v1/timed-menu-preview-review.json',
        full_source_packed_visual=Path(visual), owned_menu_native=Path(native))
    full_proof = dict(schema='subzero-five-original-menu-resources-v1',
        previous88_manifest_text=(package / 'export-manifest.json').read_bytes().decode('utf-8'),
        previous88_binding_reference={name: (package / name).read_bytes().decode('utf-8')
            for name in ('main.asm', 'animation_sources.json')},
        records={name: raw_record(path) for name, path in paths.items()},
        preview_manifests={mode: raw_record(study / (mode + '-full-side-v1/preview-manifest.json'))
            for mode in ('source', 'packed')})
    for name, row in full_proof['records'].items():
        if row['sha256'] != RECORD_SHA256[name] or digest(row['text'].encode('utf-8')) != RECORD_SHA256[name]:
            raise ValueError('Original full evidence differs before summary derivation: ' + name)
    proof = compact_full(full_proof, COMPACT_PROVENANCE)
    previous, summaries = predecessor_guard(package, proof)
    records = {name: json.loads(row['text']) for name, row in full_proof['records'].items()}
    before = {name: sha(package / name) for name in set(previous['files']) | {'export-manifest.json'}}
    if sha(study / 'subzero-menu.blend') != SOURCE:
        raise ValueError('Actual accepted07b saved menu source differs')
    author = records['authoring']
    for slot, row in author['actions'].items():
        if sha(study / 'animations' / (slot + '.bin')) != row['sha256']:
            raise ValueError('Actual saved new menu bytes differ: ' + slot)
    for mode in ('source', 'packed'):
        timing = records[mode + '_timing']
        for path, expected in timing['raw_manifests_sha256'].items():
            if sha(path) != expected:
                raise ValueError('Actual closed RAW manifest changed: ' + mode)
        raw = read(study / (mode + '-full-side-v1/preview-manifest.json'))
        for row in raw['records']:
            if sha(row['image']) != row['sha256']:
                raise ValueError('Actual closed RAW PNG changed: ' + row['image'])
        for row in timing['records']:
            if sha(row['gif']) != row['gif_sha256']:
                raise ValueError('Actual encoded movie changed: ' + row['slot'])
            for frame in row['frames']:
                if sha(frame['raw_image']) != frame['raw_sha256']:
                    raise ValueError('Actual timed RAW observation changed')
            for page in (*row['raw_pages'], *row['actual_decoded_pages']):
                if sha(page['path']) != page['sha256']:
                    raise ValueError('Actual RAW/decoded review board changed')
    proof_guard(proof)
    if any(sha(package / name) != expected for name, expected in before.items()):
        raise ValueError('Read-only collector changed qualified88 physical inputs')
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ROOT / 'extra_characters/SubZero')
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--full-visual-review', type=Path, required=True)
    parser.add_argument('--owned-native', type=Path, required=True)
    parser.add_argument('--native-reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('One fresh ignored proof path required')
    proof = collect(args.package, args.capture, args.study_dir, args.full_visual_review,
        args.owned_native, args.native_reference)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(json_bytes(proof))


if __name__ == '__main__':
    main()
