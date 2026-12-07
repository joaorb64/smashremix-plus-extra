"""Reuse completed seven-group receipt; correct baseline asset readback, then native GC."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--preview', type=Path, required=True)
    a = p.parse_args()
    report_path = a.capture / 'Jet-body-qualification-v2.json'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or report_path.exists():
        raise ValueError('Existing sole lease and fresh continuation required')
    receipt = a.capture / 'qualification-v1/qualification.json'
    seven = json.loads(receipt.read_bytes())
    rom_sha = sha(a.capture / 'ssb64asm_extra.z64')
    if not seven['passed'] or seven['rom_sha256'] != rom_sha or len(seven['steps']) != 7 or any(s['exit_code'] or not s['helper_unchanged'] for s in seven['steps']):
        raise ValueError('Same-ROM actual successful seven groups required')
    steps = [('correct-baseline-native-suit-assets', ROOT / 'scripts/bomberman/audit_suit_native_assets_v1.py',
              ['--capture', str(a.capture), '--preview', str(a.preview), '--palettes', str(a.capture / 'inputs/palettes'),
               '--output', str(a.capture / 'native-suit-assets-v2.json')]),
             ('fresh-native-materials', ROOT / 'scripts/bomberman/probe_native_suit_materials_v8.py',
              ['--capture', str(a.capture), '--output', str(a.capture / 'native-materials-v8')])]
    report = dict(passed=False, rom_sha256=rom_sha, steps=[],
        actual_seven_groups_reused_receipt_sha256=sha(receipt),
        failed_pre_suit_baseline_attempt_preserved=True, GPU_or_gameplay_accepted=False)
    for name, helper, args in steps:
        digest = sha(helper)
        with (a.capture / (name + '.stdout.log')).open('wb') as out, (a.capture / (name + '.stderr.log')).open('wb') as err:
            result = subprocess.run([sys.executable, '-B', str(helper), *args], cwd=ROOT,
                                    stdout=out, stderr=err, timeout=300)
        report['steps'].append(dict(name=name, exit_code=result.returncode, helper_sha256=digest))
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        if result.returncode or digest != sha(helper):
            raise RuntimeError('Matched shader continuation failed: ' + name)
    report['passed'] = True
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
