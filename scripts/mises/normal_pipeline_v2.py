"""First/canonical-only Mises17 source export using the existing resource lease.

No installer or nested heavy wrapper is started. A reviewed first actual export
can be installed separately; --assert-match-to then checks all41 canonical-only
outputs before the subsequent build/qualification.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.source_contract import PACKAGE, sha
from scripts.mises import normal_owned_export_v1 as OWN
from scripts.mises import normal41_completion_v1 as AUTH
from scripts.mises.normal_layer import validate_stage, need
from scripts.blitz_humanoid.profile import read_donor, derive_profile


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(Path(folder).rglob('*')) if p.is_file()}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Run under the existing scripts/heavy_resource.py sole lease')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, default=ROOT / 'smashremix/roms/original.z64')
    p.add_argument('--blender', type=Path, default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p.add_argument('--blend', type=Path, default=PACKAGE / 'mises.blend')
    p.add_argument('--template', type=Path, default=PACKAGE)
    p.add_argument('--record-sha256', required=True)
    p.add_argument('--assert-match-to', type=Path)
    p.add_argument('--timeout', type=int, default=600)
    a = p.parse_args()
    template, source = a.template.resolve(), a.blend.resolve()
    _, record = validate_stage(template, a.record_sha256)
    need(sha(source) == record['actual_source25_sha256'] and a.blender.is_file(), 'Actual saved25 source and existing locked Blender required')
    before = inventory(PACKAGE)
    source_before = sha(source)
    resources, native_main, native_model = read_donor(a.rom)
    need(derive_profile(resources, native_main, native_model) == json.loads((PACKAGE / 'profile.json').read_text()),
         'Original native profile changed; no skeleton replacement permitted')
    run = ROOT / 'artifacts/mises/normal-exports' / datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor = run / 'donor'
    donor.mkdir(parents=True)
    (donor / 'main.bin').write_bytes(native_main)
    (donor / 'character.bin').write_bytes(native_model)
    staged, receipt = run / 'staged', run / 'source-export.json'
    command = [str(a.blender), '--background', '--threads', '2', '--disable-autoexec', str(source),
        '--python-exit-code', '1', '--python', str(ROOT / 'scripts/mises/export_normal_source.py'), '--',
        '--template', str(template), '--record-sha256', a.record_sha256, '--donor-dir', str(donor),
        '--output-dir', str(staged), '--receipt', str(receipt)]
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == 'nt' else 0
    AUTH.require_export_process(Path(OWN.__file__))
    with (run / 'export.stdout.log').open('w', encoding='utf-8') as out, (run / 'export.stderr.log').open('w', encoding='utf-8') as err:
        OWN.run_owned_export(command, cwd=ROOT, stdout=out, stderr=err, timeout=a.timeout, check=True, creationflags=flags, ledger=run / 'export-owned-process.json')
    validate_stage(staged, a.record_sha256)
    result = json.loads(receipt.read_text())
    need(result['pass_all'] and result['source_regenerated'] and result['files41_RAW'] == inventory(staged) and
         result['actual_source_quarter_poses'] == 1267 and inventory(PACKAGE) == before and sha(source) == source_before,
         'Actual complete41 regenerated source receipt/canonical preservation failed')
    repeat = None
    if a.assert_match_to:
        first = a.assert_match_to.resolve()
        validate_stage(first, a.record_sha256)
        need(result['files41_RAW'] == inventory(first) == inventory(PACKAGE),
             'Canonical-only repeat must equal first/current in every physical41 RAW byte')
        need(source == (PACKAGE / 'mises.blend').resolve() and template == PACKAGE.resolve(),
             'Repeat must use canonical source and canonical compact record without artifact source overrides')
        repeat = dict(pass_all41_RAW=True, first=str(first), current=str(PACKAGE), repeat=str(staged),
                      package41_RAW=result['files41_RAW'], actual_source_export_sha256=sha(receipt))
        (run / 'canonical-repeat.json').write_text(json.dumps(repeat, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, stage=str(staged), source_export_receipt=str(receipt),
        source_export_receipt_sha256=sha(receipt), native_clips=17, resources=19, installed=False,
        canonical_only_repeat_passed=repeat is not None)))


if __name__ == '__main__':
    main()
