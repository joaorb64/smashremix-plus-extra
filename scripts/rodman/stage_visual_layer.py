"""Prepare the complete, reversible63-file Rodman photo visual layer.

First-stage tool only, requiring accepted actual source/packed movies and the
complete twelve-clip geometry/sole/contact gate. Never installs or changes old
kit proof pins. Routine export/build support must be qualified separately.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import visual_contract as contract

PACKAGE = ROOT/'extra_characters/Rodman'
OVERLAYS, ADDITIONS = contract.OVERLAYS, contract.ADDITIONS
sha, inventory, encode = contract.sha, contract.inventory, contract.encode


def main():
    p = argparse.ArgumentParser(); p.add_argument('--study', type=Path, required=True)
    p.add_argument('--export', dest='export_dir', type=Path, required=True)
    p.add_argument('--geometry', type=Path, required=True); p.add_argument('--review', type=Path, required=True)
    p.add_argument('--encoding', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Fresh complete stage required')
    records = contract.prepare(PACKAGE, a.study, a.export_dir, a.geometry, a.review, a.encoding)
    before = records['predecessor62_RAW']; author = json.loads(records['author_RAW'])
    source_sha = records['source_sha256']
    files = records['evidence']['source_export_files']
    for name, row in files.items():
        if name not in OVERLAYS and row['sha256'] != before[name]:
            raise ValueError('Visual layer changed protected predecessor input: '+name)
    shutil.copytree(PACKAGE, a.output)
    shutil.copyfile(author['candidate'], a.output/'rodman.blend')
    for name in OVERLAYS & set(files):
        shutil.copyfile(a.export_dir/name, a.output/name)
    (a.output/'animation_sources.json').write_bytes(contract.binding_overlay(records))
    (a.output/'visual-source.json').write_bytes(encode(records))
    (a.output/'source-manifest.json').write_bytes(encode(contract.manifest(records)))
    contract.guard(a.output)
    actual = inventory(a.output)
    if len(actual) != 63 or set(actual) != set(before)|ADDITIONS:
        raise ValueError('Complete matched63 stage required')
    if any(actual[n] != h for n, h in before.items() if n not in OVERLAYS):
        raise ValueError('A protected one of52 predecessor inputs changed')
    if inventory(PACKAGE) != before:
        raise ValueError('First-stage visual preparation changed canonical62')
    result = dict(pass_all=True, installed=False, stage=str(a.output.resolve()), physical_inputs=63,
        preserved_predecessor_physical_inputs=52, source_sha256=source_sha, all12_V7_clips_RAW_exact=True,
        original13_and17_reference_Actions_exact=True, actual_source_Actions=21,
        declared_changed4_native_clips=sorted(contract.CHANGED_CLIPS),
        matched_inputs=actual, routine_export_and_compiled_qualification_pending=True,
        live_gameplay_verified=False)
    a.output.with_name(a.output.name+'-stage-report.json').write_bytes(encode(result))
    print(json.dumps(dict(pass_all=True, stage=str(a.output), physical_inputs=63, installed=False)))


if __name__ == '__main__':
    main()
