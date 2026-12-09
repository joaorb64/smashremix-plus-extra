"""Stage uninstalled public75 only after actual source33/full1690 root approval."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_codec_v1 as CODEC
from scripts.rodman import crouch33_public_contract_v1 as PUBLIC


def relative(name):
    p = PurePosixPath(name)
    CODEC.require(type(name) is str and not p.is_absolute() and '\\' not in name and
                  '..' not in p.parts and name == p.as_posix(), 'Invalid public relative path')
    return p.parts


def overlaps(a, b):
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ROOT/'extra_characters/Rodman')
    parser.add_argument('--export', dest='export_dir', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--root-review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    CODEC.complete_pins()
    CODEC.require(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole resource lease required')
    package, exported, native, review = [PUBLIC.safe(p) for p in
        (a.package, a.export_dir, a.native, a.root_review)]
    out = a.output.absolute()
    report_path = out.with_name(out.name+'-stage-report.json')
    PUBLIC.safe(out.parent)
    CODEC.require(not os.path.lexists(out) and not os.path.lexists(report_path), 'Fresh stage/report required')
    CODEC.require(not any(overlaps(out, p) or overlaps(report_path, p)
                          for p in (package, exported, native, review)), 'Stage/evidence roots overlap')
    exported_receipt = PUBLIC.safe(exported/'crouch-export.json')
    base_path = PUBLIC.safe(exported/'crouch-proof-base.json')
    CODEC.require(C.sha(exported_receipt) == CODEC.SOURCE_AUTHORITY and C.sha(base_path) == CODEC.BASE_SHA and
                  C.sha(native) == CODEC.NATIVE_SHA and C.sha(review) == CODEC.ROOT_REVIEW_SHA,
                  'Actual source/native/root RAW authorities required')
    base_raw, review_raw = base_path.read_bytes(), review.read_bytes()
    base, e, n = json.loads(base_raw), C.read(exported_receipt), C.read(native)
    C.validate_base(base)
    CODEC.require(e['pass_all'] is True and e['source_sha256'] == C.SOURCE and
                  (e['source_Actions'], e['native_clips']) == (33, 20) and
                  e['source_base_proof_sha256'] == CODEC.BASE_SHA, 'Actual matched f0/source33 export required')
    CODEC.require(all(n[k] is True for k in ('pass_all', 'complete_native_gate',
        'physical_victim_contact_complete', 'all_new_tilt_and_crouch_bindings_executed')) and
        n['source_sha256'] == C.SOURCE and n['source_export_sha256'] == CODEC.SOURCE_AUTHORITY and
        n['source_base_proof_sha256'] == CODEC.BASE_SHA,
        'Actual completed current native API subject required')
    CODEC.require(all(type(v) is list for v in n['groups'].values()) and
                  {k: len(v) for k, v in n['groups'].items()} == PUBLIC.GROUP_COUNTS,
                  'Actual complete nine-group1690 domain required')
    before = C.inventory(package)
    CODEC.require(before == base['predecessor63_RAW'] and len(before) == 63, 'Exact unchanged predecessor63 required')
    expected = set(before) | C.ADDITIONS
    prepared = {}
    for name, row in e['files'].items():
        CODEC.require(name in expected, 'Exported role outside public75')
        source = PUBLIC.safe(exported.joinpath(*relative(name)))
        raw = source.read_bytes()
        CODEC.require(C.digest(raw) == row['sha256'], 'Actual source export changed: '+name)
        if name in before and name not in C.OVERLAYS:
            CODEC.require(row['sha256'] == before[name], 'Protected predecessor export differs: '+name)
        prepared[name] = raw
    envelope_raw = CODEC.encode_envelope(base_raw, review_raw)
    out.mkdir(exist_ok=False)
    for name, digest in before.items():
        source = PUBLIC.safe(package.joinpath(*relative(name)))
        raw = source.read_bytes()
        CODEC.require(C.digest(raw) == digest, 'Predecessor changed during staging')
        target = out.joinpath(*relative(name))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    for name, raw in prepared.items():
        target = out.joinpath(*relative(name))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (out/'crouch-source.json').write_bytes(envelope_raw)
    (out/'main.asm').write_bytes(C.main_source(base))
    (out/'animation_sources.json').write_bytes(C.source_bindings(base))
    (out/'source-manifest.json').write_bytes(C.encode(PUBLIC.manifest(out, base)))
    _, actual = PUBLIC.guard(out)
    CODEC.require(C.inventory(package) == before, 'Read-only staging changed canonical63')
    result = dict(schema='rodman-source33-public75-stage-v1', passed=True, installed=False,
        source_Actions=33, native_clips=20, physical_inputs=75, all75_RAW=actual,
        original63_RAW=before, original_source_export_sha256=CODEC.SOURCE_AUTHORITY,
        native_SHA256=CODEC.NATIVE_SHA, root_review_sha256=CODEC.ROOT_REVIEW_SHA,
        declared_resource_roles=23, compiled_new23_or_heap_or_GPU_accepted=False,
        helper_sha256=C.sha(__file__))
    with report_path.open('xb') as stream:
        stream.write(C.encode(result))
    print(C.encode(dict(passed=True, physical_inputs=75, installed=False)).decode(), flush=True)


if __name__ == '__main__':
    main()
