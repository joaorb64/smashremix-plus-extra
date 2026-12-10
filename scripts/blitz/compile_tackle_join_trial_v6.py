"""Scoped actual private123/94 compile, protected shared inputs, no installation.

Requires the genuine source94 study and independent closed fresh83 repeat.
No Blender/export/native CPU job is launched here; append and assembly are the
only children, under the coordinator's existing unnested heavy-resource lease.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import traceback
import uuid

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import tackle_join_source_v6 as T
from scripts.blitz import tackle_join_compiled_v6 as C

SHARED = ('smashremix/roms/original_extra.z64', 'smashremix/roms/filename_overrides_extra.txt')
DELAYS = ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')


def snapshot(root, limit=12000):
    root = O.chain(root); result = {}
    O.need(root.is_dir(), 'Protected input directory missing: ' + str(root))
    for path in sorted(root.rglob('*')):
        O.chain(path); mode = path.lstat().st_mode
        if stat.S_ISREG(mode):
            result[path.relative_to(root).as_posix()] = path.read_bytes()
        else:
            O.need(stat.S_ISDIR(mode), 'Nonregular protected input')
        O.need(len(result) <= limit, 'Protected input inventory exceeds declared bound')
    return result


def hashes(files):
    return {n: O.sha(b) for n, b in files.items()}


def write_new(path, raw):
    path = O.chain(path); path.parent.mkdir(parents=True, exist_ok=True); O.chain(path.parent)
    with path.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    O.need(path.read_bytes() == raw, 'New capture write differs: ' + str(path))


def save(path, value):
    raw = O.canonical(value) + b'\n'; temporary = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
    write_new(temporary, raw); O.chain(path.parent); O.chain(path); os.replace(temporary, path)
    O.need(path.read_bytes() == raw, 'Journal publication differs')


def copy_files(files, destination):
    destination = O.chain(destination)
    O.need(not destination.exists(), 'Fresh capture tree required'); destination.mkdir(parents=True)
    for name, raw in files.items():
        p = PurePosixPath(name)
        O.need(not p.is_absolute() and p.as_posix() == name and all(x not in ('', '.', '..') for x in p.parts)
               and '\\' not in name and ':' not in name, 'Unsafe captured relative path')
        write_new(destination.joinpath(*p.parts), raw)
    O.need(snapshot(destination, max(1, len(files))) == files, 'Captured tree differs')


def helper_files():
    paths = {Path(__file__).absolute(), ROOT / (C.__name__.replace('.', '/') + '.py'),
             ROOT / 'scripts/blitz/probe_native_movement_battle_v1.py',
             ROOT / 'character_appender.py', ROOT / 'patch_extra.bat', ROOT / 'SSB.py',
             ROOT / 'tests/css_native_files.py', ROOT / 'tests/blitz_mips.py',
             ROOT / 'tests/test_css_preview_runtime.py'}
    for folder in ('scripts/blitz', 'scripts/blitz_humanoid', 'smashremix_extra'):
        paths.update((ROOT / folder).rglob('*.py'))
    # The actual appender/assembler consumes the locked base assembly tree.
    paths.update((ROOT / 'smashremix/src').rglob('*.asm'))
    return {p.relative_to(ROOT).as_posix(): O.sha(O.chain(p).read_bytes()) for p in sorted(paths)}


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for n in ('study-root', 'repeat-root', 'parent-capture', 'output'):
        p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--study-sha256', required=True)
    p.add_argument('--repeat-sha256', required=True)
    a = p.parse_args()
    C.require_profile_pin()
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing coordinator sole lease required')
    study_root, repeated, parent, out = map(O.chain, (a.study_root, a.repeat_root, a.parent_capture, a.output))
    canonical = O.chain(ROOT / 'extra_characters/Blitz')
    O.need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/blitz'), 'Fresh own build output required')
    for source in (study_root, repeated, parent, canonical):
        O.need(out != source and out not in source.parents and source not in out.parents,
               'Scoped build overlaps a protected source')
    study_raw = (study_root / 'tackle-study.json').read_bytes(); study = json.loads(study_raw)
    repeat_raw = (repeated / 'repeat.json').read_bytes(); repeat = json.loads(repeat_raw)
    O.need(O.sha(study_raw) == a.study_sha256 and O.sha(repeat_raw) == a.repeat_sha256,
           'Actual source-study and independent-repeat receipt pins required')
    O.need(study['schema'] == 'blitz-private-current92-supported-tackle-join-study-and-matched-export-v6'
           and study['passed'] is True and study['installed'] is False and all(study['protections'].values())
           and study['private_profile_sha256'] == C.PROFILE_SHA and study['all83_fresh_matched'] is True,
           'Actual positive complete source94 study required')
    O.need(repeat['schema'] == 'blitz-private94-supported-owned123-closed-fresh83-repeat-v6'
           and repeat['passed'] is True and repeat['installed'] is False
           and repeat['whole123_RAW_exact'] is True and repeat['all83_fresh_RAW_exact'] is True
           and all(repeat['protections'].values()), 'Actual independently fresh private123 repeat required')
    source = O.chain(repeated / 'Blitz'); subject = T.guard(source, C.PROFILE_SHA)
    first = T.guard(study_root / 'Blitz', C.PROFILE_SHA)
    O.need(subject['inventory'] == first['inventory'] == study['candidate_inventory'] == repeat['candidate_inventory']
           and len(subject['required_inventory']) == 123, 'Whole actual repeated123 source sets differ')
    files = snapshot(source, 124); canonical_before = snapshot(canonical, 124)
    public = O.guard(canonical)
    O.need(public['required_inventory'] == subject['profile']['parent_payload_RAW'],
           'Public current122 differs from the authenticated private94 predecessor')
    for record in (study, repeat):
        O.need(all(O.sha(O.chain(ROOT / n).read_bytes()) == h for n, h in record['helpers'].items()),
               'Executed study/repeat helper closure changed')
    parent_before = snapshot(parent / 'inputs', 124)
    parent_rom = (parent / 'ssb64asm_extra.z64').read_bytes(); parent_symbols = (parent / 'symbols.log').read_bytes()
    O.need(O.sha(parent_rom) == C.PARENT_ROM_SHA and O.sha(parent_symbols) == C.PARENT_SYMBOLS_SHA,
           'Literal current92 same-scope parent required')
    helpers = helper_files(); delays = {n: (ROOT / n).read_bytes() for n in DELAYS}
    O.need(len({O.sha(b) for b in delays.values()}) == 1, 'Both canonical InputDelay copies must match')
    original = ROOT / 'smashremix/roms/original.z64'; original_sha = O.sha(O.chain(original).read_bytes())
    O.need(original_sha == O.ORIGINAL_ROM_SHA, 'Locked original ROM differs')
    shared_before = {n: O.chain(ROOT / n).read_bytes() if (ROOT / n).exists() else None for n in SHARED}
    out.mkdir(parents=True); cap = out / 'capture'; cap.mkdir(); space = out / 'workspace'; space.mkdir()
    package = space / 'extra_characters/Blitz'; shared_written = False
    report = dict(schema=C.SCHEMA, passed=False, installed=False, phase='prepare', steps=[],
        package_sha256=hashes(files), private94_profile_sha256=C.PROFILE_SHA, source_Action_count=94,
        source_required_files=123, parent_capture=str(parent), parent_ROM_sha256=C.PARENT_ROM_SHA,
        parent_symbols_sha256=C.PARENT_SYMBOLS_SHA, study_sha256=a.study_sha256, repeat_sha256=a.repeat_sha256,
        helper_sha256=helpers, canonical122_before=hashes(canonical_before),
        native_or_GPU_or_gameplay_accepted=False, source94_projected_into_owned92=False)
    try:
        copy_files(files, package); copy_files(files, cap / 'inputs')
        write_new(cap / 'source-study.json', study_raw); write_new(cap / 'owned-repeat.json', repeat_raw)
        write_new(cap / 'package-before.json', O.canonical(hashes(files)) + b'\n')
        for n, raw in shared_before.items():
            if raw is not None:
                write_new(out / 'shared-backup' / Path(n).name, raw)
        save(out / 'shared-journal.json', dict(phase='both-backups-complete-before-append',
             files={n: dict(existed=b is not None, sha256=O.sha(b) if b is not None else None)
                    for n, b in shared_before.items()}))
        for n in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics',
                  'extra_music', 'extra_toggles', 'extra_stages'):
            subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(space / n), str(ROOT / n)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
        started = datetime.now(timezone.utc)
        for name, argv in (
                ('append', [sys.executable, '-B', str(ROOT / 'character_appender.py'), '--single_character', 'Blitz']),
                ('assemble', ['cmd.exe', '/d', '/c', str(ROOT / 'patch_extra.bat')])):
            report['phase'] = name; save(cap / 'build.json', report); shared_written = True
            with (cap / (name + '.stdout.log')).open('xb') as stdout, (cap / (name + '.stderr.log')).open('xb') as stderr:
                child = subprocess.run(argv, cwd=space, stdout=stdout, stderr=stderr,
                    env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=name, exit_code=child.returncode))
            O.need(child.returncode == 0, 'Scoped ' + name + ' failed; retained logs')
        report['phase'] = 'capture'
        for n, dest in (('ssb64asm_extra.z64', 'ssb64asm_extra.z64'), ('logfile.log', 'symbols.log'), ('output.log', 'output.log')):
            path = O.chain(space / n)
            O.need(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= started, 'Stale scoped output')
            write_new(cap / dest, path.read_bytes())
        generated = snapshot(space / 'src'); copy_files(generated, cap / 'generated-src')
        for n in C.GENERATED:
            write_new(cap / n, generated[n])
        write_new(cap / 'generated-main.asm', (space / 'main.asm').read_bytes())
        processed = snapshot(space / 'build/extra_characters/Blitz', 2048)
        copy_files(processed, cap / 'processed-Blitz')
        readback, records = C.inspect(cap, parent)
        save(cap / 'compiled-readback.json', readback)
        save(cap / 'actual-File-table.json', records)
        O.need(generated['InputDelay.asm'] == delays['src/InputDelay.asm'], 'Generated InputDelay differs')
        report.update(passed=True, phase='complete', fighter_id=readback['fighter_id'],
            rom_sha256=readback['ROM_sha256'], symbols_sha256=readback['symbols_sha256'],
            captured_rom=str(cap / 'ssb64asm_extra.z64'), symbols=str(cap / 'symbols.log'),
            processed_package=str(cap / 'processed-Blitz'), generated_src_RAW=hashes(generated),
            processed_package_RAW=hashes(processed), compiled_readback_sha256=O.sha((cap / 'compiled-readback.json').read_bytes()),
            actual_File_table_sha256=O.sha((cap / 'actual-File-table.json').read_bytes()))
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        primary = sys.exc_info()[1]; checks = {}; errors = []
        for n, raw in shared_before.items():
            try:
                path = O.chain(ROOT / n); current = path.read_bytes() if path.exists() else None
                if shared_written and current is not None:
                    write_new(out / 'shared-after-build' / Path(n).name, current)
                if current != raw:
                    O.need(shared_written, 'Shared input changed before our child')
                    if raw is None:
                        path.unlink()
                    else:
                        temporary = path.with_name('.blitz94-restore-' + uuid.uuid4().hex + '.tmp')
                        write_new(temporary, raw); os.replace(temporary, path)
                checks['shared_restored:' + n] = (path.read_bytes() if path.exists() else None) == raw
            except Exception as e:
                checks['shared_restored:' + n] = False; errors.append(n + ': ' + repr(e))
        predicates = {
            'canonical122_unchanged': lambda: snapshot(canonical, 124) == canonical_before,
            'actual_private123_source_unchanged': lambda: snapshot(source, 124) == files,
            'private_workspace_source_unchanged': lambda: not package.exists() or snapshot(package, 124) == files,
            'actual_study_and_repeat_unchanged': lambda: (study_root / 'tackle-study.json').read_bytes() == study_raw
                and (repeated / 'repeat.json').read_bytes() == repeat_raw,
            'parent_inputs_and_ROM_symbols_unchanged': lambda: snapshot(parent / 'inputs', 124) == parent_before
                and (parent / 'ssb64asm_extra.z64').read_bytes() == parent_rom and (parent / 'symbols.log').read_bytes() == parent_symbols,
            'declared_helpers_unchanged': lambda: all(O.sha(O.chain(ROOT / n).read_bytes()) == h for n, h in helpers.items()),
            'both_InputDelay_unchanged': lambda: all((ROOT / n).read_bytes() == b for n, b in delays.items()),
            'locked_original_ROM_unchanged': lambda: O.sha(original.read_bytes()) == original_sha,
        }
        for name, predicate in predicates.items():
            try:
                checks[name] = bool(predicate())
            except Exception as e:
                checks[name] = False; errors.append(name + ': ' + repr(e))
        report['final_protection'] = dict(checks=checks, errors=errors,
            all_exact=len(checks) == len(SHARED) + len(predicates) and all(checks.values()) and not errors)
        report['passed'] = report['passed'] and report['final_protection']['all_exact']
        save(cap / 'build.json', report)
        save(out / 'shared-journal.json', dict(phase='restored' if all(checks.get('shared_restored:' + n, False) for n in SHARED)
             else 'recovery-required', checks=checks, errors=errors, child_may_have_written=shared_written,
             hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None:
            O.need(report['passed'], 'Private94 scoped compile/protection failed')
    print(json.dumps(dict(passed=True, ROM_sha256=report['rom_sha256'], symbols_sha256=report['symbols_sha256'],
                          fighter_id=report['fighter_id'], capture=str(cap), new_native_playback=False)))


if __name__ == '__main__':
    main()
