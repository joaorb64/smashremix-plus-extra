"""Scoped source65/private104 build from two actual closed owned-source exports.

No installation or native acceptance. Canonical102, InputDelay and both fixed
shared generated outputs are protected. Run only under the existing sole lease.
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
from scripts.subzero import ground_compact_private_contract_v1 as Q
C,P=Q.C,Q.P
from tests.blitz_mips import CompiledRom, symbols
from SSB import N64, SSBtbl, fetch


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def real(path, missing=False):
    path = Path(os.path.abspath(path))
    for item in reversed([path, *path.parents]):
        if not item.exists():
            if missing:
                continue
            raise ValueError('Missing owned path: ' + str(item))
        info = item.lstat()
        if item.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Reparse path is not an owned source/output: ' + str(item))
    return path


def captured_path(capture, value):
    if type(value) is not str:
        raise ValueError('An actual captured artifact path is required')
    path=Path(value)
    path=real(path if path.is_absolute() else capture/path)
    if not path.is_relative_to(capture):
        raise ValueError('Baseline artifact escapes its explicit capture')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('first-export','second-export','baseline-capture','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--preflight-only',action='store_true',
        help='Validate actual exports/baseline/protection read sets without creating output or running a build')
    args=parser.parse_args()
    if not args.preflight_only and os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Existing sole heavy lease required')
    exports=[real(args.first_export),real(args.second_export)]
    if (exports[0]==exports[1] or exports[0].is_relative_to(exports[1])
            or exports[1].is_relative_to(exports[0])):
        raise ValueError('Two independently fresh disjoint export folders required')
    source=real(exports[1]/'package');selected=Q.guard(source)
    old_bindings=json.loads(selected['profile']['predecessor_bindings_RAW'])
    old_slots={slot for slot,row in old_bindings.items() if isinstance(row,dict) and 'action' in row}
    if len(old_slots)!=61 or not set(Q.MOTIONS)<=old_slots:
        raise ValueError('Exact61 predecessor active roles required')
    baseline=real(args.baseline_capture)
    baseline_view=P.guard(real(baseline/'inputs'))
    baseline_proof=P.require_public_compile(baseline,baseline/'inputs')
    if baseline_view['RAW']!=selected['profile']['predecessor102_RAW']:
        raise ValueError('Explicit public102 compiled baseline differs from owned predecessor')
    baseline_build=C.read(real(baseline/'build.json'))
    baseline_paths=[baseline/'build.json',baseline/'File.asm',
        captured_path(baseline,baseline_build['captured_rom']),captured_path(baseline,baseline_build['captured_symbols'])]
    baseline_readset={str(real(path)):sha(real(path)) for path in baseline_paths}

    out=real(args.output,missing=True)
    if (out.exists()or not out.is_relative_to(ROOT/'artifacts/subzero')
            or any(out.is_relative_to(p)or p.is_relative_to(out)for p in exports+[baseline,ROOT/'extra_characters/SubZero'])):
        raise ValueError('Fresh disjoint private ground104 build output required')
    export_records=[];export_readset={}
    for index,directory in enumerate(exports):
        receipt=real(directory/'export.json');raw=receipt.read_bytes();record=json.loads(raw)
        package_view=Q.guard(real(directory/'package'))
        if (record['schema']!='subzero-ground-compact-private104-matched-export-v1'
                or record['passed']is not True
                or record['mode']!=('first-actual-source65-private104'if index==0 else'owned-source65-private104-repeat')
                or record['producer_sha256']!=sha(ROOT/'scripts/subzero/export_ground_compact_private_v1.py')
                or record['contract_sha256']!=sha(Path(Q.__file__))
                or record['complete_package_RAW']!=package_view['RAW']
                or package_view['RAW']!=selected['RAW']
                or record['derive_helper_sha256']!=sha(ROOT/'scripts/subzero/derive_ground_compact_source65_v1.py')
                or record['whole102_fresh_regeneration_exact']is not True
                or record['fresh_model_Main_dependency_RAW_exact']is not True
                or record['original62_Actions_assets_context_fresh_exact']is not True
                or record['parent63_preservation_authenticated_by_saved_source_author']is not True
                or record['other58_active_packet_bytes_exact']is not True
                or record['original_unbound_RUN_RAW_exact']is not True
                or record['source_actions']!=65 or record['source65_sha256']!=Q.SOURCE
                or record['source_input_RAW']!=(selected['profile']['predecessor102_RAW']if index==0 else selected['RAW'])
                or record['new_native_allocation_compiled_GPU_public_or_install_accepted']is not False
                or record['new_native_consumer_active_heap_AObj_allocation_compiled_GPU_public_manual_accepted']is not False
                or record['protection']['passed']is not True):
            raise ValueError('Actual complete first and owned-repeat private104 exports required')
        if any(sha(real(p))!=h for p,h in record['protected_readset_RAW'].items()):
            raise ValueError('Consumed exporter/source/donor authority changed')
        for name,digest in record['protected_readset_RAW'].items():
            if name in export_readset and export_readset[name]!=digest:
                raise ValueError('Two actual exports disagree on a consumed read-set identity')
            export_readset[name]=digest
        if (set(record['original102_changed'])!=Q.OVERLAYS
                or set(record['added_paths'])!=Q.ADDITIONS
                or record['all61_historical_packets_fresh_RAW_exact']!={s:selected['profile']['predecessor102_RAW']['animations/'+s+'.bin'] for s in old_slots}
                or not Q.equal(record['typed_packets'],{slot:Q.report_for(slot) for slot in Q.MOTIONS})
                or record['complete_package_count']!=104
                or any(value is not True for value in record['protection']['checks'].values())):
            raise ValueError('Exact61 historical clips/3 typed replacements/5 overlays/2 additions required')
        export_records.append(dict(directory=str(directory),receipt=str(receipt),receipt_sha256=sha(receipt),
            complete_package_RAW=package_view['RAW']))
    repeat_raw=C.encode(dict(schema='subzero-ground-compact-private104-two-actual-exports-v1',
        passed=True,exports=export_records,complete_package_RAW=selected['RAW'],
        native_compiled_heap_GPU_or_install_accepted=False))
    canonical=real(ROOT/'extra_characters/SubZero');before=P.guard(canonical)['RAW']
    if before!=selected['profile']['predecessor102_RAW']:
        raise ValueError('Current canonical102 changed')
    delays = {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helpers = {name: sha(ROOT / name) for name in (
        'scripts/subzero/compile_ground_compact_private_v1.py',
        'scripts/subzero/ground_compact_private_contract_v1.py',
        'scripts/subzero/derive_ground_compact_source65_v1.py',
        'scripts/subzero/export_ground_compact_private_v1.py',
        'scripts/subzero/export_entry_low_ready_public_v1.py',
        'scripts/subzero/entry_low_ready_public_contract_v1.py',
        'character_appender.py', 'patch_extra.bat')}
    if args.preflight_only:
        print(json.dumps(dict(schema='subzero-ground-compact-private104-compile-preflight-v1',passed=True,
            actual_two_export_receipt_SHA=[r['receipt_sha256'] for r in export_records],
            complete104_RAW_sha256=hashlib.sha256(C.encode(selected['RAW'])).hexdigest(),
            explicit_public102_build_sha256=baseline_proof['build_sha256'],
            canonical102_unchanged=P.guard(canonical)['RAW']==before,
            output_created=False,build_or_native_executed=False)),flush=True)
        return
    out.mkdir(parents=True, exist_ok=False)
    cap, space = out / 'capture', out / 'workspace'
    cap.mkdir()
    space.mkdir()
    package = space / 'extra_characters/SubZero'
    package.parent.mkdir()
    shutil.copytree(source, package)
    shutil.copytree(source, cap / 'inputs')
    if Q.guard(package)['RAW'] != selected['RAW'] or Q.guard(cap / 'inputs')['RAW'] != selected['RAW']:
        raise ValueError('Copied private source65/104 inputs differ')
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
    report = dict(schema='subzero-ground-compact-private104-compiled-capture-v1',
        passed=False, character='SubZero', installed=False,
        source_inputs_sha256=selected['RAW'], source_manifest_sha256=selected['RAW']['export-manifest.json'],
        repeat_sha256=hashlib.sha256(repeat_raw).hexdigest(), helpers=helpers,
        canonical102_before_RAW=before, baseline_public102=baseline_proof,
        baseline_capture=str(baseline),baseline_readset_RAW=baseline_readset,
        source65_sha256=Q.SOURCE,source65_scene=Q.SCENE,canonical_InputDelay_SHA=delays,
        export_consumed_readset_RAW=export_readset,
        source_visual_review_sha256=Q.FULL_VISUAL_REVIEW_SHA,
        expected_ROM_parity_to_public102=False,
        typed_resource_binding_native_Demo_allocation_or_public_qualified=False,
        shared_generated_outputs=shared_outputs,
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
        log=(cap/'output.log').read_text(errors='replace')
        printed = re.findall(r'^SUBZERO ID: (0x[0-9a-fA-F]+)', log, re.M)
        added=re.findall(r'^Added Character: SUBZERO\s*$',log,re.M)
        if len(printed) != 1 or len(added)!=1 or int(printed[0], 16) != own:
            raise ValueError('Actual compiled fighter ID and registration log differ')
        report.update(passed=True, fighter_id=hex(own), rom=str(rom_path), symbols=str(sym_path),
            captured_rom=str(rom_path), captured_symbols=str(sym_path),
            rom_sha256=sha(rom_path), symbols_sha256=sha(sym_path),
            file_definitions_sha256=sha(cap / 'File.asm'),
            file_table_rom_offset=table_position, file_table_count=table_count,
            file_table_ASM_pointer=table_asm_position,
            processed_package='processed', processed_inputs_sha256=C.inventory(cap / 'processed'),
            active_ground_motion_packets={slot:row['sha256'] for slot,row in Q.MOTIONS.items()},
            source60_sha256=C.SOURCE60,historical_source59_sha256=C.SOURCE59,
            native_flags_declared=1,source_programs_declared=26,ordinary_body_DObjs_declared=25,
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
                    if state['observed_exit_sha256']!=state['before_sha256']:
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
            ('canonical102_RAW_exact', lambda: C.inventory(canonical) == before),
            ('selected_source104_RAW_exact', lambda: Q.guard(source)['RAW'] == selected['RAW']),
            ('copied_source104_RAW_exact', lambda: Q.guard(package)['RAW'] == selected['RAW']),
            ('captured_source104_RAW_exact', lambda: Q.guard(cap / 'inputs')['RAW'] == selected['RAW']),
            ('export_receipts_RAW_exact', lambda: all(sha(Path(r['receipt']))==r['receipt_sha256']for r in export_records)),
            ('export_packages_RAW_exact', lambda: all(Q.guard(Path(r['directory'])/'package')['RAW']==selected['RAW']for r in export_records)),
            ('explicit_baseline102_RAW_exact', lambda: P.guard(baseline/'inputs')['RAW']==baseline_view['RAW']),
            ('explicit_baseline_capture_RAW_exact', lambda: all(sha(Path(p))==h for p,h in baseline_readset.items())),
            ('consumed_export_source_donor_helpers_RAW_exact', lambda: all(sha(real(p))==h for p,h in export_readset.items())),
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
