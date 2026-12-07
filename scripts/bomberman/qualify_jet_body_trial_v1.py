"""Existing matched suit gates, then fresh native material checks on the same ROM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--resource', type=Path, required=True)
    p.add_argument('--preview', type=Path, required=True)
    p.add_argument('--reproduced-images', type=Path, required=True)
    a = p.parse_args()
    report_path = a.capture / 'Jet-body-qualification.json'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or report_path.exists():
        raise ValueError('Existing sole lease and fresh qualification required')
    steps = [('existing-seven-and-suit-assets', ROOT / 'scripts/bomberman/qualify_suit_trial_v1.py',
              ['--capture', str(a.capture), '--resource', str(a.resource), '--preview', str(a.preview),
               '--reproduced-images', str(a.reproduced_images)]),
             ('fresh-native-materials', ROOT / 'scripts/bomberman/probe_native_suit_materials_v8.py',
              ['--capture', str(a.capture), '--output', str(a.capture / 'native-materials-v8')])]
    report = dict(passed=False, steps=[], GPU_or_gameplay_accepted=False)
    for name, helper, args in steps:
        digest = hashlib.sha256(helper.read_bytes()).hexdigest()
        with (a.capture / (name + '.stdout.log')).open('wb') as out, (a.capture / (name + '.stderr.log')).open('wb') as err:
            result = subprocess.run([sys.executable, '-B', str(helper), *args], cwd=ROOT,
                                    stdout=out, stderr=err, timeout=1200)
        report['steps'].append(dict(name=name, exit_code=result.returncode, helper_sha256=digest))
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        if result.returncode or digest != hashlib.sha256(helper.read_bytes()).hexdigest():
            raise RuntimeError('Matched shader qualification failed: ' + name)
    report['passed'] = True
    report['rom_sha256'] = hashlib.sha256((a.capture / 'ssb64asm_extra.z64').read_bytes()).hexdigest()
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
