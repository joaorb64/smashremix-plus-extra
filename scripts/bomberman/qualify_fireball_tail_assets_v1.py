"""Serial existing seven-group qualification plus exact native suit asset readback."""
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
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or (a.capture / 'suit-qualification-v1.json').exists():
        raise ValueError('Existing sole lease and fresh qualification required')
    for image in (a.capture / 'inputs/palettes').glob('*.png'):
        if image.read_bytes() != (a.reproduced_images / 'palettes' / image.name).read_bytes():
            raise ValueError('Derived suit image is not reproducible')
    steps = [
        ('seven-groups', ROOT / 'scripts/bomberman/qualify_fireball_tail_v1.py',
         ['--capture', str(a.capture), '--resource', str(a.resource), '--output', str(a.capture / 'qualification-v1')]),
        ('native-suit-assets', ROOT / 'scripts/bomberman/audit_suit_native_assets_v1.py',
         ['--capture', str(a.capture), '--preview', str(a.preview), '--palettes', str(a.capture / 'inputs/palettes'),
          '--output', str(a.capture / 'native-suit-assets-v1.json')]),
    ]
    result = dict(schema='bomberman-matched-six-phase-suit-qualification-v1', passed=False, steps=[],
        native_actor_costume_application_GPU_and_gameplay_accepted=False)
    def save():
        (a.capture / 'suit-qualification-v1.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    save()
    for name, helper, arguments in steps:
        digest = hashlib.sha256(helper.read_bytes()).hexdigest()
        with (a.capture / (name + '.stdout.log')).open('wb') as stdout, (a.capture / (name + '.stderr.log')).open('wb') as stderr:
            proc = subprocess.run([sys.executable, '-B', str(helper), *arguments], cwd=ROOT,
                                  stdout=stdout, stderr=stderr, timeout=900)
        result['steps'].append(dict(name=name, helper_sha256=digest, exit_code=proc.returncode))
        save()
        if proc.returncode or hashlib.sha256(helper.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Qualification failed: ' + name)
    result['passed'] = True
    result['rom_sha256'] = hashlib.sha256((a.capture / 'ssb64asm_extra.z64').read_bytes()).hexdigest()
    save()
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
