"""Uninstalled C33 public75 scoped capture; no install or native qualification.

Uses the existing sole lease, isolated appender workspace and legacy32 scoped
profile. Both fixed shared generated files are captured/restored independently.
Full1690/root approval and an actual owned public75 repeat are prerequisites.
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_contract_v1 as PUBLIC
from scripts.rodman import crouch33_public_codec_v1 as CODEC
from scripts.rodman import crouch33_public_pipeline_v1 as PIPE
from tests.blitz_mips import CompiledRom, symbols
from SSB import N64, SSBtbl, fetch


def real(path, missing=False):
    path = Path(os.path.abspath(path))
    for item in reversed([path, *path.parents]):
        if not os.path.lexists(item):
            if missing:
                continue
            raise ValueError('Missing owned input: '+str(item))
        st = item.lstat()
        if item.is_symlink() or getattr(st, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Reparse path is not an owned input/output: '+str(item))
    return path


def overlap(a, b):
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'repeat', 'baseline-capture', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--repeat-sha256', required=True)
    parser.add_argument('--preflight-only', action='store_true')
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole root lease required before public proof validation')
    CODEC.complete_pins()
    source, repeat, baseline = map(real, (args.package, args.repeat, args.baseline_capture))
    base, selected = PUBLIC.guard(source)
    before = C.inventory(ROOT/'extra_characters/Rodman')
    if before != base['predecessor63_RAW'] or len(before) != 63:
        raise ValueError('Exact unchanged canonical predecessor63 required before adoption')
    if C.sha(repeat) != args.repeat_sha256:
        raise ValueError('Actual owned public75 repeat receipt SHA required')
    outer = C.read(repeat)
    if (outer['schema'] != 'rodman-source33-public75-normal-owned-repeat-v1' or
            outer['passed'] is not True or outer['installed'] is not False or
            outer['routine_canonical_only'] is not True or outer['source_Actions'] != 33 or
            outer['native_clips'] != 20 or outer['physical_inputs'] != 75 or
            outer['source_sha256'] != C.SOURCE or outer['all75_RAW'] != selected or
            outer['declared_resource_roles'] != PIPE.resource_roles(base) or
            outer['original_source_export_authority'] != CODEC.SOURCE_AUTHORITY or
            outer['actual_export_exit_code'] != 0):
        raise ValueError('Actual complete source33/active20 owned public75 repeat required')
    command = outer['actual_export_command']
    if '--package' not in command or real(command[command.index('--package')+1]) != source:
        raise ValueError('Repeat must freshly use this explicit owned75 package')
    child_path, stage = real(outer['actual_source_export']), real(outer['stage'])
    child = C.read(child_path)
    if (C.sha(child_path) != outer['actual_source_export_sha256'] or
            PUBLIC.guard(stage)[1] != selected or child['pass_all'] is not True or
            child['canonical_only'] is not True or child['source_sha256'] != C.SOURCE or
            (child['source_Actions'], child['native_clips']) != (33, 20) or
            child['source_base_proof_sha256'] != CODEC.BASE_SHA or
            child['helper_sha256'] != C.sha(PIPE.EXPORTER) or
            child['current_inputs_RAW'] != selected or child['full75_RAW_repeat_exact'] is not True):
        raise ValueError('Actual public exporter child/package differs from its outer receipt')
    repeat_readset = {str(repeat): C.sha(repeat), str(child_path): C.sha(child_path)}
    for name, digest in outer['direct_helpers_RAW'].items():
        path = real(ROOT/name)
        if C.sha(path) != digest:
            raise ValueError('Consumed public exporter helper changed: '+name)
        repeat_readset[str(path)] = digest
    for name, row in child['files'].items():
        path = real(child_path.parent/name)
        if C.sha(path) != row['sha256'] or row['sha256'] != selected[name]:
            raise ValueError('Actual exported source bytes changed: '+name)
        repeat_readset[str(path)] = row['sha256']
    old_build = C.read(real(baseline/'build.json'))
    qualified = C.read(real(baseline/'visual-qualification.json'))
    if (C.sha(baseline/'visual-qualification.json') != C.T.QUALIFIED63 or
            C.inventory(baseline/'source-inputs') != before or
            old_build['rom_sha256'] != qualified['rom_sha256'] or
            old_build['symbols_sha256'] != qualified['symbols_sha256']):
        raise ValueError('Explicit original qualified63 capture identity required')
    baseline_readset = {}
    for path in (baseline/'build.json', baseline/'visual-qualification.json', baseline/'File.asm',
                 Path(old_build['rom']), Path(old_build['symbols'])):
        path = real(path)
        if not path.is_relative_to(baseline):
            raise ValueError('Baseline artifact escapes explicit capture')
        baseline_readset[str(path)] = C.sha(path)
    if (baseline_readset[str(real(old_build['rom']))] != qualified['rom_sha256'] or
            baseline_readset[str(real(old_build['symbols']))] != qualified['symbols_sha256']):
        raise ValueError('Baseline ROM/symbol bytes changed')
    out = real(args.output, missing=True)
    if (os.path.lexists(out) or not out.is_relative_to(ROOT/'artifacts/rodman') or
            any(overlap(out, p) for p in (source, repeat, stage, child_path, baseline,
                                         ROOT/'extra_characters/Rodman'))):
        raise ValueError('Fresh disjoint Rodman build output required')
    delay_paths = ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')
    delays = {name: C.sha(ROOT/name) for name in delay_paths}
    if len(set(delays.values())) != 1:
        raise ValueError('Canonical InputDelay copies differ')
    helper_names = set(PIPE.DIRECT_HELPERS) | {
        'scripts/rodman/build_crouch33_public_v1.py',
        'scripts/rodman/crouch33_public_compiled_v1.py',
        'scripts/rodman/verify_crouch33_public_heap_v1.py',
        'scripts/rodman/verify_animation_heap.py', 'character_appender.py', 'patch_extra.bat'}
    helper_names.update(p.relative_to(ROOT).as_posix() for p in (ROOT/'smashremix_extra').rglob('*.py'))
    helpers = {name: C.sha(real(ROOT/name)) for name in sorted(helper_names)}
    if args.preflight_only:
        print(C.encode(dict(schema='rodman-source33-public75-build-preflight-v1', passed=True,
            package_files=75, source_Actions=33, native_clips=20,
            repeat_sha256=C.sha(repeat), baseline_qualified63_sha256=C.T.QUALIFIED63,
            output_created=False, build_or_native_executed=False)).decode())
        return
    out.mkdir(parents=True, exist_ok=False)
    cap, space = out/'capture', out/'workspace'; cap.mkdir(); space.mkdir()
    package = space/'extra_characters/Rodman'; package.parent.mkdir()
    shutil.copytree(source, package); shutil.copytree(source, cap/'source-inputs')
    if PUBLIC.guard(package)[1] != selected or PUBLIC.guard(cap/'source-inputs')[1] != selected:
        raise ValueError('Copied public75 inputs differ')
    (cap/'source-inputs.json').write_bytes(C.encode(selected))
    shutil.copyfile(repeat, cap/'public-owned-repeat.json')
    shared_outputs = {}
    for filename in ('original_extra.z64', 'filename_overrides_extra.txt'):
        path = real(ROOT/'smashremix/roms'/filename, missing=True)
        if path.exists() and not path.is_file():
            raise ValueError('Shared generated target is nonregular')
        digest = C.sha(path) if path.is_file() else None
        backup = cap/('shared-before-'+filename)
        if digest is not None:
            shutil.copy2(path, backup)
        shared_outputs[filename] = dict(path=str(path), existed_before=digest is not None,
            before_sha256=digest, backup=str(backup) if digest is not None else None)
    report = dict(schema='rodman-source33-public75-scoped-compiled-capture-v1', passed=False,
        character='Rodman', installed=False, source75_RAW=selected, source_sha256=C.SOURCE,
        source_Actions=33, native_clips=20, source_manifest_sha256=selected['source-manifest.json'],
        canonical63_before_RAW=before, baseline63_capture=str(baseline),
        baseline63_readset_RAW=baseline_readset, public_repeat_sha256=C.sha(repeat),
        public_repeat_readset_RAW=repeat_readset, helpers_RAW=helpers,
        canonical_InputDelay_RAW=delays, shared_generated_outputs=shared_outputs,
        sram_profile='legacy32-scoped-single-character', steps=[],
        compiled23_native_heap_GPU_or_manual_accepted=False)
    failure = None
    try:
        for name in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics',
                     'extra_music', 'extra_toggles', 'extra_stages'):
            subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(space/name), str(ROOT/name)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        started = datetime.now(timezone.utc)
        commands = (
            ('append', [sys.executable, '-B', str(ROOT/'character_appender.py'),
                        '--single_character', 'Rodman', '--sram-profile', 'legacy32']),
            ('assemble', ['cmd.exe', '/d', '/c', str(ROOT/'patch_extra.bat')]))
        for name, argv in commands:
            with (cap/(name+'.stdout.log')).open('wb') as stdout, (cap/(name+'.stderr.log')).open('wb') as stderr:
                child = subprocess.run(argv, cwd=space, stdout=stdout, stderr=stderr,
                    env=dict(os.environ, PYTHONUNBUFFERED='1', OPENBLAS_NUM_THREADS='2',
                             OMP_NUM_THREADS='2', MKL_NUM_THREADS='2'),
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)|getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
            report['steps'].append(dict(name=name, argv=argv, exit_code=child.returncode))
            print(C.encode(report['steps'][-1]).decode(), flush=True)
            if child.returncode:
                raise ValueError('Scoped public75 build failed: '+name)
        for filename, target in (('ssb64asm_extra.z64', 'Rodman-source33.z64'),
                                 ('logfile.log', 'symbols.log'), ('output.log', 'output.log')):
            path = space/filename
            if datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) < started:
                raise ValueError('Stale generated build output: '+filename)
            shutil.copyfile(path, cap/target)
        shutil.copytree(space/'build/extra_characters/Rodman', cap/'package')
        shutil.copytree(space/'src', cap/'generated-src')
        for name in ('File.asm', 'Character.asm', 'CharacterSelect.asm', 'TagTeam.asm', 'FGM.asm', 'SRAM.asm'):
            shutil.copyfile(space/'src'/name, cap/name)
        rom_path, sym_path = cap/'Rodman-source33.z64', cap/'symbols.log'
        rom, labels = CompiledRom(rom_path), symbols(sym_path); image = N64(rom.data)
        table_position, table_asm_position = fetch(image, 0x41F08), image.getASMvalue(0x527E4, 0x527F4)
        table_count = image.getASMvalue(0x527E8, 0x527F8)
        if (table_position != table_asm_position or not 0 < table_count < 0x10000 or
                not 0 < table_position < len(rom.data)-(table_count+1)*12 or
                len(SSBtbl.fromROM(image, pos=table_position, num=table_count)) != table_count):
            raise ValueError('Matching compiled File table pointer/count differ')
        own = rom.fighter_id(labels['Character.RODMAN_character_struct'])
        log = (cap/'output.log').read_text(errors='strict')
        printed = re.findall(r'^RODMAN ID:\s*(0x[0-9a-fA-F]+)', log, re.M)
        added = re.findall(r'^Added Character:\s*RODMAN\s*$', log, re.M)
        if len(printed) != 1 or len(added) != 1 or int(printed[0], 16) != own:
            raise ValueError('Actual compiled/printed Rodman identity differs')
        report.update(passed=True, fighter_id=hex(own), rom=str(rom_path), symbols=str(sym_path),
            rom_sha256=C.sha(rom_path), symbols_sha256=C.sha(sym_path),
            file_definitions_sha256=C.sha(cap/'File.asm'), file_table_rom_offset=table_position,
            file_table_count=table_count, file_table_ASM_pointer=table_asm_position,
            processed_inputs_RAW=C.inventory(cap/'package'),
            declared_owned_resources=PIPE.resource_roles(base), declared_parameter_bindings=22)
    except BaseException as error:
        failure = error; report.update(passed=False, exception=repr(error), traceback=traceback.format_exc())
    finally:
        checks, errors = {}, []
        for filename, state in shared_outputs.items():
            try:
                path = real(state['path'], missing=True)
                if path != ROOT/'smashremix/roms'/filename or (path.exists() and not path.is_file()):
                    raise ValueError('Unexpected shared generated-output path/type')
                state['observed_exit_sha256'] = C.sha(path) if path.is_file() else None
                if path.is_file():
                    shutil.copyfile(path, cap/('shared-observed-exit-'+filename))
                if state['existed_before']:
                    backup = real(state['backup'])
                    if C.sha(backup) != state['before_sha256']:
                        raise ValueError('Shared generated-output backup changed')
                    if state['observed_exit_sha256'] != state['before_sha256']:
                        shutil.copy2(backup, path)
                    restored = C.sha(path) == state['before_sha256']
                else:
                    if path.is_file():
                        path.unlink()
                    restored = not path.exists()
                state['restored'] = restored; checks['shared_'+filename+'_restored'] = restored
            except Exception as error:
                checks['shared_'+filename+'_restored'] = False; errors.append(filename+': '+repr(error))
        for name, check in (
            ('canonical63_RAW_exact', lambda: C.inventory(ROOT/'extra_characters/Rodman') == before),
            ('selected_public75_RAW_exact', lambda: PUBLIC.guard(source)[1] == selected),
            ('repeat_public75_RAW_exact', lambda: PUBLIC.guard(stage)[1] == selected),
            ('workspace_public75_RAW_exact', lambda: PUBLIC.guard(package)[1] == selected),
            ('captured_public75_RAW_exact', lambda: PUBLIC.guard(cap/'source-inputs')[1] == selected),
            ('baseline63_source_RAW_exact', lambda: C.inventory(baseline/'source-inputs') == before),
            ('baseline_capture_RAW_exact', lambda: all(C.sha(real(p)) == h for p, h in baseline_readset.items())),
            ('repeat_readset_RAW_exact', lambda: all(C.sha(real(p)) == h for p, h in repeat_readset.items())),
            ('InputDelay_RAW_exact', lambda: all(C.sha(ROOT/n) == h for n, h in delays.items())),
            ('generator_public_helpers_RAW_exact', lambda: all(C.sha(ROOT/n) == h for n, h in helpers.items()))):
            try:
                checks[name] = check()
            except Exception as error:
                checks[name] = False; errors.append(name+': '+repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors, passed=not errors and all(checks.values()))
        if not report['final_protection']['passed']:
            report['passed'] = False
            if failure is None:
                failure = ValueError('Scoped build input/shared-output protection failed')
        (cap/'build.json').write_bytes(C.encode(report))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(C.encode({k: report[k] for k in ('passed', 'fighter_id', 'rom_sha256', 'symbols_sha256')}).decode(), flush=True)


if __name__ == '__main__':
    main()
