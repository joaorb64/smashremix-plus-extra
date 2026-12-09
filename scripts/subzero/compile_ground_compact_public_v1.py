"""Public104 scoped whole-ROM parity from one actual complete owned repeat.

No installation or new native acceptance. Canonical102, InputDelay and both fixed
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
from scripts.subzero import ground_compact_public_contract_v1 as P
Q,C=P.Q,P.C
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
    for name in ('stage','public-export','private-capture','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--preflight-only',action='store_true',
        help='Validate actual exports/baseline/protection read sets without creating output or running a build')
    args=parser.parse_args()
    if not args.preflight_only and os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Existing sole heavy lease required')
    P.complete_pins()
    stage=real(args.stage);export=real(args.public_export);private_capture=real(args.private_capture)
    source=real(export/'package');selected=P.guard(source);staged=P.guard(stage)
    if staged['RAW']!=selected['RAW'] or staged['private_RAW']!=selected['private_RAW']:
        raise ValueError('One complete owned-public repeat must match actual stage104 exactly')
    stage_receipt=real(stage.parent/'stage.json');s=C.read(stage_receipt)
    if (s['schema']!='subzero-ground-compact-public104-stage-v1' or s['passed'] is not True
            or s['root_review_sha256']!=P.ROOT_REVIEW_SHA or s['stage104_RAW']!=selected['RAW']
            or s['private104_RAW']!=selected['private_RAW'] or set(s['metadata_changed'])!=P.METADATA
            or s['inputs_unchanged'] is not True):
        raise ValueError('Actual reviewed metadata-only public104 stage required')
    receipt=real(export/'export.json');record=C.read(receipt)
    if (record['schema']!='subzero-ground-compact-public104-matched-export-v1'
            or record['passed'] is not True or record['mode']!='owned-public104-repeat'
            or record['producer_sha256']!=sha(ROOT/'scripts/subzero/export_ground_compact_public_v1.py')
            or record['public_contract_sha256']!=sha(Path(P.__file__))
            or record['private_producer_sha256']!='a3960595da22e75112371ad1cb7cb4f18ba6c333a608903773f6ddba9c7cbc4a'
            or record['private_contract_sha256']!=P.PRIVATE_CONTRACT_SHA
            or record['root_review_sha256']!=P.ROOT_REVIEW_SHA or record['complete104_RAW_repeat_exact'] is not True
            or record['input104_RAW']!=selected['RAW'] or record['complete104_RAW']!=selected['RAW']
            or record['private104_RAW']!=selected['private_RAW'] or record['private_source65_fresh_regeneration'] is not True
            or record['inputs_unchanged'] is not True):
        raise ValueError('Actual full fresh owned-public104 repeat required')
    nested=real(record['actual_nested_private_receipt'])
    if not nested.is_relative_to(export) or sha(nested)!=record['actual_nested_private_receipt_sha256']:
        raise ValueError('Actual nested private regeneration receipt differs')
    n=C.read(nested)
    if (n['schema']!='subzero-ground-compact-private104-matched-export-v1' or n['passed'] is not True
            or n['mode']!='owned-source65-private104-repeat' or n['complete_package_RAW']!=selected['private_RAW']
            or n['producer_sha256']!='a3960595da22e75112371ad1cb7cb4f18ba6c333a608903773f6ddba9c7cbc4a'
            or n['contract_sha256']!=P.PRIVATE_CONTRACT_SHA
            or n['derive_helper_sha256']!='e3a8e4e93ee0502b6da9184d15fe86311333fb44e08cbf80db5fadba39a19aeb'
            or n['other58_active_packet_bytes_exact'] is not True or n['fresh_model_Main_dependency_RAW_exact'] is not True):
        raise ValueError('Actual private104 producer/source-history bridge differs')
    private_build=real(private_capture/'build.json');b=C.read(private_build)
    private_view=Q.guard(real(private_capture/'inputs'))
    private_rom=captured_path(private_capture,b['captured_rom']);private_symbols=captured_path(private_capture,b['captured_symbols'])
    if (sha(private_build)!=P.BUILD_SHA or b['schema']!='subzero-ground-compact-private104-compiled-capture-v1'
            or b['passed'] is not True or b['final_protection']['passed'] is not True
            or b['source_inputs_sha256']!=selected['private_RAW'] or private_view['RAW']!=selected['private_RAW']
            or b['source_manifest_sha256']!=P.PRIVATE_MANIFEST_SHA or sha(private_rom)!=P.ROM_SHA or sha(private_symbols)!=P.SYMBOLS_SHA):
        raise ValueError('Actual complete original private5247 capture required')
    out=real(args.output,missing=True)
    if (out.exists() or not out.is_relative_to(ROOT/'artifacts/subzero')
            or any(out.is_relative_to(p) or p.is_relative_to(out) for p in [stage,export,private_capture,ROOT/'extra_characters/SubZero'])):
        raise ValueError('Fresh disjoint public104 parity build output required')
    export_readset={}
    for consumed in [s['protected_readset_RAW'],record['protected_readset_RAW'],n['protected_readset_RAW']]:
        for name,digest in consumed.items():
            if name in export_readset and export_readset[name]!=digest:raise ValueError('Authorities disagree on one read-set identity')
            if sha(real(name))!=digest:raise ValueError('Consumed source/helper/donor changed')
            export_readset[name]=digest
    binary_roots={Path(name).parent for name in export_readset if Path(name).name in ('main.bin','character.bin')}
    donor_read_roots=[parent for parent in binary_roots
        if {'main.bin','character.bin'} <= {Path(name).name for name in export_readset if Path(name).parent==parent}]
    if any(out.is_relative_to(parent) or parent.is_relative_to(out) for parent in donor_read_roots):
        raise ValueError('Public build output overlaps a consumed model/Main donor or source read root')
    export_records=[dict(directory=str(export),receipt=str(receipt),receipt_sha256=sha(receipt),complete_package_RAW=selected['RAW'])]
    authority_readset={str(path):sha(path) for path in [stage_receipt,receipt,nested,private_build,private_rom,private_symbols]}
    generator_paths=[ROOT/'character_appender.py',ROOT/'patch_extra.bat',ROOT/'SSB.py',ROOT/'smashremix/roms/original.z64']
    generator_paths+=sorted((ROOT/'smashremix_extra').rglob('*.py'))
    generator_paths+=sorted((ROOT/'smashremix_overwrite').rglob('*.asm'))
    generator_readset={str(real(path)):sha(real(path)) for path in generator_paths}
    repeat_raw=C.encode(dict(schema='subzero-ground-compact-public104-actual-owned-repeat-v1',passed=True,
        stage_receipt_sha256=sha(stage_receipt),public_export=export_records[0],original_private_build_sha256=P.BUILD_SHA,
        private104_RAW=selected['private_RAW'],complete104_RAW=selected['RAW'],fresh_public_compile_or_install_accepted=False))
    canonical=real(ROOT/'extra_characters/SubZero');before=Q.P.guard(canonical)['RAW']
    if before!=selected['profile']['predecessor102_RAW']:raise ValueError('Canonical source102 changed before parity build')
    baseline=private_capture;baseline_view=private_view;baseline_readset=authority_readset
    baseline_proof=dict(build_sha256=P.BUILD_SHA,ROM_sha256=P.ROM_SHA,symbols_sha256=P.SYMBOLS_SHA)
    delays = {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helpers = {name: sha(ROOT / name) for name in (
        'scripts/subzero/compile_ground_compact_public_v1.py',
        'scripts/subzero/ground_compact_public_contract_v1.py',
        'scripts/subzero/export_ground_compact_public_v1.py',
        'scripts/subzero/ground_compact_private_contract_v1.py',
        'scripts/subzero/derive_ground_compact_source65_v1.py',
        'scripts/subzero/export_ground_compact_private_v1.py',
        'scripts/subzero/export_entry_low_ready_public_v1.py',
        'scripts/subzero/entry_low_ready_public_contract_v1.py',
        'character_appender.py', 'patch_extra.bat')}
    helpers.update({name:sha(ROOT/name) for name in P.NATIVE_HELPERS})
    if args.preflight_only:
        print(json.dumps(dict(schema='subzero-ground-compact-public104-compile-preflight-v1',passed=True,
            actual_public_owned_export_receipt_sha256=export_records[0]['receipt_sha256'],
            complete104_RAW_sha256=hashlib.sha256(C.encode(selected['RAW'])).hexdigest(),
            original_private_build_sha256=P.BUILD_SHA,
            canonical102_unchanged=Q.P.guard(canonical)['RAW']==before,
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
    if P.guard(package)['RAW'] != selected['RAW'] or P.guard(cap / 'inputs')['RAW'] != selected['RAW']:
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
    report = dict(schema=P.PUBLIC_BUILD_SCHEMA,
        passed=False, character='SubZero', installed=False,
        source_inputs_sha256=selected['RAW'], source_manifest_sha256=selected['RAW']['export-manifest.json'],
        repeat_sha256=hashlib.sha256(repeat_raw).hexdigest(), helpers=helpers,
        canonical102_before_RAW=before, original_private104=baseline_proof,
        baseline_capture=str(baseline),baseline_readset_RAW=baseline_readset,
        source65_sha256=Q.SOURCE,source65_scene=Q.SCENE,canonical_InputDelay_SHA=delays,
        export_consumed_readset_RAW=export_readset,generation_source_readset_RAW=generator_readset,authority_readset_RAW=authority_readset,
        root_review_sha256=P.ROOT_REVIEW_SHA,qualified_private_build_sha256=P.BUILD_SHA,
        donor_and_source_binary_read_roots=[str(parent) for parent in donor_read_roots],
        source_visual_review_sha256=Q.FULL_VISUAL_REVIEW_SHA,
        expected_whole_ROM_sha256=P.ROM_SHA,expected_whole_symbols_sha256=P.SYMBOLS_SHA,exact_private_ROM_symbols_parity=False,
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
        if rom_path.read_bytes()!=private_rom.read_bytes() or sym_path.read_bytes()!=private_symbols.read_bytes():
            raise ValueError('Public104 complete ROM/symbols differ from qualified private5247; no resource-only parity')
        report['exact_private_ROM_symbols_parity']=True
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
            actual_public_repeat_reference=export_records[0],original_private_two_export_references=b['two_actual_export_references'])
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
            ('selected_public104_RAW_exact', lambda: P.guard(source)['RAW'] == selected['RAW']),
            ('copied_public104_RAW_exact', lambda: P.guard(package)['RAW'] == selected['RAW']),
            ('captured_public104_RAW_exact', lambda: P.guard(cap / 'inputs')['RAW'] == selected['RAW']),
            ('export_receipts_RAW_exact', lambda: all(sha(Path(r['receipt']))==r['receipt_sha256']for r in export_records)),
            ('public_stage_and_export_RAW_exact', lambda: P.guard(stage)['RAW']==selected['RAW'] and P.guard(source)['RAW']==selected['RAW']),
            ('original_private104_RAW_exact', lambda: Q.guard(private_capture/'inputs')['RAW']==selected['private_RAW']),
            ('original_private_capture_authorities_RAW_exact', lambda: all(sha(Path(p))==h for p,h in authority_readset.items())),
            ('generation_sources_and_original_ROM_RAW_exact', lambda: all(sha(real(p))==h for p,h in generator_readset.items())),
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
