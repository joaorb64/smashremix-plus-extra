"""Complete86 canonical-only identity build; no installation is performed."""
from datetime import datetime, timezone
import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.achilles.identity_build_contract import adoption, identity_branch, need, sha, CANONICAL_INPUTDELAY_SHA256
from scripts.achilles.identity_package import compose, inventory, validate_complete
from scripts.achilles.identity_layer import SOURCE
from scripts.achilles.verify_identity_build_v2 import require_binding_inventory

PACKAGE = ROOT / 'extra_characters/Achilles'
SUPPORT = ('scripts/achilles_pipeline.py', 'scripts/build-achilles.ps1', 'scripts/heavy_resource.py',
    'scripts/unittest_success_log.py', 'scripts/unittest_case_inventory.py', 'scripts/blitz/boot_check.py', 'scripts/blitz_pipeline.py',
    'scripts/blitz_humanoid/animation.py', 'scripts/blitz_humanoid/export_animation.py',
    'scripts/blitz_humanoid/export_model.py', 'scripts/blitz_humanoid/profile.py', 'scripts/blitz_humanoid/rig.py',
    'scripts/rodman/kit_native_fixture.py', 'scripts/rodman/kit_compiled_fixture.py', 'tests/blitz_mips.py',
    'character_appender.py', 'patch_extra.bat', 'SSB.py',
    'smashremix_overwrite/ExtraCharacterSelect.asm')
TESTS = tuple(p.relative_to(ROOT).as_posix() for p in sorted((ROOT / 'tests').glob('test_achilles*.py')))
OBSERVER_REVIEW_SHA256 = '3489580a053672c3e320f8c2f79146cc24e5b14259de7ed7f87de557e977441f'
OBSERVER_REVIEW = ROOT / 'artifacts/achilles/identity-20261128/descriptorless-observer-v2/root-observer-review-v1.json'


def observer_adoption():
    need(isinstance(OBSERVER_REVIEW_SHA256, str) and len(OBSERVER_REVIEW_SHA256) == 64,
         'Actual focused descriptorless observer/root review required before fresh public39')
    need(sha(OBSERVER_REVIEW) == OBSERVER_REVIEW_SHA256, 'Exact actual focused observer root review changed')
    review = json.loads(OBSERVER_REVIEW.read_text())
    proof_path = Path(review['actual_observer_proof'])
    proof = json.loads(proof_path.read_text())
    failed = ROOT / 'artifacts/achilles/builds/20261129-043225-866590'
    original = json.loads((failed / 'build.json').read_text())
    need(review['schema'] == 'achilles-root-actual45-43payload-42binding-observer-review-v1' and
         review['accepted_for_fresh_public39'] and review['actual_observer_exit_code'] == 0 and
         review['failed_original_public_remains_unqualified'] and
         review['actual_observer_proof_sha256'] == sha(proof_path) and proof['pass_all'] and
         proof['helper_sha256'] == sha(ROOT / 'scripts/achilles/verify_identity_build_v2.py') and
         proof['rom_sha256'] == original['rom_sha256'] == sha(original['rom']) and
         proof['symbols_sha256'] == original['symbols_sha256'] == sha(original['symbols']) and
         proof['actual_full86_captured_source_RAW'] == inventory(PACKAGE) and
         original['status'] == 'failed' and review['original_public_parent_exit_code'] == 1 and
         review['native_playback_heap_boot_not_run_by_focused_observer'] and
         not review['live_gameplay_verified'], 'Actual focused observer provenance/scope required')
    require_binding_inventory(proof, json.loads((PACKAGE / 'source-manifest.json').read_text()))
    return review


def helper_inventory():
    paths = [p for p in (ROOT / 'scripts/achilles').glob('*.py')]
    # CharacterAppender dynamically imports multiple processors and injector,
    # audio, image, palette, relocation and template helpers. Freeze the entire
    # plugin package, including non-.py package resources, not one direct file.
    paths.extend(p for p in (ROOT / 'smashremix_extra').rglob('*') if p.is_file() and
                 '__pycache__' not in p.parts and p.suffix != '.pyc')
    paths.extend(ROOT / name for name in (*SUPPORT, *TESTS))
    paths.extend(ROOT / name for name in ('requirements.txt', 'requirements.lock', 'pyproject.toml', 'uv.lock')
                 if (ROOT / name).is_file())
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}


def inputdelay_inventory():
    return {name: sha(ROOT / name) for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')}


LEGACY39_IDS_SHA256 = 'a7479b80b0dffa76c39dfbe6e0176f40ed7482bc2f075ac7192951635821322e'
LEGACY39_MODULES = {'test_achilles_attacks', 'test_achilles_combat', 'test_achilles_recovery', 'test_achilles_signatures'}
NATIVE_POLICY = {'AchillesCompiledTests': 'Requires matching captured --rom and --symbols',
                 'AchillesRecoveryCompiledTests': 'Requires matching new captured --rom and --symbols'}
METADATA_REPLAY_REVIEW_SHA256 = 'b060fe8bfc0a0fae3cb07da056813c2f6d0c4453c9592016c81b9ce71afde5aa'
METADATA_REPLAY_REVIEW = ROOT / 'artifacts/achilles/identity-20261128/metadata-replay46-v1/root-metadata-review-v1.json'


def declared_cases():
    from scripts.unittest_case_inventory import discover_cases
    sys.path.insert(0, str(ROOT / 'tests'))
    need({Path(p).stem for p in TESTS} == LEGACY39_MODULES | {'test_achilles_source', 'test_achilles_package'},
         'Freeze the complete actual six-file test_achilles*.py inventory')
    discovered = discover_cases([Path(p).stem for p in TESTS])
    result = {}
    for name, metadata in discovered.items():
        native = metadata['class_name'] in NATIVE_POLICY
        need(not metadata['method_skip'] and metadata['class_skip'] == native and
             (metadata['class_skip_reason'] == NATIVE_POLICY[metadata['class_name']] if native else metadata['class_skip_reason'] is None),
             'Only the two declared captured-native class skips are allowed')
        result[name] = dict(metadata, native=native,
            discovery_skip_reason=NATIVE_POLICY[metadata['class_name']] if native else None)
    legacy = sorted(name for name, row in result.items() if row['module'] in LEGACY39_MODULES)
    digest = __import__('hashlib').sha256((json.dumps(legacy, separators=(',', ':')) + '\n').encode()).hexdigest()
    need(len(legacy) == 39 and digest == LEGACY39_IDS_SHA256 and len(result) == 46 and
         sum(row['native'] for row in result.values()) == 28,
         'Preserve original39 plus actual source/package7: all46 =18data+28native')
    return result


def reconciliation_core_sha256():
    tree = ast.parse(Path(__file__).read_bytes())
    names = {'declared_cases', 'reconcile_texts', 'reconcile_cases'}
    core = {node.name: ast.dump(node, include_attributes=False) for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in names}
    value = dict(functions=core, test_files=TESTS, native_policy=NATIVE_POLICY,
                 legacy39=LEGACY39_IDS_SHA256,
                 inventory_helper_sha256=sha(ROOT / 'scripts/unittest_case_inventory.py'))
    return __import__('hashlib').sha256((json.dumps(value, sort_keys=True) + '\n').encode()).hexdigest()


def reconcile_texts(unit_text, callback_texts, declared):
    """Pure log reconciliation; projections never execute or invent a test."""
    from scripts.unittest_success_log import START, SUMMARY, parse_text
    need(len(declared) == 46 and sum(row['native'] for row in declared.values()) == 28,
         'Actual46/18/28 inventory required')
    data_ids = {name for name, row in declared.items() if not row['native']}
    native_ids = set(declared) - data_ids
    lines, skipped, seen, summaries, endings = [], [], set(), 0, 0
    for value in unit_text.splitlines():
        start = START.fullmatch(value)
        if start:
            short = '.'.join(start[2].split('.')[-2:])
            need(short in declared and short not in seen and start[2] == declared[short]['full_id'],
                 'Unknown, duplicated or wrong-context discovery case')
            seen.add(short)
            tail = start[3].strip()
            if tail.startswith('skipped '):
                need(declared[short]['native'] and
                     ast.literal_eval(tail[8:]) == declared[short]['discovery_skip_reason'],
                     'Wrong discovery skip reason or non-native skip')
                skipped.append(dict(case_id=short, full_id=start[2], reason=ast.literal_eval(tail[8:])))
                continue
            need(not declared[short]['native'], 'Native discovery case unexpectedly ran outside its captured phase')
        elif SUMMARY.fullmatch(value):
            need(int(SUMMARY.fullmatch(value)[1]) == len(declared), 'Complete46 discovery summary required')
            summaries += 1
            value = re.sub(r'^Ran \d+ tests', 'Ran ' + str(len(data_ids)) + ' tests', value)
        elif value.startswith('OK (skipped='):
            need(value == 'OK (skipped=28)', 'Exactly28 declared native discovery skips required')
            endings += 1
            value = 'OK'
        lines.append(value)
    need(seen == set(declared) and summaries == endings == 1 and
         {row['case_id'] for row in skipped} == native_ids and len(skipped) == 28,
         'Missing discovery data/native case, summary or declared28 skip')
    normalized = '\n'.join(lines) + '\n'
    data = parse_text(normalized, 18, data_ids)
    phases = {'callbacks': 'test_achilles_signatures', 'recovery-callbacks': 'test_achilles_recovery'}
    need(set(callback_texts) == set(phases), 'Both actual captured callback suite logs required')
    raw_runs, records, all_callback_ids = {}, [], set()
    native_successes, data_repeats = [], []
    for phase, module in phases.items():
        expected = {name for name, row in declared.items() if row['module'] == module}
        # The CLI executes the named test file as __main__, unlike discovery.
        for value in callback_texts[phase].splitlines():
            start = START.fullmatch(value)
            if start:
                short = '.'.join(start[2].split('.')[-2:])
                need(short in expected and start[2] == '__main__.' + short,
                     'Unknown or wrong-context captured callback case')
        parsed = parse_text(callback_texts[phase], len(expected), expected)
        raw_runs[phase] = parsed['full_ids']
        for full, short in zip(parsed['full_ids'], parsed['case_ids']):
            need(short not in all_callback_ids, 'Duplicate actual callback/native case across phases')
            all_callback_ids.add(short)
            row = dict(phase=phase, full_id=full, case_id=short,
                       declared_native=declared[short]['native'], discovery_full_id=declared[short]['full_id'])
            records.append(row)
            (native_successes if row['declared_native'] else data_repeats).append(row)
    actual_native = [row['case_id'] for row in native_successes]
    need(len(records) == 35 and len(actual_native) == len(set(actual_native)) == 28 and
         set(actual_native) == native_ids and len(data_repeats) == 7 and
         all(row['case_id'] in data_ids for row in data_repeats),
         'All35 raw callbacks must be exactly28 native plus7 declared data repeats')
    need(set(data['case_ids']) | set(actual_native) == set(declared) and
         not(set(data['case_ids']) & set(actual_native)), 'All46 distinct checks must close as18data+28native')
    return dict(unique_checks=46, data_checks=18, native_checks=28,
        actual_data_successes=data['case_ids'], actual_native_successes=actual_native,
        raw_captured_callback_full_IDs=raw_runs, actual_raw_callback_success_count=35,
        raw_callback_success_records=records, callback_data_repeat_records=data_repeats,
        callback_data_repeat_count=7, repeats_counted_as_additional_checks=False,
        discovery_only_native_skips=skipped, qualification_skips=0,
        all46_case_IDs_passed=True, original39_case_IDs_preserved=True,
        inventory_full_metadata=declared), normalized


def reconcile_cases(folder, declared, output_dir=None):
    folder = Path(folder)
    texts = {name: (folder / (name + '.stderr.log')).read_text(encoding='utf-8-sig')
             for name in ('callbacks', 'recovery-callbacks')}
    result, normalized = reconcile_texts((folder / 'unit.stderr.log').read_text(encoding='utf-8-sig'), texts, declared)
    destination = folder if output_dir is None else Path(output_dir)
    output = destination / 'unit-data-successes-normalized46.txt'
    need(not output.exists(), 'Preserve every metadata projection attempt')
    output.write_text(normalized, encoding='utf-8', newline='\n')
    result['raw_unit_log_sha256'] = sha(folder / 'unit.stderr.log')
    result['raw_callback_log_sha256'] = {name: sha(folder / (name + '.stderr.log')) for name in texts}
    result['explicit_data_projection_sha256'] = sha(output)
    return result


def metadata_adoption():
    need(isinstance(METADATA_REPLAY_REVIEW_SHA256, str) and len(METADATA_REPLAY_REVIEW_SHA256) == 64,
         'Actual focused46 metadata replay/root review required before a fresh public46 build')
    need(sha(METADATA_REPLAY_REVIEW) == METADATA_REPLAY_REVIEW_SHA256, 'Actual replay/root review changed')
    review = json.loads(METADATA_REPLAY_REVIEW.read_text())
    path = Path(review['actual_metadata_replay_proof'])
    proof = json.loads(path.read_text())
    need(review['schema'] == 'achilles-root-actual46-metadata-replay-review-v1' and
         review['accepted_for_new_fresh_public46'] and review['actual_replay_job_exit_code'] == 0 and
         review['original_failed_capture_remains_unqualified'] and
         review['actual_metadata_replay_proof_sha256'] == sha(path) and proof['pass_all_metadata_replay'] and
         proof['reconciliation_core_sha256'] == reconciliation_core_sha256() and
         proof['helper_sha256'] == sha(ROOT / 'scripts/achilles/reconcile_identity_metadata_v1.py') and
         proof['shared_inventory_helper_sha256'] == sha(ROOT / 'scripts/unittest_case_inventory.py') and
         proof['all_six_current_test_files'] == {p: sha(ROOT / p) for p in TESTS} and
         review['original_public_parent_exit_code'] == 1 and
         proof['actual_reconciliation']['all46_case_IDs_passed'] and proof['negative_controls_count'] == 5 and
         proof['no_tests_native_build_or_original_capture_mutation'] and not proof['old_capture_qualified'],
         'Actual reviewed46 reconciliation and rejection controls required')
    return review


def run(args):
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    observer_adoption()
    metadata_adoption()
    need(identity_branch(PACKAGE), 'Only exact installed identity43 enters this branch')
    original_inputdelay = inputdelay_inventory()
    canonical = CANONICAL_INPUTDELAY_SHA256
    need(all(value == canonical for value in original_inputdelay.values()), 'InputDelay differs from its exact qualified canonical bytes')
    started = datetime.now(timezone.utc)
    folder = ROOT / 'artifacts/achilles/builds' / started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    result = dict(character='Achilles', own_quiet_identity=True, status='identity86_preflight_pending',
        started_utc=started.isoformat(), live_gameplay_verified=False, qualification_complete=False,
        public_wrapper_exit_requires_external_observation=True, expected_canonical_InputDelay_sha256=canonical,
        original_InputDelay_hashes=original_inputdelay, steps=[])
    phase = 'preflight'
    def save():
        (folder / 'build.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    save()
    try:
        acceptance, source86 = adoption(PACKAGE)
        declared = declared_cases()
        helpers = helper_inventory()
        for name in helpers:
            target = folder / 'frozen-helpers' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        for name in original_inputdelay:
            target = folder / 'original-InputDelay' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
            need(sha(target) == canonical, 'Actual original canonical InputDelay capture differs')
        result.update(source86_RAW=source86, physical_source_input_count=86, frozen_helpers=helpers,
            actual_adoption_sha256=sha(ROOT / 'artifacts/achilles/identity-20261128/production-acceptance-v1.json'),
            canonical_InputDelay_sha256=canonical, status='canonical_only86_reproduction_pending')
        (folder / 'declared-case-IDs.json').write_text(json.dumps(declared, indent=2) + '\n', encoding='utf-8')
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)
        def unchanged():
            need(inventory(PACKAGE) == source86, 'Complete installed86 changed during fresh build')
            need(all(sha(ROOT / name) == h for name, h in helpers.items()), 'Frozen helper/test changed during fresh build')
            need(inputdelay_inventory() == original_inputdelay, 'Exact original/current canonical InputDelay changed during fresh build')
        def step(name, command, timeout=900):
            nonlocal phase
            phase = name
            row = dict(name=name, argv=command, started_utc=datetime.now(timezone.utc).isoformat(), exit_code=None,
                       InputDelay_before=inputdelay_inventory())
            result['steps'].append(row)
            save()
            with (folder / (name + '.stdout.log')).open('w', encoding='utf-8') as out, (folder / (name + '.stderr.log')).open('w', encoding='utf-8') as err:
                child = subprocess.Popen(command, cwd=ROOT, stdout=out, stderr=err, env=env, creationflags=flags)
                row['retained_owned_pid'] = child.pid
                save()
                try:
                    code = child.wait(timeout=timeout)
                except subprocess.TimeoutExpired as error:
                    cleanup = dict(owned_root_pid=child.pid, retained_Popen_handle=True,
                                   timed_out_after_seconds=timeout, taskkill_argv=None)
                    cleanup_started = time.monotonic()
                    try:
                        if child.poll() is None:
                            argv = ['taskkill.exe', '/PID', str(child.pid), '/T', '/F']
                            cleanup['taskkill_argv'] = argv
                            killed = subprocess.run(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                    timeout=15, creationflags=flags)
                            cleanup.update(taskkill_returncode=killed.returncode,
                                           tree_kill_command_succeeded=killed.returncode == 0)
                        else:
                            cleanup['tree_kill_skipped_owned_root_already_exited'] = True
                    except BaseException as failure:
                        cleanup['tree_kill_exception'] = repr(failure)
                        error.add_note('Owned child cleanup failed: ' + repr(failure))
                    try:
                        child.wait(timeout=15)
                        cleanup['owned_root_closed_after_bounded_wait'] = True
                    except BaseException as failure:
                        cleanup['owned_root_closed_after_bounded_wait'] = False
                        cleanup['owned_wait_exception'] = repr(failure)
                        error.add_note('Owned child bounded wait failed: ' + repr(failure))
                    cleanup['elapsed_seconds'] = time.monotonic() - cleanup_started
                    try:
                        (folder / (name + '.timeout-cleanup.json')).write_text(json.dumps(cleanup, indent=2) + '\n', encoding='utf-8')
                    except BaseException as failure:
                        error.add_note('Owned child cleanup report failed: ' + repr(failure))
                    raise
                finally:
                    row.update(exit_code=child.returncode, finished_utc=datetime.now(timezone.utc).isoformat(),
                               InputDelay_after=inputdelay_inventory())
                    save()
            need(code == 0, 'Achilles ' + name + ' failed; preserve ' + str(folder))
            unchanged()
        if not args.skip_export:
            step('export', [sys.executable, str(ROOT / 'scripts/achilles_pipeline.py'), '--stage-only'])
            text = (folder / 'export.stdout.log').read_text(encoding='utf-8')
            objects = []
            for match in re.finditer(r'\{', text):
                try:
                    value, consumed = json.JSONDecoder().raw_decode(text[match.start():])
                    if isinstance(value, dict) and 'stage' in value and value.get('source_sha256') == SOURCE:
                        objects.append(value)
                except ValueError:
                    pass
            need(len(objects) == 1 and objects[0]['status'] == 'staged_signature_review_pending',
                 'One actual canonical stage-only export record required')
            composed = compose(Path(objects[0]['stage']), folder / 'canonical-export86', Path(acceptance['original83_backup']))
            need(composed['actual_full86_RAW'] == source86 and composed['canonical_before_RAW'] == source86,
                 'Actual canonical-only full86 source reproduction differs in a physical byte')
            result.update(actual_canonical_only_full86_reproduction=True,
                canonical_reproduction_receipt_sha256=sha(folder / 'canonical-export86/matched-package.json'))
        else:
            result.update(export_skipped=True, actual_canonical_only_full86_reproduction_in_this_build=False,
                prior_reviewed_canonical_repeat_required_and_verified=True)
        shutil.copytree(PACKAGE, folder / 'source-inputs')
        need(inventory(folder / 'source-inputs') == source86, 'Snapshot omitted/changed a physical image/support/source file')
        validate_complete(folder / 'source-inputs')
        result['source_manifest_sha256'] = sha(folder / 'source-inputs/source-manifest.json')
        result['runtime_sources'] = {p.relative_to(ROOT).as_posix(): sha(p) for p in PACKAGE.rglob('*.asm')}
        step('unit', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_achilles*.py', '-v'])
        step('append', [sys.executable, str(ROOT / 'character_appender.py'), '--single_character', 'Achilles'])
        step('assemble', ['cmd.exe', '/d', '/c', str(ROOT / 'patch_extra.bat')])
        assembly = (folder / 'assemble.stdout.log').read_text(errors='replace') + (folder / 'assemble.stderr.log').read_text(errors='replace')
        need(not re.search(r'NOT ENOUGH ACTION SLOTS|UNSUPPORTED STALING ID|edit_action aborted', assembly, re.I),
             'Actual native allocation/action warning must not be accepted')
        for source, name in ((ROOT / 'ssb64asm_extra.z64', 'Achilles-charge-shield.z64'),
                (ROOT / 'output.log', 'output.log'), (ROOT / 'logfile.log', 'symbols.log')):
            need(datetime.fromtimestamp(source.stat().st_mtime, timezone.utc) >= started, 'Build output is stale: ' + str(source))
            shutil.copyfile(source, folder / name)
        shutil.copyfile(ROOT / 'src/File.asm', folder / 'File.asm')
        shutil.copytree(ROOT / 'build/extra_characters/Achilles', folder / 'package')
        output = (folder / 'output.log').read_text(errors='replace')
        ids = re.findall(r'^ACHILLES ID:\s*(0x[0-9A-Fa-f]+)', output, re.M)
        need(len(ids) == 1 and re.search(r'Added Character:\s*ACHILLES\b', output), 'Fresh dynamic Achilles ID missing/ambiguous')
        result.update(fighter_id=ids[0], rom=str(folder / 'Achilles-charge-shield.z64'),
            rom_sha256=sha(folder / 'Achilles-charge-shield.z64'), symbols=str(folder / 'symbols.log'),
            symbols_sha256=sha(folder / 'symbols.log'), file_definitions_sha256=sha(folder / 'File.asm'),
            processed_package_RAW=inventory(folder / 'package'), status='identity43_fresh_native_resources_heap_boot_pending')
        save()
        step('callbacks', [sys.executable, str(ROOT / 'tests/test_achilles_signatures.py'), '--rom', result['rom'], '--symbols', result['symbols']], 300)
        step('recovery-callbacks', [sys.executable, str(ROOT / 'tests/test_achilles_recovery.py'), '--rom', result['rom'], '--symbols', result['symbols']], 300)
        step('identity-files', [sys.executable, str(ROOT / 'scripts/achilles/verify_identity_build_v2.py'), str(folder)], 180)
        step('identity-native', [sys.executable, str(ROOT / 'scripts/achilles/verify_identity_runtime_v2.py'), '--capture', str(folder)], 900)
        step('animation-heap', [sys.executable, str(ROOT / 'scripts/achilles/verify_animation_heap.py'), '--capture', str(folder)], 300)
        step('boot', [sys.executable, str(ROOT / 'scripts/achilles/verify_build.py'), str(folder)], 180)
        actual_cases = reconcile_cases(folder, declared)
        files = json.loads((folder / 'identity-compiled-files-v2.json').read_text())
        native = json.loads((folder / 'identity-native.json').read_text())
        heap = json.loads((folder / 'animation-heap.json').read_text())
        boot = json.loads((folder / 'verification.json').read_text())
        require_binding_inventory(files, json.loads((PACKAGE / 'source-manifest.json').read_text()))
        need(files['pass_all'] and len(files['actual45_resources']) == 45 and
             native['schema'] == 'achilles-fresh-compiled43payload-42binding-quiet-identity-native-v2' and
             native['actual_owned_payloads'] == 43 and native['actual_parameter_bound_clips'] == 42 and
             native['descriptorless_GRAB_WAIT_holds_terminal_PULL'] and native['GRAB_WAIT_File_loaded_by_native'] is False and
             native['pass_all'] and heap['pass_all'] and boot['offline_boot_checks_passed'], 'Actual fresh resources/native/heap/boot must all pass')
        for proof in (files, native, heap, boot):
            need(proof['rom_sha256'] == result['rom_sha256'] and proof['symbols_sha256'] == result['symbols_sha256'],
                 'All final gates must use this same captured ROM/symbols')
        need(inventory(folder / 'source-inputs') == source86, 'Frozen complete86 capture changed')
        unchanged()
        result.update(status='identity43_resources_native_callbacks_heap_boot_passed_manual_gameplay_unverified',
            finished_utc=datetime.now(timezone.utc).isoformat(), compiled_callback_checks='passed',
            quiet_identity_actual_compiled_bindings='passed', quiet_identity_actual_native_playback='passed',
            actual_native_animation_heap_checks='passed', offline_boot_checks='passed',
            actual_case_reconciliation=actual_cases, actual_registered_resources=45, actual_owned_clip_payloads=43,
            actual_parameter_bound_clip_count=42, descriptorless_native_states=['GRAB_WAIT'],
            captured_physical_inputs=86, evidence_receipts={name: sha(folder / name) for name in
                ('identity-compiled-files-v2.json', 'identity-native.json', 'animation-heap.json', 'verification.json')})
        result['final_InputDelay_hashes'] = inputdelay_inventory()
        save()
        (folder.parent / 'latest-build.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(dict(capture=str(folder), fighter_id=ids[0], resources=45, owned_payloads=43, parameter_bound_clips=42, descriptorless_states=1, physical_inputs=86,
            unique_checks=46, data_checks=18, native_checks=28,
            native_playback_heap_boot='passed', live_gameplay_verified=False, qualification_complete=False)), flush=True)
        return result
    except BaseException:
        result.update(status='failed', failed_phase=phase, failed_utc=datetime.now(timezone.utc).isoformat(), exception=traceback.format_exc())
        save()
        raise
