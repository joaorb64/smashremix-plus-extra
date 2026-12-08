"""Capture public97 and require exact qualified private ROM/symbol parity.

Consumes the actual full two-repeat/refusal review, not a private-study proof.
The frozen private compiler is unchanged. This builds only; no native calls.
"""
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
from scripts.subzero import run_articulated_public_contract_v1 as P
from scripts.subzero import audit_run_articulated_public_v1 as AUD

AUDITOR_SHA = '7ba65cda56c9826a0425e2a23f483333e27e58e08703ed0f9b2b27ddb4de74a6'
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
        raise ValueError('Fresh public Sub-Zero build output required')
    if out.is_relative_to(source) or source.is_relative_to(out):
        raise ValueError('Build output overlaps source')
    repeat_raw = repeat_path.read_bytes()
    repeat = json.loads(repeat_raw)
    selected = P.guard(source)
    if (sha(Path(AUD.__file__)) != AUDITOR_SHA
            or repeat['schema'] != 'subzero-run-articulated-public97-refusal-repeat-review-v1'
            or repeat['passed'] is not True
            or repeat['mode'] != 'refusals_and_two_fresh_repeats'
            or repeat['two_fresh_public_repeats_accepted'] is not True
            or repeat['stage97_RAW'] != selected['RAW']
            or repeat['root_review_sha256'] != P.ROOT_REVIEW_SHA
            or repeat['input_packages_unchanged'] is not True
            or repeat['helpers_receipts_unchanged'] is not True
            or repeat['new_native_build_install_RSP_GPU_or_manual_execution'] is not False):
        raise ValueError('Actual complete two-fresh-public-repeat/refusal review required')
    if [r['name'] for r in repeat['refusal_controls']] != [
            'wrong_current_marker','stale_embedded_review_even_with_updated_local_digest',
            'historical_private_approval_cannot_be_rewritten'] or any(
            r['rejected'] is not True for r in repeat['refusal_controls']):
        raise ValueError('Actual three public refusal controls are missing')
    audit_key = str(Path(AUD.__file__))
    if repeat['helper_receipt_RAW'][audit_key] != AUDITOR_SHA:
        raise ValueError('Two-repeat review used another audit helper')
    repeat_references = {}
    for key in ('repeat1','repeat2'):
        record = repeat[key]
        repeat_package,receipt = real(record['package']),real(record['receipt'])
        if (P.guard(repeat_package)['RAW'] != selected['RAW']
                or sha(receipt) != record['receipt_sha256']
                or record['complete97_RAW'] != selected['RAW']):
            raise ValueError('Referenced actual public repeat inputs/receipts changed')
        verified = AUD.review_repeat(repeat_package,receipt,selected['RAW'],selected)
        if C.encode(verified) != C.encode(record):
            raise ValueError('Actual public export review no longer reproduces its full record')
        repeat_references[key] = dict(package=str(repeat_package),receipt=str(receipt),
            receipt_sha256=sha(receipt))
    if repeat_references['repeat1']['package'] == repeat_references['repeat2']['package']:
        raise ValueError('Two independently fresh public repeat outputs required')
    canonical = real(ROOT / 'extra_characters/SubZero')
    before = C.inventory(canonical)
    if before != selected['profile']['predecessor95_RAW']:
        raise ValueError('Complete canonical95 changed')
    delays = {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helpers = {name: sha(ROOT / name) for name in (
        'scripts/subzero/compile_run_articulated_public_v1.py',
        'scripts/subzero/run_articulated_private_contract_v1.py',
        'scripts/subzero/run_articulated_public_contract_v1.py',
        'scripts/subzero/audit_run_articulated_public_v1.py',
        'scripts/subzero/export_run_articulated_public_v1.py',
        'character_appender.py', 'patch_extra.bat')}
    out.mkdir(parents=True, exist_ok=False)
    cap, space = out / 'capture', out / 'workspace'
    cap.mkdir()
    space.mkdir()
    package = space / 'extra_characters/SubZero'
    package.parent.mkdir()
    shutil.copytree(source, package)
    shutil.copytree(source, cap / 'inputs')
    if P.guard(package)['RAW'] != selected['RAW'] or P.guard(cap / 'inputs')['RAW'] != selected['RAW']:
        raise ValueError('Copied public97 inputs differ')
    (cap / 'matched-repeat.json').write_bytes(repeat_raw)
    (cap / 'source-inputs.json').write_bytes(C.encode(selected['RAW']))
    shared = real(ROOT / 'smashremix/roms/original_extra.z64', missing=True)
    if shared.exists() and not shared.is_file():
        raise ValueError('Shared generated ROM target is not a regular file')
    shared_before = sha(shared) if shared.is_file() else None
    if shared_before:
        shutil.copy2(shared, cap / 'shared-original_extra-before.z64')
    report = dict(schema='subzero-run-articulated-public97-compiled-capture-v1',
        passed=False, character='SubZero', installed=False,
        source_inputs_sha256=selected['RAW'], source_manifest_sha256=selected['RAW']['export-manifest.json'],
        repeat_sha256=hashlib.sha256(repeat_raw).hexdigest(), helpers=helpers,
        actual_public_repeat_references=repeat_references,
        historical_private_build_sha256=P.BUILD_SHA,
        historical_private_source97_manifest_sha256=P.COMPILED_SOURCE97_MANIFEST_SHA,
        expected_ROM_sha256=P.ROM_SHA, expected_symbols_sha256=P.SYMBOLS_SHA,
        root_review_sha256=P.ROOT_REVIEW_SHA,
        exact_private_ROM_symbols_parity=False,
        historical_native_parser_evidence_retained_by_exact_parity=False,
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
                raise ValueError('Public scoped build failed: ' + name)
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
        report.update(fighter_id=hex(own),rom=str(rom_path),symbols=str(sym_path),
            captured_rom=str(rom_path),captured_symbols=str(sym_path),
            rom_sha256=sha(rom_path),symbols_sha256=sha(sym_path))
        if report['rom_sha256'] != P.ROM_SHA or report['symbols_sha256'] != P.SYMBOLS_SHA:
            raise ValueError('Public compiled ROM/symbols differ from qualified private capture; retain new negative')
        report.update(passed=True, exact_private_ROM_symbols_parity=True,
            historical_native_parser_evidence_retained_by_exact_parity=True, fighter_id=hex(own), rom=str(rom_path), symbols=str(sym_path),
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
            else:
                # Restore a genuinely absent generated output only at this
                # fixed verified path. No source or recursive deletion.
                expected_shared = ROOT / 'smashremix/roms/original_extra.z64'
                if shared != expected_shared:
                    raise ValueError('Unexpected shared generated ROM path')
                if shared.is_file():
                    shared.unlink()
                protection['shared_generated_output_restored'] = not shared.exists()
        except Exception as error:
            errors.append('shared output: ' + repr(error))
        for name, check in (
            ('canonical95_RAW_exact', lambda: C.inventory(canonical) == before),
            ('selected_source97_RAW_exact', lambda: P.guard(source)['RAW'] == selected['RAW']),
            ('copied_source97_RAW_exact', lambda: P.guard(package)['RAW'] == selected['RAW']),
            ('captured_source97_RAW_exact', lambda: P.guard(cap / 'inputs')['RAW'] == selected['RAW']),
            ('repeat_RAW_exact', lambda: repeat_path.read_bytes() == repeat_raw),
            ('actual_export_receipts_RAW_exact', lambda: all(sha(Path(r['receipt'])) == r['receipt_sha256'] for r in repeat_references.values())),
            ('actual_repeat_packages_RAW_exact', lambda: all(P.guard(Path(r['package']))['RAW'] == selected['RAW'] for r in repeat_references.values())),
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
                failure = ValueError('Public build input/output protection failed')
        (cap / 'build.json').write_bytes(C.encode(report))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(json.dumps({k: report[k] for k in ('passed', 'fighter_id', 'rom_sha256', 'symbols_sha256')}), flush=True)


if __name__ == '__main__':
    main()
