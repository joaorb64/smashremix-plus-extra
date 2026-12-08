"""Capture a source-matched private97 build; never install or launch it."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import run_articulated_private_contract_v1 as C
from tests.blitz_mips import CompiledRom, symbols
from SSB import N64, SSBtbl, fetch


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def real(path, missing=False):
    path = Path(path).absolute()
    for item in reversed([path, *path.parents]):
        if not item.exists():
            if missing:
                continue
            raise ValueError('Missing owned path: ' + str(item))
        info = item.lstat()
        if item.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Reparse path is not an owned source/output: ' + str(item))
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repeat', 'package', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing sole heavy lease required')
    source = real(args.package)
    repeat_path = real(args.repeat)
    out = real(args.output, missing=True)
    if out.exists() or not out.is_relative_to(ROOT / 'artifacts/subzero'):
        raise ValueError('Fresh private Sub-Zero build output required')
    if out.is_relative_to(source) or source.is_relative_to(out):
        raise ValueError('Build output overlaps source')
    repeat_raw = repeat_path.read_bytes()
    repeat = json.loads(repeat_raw)
    selected = C.guard(source)
    if (repeat['schema'] != 'subzero-private97-two-fresh-owned-source-exports-root-v2'
            or repeat['passed'] is not True or repeat['actual_independent_exports'] != 2
            or repeat['full97_RAW_exact'] != selected['RAW']
            or repeat['compiled_native_public_or_install_accepted'] is not False):
        raise ValueError('Actual two independent matching private97 exports required')
    canonical = real(ROOT / 'extra_characters/SubZero')
    before = C.inventory(canonical)
    if before != selected['profile']['predecessor95_RAW']:
        raise ValueError('Complete canonical95 changed')
    delays = {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helpers = {name: sha(ROOT / name) for name in (
        'scripts/subzero/compile_run_articulated_private_v1.py',
        'scripts/subzero/run_articulated_private_contract_v1.py',
        'character_appender.py', 'patch_extra.bat')}
    out.mkdir(parents=True, exist_ok=False)
    cap, space = out / 'capture', out / 'workspace'
    cap.mkdir()
    space.mkdir()
    package = space / 'extra_characters/SubZero'
    package.parent.mkdir()
    shutil.copytree(source, package)
    shutil.copytree(source, cap / 'inputs')
    if C.guard(package)['RAW'] != selected['RAW'] or C.guard(cap / 'inputs')['RAW'] != selected['RAW']:
        raise ValueError('Copied private97 inputs differ')
    (cap / 'matched-repeat.json').write_bytes(repeat_raw)
    (cap / 'source-inputs.json').write_bytes(C.encode(selected['RAW']))
    shared = real(ROOT / 'smashremix/roms/original_extra.z64', missing=True)
    shared_before = sha(shared) if shared.is_file() else None
    if shared_before:
        shutil.copy2(shared, cap / 'shared-original_extra-before.z64')
    report = dict(schema='subzero-run-articulated-private97-compiled-capture-v1',
        passed=False, character='SubZero', installed=False,
        source_inputs_sha256=selected['RAW'], source_manifest_sha256=selected['RAW']['export-manifest.json'],
        repeat_sha256=hashlib.sha256(repeat_raw).hexdigest(), helpers=helpers,
        canonical95_before_RAW=before, canonical_InputDelay_SHA=delays,
        shared_original_extra_before_sha256=shared_before,
        sram_profile='legacy32-scoped-single-character', steps=[],
        native_heap_player_GPU_or_gameplay_qualified=False)
    failure = None
    try:
        for name in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics',
                     'extra_music', 'extra_toggles', 'extra_stages'):
            subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(space / name), str(ROOT / name)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
        started = datetime.now(timezone.utc)
        commands = (
            ('append', [sys.executable, '-B', str(ROOT / 'character_appender.py'),
                        '--single_character', 'SubZero', '--sram-profile', 'legacy32']),
            ('assemble', ['cmd.exe', '/d', '/c', str(ROOT / 'patch_extra.bat')]))
        for name, argv in commands:
            with (cap / (name + '.stdout.log')).open('wb') as stdout, (cap / (name + '.stderr.log')).open('wb') as stderr:
                # The existing sole outer lease bounds the entire process tree.
                result = subprocess.run(argv, cwd=space, stdout=stdout, stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(name=name, argv=argv, exit_code=result.returncode))
            print(json.dumps(report['steps'][-1]), flush=True)
            if result.returncode:
                raise ValueError('Private scoped build failed: ' + name)
        for filename, target in (('ssb64asm_extra.z64', 'ssb64asm_extra.z64'),
                                 ('logfile.log', 'symbols.log'), ('output.log', 'output.log')):
            path = space / filename
            if datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) < started:
                raise ValueError('Stale generated build output: ' + filename)
            shutil.copyfile(path, cap / target)
        shutil.copytree(space / 'build/extra_characters/SubZero', cap / 'processed')
        shutil.copytree(space / 'src', cap / 'generated-src')
        for name in ('File.asm', 'Character.asm', 'CharacterSelect.asm', 'TagTeam.asm', 'FGM.asm', 'SRAM.asm'):
            shutil.copyfile(space / 'src' / name, cap / name)
        rom_path, sym_path = cap / 'ssb64asm_extra.z64', cap / 'symbols.log'
        rom, labels = CompiledRom(rom_path), symbols(sym_path)
        image = N64(rom.data)
        table_position = fetch(image, 0x41F08)
        table_asm_position = image.getASMvalue(0x527E4, 0x527F4)
        table_count = image.getASMvalue(0x527E8, 0x527F8)
        if (table_position != table_asm_position or not 0 < table_count < 0x10000
                or not 0 < table_position < len(rom.data) - (table_count + 1) * 12):
            raise ValueError('Matching compiled File table pointers/count differ')
        table = SSBtbl.fromROM(image, pos=table_position, num=table_count)
        if len(table) != table_count:
            raise ValueError('Explicit compiled File inventory extent differs')
        own = rom.fighter_id(labels['Character.SUBZERO_character_struct'])
        printed = re.findall(r'^SUBZERO ID: (0x[0-9a-fA-F]+)', (cap / 'output.log').read_text(errors='replace'), re.M)
        if len(printed) != 1 or int(printed[0], 16) != own:
            raise ValueError('Actual compiled fighter ID and registration log differ')
        report.update(passed=True, fighter_id=hex(own), rom=str(rom_path), symbols=str(sym_path),
            captured_rom=str(rom_path), captured_symbols=str(sym_path),
            rom_sha256=sha(rom_path), symbols_sha256=sha(sym_path),
            file_definitions_sha256=sha(cap / 'File.asm'),
            file_table_rom_offset=table_position, file_table_count=table_count,
            file_table_ASM_pointer=table_asm_position,
            processed_package='processed', processed_inputs_sha256=C.inventory(cap / 'processed'),
            active_owned_RUN_sha256=C.NEW_RUN, source60_sha256=C.SOURCE60,
            historical_source59_sha256=C.SOURCE59)
    except BaseException as error:
        failure = error
        report.update(passed=False, exception=repr(error), traceback=traceback.format_exc())
    finally:
        protection, errors = {}, []
        # Only this generated shared file is changed by the existing appender.
        # Preserve its actual build input, then restore the pre-job output under
        # the still-held resource lease. No canonical source is restored blindly.
        try:
            if shared.is_file():
                report['shared_original_extra_built_sha256'] = sha(shared)
                shutil.copyfile(shared, cap / 'shared-original_extra-build-input.z64')
            if shared_before:
                if sha(cap / 'shared-original_extra-before.z64') != shared_before:
                    raise ValueError('Shared generated-output backup changed')
                shutil.copy2(cap / 'shared-original_extra-before.z64', shared)
                protection['shared_generated_output_restored'] = sha(shared) == shared_before
        except Exception as error:
            errors.append('shared output: ' + repr(error))
        for name, check in (
            ('canonical95_RAW_exact', lambda: C.inventory(canonical) == before),
            ('selected_source97_RAW_exact', lambda: C.guard(source)['RAW'] == selected['RAW']),
            ('copied_source97_RAW_exact', lambda: C.guard(package)['RAW'] == selected['RAW']),
            ('captured_source97_RAW_exact', lambda: C.guard(cap / 'inputs')['RAW'] == selected['RAW']),
            ('repeat_RAW_exact', lambda: repeat_path.read_bytes() == repeat_raw),
            ('InputDelay_RAW_exact', lambda: all(sha(ROOT / n) == h for n, h in delays.items())),
            ('declared_helpers_RAW_exact', lambda: all(sha(ROOT / n) == h for n, h in helpers.items()))):
            try:
                protection[name] = check()
            except Exception as error:
                errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=protection, errors=errors,
            passed=not errors and all(protection.values()))
        if not report['final_protection']['passed']:
            report['passed'] = False
            if failure is None:
                failure = ValueError('Private build input/output protection failed')
        (cap / 'build.json').write_bytes(C.encode(report))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(json.dumps({k: report[k] for k in ('passed', 'fighter_id', 'rom_sha256', 'symbols_sha256')}), flush=True)


if __name__ == '__main__':
    main()
