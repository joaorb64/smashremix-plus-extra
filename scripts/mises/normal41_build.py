"""Scoped matched41 public branch; all29 cases/19 Files/native98 heap/boot.

Invoked by the existing public Mises wrapper under its existing sole lease.
No install or source-study fallback. Latest/qualified is written only at end.
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises import normal41_contract as C
from scripts.mises import normal41_build_support as B
from scripts.mises import normal41_pipeline as P
from scripts.mises.signature_data import IMPLEMENTED


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--skip-export', action='store_true')
    p.add_argument('--backup27', type=Path, required=True)
    p.add_argument('--repeat', type=Path)
    p.add_argument('--repeat-sha256')
    a = p.parse_args()
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing public Mises sole lease required')
    C.guard(C.PACKAGE)
    B.case_inventory()
    started = datetime.now(timezone.utc)
    if a.skip_export:
        C.need(a.repeat is not None and a.repeat_sha256 is not None,
            'Matched41 SkipExport requires actual installed-canonical repeat and explicit hash')
        repeat, repeat_sha = a.repeat.resolve(), a.repeat_sha256
    else:
        C.need(a.repeat is None and a.repeat_sha256 is None, 'Routine build creates its own actual canonical41 repeat')
        actual = P.run(SimpleNamespace(create_if_missing=False, refresh_identity=False, correct_reviewed_nose=False,
            blend=C.PACKAGE / 'mises.blend', bindings=C.PACKAGE / 'animation_sources.json',
            rom=ROOT / 'smashremix/roms/original.z64', timeout=900,
            blender=Path(os.getenv('BLENDER_EXE', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))))
        repeat = Path(actual['stage_report'])
        repeat_sha = C.sha(repeat)
    folder = ROOT / 'artifacts/mises/builds' / started.strftime('%Y%m%d-%H%M%S-%f')
    record = B.begin_snapshot(C.PACKAGE, folder, repeat, repeat_sha, a.backup27)
    build = dict(record)
    build.update(character='Mises', custom_moves=list(IMPLEMENTED), started_utc=started.isoformat(),
        source_inputs_sha256=C.sha(folder / 'source-inputs.json'), status='matched41_start_frozen_all29_pending',
        canonical_inputdelay_sha256=C.CANONICAL_INPUT_DELAY, all_gates_passed=False)
    env = dict(os.environ, PYTHONUNBUFFERED='1', OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)
    steps = []
    def save():
        (folder / 'build.json').write_bytes(C.encode(build))
    def step(name, command, timeout):
        B.assert_frozen(C.PACKAGE, folder, record)
        begin, code = time.monotonic(), None
        print('Mises matched41 ' + name + ' start ' + datetime.now(timezone.utc).isoformat(), flush=True)
        try:
            with (folder / (name + '.stdout.log')).open('w') as stdout, (folder / (name + '.stderr.log')).open('w') as stderr:
                child = subprocess.run(command, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, timeout=timeout, creationflags=flags)
                code = child.returncode
        finally:
            steps.append(dict(name=name, argv=command, returncode=code, seconds=time.monotonic() - begin, timeout_seconds=timeout,
                stdout_sha256=C.sha(folder / (name + '.stdout.log')), stderr_sha256=C.sha(folder / (name + '.stderr.log'))))
            (folder / 'normal41-build-steps.json').write_bytes(C.encode(dict(steps=steps)))
        B.assert_frozen(C.PACKAGE, folder, record)
        C.need(code == 0, 'Actual Mises matched41 phase failed: ' + name + '; preserve ' + str(folder))
        print('Mises matched41 ' + name + ' passed ' + datetime.now(timezone.utc).isoformat(), flush=True)
    save()
    try:
        step('unit', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_mises*.py', '-v'], 120)
        step('append', [sys.executable, 'character_appender.py', '--single_character', 'Mises'], 600)
        assembling = datetime.now(timezone.utc)
        step('assemble', ['cmd.exe', '/d', '/c', str(ROOT / 'patch_extra.bat')], 600)
        for name in ('ssb64asm_extra.z64', 'output.log', 'logfile.log'):
            path = ROOT / name
            C.need(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= assembling, 'Fresh actual scoped output missing/stale: ' + name)
            shutil.copyfile(path, folder / name)
        shutil.copyfile(ROOT / 'src/File.asm', folder / 'File.asm')
        shutil.copytree(ROOT / 'build/extra_characters/Mises', folder / 'package')
        output = (folder / 'output.log').read_text()
        ids = re.findall(r'^MISES ID:\s*(0x[0-9A-Fa-f]+)', output, re.M)
        C.need(len(ids) == 1 and 'Added Character: MISES' in output, 'Actual fresh Mises identity missing/ambiguous')
        rom, symbols = folder / 'ssb64asm_extra.z64', folder / 'logfile.log'
        build.update(fighter_id=ids[0], rom=str(rom.resolve()), captured_rom=str(rom.resolve()), rom_sha256=C.sha(rom),
            symbols=str(symbols.resolve()), symbols_sha256=C.sha(symbols), file_definitions_sha256=C.sha(folder / 'File.asm'),
            status='matched41_compiled_all29_actual19_native98_pending')
        save()
        step('callbacks', [sys.executable, 'tests/test_mises_runtime.py', '--capture', str(folder)], 600)
        step('normal41-smoke', [sys.executable, 'scripts/mises/normal41_smoke.py', '--capture', str(folder),
            '--output', str(folder / 'normal41-smoke')], 900)
        smoke = folder / 'normal41-smoke/native-normal41-smoke.json'
        step('normal41-callbacks', [sys.executable, 'scripts/mises/normal41_tests.py', '--capture', str(folder),
            '--smoke-proof', str(smoke), '--smoke-sha256', C.sha(smoke), '--output', str(folder / 'normal41-native')], 6000)
        step('normal41-resources', [sys.executable, 'scripts/mises/normal41_compiled.py', '--capture', str(folder),
            '--output', str(folder / 'normal41-resources.json')], 300)
        step('heap', [sys.executable, 'scripts/mises/normal41_heap.py', '--capture', str(folder),
            '--output', str(folder / 'animation-heap.json')], 600)
        step('boot', [sys.executable, 'scripts/blitz/boot_check.py', '--rom', str(rom), '--symbols', str(symbols),
            '--output-dir', str(folder / 'boot-profile')], 180)
        named = B.reconcile(C.PACKAGE, folder, record)
        resources = C.read(folder / 'normal41-resources.json')
        heap, boot = C.read(folder / 'animation-heap.json'), C.read(folder / 'boot-profile/boot.json')
        C.need(resources['pass_all'] and (resources['actual_resource_count'], resources['actual_native_clips'], resources['actual_parameter_bindings']) == (19, 17, 19) and
            resources['complete41_RAW'] == record['source41_RAW'] and heap['native_fighters_scanned'] == 98 and
            heap['all17_owned_animation_Files_scanned'] and heap['all_motion_and_menu_bindings_accounted'] and boot['offline_boot_checks_passed'],
            'Actual all19 Files/native17/source25/native98 allocation/boot required')
        B.assert_frozen(C.PACKAGE, folder, record)
        C.need(C.sha(rom) == build['rom_sha256'] and C.sha(symbols) == build['symbols_sha256'], 'Actual captured ROM/symbols changed during checks')
        qualified = dict(schema='mises-matched41-complete29-offline-qualification-v1', all_gates_passed=True,
            rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'], fighter_id=build['fighter_id'],
            actual_unique_cases=29, actual_data_cases=11, actual_native_cases=18, all_original23_ids_preserved=True,
            all_original12_native_method_AST_exact=True, actual_resources=19, actual_native_clips=17,
            actual_parameter_bindings=19, actual_source_Actions=25, all41_RAW=record['source41_RAW'],
            actual_complete_original27_backup=str(a.backup27.resolve()), historical_capture_source_subset_only=25,
            actual_production_prerequisites_sha256=record['production_prerequisites_sha256'],
            actual_canonical_repeat_sha256=repeat_sha, named_case_reconciliation=named,
            actual_native6_receipt_sha256=C.sha(folder / 'normal41-native/native-normal41-capture.json'),
            actual_native_short_smoke_sha256=C.sha(smoke), actual19_resources_sha256=C.sha(folder / 'normal41-resources.json'),
            actual_native_heap_receipt_sha256=C.sha(folder / 'animation-heap.json'), native_fighters_scanned=98,
            motion_heap_bytes=heap['complete_motion_heap_bytes'], menu_heap_bytes=heap['menu_and_motion_heap_bytes'],
            boot_receipt_sha256=C.sha(folder / 'boot-profile/boot.json'), crc1=boot['crc1'], crc2=boot['crc2'],
            frozen_helpers=record['frozen_helpers'], finished_utc=datetime.now(timezone.utc).isoformat(), GPU_or_live_gameplay_verified=False,
            boundaries=['Actual all29 named source/captured checks,19 resources/17 clips/25 source Actions, native98 allocation and boot only',
                'Real current File/event/predicate/callback context; supplied resource/DObj/matrix-cache/cancel/terrain/verified AV device services remain explicit',
                'Full own11 victim/book48/Size/contact/group gates; source/filter/GPU/gamefeel/full battle and manual acceptance remain separate'])
        receipt = folder / 'normal41-qualification.json'
        receipt.write_bytes(C.encode(qualified))
        build.update(status='matched41_all29_actual19_native98_heap_boot_qualified_offline_gameplay_unverified', all_gates_passed=True,
            actual_unique_cases=29, source_checks=11, native_checks=18, actual_resources=19, actual_native_clips=17,
            qualification=str(receipt.resolve()), qualification_sha256=C.sha(receipt), finished_utc=qualified['finished_utc'])
        save()
        (folder.parent / 'latest-build.json').write_bytes(C.encode(build))
        print(C.encode(build).decode(), flush=True)
        return build
    except BaseException:
        build.update(status='matched41_failed_unqualified', all_gates_passed=False, exception=traceback.format_exc(),
            finished_utc=datetime.now(timezone.utc).isoformat())
        (folder / 'exception.txt').write_text(build['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    run()
