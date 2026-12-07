"""Install the qualified matched suit package, then verify canonical-only export."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Bomberman'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh installation output required')
    suite = json.loads((a.capture / 'suit-qualification-v1.json').read_bytes())
    native = json.loads((a.capture / 'native-suit-assets-v1.json').read_bytes())
    rom_sha = sha(a.capture / 'ssb64asm_extra.z64')
    if not suite['passed'] or not native['passed'] or suite['rom_sha256'] != rom_sha or native['rom_sha256'] != rom_sha:
        raise ValueError('Actual complete exact-ROM suit qualification required')
    inputs = a.capture / 'inputs'
    if inventory(inputs) != json.loads((a.capture / 'source-inputs.json').read_bytes()):
        raise ValueError('Captured source inputs changed')
    manifest = json.loads((inputs / 'source-manifest.json').read_bytes())
    if len(manifest['files']) != 224 or sha(inputs / 'bomberman.blend') != manifest['blend_sha256']:
        raise ValueError('Exact matched source53/224 payloads required')
    before = inventory(PACKAGE)
    a.output.mkdir(parents=True)
    backup = a.output / 'previous260'
    shutil.copytree(PACKAGE, backup)
    if inventory(backup) != before:
        raise ValueError('Full previous package backup differs')
    changed = list(manifest['files']) + ['source-manifest.json', 'bomberman.blend'] + [f'palettes/suit-c{i}.png' for i in range(1, 5)]
    report = dict(schema='bomberman-qualified-suit-install-v1', installed=False,
        rom_sha256=rom_sha, before_RAW=before, backup=str(backup.resolve()),
        actual_native_actor_costume_GPU_and_gameplay_accepted=False)
    def save():
        (a.output / 'installation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    save()
    try:
        for name in changed:
            src, dst = inputs / name, PACKAGE / name
            if name in manifest['files'] and sha(src) != manifest['files'][name]:
                raise ValueError('Matched managed source changed: ' + name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        after = inventory(PACKAGE)
        if any(after.get(n) != v for n, v in before.items() if n not in changed):
            raise ValueError('Unrelated canonical package file changed')
        argv = [sys.executable, '-B', str(ROOT / 'scripts/bomberman/export.py'), '--output', str((a.output / 'canonical-export').resolve())]
        with (a.output / 'canonical-export.stdout.log').open('wb') as stdout, (a.output / 'canonical-export.stderr.log').open('wb') as stderr:
            proc = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=900)
        if proc.returncode:
            raise RuntimeError('Canonical-only producer failed')
        fresh = a.output / 'canonical-export/Bomberman'
        if any((fresh / n).read_bytes() != (inputs / n).read_bytes() for n in list(manifest['files']) + ['source-manifest.json']):
            raise ValueError('Canonical-only224-file/manifest parity failed')
        if inventory(PACKAGE) != after:
            raise ValueError('Canonical-only producer mutated its source package')
        report.update(installed=True, canonical_only_224_and_manifest_RAW_exact=True,
                      after_RAW=after, source_blend_sha256=sha(PACKAGE / 'bomberman.blend'))
        save()
    except Exception:
        for name in changed:
            dst = PACKAGE / name
            if name in before:
                shutil.copyfile(backup / name, dst)
            elif dst.exists():
                dst.unlink()
        report['rollback_RAW_exact'] = inventory(PACKAGE) == before
        save()
        raise
    print(json.dumps({k: v for k, v in report.items() if k not in ('before_RAW', 'after_RAW')}), flush=True)


if __name__ == '__main__':
    main()
