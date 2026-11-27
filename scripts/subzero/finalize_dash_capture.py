"""Record a complete immutable78-check dash capture and raw64-file portable repeat."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT/'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write(path, data):
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8'); temporary.replace(path)


def qualify(capture, portable):
    build_path = capture/'build.json'; build = read(build_path)
    manifest = read(capture/'source-inputs/export-manifest.json')
    require(manifest.get('own_dash'), 'Capture predates the owned dash')
    rom, symbols = capture/'ssb64asm_extra.z64', capture/'logfile.log'
    for path, key in ((rom, 'rom_sha256'), (symbols, 'symbols_sha256'),
                      (capture/'File.asm', 'file_definitions_sha256'),
                      (capture/'freeze-textures.bin', 'freeze_texture_reference_sha256'),
                      (capture/'source-inputs/export-manifest.json', 'source_manifest_sha256')):
        require(sha(path) == build[key].lower(), 'Immutable capture identity changed: '+key)
    retry_path=capture/'dash-runtime-corrected-receipt.json'
    retry=read(retry_path)if retry_path.exists()else None
    tests = retry['tests_sha256']if retry else build['tests_sha256']
    require('tests/test_subzero_dash_runtime.py' in tests and 'tests/test_subzero_dash.py' in tests,
            'New executed test identities missing')
    for name, value in tests.items():
        require(sha(ROOT/name) == value, 'Executed test helper changed: '+name)
    log = capture/'focused-tests.stderr.log'; text = log.read_text(encoding='utf-8-sig', errors='replace')
    require(re.search(r'Ran 78 tests in ', text) and 'skipped=' not in text,
            'All78 initial cases must execute without capture skips')
    pattern=r'^test_\w+ \(([^)]+)\) \.\.\. (ok|FAIL)$'
    original=dict(re.findall(pattern,text,re.M))
    require(len(original)==78,'Initial named-case inventory differs')
    evidence={'initial_focused_log_sha256':sha(log)}
    if retry:
        failed='tests.test_subzero_dash_runtime.SubZeroDashCompiledTests.test_real_parser_actual_shoulder_forearm_surfaces_shared_hitgroup_and_size'
        require([name for name,status in original.items()if status!='ok']==[failed]
                and 'FAILED (failures=1)'in text,'Initial counterexample differs from the preserved fixture-only failure')
        retry_log=capture/'dash-runtime-corrected.stderr.log';retried=retry_log.read_text(encoding='utf-8-sig',errors='replace')
        cases=dict(re.findall(pattern,retried,re.M))
        expected={name for name in original if '.SubZeroDashCompiledTests.'in name}
        require(retry['exit_code']==0 and len(cases)==5 and set(cases)==expected
                and all(status=='ok'for status in cases.values())and re.search(r'Ran 5 tests in ',retried)
                and re.search(r'^OK\s*$',retried,re.M)and 'skipped='not in retried,'Corrected five-case module did not completely pass')
        require(retry['fixture_sha256']==tests['tests/test_subzero_dash_runtime.py'],'Retry fixture identity differs')
        for key in ('rom_sha256','symbols_sha256'):
            require(retry[key].lower()==build[key].lower(),'Retry used another immutable candidate')
        old=capture/'first-dash-fixture-failure/test_subzero_dash_runtime.py'
        declared={name.replace(chr(92),'/'):value for name,value in read(old.parent/'sha256.json').items()}
        require(set(declared)=={'tests/test_subzero_dash_runtime.py'},'Original failed fixture receipt keyset differs')
        require(sha(old)==declared['tests/test_subzero_dash_runtime.py'],'Original failed fixture changed')
        original.update(cases)
        evidence.update(initial_passes=77,corrected_module_cases=5,repeated_already_passing_cases=4,
                        corrected_log_sha256=sha(retry_log),retry_receipt_sha256=sha(retry_path),original_fixture_sha256=sha(old))
    else:
        require(all(status=='ok'for status in original.values())and re.search(r'^OK\s*$',text,re.M),
                'Focused run is incomplete or failed')
    native_classes={'IceCompiledTests','SubZeroLifecycleTests','SubZeroSpecialCompiledTests',
                    'SubZeroAttackCompiledTests','SubZeroCombatCompiledTests','SubZeroGrabRuntimeTests','SubZeroDashCompiledTests'}
    require(all(status=='ok'for status in original.values())and sum(name.split('.')[-2]in native_classes for name in original)==55,
            'Merged named inventory must contain55native/23data passing cases,78unique')
    audit_path = capture/'ice-verification.json'; audit = read(audit_path)
    require(audit['rom_sha256'].lower() == build['rom_sha256'].lower()
            and audit['symbols_sha256'].lower() == build['symbols_sha256'].lower()
            and audit['offline_boot_checks_passed'] and not audit['live_boot_observed'],
            'Actual boot/resource receipt is missing or from another capture')
    require(len(audit['processed_owned_resources']) == 39 and len(audit['animations']) == 40,
            'Complete39-resource/40-binding audit required')
    require(audit['fighter_id'].lower() == build['fighter_id'].lower(), 'Captured own IDs disagree')
    steps=read(capture/'independent-audit-portable-steps.json')
    audit_step=next(row for row in steps if row['name']=='independent-ice-audit')
    require(audit_step['exit_code']==0 and audit_step['helper_sha256']==sha(Path(__file__).with_name('check_ice_build.py')),
            'Executed independent audit identity changed')
    portable_proof=read(capture/'root-portable-proof.json')
    require(portable_proof['files_checked']==64 and portable_proof['all_raw_exact']
            and portable_proof['canonical_only']and portable_proof['metadata_exceptions']==[]
            and Path(portable_proof['portable_stage']).resolve()==portable,'Canonical-only portable evidence missing')
    names = set(manifest['files'])|{'export-manifest.json'}
    require(len(names) == 64 and len(manifest['animations']) == 36
            and len(manifest['dash_authoring']['original_native_clips']) == 35,
            'Complete64-file/36-clip/35-preserved ledger required')
    raw = []
    for name in sorted(names):
        frozen = capture/'source-inputs'/name; value = sha(frozen)
        if name != 'export-manifest.json':
            require(value == manifest['files'][name]['sha256']
                    and frozen.stat().st_size == manifest['files'][name]['bytes'],
                    'Captured source manifest mismatch: '+name)
        for folder in (PACKAGE, portable):
            require(sha(folder/name) == value, 'Raw canonical/capture/portable mismatch: '+str(folder/name))
        raw.append(dict(path=name, bytes=frozen.stat().st_size, sha256=value))
    for name, value in build['runtime_sources'].items():
        require(sha(ROOT/name) == value, 'Captured native source changed: '+name)
    require((ROOT/'src/InputDelay.asm').read_bytes() == (ROOT/'smashremix/src/InputDelay.asm').read_bytes(),
            'Canonical InputDelay changed')
    geometry = manifest['dash_geometry']; prior_sizes = {slot: (capture/'source-inputs/animations'/(slot+'.bin')).stat().st_size
                   for slot in manifest['dash_authoring']['original_native_clips']}
    native_size = (capture/'source-inputs/animations/DASH_ATTACK.bin').stat().st_size
    require(native_size <= max(prior_sizes.values()), 'New dash exceeds the preserved owned-bank maximum')
    result = dict(schema='subzero-dash-offline-qualification-v1', pass_all=True,
        fighter_id=build['fighter_id'], rom_sha256=sha(rom), symbols_sha256=sha(symbols),
        crc1=audit['crc1'], crc2=audit['crc2'], unique_checks=78, native_checks=55, data_checks=23,
        processed_resources=39, bindings=40, registered_clips=36, preserved_clips=35,
        portable_stage=str(portable), raw_files_checked=64, metadata_exceptions=[], files=raw,
        actual_hidden_selector_cubic_physics_executed=True, native_world_position_integration_executed=False,
        native_gc_node_and_ftparts_allocation_service_boundary=True,
        new_clip_bytes=native_size, largest_preserved_registered_clip_bytes=max(prior_sizes.values()),
        new_clip_does_not_increase_registered_bank_maximum=True,
        maximum_source_native_vertex_delta=geometry['maximum_direct_source_native_vertex_delta_native'],
        maximum_support_sole_delta=geometry['maximum_support_sole_delta_native'],
        minimum_body_floor_delta=geometry['minimum_body_floor_delta_native'],
        no_native_carry_baked_into_body=geometry['maximum_body_pelvis_forward_change_native'] <= .25,
        focused_log_sha256=sha(log), audit_sha256=sha(audit_path), tests_sha256=tests,test_evidence=evidence,
        qualifier_sha256=sha(Path(__file__)), live_gameplay_verified=False,
        manual_gates=['Normal dash/facing/Size/slopes/ledges and interruptions',
                      'Actual hit feel/balance, movement and rendering in the user-operated emulator'])
    latest = capture.parent/'latest-build.json'
    if latest.exists():
        previous=read(latest)
        if previous['rom_sha256'].lower()!=sha(rom):
            predecessor=Path(manifest['dash_authoring']['reference_capture']);prior=read(predecessor/'build.json')
            require(previous['rom_sha256'].lower()==prior['rom_sha256'].lower()==sha(predecessor/'ssb64asm_extra.z64'),
                    'Latest is neither this candidate nor the exact qualified35clip predecessor')
            for name,value in manifest['dash_authoring']['baseline62_files'].items():
                require(sha(predecessor/'source-inputs'/name)==value,'Qualified predecessor62file baseline differs: '+name)
        saved_latest=capture/'latest.before-dash-qualification.json'
        if not saved_latest.exists():saved_latest.write_bytes(latest.read_bytes())
    backup = capture/'build.before-dash-qualification.json'
    if not backup.exists():
        backup.write_bytes(build_path.read_bytes())
    write(capture/'dash-qualification.json', result)
    build.update(status='physical_dash_grabs_combat_A_specials_callbacks_resources_portable_passed_gameplay_unverified',
                 captured_callback_checks=78, captured_native_checks=55, captured_data_checks=23,
                 resource_checks=39, root_verification='dash-qualification.json',
                 compiled_callback_checks='passed',first_A_group_compiled_checks='passed',combat_group_compiled_checks='passed',
                 native_grab_group_compiled_checks='passed',native_dash_group_compiled_checks='passed',own_dash=True,tests_sha256=tests,
                 verification_finished_utc=datetime.now(timezone.utc).isoformat())
    write(build_path, build); write(latest, build)
    return {key: value for key, value in result.items() if key not in ('files', 'tests_sha256')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True); parser.add_argument('--portable-stage', type=Path, required=True)
    args = parser.parse_args(); print(json.dumps(qualify(args.capture.resolve(), args.portable_stage.resolve()), indent=2))
