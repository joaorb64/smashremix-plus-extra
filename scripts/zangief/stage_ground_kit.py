"""Prepare the complete reversible43-file owned ground-kit package; no install."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.zangief import ground_kit_contract as contract


def main():
    p = argparse.ArgumentParser(); p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--package', type=Path, default=ROOT/'extra_characters/Zangief'); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Fresh full43 stage required')
    report = json.loads((a.export_dir/'report.json').read_bytes())
    proof = json.loads((a.export_dir/'ground-kit-proof.json').read_bytes())
    if not report['pass_all'] or report['source_sha256'] != proof['source_sha256'] or contract.sha(a.export_dir/'ground-kit-proof.json') != report['ground_kit_proof_sha256']:
        raise ValueError('Actual complete seventeen-Action native export required')
    before = contract.inventory(a.package)
    if before != proof['predecessor33_RAW'] or len(before) != 33:
        raise ValueError('Initial stage must descend from exact protected original33')
    for name, row in report['files'].items():
        if contract.record(name, (a.export_dir/name).read_bytes()) != row:
            raise ValueError('Actual saved native export file changed: '+name)
        if name not in contract.OVERLAYS|contract.ADDITIONS and contract.sha(a.export_dir/name) != before[name]:
            raise ValueError('Ground-kit export changed protected predecessor file: '+name)
    shutil.copytree(a.package, a.output)
    for name in {'zangief.blend', 'tilt_data.asm'} | {'animations/'+s+'.bin' for s in contract.NEW_SLOTS}:
        shutil.copyfile(a.export_dir/name, a.output/name)
    (a.output/'ground-kit-source.json').write_bytes(contract.encode(proof))
    (a.output/'animation_sources.json').write_bytes(contract.source_bindings(proof))
    (a.output/'main.asm').write_bytes(contract.main_source(proof))
    (a.output/'export-manifest.json').write_bytes(contract.encode(contract.manifest(a.output, proof)))
    contract.guard(a.output)
    if contract.inventory(a.package) != before:
        raise ValueError('Preparing ignored stage changed original canonical33')
    result = dict(pass_all=True, installed=False, physical_inputs=43, preserved_original_RAW_inputs=29,
        source_actions=17, native_clips=17, owned_bindings=19, source_sha256=proof['source_sha256'],
        stage=str(a.output.resolve()), matched43_RAW=contract.inventory(a.output),
        compiled_native_qualification_pending=True, live_gameplay_verified=False)
    a.output.with_name(a.output.name+'-stage-report.json').write_bytes(contract.encode(result))
    print(json.dumps(dict(pass_all=True, physical_inputs=43, installed=False)))


if __name__ == '__main__':
    main()
