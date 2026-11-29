"""Fresh complete75 candidate after actual source/native proofs; no install."""
import argparse
import os
from pathlib import Path
import shutil
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch_contract as C


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, default=ROOT / 'extra_characters/Rodman')
    p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--native', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    package, exported, out = map(lambda path: path.resolve(), (a.package, a.export_dir, a.output))
    before = C.inventory(package)
    if out.exists():
        raise FileExistsError('Preserve every complete matched candidate attempt')
    base = C.read(exported / 'crouch-proof-base.json')
    C.validate_base(base)
    if before != base['predecessor63_RAW']:
        raise ValueError('Exact qualified63 remains required before staging')
    proof = C.complete_proof(base, exported / 'crouch-export.json', a.native)
    receipt = C.read(exported / 'crouch-export.json')
    if any(C.sha(exported / n) != row['sha256'] for n, row in receipt['files'].items()):
        raise ValueError('Actual source export changed')
    shutil.copytree(package, out)
    for name in receipt['files']:
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(exported / name, target)
    (out / 'crouch-source.json').write_bytes(C.encode(proof))
    (out / 'main.asm').write_bytes(C.main_source(proof))
    (out / 'animation_sources.json').write_bytes(C.source_bindings(proof))
    (out / 'source-manifest.json').write_bytes(C.encode(C.manifest(out, proof)))
    C.guard(out, require_first=False)
    if C.inventory(package) != before:
        raise ValueError('Candidate staging changed canonical63')
    report = dict(pass_all=True, installed=False, physical_inputs=75, source_Actions=29, native_clips=20,
                  resources=23, all75_RAW=C.inventory(out), original63_RAW=before, protected59_RAW_exact=True,
                  source_proof_sha256=C.sha(out / 'crouch-source.json'), helper_sha256=C.sha(__file__),
                  new_compiled_native_qualification_pending=True, live_gameplay_verified=False)
    (out.parent / (out.name + '-stage-report.json')).write_bytes(C.encode(report))
    print(C.encode(dict(pass_all=True, physical_inputs=75, installed=False)).decode())


if __name__ == '__main__':
    main()
