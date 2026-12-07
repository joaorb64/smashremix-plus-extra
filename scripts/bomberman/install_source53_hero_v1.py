"""Install the qualified managed set and scene, then prove canonical-source parity.

Complete local backup and file-level rollback preserve the previous package.
This is an advanced development checkpoint, not live gameplay acceptance.
"""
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


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in folder.rglob('*') if p.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--strict-export', type=Path, required=True)
    p.add_argument('--author-report', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh install report/backup required')
    source = a.capture.resolve() / 'inputs'
    if PACKAGE.resolve() != (ROOT / 'extra_characters/Bomberman').resolve() or not a.output.resolve().is_relative_to(ROOT / 'artifacts/bomberman'):
        raise ValueError('Installation/backup path outside the explicit scope')
    build = json.loads((a.capture / 'build.json').read_bytes())
    qualification = json.loads((a.capture / 'qualification-v1/qualification.json').read_bytes())
    if not qualification['passed'] or qualification['rom_sha256'] != build['rom_sha256']:
        raise ValueError('Complete matching qualification required')
    author = json.loads(a.author_report.read_bytes())
    before = inventory(PACKAGE)
    if before != author['baseline_package_RAW']:
        raise ValueError('Preserve a changed canonical package; review before installation')
    manifest = json.loads((source / 'source-manifest.json').read_bytes())
    strict = Path(json.loads((a.strict_export / 'export.json').read_bytes())['stage'])
    if (strict / 'source-manifest.json').read_bytes() != (source / 'source-manifest.json').read_bytes():
        raise ValueError('Strict current producer manifest differs from compiled subject')
    names = set(manifest['files']) | {'source-manifest.json', 'bomberman.blend'}
    if sha(source / 'bomberman.blend') != manifest['blend_sha256']:
        raise ValueError('Exact qualified saved scene required')
    for name, digest in manifest['files'].items():
        if sha(source / name) != digest or sha(strict / name) != digest:
            raise ValueError('Current producer/compiled payload differs: ' + name)
    for name in names:
        if not (source / name).resolve().is_relative_to(source) or not (PACKAGE / name).resolve().is_relative_to(PACKAGE):
            raise ValueError('Invalid managed source/destination')
    a.output.mkdir(parents=True)
    backup = a.output / 'previous253'
    shutil.copytree(PACKAGE, backup)
    if inventory(backup) != before:
        raise ValueError('Complete backup differs')
    report = dict(schema='bomberman-qualified-source53-Hero-install-v1', installed=False,
                  qualified_ROM_sha256=build['rom_sha256'], backup=str(backup.resolve()),
                  before253_RAW=before, source_blend_sha256=manifest['blend_sha256'],
                  managed_payloads=len(manifest['files']), gameplay_or_GPU_accepted=False)
    try:
        for name in sorted(names):
            destination = PACKAGE / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, destination)
            if sha(destination) != sha(source / name):
                raise ValueError('Installed copy differs: ' + name)
        # No staged proof JSON, logs, historical archives or renders are copied.
        # Everything outside the declared managed set and scene stays exact.
        if any(sha(PACKAGE / name) != digest for name, digest in before.items() if name not in names):
            raise ValueError('Unrelated canonical file changed')
        repeat = a.output / 'canonical-export'
        argv = [sys.executable, '-B', str(ROOT / 'scripts/bomberman/export_v5.py'),
                '--output', str(repeat.resolve()), '--bomb-profile', 'hero']
        with (a.output / 'canonical-export.stdout.log').open('wb') as out, (a.output / 'canonical-export.stderr.log').open('wb') as err:
            result = subprocess.run(argv, cwd=ROOT, stdout=out, stderr=err, timeout=1200)
        if result.returncode:
            raise RuntimeError('Canonical-only source export failed')
        produced = repeat / 'Bomberman'
        if (produced / 'source-manifest.json').read_bytes() != (source / 'source-manifest.json').read_bytes():
            raise ValueError('Canonical source does not reproduce matching manifest')
        if any((produced / name).read_bytes() != (source / name).read_bytes() for name in manifest['files']):
            raise ValueError('Canonical source does not reproduce every managed payload')
        report.update(installed=True, canonical_only_export_RAW_exact=True,
                      current_physical_files=len(inventory(PACKAGE)), after_RAW=inventory(PACKAGE),
                      deliberately_excluded_staging_proof='grabs-source.json')
    except BaseException:
        for name in names:
            destination = PACKAGE / name
            if name in before:
                shutil.copyfile(backup / name, destination)
            else:
                destination.unlink(missing_ok=True)
        report.update(rolled_back=True, rollback_RAW_exact=inventory(PACKAGE) == before)
        (a.output / 'installation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        raise
    (a.output / 'installation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('before253_RAW', 'after_RAW')}), flush=True)


if __name__ == '__main__':
    main()
