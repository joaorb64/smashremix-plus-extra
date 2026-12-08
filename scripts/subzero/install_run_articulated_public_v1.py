"""Adopt the qualified incremental RUN97 with a complete95 backup and repeat.

This changes only three overlays and two owned-source additions. It never
launches an emulator. The existing outer lease owns every child timeout.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import run_articulated_private_contract_v1 as C
from scripts.subzero import run_articulated_public_contract_v1 as P


def real(value, missing=False):
    value = Path(value).absolute()
    for parent in reversed([value, *value.parents]):
        if not parent.exists() and missing:
            continue
        info = parent.lstat()
        if parent.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('An owned regular path is required: ' + str(parent))
    return value


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic(path, raw):
    path = real(path, missing=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=path.name + '.', suffix='.installing', dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(raw)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'capture', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing sole heavy lease required')
    source, capture, out = real(args.package), real(args.capture), real(args.output, missing=True)
    canonical = real(ROOT/'extra_characters/SubZero')
    if out.exists() or not out.is_relative_to(ROOT/'artifacts/subzero'):
        raise ValueError('Fresh owned backup/report directory required')
    if any(out.is_relative_to(p) or p.is_relative_to(out) for p in (source, capture, canonical)):
        raise ValueError('Backup/report directory overlaps an input')
    selected = P.guard(source)
    metadata_raw = (capture/'build.json').read_bytes()
    metadata = json.loads(metadata_raw)
    if (metadata['schema'] != 'subzero-run-articulated-public97-compiled-capture-v1'
            or metadata['passed'] is not True or metadata['exact_private_ROM_symbols_parity'] is not True
            or metadata['source_inputs_sha256'] != selected['RAW']
            or metadata['rom_sha256'] != P.ROM_SHA or metadata['symbols_sha256'] != P.SYMBOLS_SHA
            or metadata['final_protection']['passed'] is not True
            or P.guard(capture/'inputs')['RAW'] != selected['RAW']
            or digest(capture/'ssb64asm_extra.z64') != P.ROM_SHA
            or digest(capture/'symbols.log') != P.SYMBOLS_SHA):
        raise ValueError('Actual complete compiled public97 parity/protection required')
    before = C.inventory(canonical)
    if before != selected['profile']['predecessor95_RAW']:
        raise ValueError('Complete canonical95 predecessor differs')
    C.LEGACY.outer_guard(canonical)
    changed = sorted(n for n, value in selected['RAW'].items() if before.get(n) != value)
    if set(changed) != C.OVERLAYS | C.ADDITIONS:
        raise ValueError('Only three overlays and two additions may be adopted')
    delays = {name: digest(ROOT/name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if delays != metadata['canonical_InputDelay_SHA'] or len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay differs from the exact compiled capture')
    protected = {str(p): digest(p) for p in (Path(__file__), Path(C.__file__), Path(P.__file__),
        ROOT/'scripts/subzero_pipeline.py', capture/'build.json',
        ROOT/'src/InputDelay.asm', ROOT/'smashremix/src/InputDelay.asm')}
    out.mkdir(parents=True)
    backup = out/'before95'
    shutil.copytree(canonical, backup)
    if C.inventory(backup) != before:
        raise ValueError('Complete95 backup does not match')
    report = dict(schema='subzero-incremental-public97-protected-adoption-v1', passed=False,
        installed=False, backup=str(backup), before95_RAW=before, selected97_RAW=selected['RAW'],
        changed_paths=changed, compiled_capture_sha256=hashlib.sha256(metadata_raw).hexdigest(),
        ROM_sha256=P.ROM_SHA, symbols_sha256=P.SYMBOLS_SHA,
        full_acting_actor_File_residency_physics_8Mi_RSP_GPU_or_manual_accepted=False)
    written, failure = [], None
    try:
        # Publish the complete current ledger only after every owned payload.
        order = [name for name in changed if name != 'export-manifest.json'] + ['export-manifest.json']
        for name in order:
            atomic(canonical/name, C.safe(source, name).read_bytes())
            written.append(name)
        if P.guard(canonical)['RAW'] != selected['RAW']:
            raise ValueError('Installed complete97 differs')
        argv = [sys.executable, '-B', str(ROOT/'scripts/subzero_pipeline.py'), '--stage-only']
        with (out/'pipeline.stdout.log').open('wb') as stdout, (out/'pipeline.stderr.log').open('wb') as stderr:
            result = subprocess.run(argv, cwd=ROOT, stdout=stdout, stderr=stderr,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        if result.returncode:
            raise ValueError('Canonical public dispatcher repeat failed; see preserved logs')
        lines = (out/'pipeline.stdout.log').read_text().splitlines()
        returned = json.loads(next(line for line in reversed(lines) if line.startswith('{')))
        repeat = real(returned['stage'])
        if (not repeat.is_relative_to(ROOT/'artifacts/subzero/exports')
                or returned['source_blend_sha256'] != C.SOURCE60
                or P.guard(repeat)['RAW'] != selected['RAW']
                or P.guard(canonical)['RAW'] != selected['RAW']):
            raise ValueError('Actual canonical pipeline did not reproduce all97')
        if C.inventory(backup) != before or any(digest(Path(p)) != h for p, h in protected.items()):
            raise ValueError('Backup/helper/InputDelay/capture changed')
        report.update(passed=True, installed=True, routine_pipeline_repeat=returned,
            routine_complete97_RAW_exact=True, original92_physical_paths_exact=True,
            owned_source60_sha256=C.SOURCE60, historical_source59_sha256=C.SOURCE59,
            active_RUN_sha256=C.NEW_RUN, protected_inputs_RAW=protected)
    except BaseException as error:
        failure = error
        report.update(exception=repr(error), traceback=traceback.format_exc())
        # This owned five-path transaction is restored from its exact backup;
        # other character/source files are never replaced or recursively moved.
        for name in reversed(written):
            target = real(canonical/name, missing=True)
            if not target.is_relative_to(canonical):
                raise ValueError('Rollback target escapes canonical package')
            if name in before:
                atomic(target, C.safe(backup, name).read_bytes())
            elif target.is_file():
                target.unlink()
        report['restored_complete95_after_failure'] = C.inventory(canonical) == before
    finally:
        (out/'installation.json').write_bytes(C.encode(report))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(C.encode(dict(passed=True, installed=True, files=97, changed=changed,
        RUN_sha256=C.NEW_RUN, full_actor_GPU_or_manual_accepted=False)).decode())


if __name__ == '__main__':
    main()
