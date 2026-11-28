"""Start-frozen full41 capture and all29 actual named-case reconciliation.

Original11 source/12 native IDs remain. Only two source bodies gain guarded
41 branches; every original native test method AST must remain exact.
"""
import ast
from pathlib import Path
import re
import shutil

from scripts.mises import normal41_contract as C
from scripts.unittest_success_log import START,SUMMARY,parse_text,read_successful_cases

ROOT=C.ROOT
ORIGINAL_METHOD_AST={'tests/test_mises_package.py::MisesHeadTests.test_nose_has_short_projection_and_finite_blunt_tip': '05bcea73ca6fd592f6dda3691abf5f5c7110fba6d4cc0bfd6187029a6dae7a1a', 'tests/test_mises_package.py::MisesExportTests.test_source_and_complete_native_export_set_are_matched': 'f9dbad4a6521496a24d3d614e3d8ef916d55712ed1cca5d653c8d925701cbd9b', 'tests/test_mises_package.py::MisesExportTests.test_native_contract_and_internal_chains_remain_valid': '9f874c5e36202251fd80bfbb46450923d061c62268e6f5c0fcb827df4a9ff023', 'tests/test_mises_package.py::MisesExportTests.test_actual_export_has_original_book_on_intended_native_joint': 'a5f1380fcede55678e09773fa9e0e334e995f92457c35519c33840d1ce318f83', 'tests/test_mises_package.py::MisesExportTests.test_rendered_stock_obeys_native_ci4_color_budget': '26c235201a7fffd26d36ad7fa155e47ef62348da53bc8eeff3e2f7abcb54ae23', 'tests/test_mises_package.py::MisesInstallTests.test_corrupt_staged_binary_cannot_replace_active_package': 'bf05eec99d1777ae78fa2bc7978ca9cafcb3e900db848635932b89d8bc798973', 'tests/test_mises_package.py::MisesInstallTests.test_partial_replacement_failure_rolls_back_every_binary': '07364d7c5bf800ed75f54a72f1befc4c8e596327f6aaeec68b758122526730d5', 'tests/test_mises_package.py::MisesInstallTests.test_commit_manifest_is_compact_and_staging_keeps_vertex_evidence': 'eb13086032804ac040b874f5604d9a16af655e8cd0f04c86c06643376019d0bb', 'tests/test_mises_package.py::MisesInstallTests.test_manifest_replacement_failure_restores_source_and_native_group': '2df30df8ae01706f4bfcd3ae6bca24df9099671c2d998c2b328f2c3a64c8b7e9', 'tests/test_mises_package.py::MisesInstallTests.test_runtime_change_after_staging_refuses_install': 'fe8a18a3bdad7a4fe04c8080a7fdaabcc97c7e8fce168edc8768cc10087f48a2', 'tests/test_mises_package.py::MisesInstallTests.test_tracked_text_runtime_identity_accepts_only_line_ending_equivalence': 'e78d42663561641feb2114e07e905c1b1cda1633d9e14843623f6d41d9cb3ce4', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_owned_inputs_and_no_native_catch_callbacks': '87f7f36abb45532dec3b30117bf244dbf67eb939bc4bf06d834540532366d578', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_all_seven_registered_animation_resources_are_exact': '5dc1e4ecc9d63f19ccfe6edfb213d13c019d7b7d792324cc047684d5533ef3d7', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_initial_zero_is_valid_then_terminal_zero_finishes': '9cceec47e5bbeaecc3469398c85ca3d1b134d2a24c1d1d64372a3c222e4bc379', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_actual_set_air_consumes_max_jumps_and_impulse_occurs_once': '150f2be5cabce14e6337a9c266d0ad1c3dea24203042db75537686d0d86a412c', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_walkoff_during_up_startup_reconsumes_jumps_after_real_set_air': 'd7fb2d5abebee52a55473dc4cb3ee8eca03c5fb2884995404604d0b53beb59f8', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_stale_or_foreign_callbacks_cannot_change_new_state': 'fa216931893337abde21ff5865e19ebe7dd5e34e59aa5c55a0fdaa1c87fef1af', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_cleanup_is_owned_and_helpless_has_no_cancel': '89627b2e20258f3ca90ddb14298c8a72d5dbd87a3bd870ee3d0772d45f3df92b', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_collision_routes_and_up_landing_keep_native_lifecycle': 'f70d1eea99452d5b13af50ddad06d67e9b60ab6a64b892be07a10d994d1774f3', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_air_move_physics_runs_native_gravity_instead_of_freezing': 'd739823e721c273a2d6aa1f1b529c713beda8fdd6ec5d493bc864fde9d88535b', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_actual_constructor_and_topn_scale_hooks_apply_default_once': 'b7aa57b0f8aeaedea44f26da99fa7b159d2eef8214218c655ce480626557fccc', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_native_command_window_and_kinetic_landing_preserve_victim_records': '88bc20b3eb2131f47d91b6015add8be9a07d6c711f0ea17bdf59e3b64593d471', 'tests/test_mises_runtime.py::MisesRuntimeTests.test_compiled_book_center_and_radius_cover_actual_packed_prop': '9003fd55569c4fffd8db4b727f67b525e0cc013618386803a908cbf780c25770'}
ALLOWED_SOURCE_BRANCHES={
 'tests/test_mises_package.py::MisesExportTests.test_source_and_complete_native_export_set_are_matched',
 'tests/test_mises_package.py::MisesExportTests.test_actual_export_has_original_book_on_intended_native_joint',
}
NEW_METHODS=(
 'test_01_actual19_Files_and18_native_constructor_states',
 'test_02_actual18_inputs16_negative450_body6_combo14_finite',
 'test_03_actual168_book48_Size_point_damage_rows',
 'test_04_actual126_intact_own11_victim_sweep_group_damage_rows',
 'test_05_actual402_owned_crouch_and_loaded0_post1_endpoint_rows',
 'test_06_actual36_native_ground_physics_map_Fall_rows',
)
EXPECTED_NEW_ROWS=(37,504,168,126,402,36)


def method_ast(path):
    result = {}
    tree = ast.parse(Path(path).read_bytes())
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for method in cls.body:
                if isinstance(method, ast.FunctionDef) and method.name.startswith('test_'):
                    result[cls.name + '.' + method.name] = C.digest(ast.dump(method, include_attributes=False).encode())
    return result


def case_inventory():
    data, native, current = [], [], {}
    for name in ('tests/test_mises_package.py', 'tests/test_mises_runtime.py'):
        module = Path(name).stem
        for method, hashed in method_ast(ROOT / name).items():
            key = name + '::' + method
            C.need(key in ORIGINAL_METHOD_AST, 'Unexpected or renamed original Mises case')
            if key not in ALLOWED_SOURCE_BRANCHES:
                C.need(hashed == ORIGINAL_METHOD_AST[key], 'Original Mises case body changed: ' + key)
            current[key] = hashed
            (native if module == 'test_mises_runtime' else data).append(module + '.' + method)
    C.need(set(current) == set(ORIGINAL_METHOD_AST) and len(data) == 11 and len(native) == 12,
           'All original23 named cases required')
    new = method_ast(ROOT / 'scripts/mises/normal41_tests.py')
    C.need(set(new) == {'CapturedNormalTests.' + method for method in NEW_METHODS}, 'Six concrete new captured methods required')
    return dict(data_ids=sorted(data), old_native_ids=sorted(native),
        new_native_ids=['normal41_tests.CapturedNormalTests.' + n for n in NEW_METHODS],
        actual_method_AST=current, new_method_AST=new, original23_ids=sorted(data + native),
        expected_unique_cases=29, expected_source_cases=11, expected_native_cases=18)


def dependencies():
    seeds = ['character_appender.py', 'scripts/mises_pipeline.py', 'scripts/mises/verify_package.py',
        'scripts/mises/check_build.py', 'scripts/mises/normal41_build.py', 'scripts/mises/normal41_build_support.py',
        'scripts/mises/normal41_pipeline.py', 'scripts/mises/normal41_tests.py', 'scripts/mises/normal41_smoke.py', 'scripts/mises/normal41_compiled.py',
        'scripts/mises/normal41_heap.py', 'scripts/mises/normal_pipeline.py', 'scripts/mises/export_normal_source.py',
        'scripts/mises/probe_normals_contacts_v2.py', 'scripts/heavy_resource.py',
        'tests/test_mises_package.py', 'tests/test_mises_runtime.py']
    pending, seen = [ROOT / name for name in seeds], set()
    def module(parts):
        path = ROOT.joinpath(*parts)
        for candidate in (path.with_suffix('.py'), path / '__init__.py'):
            if candidate.is_file():
                pending.append(candidate)
    while pending:
        path = pending.pop().resolve()
        if path in seen:
            continue
        C.need(path.is_relative_to(ROOT), 'Mises build helper escaped repository')
        seen.add(path)
        tree = ast.parse(path.read_bytes())
        package = list(path.parent.relative_to(ROOT).parts)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module(alias.name.split('.'))
            elif isinstance(node, ast.ImportFrom):
                base = package[:len(package) - node.level + 1] if node.level else []
                base += node.module.split('.') if node.module else []
                module(base)
                for alias in node.names:
                    if alias.name != '*':
                        module(base + alias.name.split('.'))
    seen.update(p.resolve() for p in (ROOT / 'smashremix_extra').rglob('*.py'))
    seen.update(ROOT / name for name in ('scripts/build-mises.ps1', 'patch_extra.bat',
        'src/InputDelay.asm', 'smashremix/src/InputDelay.asm', 'smashremix/src/Moveset.asm',
        'smashremix/src/Character.asm', 'smashremix/assembler/N64.inc', 'smashremix/assembler/bass.exe'))
    return {path.relative_to(ROOT).as_posix(): C.sha(path) for path in sorted(seen)}


def prerequisites(package, repeat_path, repeat_sha, backup):
    package, repeat_path, backup = map(Path, (package, repeat_path, backup))
    record, raw = C.guard(package)
    C.need(C.inventory(backup) == record['original27_RAW'] and len(C.inventory(backup)) == 27,
           'Actual full27 predecessor backup required, never the historical25 snapshot')
    C.need(C.sha(repeat_path) == repeat_sha, 'Actual fresh canonical source-repeat hash required')
    outer = C.read(repeat_path)
    C.need(outer['schema'] == 'mises-normal41-current-canonical-source-repeat-v1' and outer['pass_all'] and
        outer['routine_canonical_only'] and outer['all41_RAW'] == raw and outer['actual_export_exit_code'] == 0 and
        Path(outer['source_authority']).resolve() == (C.PACKAGE / 'mises.blend').resolve() and
        outer['source_sha256'] == C.SOURCE and (outer['source_Actions'], outer['native_clips']) == (25, 17),
        'Actual installed canonical source25/native17/complete41 regeneration required')
    command = outer['actual_export_command']
    C.need('--blend' in command and '--template' in command and
        Path(command[command.index('--blend') + 1]).resolve() == (C.PACKAGE / 'mises.blend').resolve() and
        Path(command[command.index('--template') + 1]).resolve() == C.PACKAGE.resolve() and
        '--assert-match-to' in command, 'Canonical-only actual export invocation required')
    child = Path(outer['actual_source_receipt'])
    C.need(C.sha(child) == outer['actual_source_receipt_sha256'] and
        C.sha(outer['actual_canonical_repeat']) == outer['actual_canonical_repeat_sha256'] and
        C.sha(ROOT / 'scripts/mises/export_normal_source.py') == outer['actual_export_helper_sha256'],
        'Actual source export helper/receipt changed')
    C.verify_source_receipt(child, raw)
    C.need(C.inventory(outer['stage']) == raw and C.read(outer['actual_canonical_repeat'])['package41_RAW'] == raw,
        'All41 first/current/repeat bytes required')
    return record, raw, outer


def begin_snapshot(package, capture, repeat_path, repeat_sha, backup):
    package, capture = Path(package), Path(capture)
    record, raw, outer = prerequisites(package, repeat_path, repeat_sha, backup)
    cases, helpers = case_inventory(), dependencies()
    C.need(all(C.sha(ROOT / name) == C.CANONICAL_INPUT_DELAY for name in ('src/InputDelay.asm', 'smashremix/src/InputDelay.asm')),
        'Canonical InputDelay required')
    C.need(not capture.exists(), 'Fresh complete Mises41 capture required; caller must not pre-create it')
    capture.mkdir(parents=True)
    shutil.copytree(package, capture / 'source-inputs')
    shutil.copyfile(C.PREREQUISITES, capture / 'production-prerequisites.json')
    for name, hashed in helpers.items():
        path = capture / 'helpers' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
        C.need(C.sha(path) == hashed, 'Actual helper archive differs: ' + name)
    (capture / 'case-inventory.json').write_bytes(C.encode(cases))
    (capture / 'source-inputs.json').write_bytes(C.encode(raw))
    return dict(source41_RAW=raw, physical_inputs=41, actual_source_Actions=25, actual_native_clips=17,
        expected_resources=19, normal_source_record_sha256=C.RECORD,
        frozen_helpers=helpers, case_inventory=cases, actual_canonical_repeat_sha256=repeat_sha,
        actual_canonical_repeat_path=str(Path(repeat_path).resolve()), original27_backup=str(Path(backup).resolve()),
        production_prerequisites_sha256=C.sha(C.PREREQUISITES), historical_capture=str(C.HISTORICAL_CAPTURE),
        historical_capture_input_count=25, historical25_is_not_full27=True,
        tests_sha256={n: h for n, h in helpers.items() if n.startswith('tests/test_mises')},
        GPU_or_live_gameplay_verified=False, new_native6_required_before_qualification=True)


def assert_frozen(package, capture, record):
    capture = Path(capture)
    C.need(C.inventory(package) == record['source41_RAW'] == C.inventory(capture / 'source-inputs'),
        'All41 actual current/captured RAW inputs changed')
    C.need(C.sha(C.PREREQUISITES) == record['production_prerequisites_sha256'] == C.sha(capture / 'production-prerequisites.json'),
        'Actual reviewed prerequisite inventory changed')
    C.need(all(C.sha(ROOT / name) == h and C.sha(capture / 'helpers' / name) == h for name, h in record['frozen_helpers'].items()),
        'Start-frozen Mises build/test/helper bytes changed')
    C.need(case_inventory() == record['case_inventory'], 'Actual named29 source/captured method inventory changed')


def reconcile(package, capture, record):
    capture = Path(capture)
    assert_frozen(package, capture, record)
    declared = record['case_inventory']
    # Only normalize the known12 discovery skips for parsing the11 successes.
    # Preserve the actual23-case raw log and execute all12 below without skips.
    lines, skipped, summaries, endings = [], [], 0, 0
    for line in (capture / 'unit.stderr.log').read_text(encoding='utf-8').splitlines():
        start = START.fullmatch(line)
        if start and start[3].strip().startswith('skipped '):
            short = '.'.join(start[2].split('.')[-2:])
            name = 'test_mises_runtime.' + short
            C.need(name in declared['old_native_ids'] and name not in skipped and
                ast.literal_eval(start[3].strip()[8:]) == 'Requires fresh matching captured ROM/source/symbols',
                'Only known original12 discovery-only native skips allowed')
            skipped.append(name)
        elif SUMMARY.fullmatch(line):
            C.need(int(SUMMARY.fullmatch(line)[1]) == 23, 'Actual complete23 discovery run required')
            summaries += 1
            lines.append(line.replace('Ran 23 tests', 'Ran 11 tests', 1))
        elif line.startswith('OK (skipped='):
            C.need(line == 'OK (skipped=12)', 'Exactly original12 discovery-only skips required')
            endings += 1
            lines.append('OK')
        else:
            lines.append(line)
    C.need(summaries == endings == 1 and set(skipped) == set(declared['old_native_ids']), 'All original12 discovery skips must be recorded')
    normalized = '\n'.join(lines) + '\n'
    source = parse_text(normalized, 11, ['.'.join(n.split('.')[-2:]) for n in declared['data_ids']])
    (capture / 'unit-data-successes-normalized.txt').write_text(normalized, encoding='utf-8')
    native = {}
    for step, module, wanted in [('callbacks', 'test_mises_runtime', declared['old_native_ids']),
            ('normal41-callbacks', 'normal41_tests', declared['new_native_ids'])]:
        full = read_successful_cases(capture / (step + '.stderr.log'))
        ids = [module + name[len('__main__'):] if name.startswith('__main__.') else name for name in full]
        C.need(len(ids) == len(set(ids)) == len(wanted) and set(ids) == set(wanted),
            'Actual complete no-skip captured suite required: ' + step)
        native[step] = ids
    summary = C.read(capture / 'compiled-runtime-summary.json')
    C.need(summary['successful'] and (summary['tests_run'], summary['failures'], summary['errors'], summary['skipped']) == (12, 0, 0, 0) and
        summary['actual_resource_count'] == 19 and summary['actual_native_clips'] == 17 and summary['source41_RAW'] == record['source41_RAW'],
        'Original12 captured cases must retain the actual full19 context')
    fresh = C.read(capture / 'normal41-native/native-normal41-capture.json')
    C.need(fresh['pass_all'] and fresh['all_six_new_captured_native_methods_complete'] and
        (fresh['actual_cases'], fresh['actual_skips'], fresh['actual_errors'], fresh['actual_failures']) == (6, 0, 0, 0) and
        len(fresh['all19_resources']) == 19 and fresh['source41_RAW'] == record['source41_RAW'], 'Actual new full19 native6 receipt required')
    for name, count in zip(NEW_METHODS, EXPECTED_NEW_ROWS):
        keys = [key for key in fresh['rows'] if key.endswith('.' + name)]
        C.need(len(keys) == 1 and len(fresh['rows'][keys[0]]) == count, 'Actual nonstub native row count differs: ' + name)
    extra = [value for key, value in fresh['extra'].items() if key.endswith('.' + NEW_METHODS[3])]
    C.need(len(extra) == 1 and (extra[0]['actual_startups'], extra[0]['actual_independent_victim_cases'],
        extra[0]['actual_startup_native_loaded0_and_advance_samples'], extra[0]['avoided_duplicate_startup_samples']) == (42, 126, 480, 960) and
        len(extra[0]['actual_native_unique_startups']) == 42 and not extra[0]['native_case_guards_or_count_reduced'],
        'Actual42 startup/126 independent own11 cases with exact-state reuse proof required')
    return dict(unique_checks=29, data_checks=11, native_checks=18,
        actual_data_ids=declared['data_ids'], actual_native_ids=sorted(sum(native.values(), [])),
        original23_ids_retained=True, all_original12_native_method_AST_exact=True,
        source_successes=source, actual_native_suites=native, discovery_only_skips=skipped,
        qualification_skips=0, raw_unit_stderr_sha256=C.sha(capture / 'unit.stderr.log'))
