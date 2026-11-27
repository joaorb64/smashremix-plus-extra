"""Qualify the immutable entry capture from its executed checks and raw repeat."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Skellington'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def qualify(capture):
    build_path = capture / 'build.json'
    build = read(build_path)
    rom = Path(build['captured_rom'])
    sym = capture / 'symbols.log'
    identities = {'rom_sha256': sha(rom), 'symbols_sha256': sha(sym)}
    for key, value in identities.items():
        require(value == build[key].lower(), 'Immutable capture identity changed: ' + key)
    initial = {r['name']: r for r in read(capture / 'entry-captured-checks.json')}
    corrected = {r['name']: r for r in read(capture / 'entry-captured-checks-corrected.json')}
    groups = [
        ('humanoid_runtime', 'test_skellington_humanoid_runtime.py', 5, initial),
        ('runtime-corrected', 'test_skellington_runtime.py', 27, corrected),
        ('smash_runtime', 'test_skellington_smash_runtime.py', 3, initial),
        ('back_throw', 'test_skellington_back_throw.py', 6, initial),
        ('entry_runtime-corrected', 'test_skellington_entry_runtime.py', 6, corrected),
    ]
    checks = []
    for name, helper, count, receipt in groups:
        row = receipt[name]
        require(row['exit_code'] == 0 and row['helper_sha256'] == sha(ROOT/'tests'/helper),
                'Passing executed helper identity changed: ' + name)
        logs = [capture / (name + '.' + stream + '.log') for stream in ('stdout', 'stderr')]
        text = '\n'.join(p.read_text(encoding='utf-8-sig', errors='replace') for p in logs)
        require(re.search(r'Ran ' + str(count) + r' tests? in ', text) is not None,
                'Executed native test count differs: ' + name)
        require(re.search(r'^OK\s*$', text, re.M) is not None and 'FAILED (' not in text
                and 'skipped=' not in text, 'Native group did not fully pass: ' + name)
        checks.append({'name': name, 'tests': count, 'helper_sha256': row['helper_sha256'],
                       'logs': {p.name: sha(p) for p in logs}})
    audit_path = capture / 'entry-capture-audit-corrected.json'
    audit = read(audit_path)
    audit_row = corrected['entry-capture-audit-corrected']
    require(audit_row['exit_code'] == 0 and audit['pass_all']
            and audit_row['helper_sha256'] == audit['helper_sha256']
            == sha(Path(__file__).with_name('check_entry_capture.py')), 'Audit checker changed/failed')
    require(audit['compiled_resources_checked'] == 68 and audit['animations_checked'] == 64
            and audit['inputs_checked'] == 104 and audit['all_processed_bytes_exact']
            and audit['canonical_input_delay'], 'Complete exact resource audit missing')
    files_path = capture / 'entry-native-files.json'
    files = read(files_path)
    require(files['pass_all'] and files['actual_native_size_and_pointer_relocation_executed']
            and files['no_extra_unrequested_heap_capacity']
            and files['all_native_resource_pointer_fields_exact']
            and files['actual_recursive_dependency_size'] == 542992
            and files['unique_resident_files'] == 9
            and files['real_native_heap_end'] == files['allocated_end']
            and files['helper_sha256'] == sha(Path(__file__).with_name('entry_native_files.py')),
            'Real native exact allocation/binding proof missing')
    for report in (audit, audit['boot'], files):
        for key, value in identities.items():
            require(report[key].lower() == value, 'Receipt refers to a different capture: ' + key)
    require(audit['fighter_id'].lower() == files['fighter_id'].lower() == build['fighter_id'].lower(),
            'Captured fighter IDs disagree')
    require(audit['boot']['offline_boot_checks_passed']
            and not audit['boot']['live_boot_observed'], 'Offline boot proof/label missing')
    portable_path = capture / 'root-portable-proof.json'
    portable = read(portable_path)
    require(portable['pass_all'] and portable['canonical_only_routine_export']
            and portable['files_checked'] == 104 and portable['metadata_exceptions'] == [],
            'Canonical-only raw portability proof missing')
    expected = {name: value.lower() for name, value in build['package_sha256'].items()}
    require(len(expected) == 104 and {r['path']: r['sha256'] for r in portable['files']} == expected,
            'Portable inventory differs from the complete captured raw inventory')
    stage = Path(portable['stage'])
    for name, value in expected.items():
        for folder in (capture/'inputs', PACKAGE, stage):
            require(sha(folder/name) == value, 'Raw package/capture/portable mismatch: ' + str(folder/name))
    require((capture/'InputDelay.asm').read_bytes() == (capture/'canonical-InputDelay.asm').read_bytes()
            == (ROOT/'src/InputDelay.asm').read_bytes()
            == (ROOT/'smashremix/src/InputDelay.asm').read_bytes(), 'Canonical InputDelay changed')
    data_log = capture/'data-unit.stderr.log'
    data = data_log.read_text(encoding='utf-8-sig', errors='replace')
    require(re.search(r'Ran 106 tests in ', data) and re.search(r'^OK \(skipped=47\)\s*$', data, re.M)
            and 'FAILED (' not in data, 'Data discovery did not pass 59 actual / 47 capture skips')
    result = {'schema': 'skellington-entry-offline-qualification-v1', 'pass_all': True,
              'status': 'offline_qualified_manual_gpu_camera_gameplay_pending', **identities,
              'fighter_id': audit['fighter_id'], 'crc1': audit['boot']['crc1'], 'crc2': audit['boot']['crc2'],
              'native_tests': 47, 'data_tests': 59, 'unique_tests': 106, 'compiled_resources': 68,
              'animations': 64, 'protected_raw_inputs': 104, 'portable_raw_exact': True,
              'native_recursive_resident_bytes': 542992, 'native_resident_files': 9,
              'executed_groups': checks, 'data_discovery_log_sha256': sha(data_log),
              'evidence': {p.name: sha(p) for p in (audit_path, files_path, portable_path)},
              'qualifier_sha256': sha(Path(__file__)), 'manual_gpu_camera_gameplay_acceptance': False,
              'first_failed_receipts_retained': (capture/'entry-captured-checks.json').is_file()
              and (capture/'first-failed-fixtures/sha256.json').is_file()}
    require(result['first_failed_receipts_retained'], 'Original failed fixture evidence missing')
    latest = capture.parent/'latest-build.json'
    if latest.exists():
        require(read(latest)['rom_sha256'].lower() == identities['rom_sha256'],
                'Refusing to replace latest metadata for a different candidate')
    backup = capture/'build.assembled.json'
    if not backup.exists():
        backup.write_bytes(build_path.read_bytes())
    write(capture/'entry-qualification.json', result)
    build.update(status=result['status'], qualification=str(capture/'entry-qualification.json'),
                 offline_checks={'native': 47, 'data': 59, 'unique': 106, 'resources': 68,
                                 'animations': 64, 'portable_raw_inputs': 104},
                 manual_gpu_camera_gameplay_acceptance=False)
    write(build_path, build)
    write(latest, build)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    args = parser.parse_args()
    result = qualify(args.capture.resolve())
    print(json.dumps({k: v for k, v in result.items() if k != 'executed_groups'}, indent=2))
