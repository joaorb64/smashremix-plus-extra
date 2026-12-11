"""Compile a qualified unit-scale source in an isolated scoped workspace.

The coordinator enables this only after the complete source repeat passes.
This does not export, install, run an emulator, or qualify native movement.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.gengar.captured_native_context_v1 import chain, inventory, need, sha

ROOT_BUILD_AUTHORIZED = True
EXPECTED_REPEAT_SHA = '383cbe980a4bd0a4998573bd075ddc6b1ce238bae9d691e6d65e18beb4e46092'
STUDY = ROOT/'artifacts/gengar-jump-startup-unit-scale-source-study-20261210-v2/jump-startup-study.json'
STUDY_SHA = '8a511323fb2816dcaf849fd0bd4376299d9f69b02ad1660b16fef905dfe8a16d'
INTEGER = ROOT/'artifacts/near-completion-queue-20261209-r1/Gengar-unit-scale-V2-full160-integer-preview-v1/execution.json'
INTEGER_SHA = '3a1f000d814c534c10168d00dca1938c668239abcef75f8e8448c2a019029024'
QUARTERS = ROOT/'artifacts/near-completion-queue-20261209-r1/Gengar-unit-scale-V2-original-trial-real-quarter160-preview-v1/execution.json'
QUARTERS_SHA = '4e536449f934096155dc30f5eab5ce93a24ffffdc59b441a54b2d3c3de7bf107'
DELIVERY = ROOT/'artifacts/near-completion-full29-20261210-r3/EXTRA29-FINISHING-R3-SRAM96.z64'
DELIVERY_SHA = '23041840fb39fe7ad68aca4efba30ed7f1a0dff4800f102d474b4fbe6d8c8244'
INPUT_DELAY_SHA = 'a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def load(path):
    return json.loads(path.read_bytes())


def code_inventory(path):
    return {n: h for n, h in inventory(path).items()
            if '__pycache__' not in Path(n).parts and not n.endswith('.pyc')}


def copy_tree(source, target, code=False):
    target.mkdir(parents=True, exist_ok=False)
    for name in code_inventory(source) if code else inventory(source):
        dest = target/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(chain(source/name), dest)


def generated_source_inventory(path):
    """The generated assembler tree is larger than the bounded fighter role."""
    path = chain(path)
    result = {}
    for item in sorted(path.rglob('*')):
        chain(item)
        if item.is_file():
            result[item.relative_to(path).as_posix()] = sha(item)
        need(len(result) <= 8192, 'Generated assembler source capture exceeds its own bound')
    return result


def copy_generated_source(source, target):
    need(source.name == 'src' and target.name == 'generated-src',
         'Only the explicit generated assembler tree uses the larger domain')
    records = generated_source_inventory(source)
    target.mkdir(exist_ok=False)
    for name in records:
        dest = target/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(chain(source/name), dest)
    need(generated_source_inventory(target) == records, 'Complete generated source copy differs')
    return records


def junction(target, source, workspace):
    need(not target.exists() and target.is_relative_to(workspace), 'Fresh isolated junction required')
    subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(target), str(source)],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                   creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('package', 'repeat', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole heavy lease required')
    need(ROOT_BUILD_AUTHORIZED and EXPECTED_REPEAT_SHA is not None,
         'Disabled until coordinator reviews the complete repeat')
    source, repeat, out = map(chain, (args.package, args.repeat, args.output))
    need(sha(STUDY) == STUDY_SHA and sha(INTEGER) == INTEGER_SHA
         and sha(QUARTERS) == QUARTERS_SHA and sha(repeat) == EXPECTED_REPEAT_SHA,
         'Exact successful source, preview and repeat prerequisites required')
    study, repeated = load(STUDY), load(repeat)
    source_raw = inventory(source)
    canonical = ROOT/'extra_characters/Gengar'
    original = inventory(canonical)
    need(len(source_raw) == 512 and source_raw == study['matched_private_files']
         and original == study['source_before'] and len(original) == 511,
         'Exact private512 and protected original511 required')
    need(study['passed'] and all(study['protections'].values())
         and study['unchanged_fluid_leg_tests']['successful']
         and study['unchanged_fluid_leg_tests']['tests'] == 4
         and repeated['schema'] == 'gengar-unit-scale512-closed-repeat-v1'
         and repeated['passed'] and repeated['all161_fresh_RAW_exact']
         and repeated['whole512_RAW_exact'] and len(repeated['fresh_authored_clips']) == 161
         and repeated['source_inputs_RAW'] == repeated['output_inputs_RAW'] == source_raw
         and all(repeated['protections'].values())
         and all(load(INTEGER)['steps'][i]['exit'] == 0 for i in range(4))
         and load(QUARTERS)['passed'], 'Successful complete prerequisites required')
    # The earned receipt SHA authenticates its exact whole-role repeat contract.
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts')
         and not out.is_relative_to(source) and not source.is_relative_to(out)
         and not repeat.is_relative_to(out), 'Fresh disjoint private build root required')
    need(sha(DELIVERY) == DELIVERY_SHA, 'Immutable full29 R3 delivery differs')
    delays = {n: sha(ROOT/n) for n in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    need(set(delays.values()) == {INPUT_DELAY_SHA}, 'Canonical InputDelay differs')
    protected = {str(p): sha(p) for p in (Path(__file__).absolute(), STUDY, INTEGER,
                 QUARTERS, repeat, DELIVERY, ROOT/'version.txt', ROOT/'character_appender.py',
                 ROOT/'SSB.py', ROOT/'patch_extra.bat')}
    protected.update({str(ROOT/n): h for n, h in delays.items()})
    code_before = {n: code_inventory(ROOT/n) for n in ('smashremix_extra', 'smashremix_overwrite')}
    shared = {n: sha(ROOT/'smashremix/roms'/n) if (ROOT/'smashremix/roms'/n).exists() else None
              for n in ('original_extra.z64', 'filename_overrides_extra.txt')}
    out.mkdir(parents=True)
    workspace, cap = out/'workspace', out/'capture'
    workspace.mkdir()
    cap.mkdir()
    report = dict(schema='gengar-unit-scale512-private-scoped-capture-v1', passed=False,
        installed=False, source_inputs_RAW=source_raw, canonical511_RAW=original,
        source_study_sha256=STUDY_SHA, integer_preview_sha256=INTEGER_SHA,
        quarter_preview_sha256=QUARTERS_SHA, repeat_receipt_sha256=EXPECTED_REPEAT_SHA,
        helpers_and_input_RAW=protected, shared_generated_before=shared, steps=[],
        sram_profile='legacy32-scoped-single-character', native_or_public_accepted=False)
    failure = None
    try:
        copy_tree(source, workspace/'extra_characters/Gengar')
        copy_tree(source, cap/'inputs')
        for name in ('character_appender.py', 'SSB.py', 'patch_extra.bat', 'version.txt'):
            shutil.copy2(ROOT/name, workspace/name)
        copy_tree(ROOT/'smashremix_extra', workspace/'smashremix_extra', code=True)
        for name in ('smashremix_overwrite', 'templates', 'extra_resources', 'extra_imports',
                     'extra_graphics', 'extra_music', 'extra_toggles', 'extra_stages'):
            junction(workspace/name, ROOT/name, workspace)
        base = workspace/'smashremix'
        base.mkdir()
        for path in (ROOT/'smashremix').iterdir():
            if path.name in ('roms', '.git'):
                continue
            if path.is_dir():
                junction(base/path.name, path, workspace)
            else:
                shutil.copy2(path, base/path.name)
        (base/'roms').mkdir()
        for name in ('original.z64', 'ssb.rom', 'filename_overrides.txt'):
            path = chain(ROOT/'smashremix/roms'/name)
            protected[str(path)] = sha(path)
            shutil.copy2(path, base/'roms'/name)
        environment = dict(os.environ)
        environment.pop('PYTHONPATH', None)
        environment.update(OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2',
                           PYTHONDONTWRITEBYTECODE='1')
        started = datetime.now(timezone.utc)
        for name, argv in (('append', [sys.executable, '-B', str(workspace/'character_appender.py'),
                            '--single_character', 'Gengar', '--sram-profile', 'legacy32']),
                           ('assemble', ['cmd.exe', '/d', '/c', str(workspace/'patch_extra.bat')])):
            with (cap/(name+'.stdout.log')).open('wb') as stdout, (cap/(name+'.stderr.log')).open('wb') as stderr:
                result = subprocess.run(argv, cwd=workspace, env=environment, stdout=stdout, stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(name=name, argv=argv, exit_code=result.returncode))
            print(json.dumps(report['steps'][-1]), flush=True)
            need(result.returncode == 0, 'Isolated scoped '+name+' failed')
        for name, target in (('ssb64asm_extra.z64', 'Gengar-private.z64'),
                             ('logfile.log', 'symbols.log'), ('output.log', 'output.log')):
            path = workspace/name
            need(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= started,
                 'Stale isolated build output: '+name)
            shutil.copy2(path, cap/target)
        copy_tree(workspace/'build/extra_characters/Gengar', cap/'processed')
        generated_raw = copy_generated_source(workspace/'src', cap/'generated-src')
        for name in ('File', 'Character', 'CharacterSelect', 'TagTeam', 'FGM', 'SRAM'):
            shutil.copy2(workspace/'src'/(name+'.asm'), cap/(name+'.asm'))
        from scripts.bomberman.probe_native_source_throw_v1 import InitRom
        from tests.blitz_mips import symbols
        labels, rom = symbols(cap/'symbols.log'), InitRom(cap/'Gengar-private.z64')
        count, remainder = divmod(labels['Character.SEGMENT_SIZE_TABLE_END']-
                                  labels['Character.SEGMENT_SIZE_TABLE'], 12)
        need(not remainder and 0 < count < 256, 'Actual compiled roster extent required')
        fighter = labels['Character.GENGAR_character_struct']
        ids = [i for i in range(count) if rom.word(0x80116E10+4*i) == fighter]
        printed = re.findall(r'^GENGAR ID: (0x[0-9A-Fa-f]+)',
                             (cap/'output.log').read_text(errors='replace'), re.M)
        need(len(ids) == len(printed) == 1 and ids[0] == int(printed[0], 16),
             'Actual Gengar ID, symbol table and new build log disagree')
        report.update(passed=True, fighter_id=ids[0], roster_count=count,
            captured_rom=str(cap/'Gengar-private.z64'), captured_symbols=str(cap/'symbols.log'),
            rom_sha256=sha(cap/'Gengar-private.z64'), symbols_sha256=sha(cap/'symbols.log'),
            File_sha256=sha(cap/'File.asm'), processed_inputs_RAW=inventory(cap/'processed'),
            generated_src_RAW=generated_raw,
            model_source_not_exported=True)
    except BaseException as error:
        failure = error
        report.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        checks = dict(canonical511_unchanged=inventory(canonical) == original,
            private512_unchanged=inventory(source) == source_raw,
            captured512_inputs_exact=(cap/'inputs').is_dir() and inventory(cap/'inputs') == source_raw,
            helper_and_input_readsets_unchanged=all(sha(Path(p)) == h for p, h in protected.items()),
            appender_code_unchanged=all(code_inventory(ROOT/n) == h for n, h in code_before.items()),
            private_generated_InputDelay_matches=(workspace/'src/InputDelay.asm').is_file()
                and sha(workspace/'src/InputDelay.asm') == INPUT_DELAY_SHA,
            shared_generated_outputs_untouched=all((sha(ROOT/'smashremix/roms'/n)
                if (ROOT/'smashremix/roms'/n).exists() else None) == h for n, h in shared.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()))
        with (cap/'build.json').open('xb') as stream:
            stream.write((json.dumps(report, indent=2)+'\n').encode())
    print(json.dumps(dict(capture=str(cap), SHA256=sha(cap/'build.json'), passed=report['passed'])), flush=True)
    if failure:
        raise failure
    need(report['passed'], 'Private build protection refused')


if __name__ == '__main__':
    main()
