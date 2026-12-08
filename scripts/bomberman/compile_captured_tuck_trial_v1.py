"""Compile one actual fresh281 matched export; restore both shared ROM inputs."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import traceback
import uuid

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import captured_tuck_matched_contract_v2 as OWN
from scripts.bomberman import captured_tuck_compiled_subject_v1 as SUBJECT
from scripts.bomberman import export_captured_tuck_matched_v2 as PRODUCER
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as UTIL

SCHEMA = SUBJECT.BUILD_SCHEMA
SHARED, GENERATED = UTIL.SHARED, UTIL.GENERATED
HELPERS = tuple(dict.fromkeys((*UTIL.HELPERS, *PRODUCER.HELPERS,
    'scripts/bomberman/compile_captured_tuck_trial_v1.py',
    'scripts/bomberman/captured_tuck_compiled_subject_v1.py')))
PROTECTION = {*('shared_restored:'+n for n in SHARED),
    'canonical275_RAW_exact', 'actual_matched281_RAW_exact', 'private_source281_RAW_exact',
    'matched_receipt_RAW_exact', 'parent_source278_RAW_exact', 'parent_capture_ROM_symbols_exact',
    'original_proof_inputs_exact', 'declared_helpers_RAW_exact',
    'canonical_InputDelay_RAW_exact', 'original_ROM_RAW_exact'}


def file_sha(path):
    return OWN.sha(OWN.chain(path).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('matched-export', 'parent-capture', 'predecessor-source', 'study', 'packets',
                 'merged-study', 'cubic-study', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole outer root lease required')
    matched, parent_cap, canonical, study, packets, merged, cubic = [OWN.chain(getattr(args, name))
        for name in ('matched_export', 'parent_capture', 'predecessor_source', 'study', 'packets', 'merged_study', 'cubic_study')]
    OWN.need(canonical == OWN.chain(ROOT/'extra_characters/Bomberman'), 'Preserve genuine canonical275')
    out = OWN.chain(args.output, True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh private output required')
    for protected in (matched, parent_cap, canonical, study, packets, merged, cubic):
        OWN.need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
                 'Build overlaps protected input')
    export_path = matched/'export.json'; export_raw = export_path.read_bytes(); export = json.loads(export_raw)
    OWN.need(export['schema'] == 'bomberman-private-parent278-owned56-cubic-matched281-export-v2'
        and export['passed'] is True and export['installed'] is False and export['phase'] == 'complete-private281'
        and export['full281_RAW_exact'] is True and export['old198_packets_fresh_from_actual56_RAW_exact'] is True
        and export['new_cubic_fresh_from_actual56_RAW_exact'] is True and export['fresh_model_and_Main_source_RAW_exact'] is True
        and export['final_protection']['all_exact'] is True, 'Actual fresh full281 matched PASS required')
    source = OWN.chain(export['stage'])
    OWN.need(source == OWN.chain(matched/'Bomberman') and OWN.chain(export['parent_capture']) == parent_cap
        and OWN.chain(export['predecessor_source']) == canonical, 'Matched subject/context differs')
    checked = OWN.guard(source, parent_cap, canonical, study, packets, merged, cubic)
    parent, files = checked['parent'], dict(checked['files'])
    OWN.need({n:OWN.sha(b) for n,b in files.items()} == export['proposed281_RAW'], 'Matched source ledger differs')
    OWN.need(set(export['helpers']) == set(PRODUCER.HELPERS)
        and all(file_sha(ROOT/n) == h for n,h in export['helpers'].items()), 'Executed producer helper context changed')
    parent_build = (parent_cap/'build.json').read_bytes()
    canonical_before = OWN.SAFE.snapshot(canonical, 275)
    delays = {n:file_sha(ROOT/n) for n in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}
    OWN.need(len(set(delays.values())) == 1, 'Canonical InputDelay mismatch')
    helpers = {n:file_sha(ROOT/n) for n in HELPERS}
    shared_before = {n:OWN.chain(ROOT/n).read_bytes() if (ROOT/n).exists() else None for n in SHARED}
    rom_sha = file_sha(ROOT/'smashremix/roms/original.z64')
    out.mkdir(parents=True); cap, space = out/'capture', out/'workspace'; cap.mkdir(); space.mkdir()
    report = dict(schema=SCHEMA, passed=False, installed=False, phase='prepare-private281',
        parent_capture=str(parent_cap), matched_export=str(matched), matched_export_sha256=OWN.sha(export_raw),
        parent_build_sha256=OWN.PARENT_BUILD_SHA, parent_ROM_sha256=OWN.PARENT_ROM_SHA,
        parent_symbols_sha256=OWN.PARENT_SYMBOLS_SHA, source_inputs_RAW={n:OWN.sha(b) for n,b in files.items()},
        canonical275_RAW={n:OWN.sha(b) for n,b in canonical_before.items()}, helpers=helpers, steps=[],
        native_parser_actor_AObj_8Mi_GPU_or_public_accepted=False)
    package = space/'extra_characters/Bomberman'; shared_written = False
    try:
        UTIL.copy_bytes(files, package); UTIL.copy_bytes(files, cap/'inputs')
        UTIL.write_new(cap/'source-inputs.json', OWN.encode(report['source_inputs_RAW']))
        UTIL.write_new(cap/'matched-export.json', export_raw); UTIL.write_new(cap/'parent-build.json', parent_build)
        for name, raw in shared_before.items():
            if raw is not None: UTIL.write_new(out/'shared-backup'/Path(name).name, raw)
        UTIL.save(out/'shared-journal.json', dict(phase='both-backups-complete-before-append',
            files={n:dict(existed=b is not None, sha256=OWN.sha(b) if b is not None else None) for n,b in shared_before.items()}))
        for name in ('smashremix', 'extra_resources', 'extra_imports', 'extra_graphics', 'extra_music', 'extra_toggles', 'extra_stages'):
            subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', str(space/name), str(ROOT/name)], check=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        started = datetime.now(timezone.utc)
        for name, argv in (
            ('append', [sys.executable, '-B', str(ROOT/'character_appender.py'), '--single_character', 'Bomberman']),
            ('assemble', ['cmd.exe', '/d', '/c', str(ROOT/'patch_extra.bat')])):
            report['phase'] = name; UTIL.save(cap/'build.json', report); shared_written = True
            with (cap/(name+'.stdout.log')).open('xb') as stdout, (cap/(name+'.stderr.log')).open('xb') as stderr:
                result = subprocess.run(argv, cwd=space, stdout=stdout, stderr=stderr, check=True,
                    env=dict(os.environ, PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            report['steps'].append(dict(step=name, exit_code=result.returncode))
        report['phase'] = 'capture-actual281-outputs'
        for name, dest in (('ssb64asm_extra.z64', 'ssb64asm_extra.z64'), ('logfile.log', 'symbols.log'), ('output.log', 'output.log')):
            path = OWN.chain(space/name)
            OWN.need(datetime.fromtimestamp(path.stat().st_mtime, timezone.utc) >= started, 'Stale private output')
            UTIL.write_new(cap/dest, path.read_bytes())
        generated = OWN.SAFE.snapshot(space/'src', 12000); UTIL.copy_bytes(generated, cap/'generated-src')
        UTIL.write_new(cap/'generated-main.asm', (space/'main.asm').read_bytes())
        for name in GENERATED: UTIL.write_new(cap/name, generated[name])
        processed = OWN.SAFE.snapshot(space/'build/extra_characters/Bomberman', 2048)
        UTIL.copy_bytes(processed, cap/'package'); UTIL.save(cap/'processed-inputs.json', {n:OWN.sha(b) for n,b in processed.items()})
        subject, records = SUBJECT.inspect_compiled(cap, parent, files)
        ids = re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)', (cap/'output.log').read_text(errors='replace'), re.M)
        OWN.need(len(ids) == 1 and int(ids[0], 16) == subject.report['fighter_id'], 'Actual scoped registration differs')
        OWN.need(generated['InputDelay.asm'] == (ROOT/'src/InputDelay.asm').read_bytes(), 'Generated InputDelay changed')
        UTIL.save(cap/'compiled-readback.json', dict(subject.report))
        UTIL.save(cap/'all-File-correspondence.json', dict(schema='bomberman-one-capture-before-final-Freeze-import-v1',
            old_count=len(parent.table), new_count=len(subject.table),
            only_ID_relocation=subject.report['only_native_File_ID_relocation'], actual_new_table=records))
        report.update(passed=True, phase='complete-private-captured281', fighter_id=subject.report['fighter_id'],
            rom=str(subject.rom_path), rom_sha256=subject.report['rom_sha256'], symbols=str(subject.symbols_path),
            symbols_sha256=subject.report['symbols_sha256'], source_inputs_sha256=file_sha(cap/'source-inputs.json'),
            source_manifest_sha256=file_sha(cap/'inputs/source-manifest.json'),
            generated_src_RAW={n:OWN.sha(b) for n,b in generated.items()}, processed_package_RAW={n:OWN.sha(b) for n,b in processed.items()},
            compiled_readback_sha256=file_sha(cap/'compiled-readback.json'), all_old_Bomberman_File_IDs_exact=True,
            all_old_native_File_payload_dependency_records_exact=True,
            only_native_File_ID_relocation=subject.report['only_native_File_ID_relocation'])
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        primary, checks, errors = sys.exc_info()[1], {}, []
        for name, raw in shared_before.items():
            try:
                path = OWN.chain(ROOT/name, True); current = path.read_bytes() if path.exists() else None
                if shared_written and current is not None: UTIL.write_new(out/'shared-after-build'/Path(name).name, current)
                if current != raw:
                    OWN.need(shared_written, 'Shared input changed before our child')
                    if raw is None: path.unlink()
                    else:
                        temporary = path.with_name('.capture281-restore-'+uuid.uuid4().hex+'.tmp')
                        UTIL.write_new(temporary, raw); os.replace(temporary, path)
                checks['shared_restored:'+name] = (path.read_bytes() if path.exists() else None) == raw
            except Exception as error: errors.append('Shared restore '+name+': '+repr(error))
        for name, fn in (
            ('canonical275_RAW_exact', lambda: OWN.SAFE.snapshot(canonical, 275) == canonical_before),
            ('actual_matched281_RAW_exact', lambda: OWN.SAFE.snapshot(source, 281) == files),
            ('private_source281_RAW_exact', lambda: not package.exists() or OWN.SAFE.snapshot(package, 281) == files),
            ('matched_receipt_RAW_exact', lambda: export_path.read_bytes() == export_raw),
            ('parent_source278_RAW_exact', lambda: OWN.SAFE.snapshot(parent_cap/'inputs', 278) == dict(checked['parent_files'])),
            ('parent_capture_ROM_symbols_exact', lambda: (parent_cap/'build.json').read_bytes() == parent_build
                and file_sha(parent_cap/'ssb64asm_extra.z64') == OWN.PARENT_ROM_SHA and file_sha(parent_cap/'symbols.log') == OWN.PARENT_SYMBOLS_SHA),
            ('original_proof_inputs_exact', lambda: all(file_sha(Path(n)) == h for n,h in checked['consumed'].items())),
            ('declared_helpers_RAW_exact', lambda: {n:file_sha(ROOT/n) for n in HELPERS} == helpers),
            ('canonical_InputDelay_RAW_exact', lambda: {n:file_sha(ROOT/n) for n in delays} == delays),
            ('original_ROM_RAW_exact', lambda: file_sha(ROOT/'smashremix/roms/original.z64') == rom_sha)):
            try: checks[name] = bool(fn())
            except Exception as error: checks[name] = False; errors.append(name+': '+repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors)
        if primary is not None or errors or set(checks) != PROTECTION or not all(checks.values()): report['passed'] = False
        UTIL.save(cap/'build.json', report)
        UTIL.save(out/'shared-journal.json', dict(phase='restored' if all(checks.get('shared_restored:'+n, False) for n in SHARED) else 'recovery-required',
            checks=checks, errors=errors, child_may_have_written=shared_written, hard_termination_requires_exact_two_backup_recovery=True))
        if primary is None: OWN.need(report['passed'], 'Private281 compile/protection failed; preserve evidence')
    print(json.dumps(dict(passed=True, rom_sha256=report['rom_sha256'], symbols_sha256=report['symbols_sha256'], native_accepted=False)))


if __name__ == '__main__':
    main()
