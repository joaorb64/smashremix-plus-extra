"""Scoped public102 compile; exact qualified private ROM/symbol parity required.

Two owned public repeats and both shared generated-output restorations are
mandatory. No installation, canonical source restore, or new native run.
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
from scripts.subzero import entry_low_ready_public_contract_v1 as LP
Q,C,P=LP.Q,LP.C,LP.Q.P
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
    for name in ('first-export','second-export','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Existing sole heavy lease required')
    exports=[real(args.first_export),real(args.second_export)]
    if exports[0]==exports[1]:raise ValueError('Two independently fresh export folders required')
    source=real(exports[1]/'package');selected=LP.guard(source)
    old_slots=set(json.loads(selected['profile']['predecessor_metadata_RAW']['export-manifest.json'])['animations'])
    if len(old_slots)!=59:raise ValueError('Exact baseline public59 animation domain required')
    out=real(args.output,missing=True)
    if (out.exists()or not out.is_relative_to(ROOT/'artifacts/subzero')
            or any(out.is_relative_to(p)or p.is_relative_to(out)for p in exports)):
        raise ValueError('Fresh disjoint public entry build output required')
    LP.complete_pins()
    export_records=[]
    for directory in exports:
        receipt=real(directory/'export.json');raw=receipt.read_bytes();record=json.loads(raw)
        package_view=LP.guard(real(directory/'package'))
        if (record['schema']!='subzero-entry-low-ready-public102-matched-export-v1'
                or record['passed']is not True or record['mode']!='owned-public102-repeat'
                or record['producer_sha256']!=sha(ROOT/'scripts/subzero/export_entry_low_ready_public_v1.py')
                or record['public_contract_sha256']!=sha(Path(LP.__file__))
                or record['private_producer_sha256']!=sha(ROOT/'scripts/subzero/export_entry_low_ready_private_v1.py')
                or record['root_review_sha256']!=LP.ROOT_REVIEW_SHA
                or record['original_private102_manifest_sha256']!=LP.PRIVATE_MANIFEST_SHA
                or record['input102_RAW']!=selected['RAW']
                or record['complete102_RAW']!=package_view['RAW']
                or package_view['RAW']!=selected['RAW']
                or record['private102_RAW']!=selected['private_RAW']
                or record['complete102_RAW_repeat_exact']is not True
                or record['private_source62_fresh_regeneration']is not True
                or record['original97_full_fresh_regeneration']is not True
                or record['all60_original_Actions_preserved']is not True
                or record['all59_current_packets_and_model_Main_RUN_RAW_exact']is not True
                or record['native_or_fresh_public_compile_or_install_accepted']is not False
                or record['inputs_unchanged']is not True):
            raise ValueError('Actual two complete owned-public102 exports required')
        if LP.guard(real(record['input_package']))['RAW']!=selected['RAW']:
            raise ValueError('Owned public export input was altered or private/legacy')
        if any(sha(real(p))!=h for p,h in record['protected_readset_RAW'].items()):
            raise ValueError('Public exporter/source/donor authority changed')
        nested=real(directory/'private-regenerated/export.json')
        if (real(record['actual_nested_private_receipt'])!=nested
                or sha(nested)!=record['actual_nested_private_receipt_sha256']):
            raise ValueError('Actual owned private serializer receipt differs')
        nr=json.loads(nested.read_bytes())
        private_view=Q.guard(real(directory/'private-regenerated/package'))
        if (nr['schema']!='subzero-entry-low-ready-private-matched-export-v1'
                or nr['passed']is not True or nr['mode']!='owned-source62-private-repeat'
                or nr['producer_sha256']!=record['private_producer_sha256']
                or nr['contract_sha256']!=sha(Path(Q.__file__))
                or nr['complete_package_RAW']!=selected['private_RAW']
                or private_view['RAW']!=selected['private_RAW']
                or nr['source_input_RAW']!=selected['private_RAW']
                or nr['original97_fresh_RAW_exact']is not True
                or nr['source62_fresh_geometry_RAW_exact']is not True
                or nr['all60_original_Actions_and_scene_assets_preserved']is not True
                or nr['compiled_native_chain_allocation_GPU_or_install_accepted']is not False
                or nr['protection']['passed']is not True
                or set(nr['original97_metadata_changes'])!=Q.OVERLAYS
                or set(nr['added_paths'])!=Q.ADDITIONS
                or set(nr['all59_current_packets_RAW_exact'])!=old_slots
                or nr['all59_current_packets_RAW_exact']!={slot:selected['RAW']['animations/'+slot+'.bin']for slot in old_slots}):
            raise ValueError('Actual full original97/source62 private regeneration required')
        if any(sha(real(p))!=h for p,h in nr['protected_readset_RAW'].items()):
            raise ValueError('Private serializer source/readset changed')
        export_records.append(dict(directory=str(directory),receipt=str(receipt),receipt_sha256=sha(receipt),
            complete_package_RAW=package_view['RAW'],input_package=record['input_package'],
            nested_private_receipt=str(nested),nested_private_receipt_sha256=sha(nested),
            private_package=str(directory/'private-regenerated/package'),
            export_readset_RAW=record['protected_readset_RAW'],private_export_readset_RAW=nr['protected_readset_RAW']))
    repeat_raw=C.encode(dict(schema='subzero-entry-low-ready-public102-two-actual-exports-v1',
        passed=True,exports=export_records,complete_package_RAW=selected['RAW'],
        native_compiled_heap_GPU_or_install_accepted=False))
    canonical=real(ROOT/'extra_characters/SubZero');before=P.guard(canonical)['RAW']
    if before!=selected['profile']['predecessor97_RAW']:
        raise ValueError('Current canonical97 changed')
    delays = {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helpers = {name: sha(ROOT / name) for name in (
        'scripts/subzero/compile_entry_low_ready_public_v1.py',
        'scripts/subzero/compile_entry_low_ready_private_v1.py',
        'scripts/subzero/entry_low_ready_public_contract_v1.py',
        'scripts/subzero/export_entry_low_ready_public_v1.py',
        'scripts/subzero/entry_low_ready_private_contract_v1.py',
        'scripts/subzero/export_entry_low_ready_private_v1.py',
        'scripts/subzero/export_run_articulated_public_v1.py',
        'scripts/subzero/run_articulated_public_contract_v1.py',
        'character_appender.py', 'patch_extra.bat')}
    out.mkdir(parents=True, exist_ok=False)
    cap, space = out / 'capture', out / 'workspace'
    cap.mkdir()
    space.mkdir()
    package = space / 'extra_characters/SubZero'
    package.parent.mkdir()
    shutil.copytree(source, package)
    shutil.copytree(source, cap / 'inputs')
    if LP.guard(package)['RAW'] != selected['RAW'] or LP.guard(cap / 'inputs')['RAW'] != selected['RAW']:
        raise ValueError('Copied owned public102 inputs differ')
    (cap / 'matched-exports.json').write_bytes(repeat_raw)
    (cap / 'source-inputs.json').write_bytes(C.encode(selected['RAW']))
    shared_outputs = {}
    for filename in ('original_extra.z64','filename_overrides_extra.txt'):
        shared=real(ROOT/'smashremix/roms'/filename,missing=True)
        if shared.exists()and not shared.is_file():
            raise ValueError('Shared generated target is not a regular file: '+filename)
        initial_sha=sha(shared)if shared.is_file()else None
        backup=cap/('shared-before-'+filename)
        if initial_sha:shutil.copy2(shared,backup)
        shared_outputs[filename]=dict(path=str(shared),existed_before=initial_sha is not None,
            before_sha256=initial_sha,backup=str(backup)if initial_sha else None)
    report = dict(schema=LP.PUBLIC_BUILD_SCHEMA,
        passed=False, character='SubZero', installed=False,
        source_inputs_sha256=selected['RAW'], source_manifest_sha256=selected['RAW']['export-manifest.json'],
        repeat_sha256=hashlib.sha256(repeat_raw).hexdigest(), helpers=helpers,
        canonical97_before_RAW=before, baseline_public_ROM_sha256=P.ROM_SHA, source62_sha256=Q.SOURCE62, canonical_InputDelay_SHA=delays,
        shared_generated_outputs=shared_outputs,
        sram_profile='legacy32-scoped-single-character', steps=[],
        expected_ROM_sha256=LP.ROM_SHA,expected_symbols_sha256=LP.SYMBOLS_SHA,
        root_review_sha256=LP.ROOT_REVIEW_SHA,qualified_private_build_sha256=LP.BUILD_SHA,
        qualified_private_manifest_sha256=LP.PRIVATE_MANIFEST_SHA,
        exact_private_ROM_symbols_parity=False,private_native_evidence_retained_by_exact_ROM_symbols_parity=False,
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
        report.update(fighter_id=hex(own),captured_rom=str(rom_path),captured_symbols=str(sym_path),
            rom_sha256=sha(rom_path),symbols_sha256=sha(sym_path),
            file_table_rom_offset=table_position,file_table_count=table_count)
        if report['rom_sha256']!=LP.ROM_SHA or report['symbols_sha256']!=LP.SYMBOLS_SHA:
            raise ValueError('Public ROM/symbol bytes differ from qualified private code; no adoption')
        report.update(passed=True,exact_private_ROM_symbols_parity=True,
            private_native_evidence_retained_by_exact_ROM_symbols_parity=True,
            fighter_id=hex(own), rom=str(rom_path), symbols=str(sym_path),
            captured_rom=str(rom_path), captured_symbols=str(sym_path),
            rom_sha256=sha(rom_path), symbols_sha256=sha(sym_path),
            file_definitions_sha256=sha(cap / 'File.asm'),
            file_table_rom_offset=table_position, file_table_count=table_count,
            file_table_ASM_pointer=table_asm_position,
            processed_package='processed', processed_inputs_sha256=C.inventory(cap / 'processed'),
            active_owned_RUN_sha256=C.NEW_RUN, source60_sha256=C.SOURCE60,
            historical_source59_sha256=C.SOURCE59, source62_scene=Q.SCENE,
            entry_packet_SHA={s:r['sha256']for s,r in Q.ENTRY.items()},
            declared_entry_flags=1,declared_entry_script=0x8013DD68,
            two_actual_export_references=export_records)
    except BaseException as error:
        failure = error
        report.update(passed=False, exception=repr(error), traceback=traceback.format_exc())
    finally:
        protection, errors = {}, []
        # The appender overwrites both fixed generated files through its
        # smashremix junction. Capture/restore each independently under the
        # still-held lease; never restore canonical package/source inputs.
        for filename,state in shared_outputs.items():
            try:
                shared=real(state['path'],missing=True)
                if shared!=ROOT/'smashremix/roms'/filename:
                    raise ValueError('Unexpected shared generated-output path')
                if shared.exists()and not shared.is_file():
                    raise ValueError('Shared generated output became nonregular')
                state['observed_exit_sha256']=sha(shared)if shared.is_file()else None
                if shared.is_file():shutil.copyfile(shared,cap/('shared-observed-exit-'+filename))
                if state['existed_before']:
                    backup=real(state['backup'])
                    if sha(backup)!=state['before_sha256']:
                        raise ValueError('Shared generated-output backup changed')
                    shutil.copy2(backup,shared)
                    restored=sha(shared)==state['before_sha256']
                else:
                    # Only this verified fixed generated filename may be
                    # removed to restore its genuinely absent-before state.
                    if shared.is_file():shared.unlink()
                    restored=not shared.exists()
                state['restored']=restored
                protection['shared_'+filename+'_restored']=restored
            except Exception as error:
                state['restored']=False
                protection['shared_'+filename+'_restored']=False
                errors.append('shared '+filename+': '+repr(error))
        for name, check in (
            ('canonical97_RAW_exact', lambda: C.inventory(canonical) == before),
            ('selected_source102_RAW_exact', lambda: LP.guard(source)['RAW'] == selected['RAW']),
            ('copied_source102_RAW_exact', lambda: LP.guard(package)['RAW'] == selected['RAW']),
            ('captured_source102_RAW_exact', lambda: LP.guard(cap / 'inputs')['RAW'] == selected['RAW']),
            ('export_receipts_RAW_exact', lambda: all(sha(Path(r['receipt']))==r['receipt_sha256']for r in export_records)),
            ('export_packages_RAW_exact', lambda: all(LP.guard(Path(r['directory'])/'package')['RAW']==selected['RAW']for r in export_records)),
            ('actual_public_export_inputs_RAW_exact', lambda: all(LP.guard(Path(r['input_package']))['RAW']==selected['RAW']for r in export_records)),
            ('actual_nested_private_packages_RAW_exact', lambda: all(Q.guard(Path(r['private_package']))['RAW']==selected['private_RAW']for r in export_records)),
            ('actual_nested_private_receipts_RAW_exact', lambda: all(sha(Path(r['nested_private_receipt']))==r['nested_private_receipt_sha256']for r in export_records)),
            ('all_source_export_readsets_RAW_exact', lambda: all(sha(Path(p))==h for r in export_records for key in ('export_readset_RAW','private_export_readset_RAW')for p,h in r[key].items())),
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
