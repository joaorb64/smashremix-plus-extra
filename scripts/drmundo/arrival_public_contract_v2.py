"""Strict actual receipt readers for public144. Never an installer or launcher."""
import hashlib
from pathlib import Path
from scripts.drmundo import arrival_package_v1 as K
from scripts.drmundo import arrival_public_actual_v1 as DEFAULT
from scripts.unittest_case_inventory import discover_cases

OWNED_HELPER_SHA='8238d72a8db5208d5b51d1db89edd8cd7a8498b020b9fb72927e7093627caba4'
PHASE_CAPS=dict(export=900,source=3600,append=900,assemble=900,callbacks=180,
    recovery=180,attacks=180,combat=180,grabs=180,dash=180,motions=300,air=1200,
    taunt=600,menus=1200,arrival=600,classic_runtime=180,heap=180,hud=180,boot=180)
ORIGINAL142_SHA='1156897d9a3a2ec8a97167760f7fe2f23cf7f98187e30689baff6bfb9e49a7f5'
NEW_IDS={'MundoArrivalCompiledTests.test_01_actual219_File_rows_dynamic_guarded_begin_and_five_owner_controls',
         'MundoArrivalCompiledTests.test_02_full90_30_both_facings_real_hidden_native_END_and_natural_Wait'}
PROCESS_CASES={'normal0','nonzero7','real_venv_tree_timeout_and_separate_sentinel','already_exited_race',
    'taskkill_nonzero','taskkill_raises_and_report_fails',
    'postspawn_ledger_failure_retains_primary_and_cleans_only_fake_owned_handle'}


def subject(path,expected):
    K.need(path is not None and expected is not None,'Public269 held on an actual reviewed prerequisite')
    path=K.ROOT/path
    K.need(K.sha(path)==expected,'Actual public prerequisite changed: '+str(path))
    return K.read(path)


def reviewed_process(context):
    p=subject(context.PROCESS_PATH,context.PROCESS_SHA);r=subject(context.PROCESS_ROOT_PATH,context.PROCESS_ROOT_SHA)
    K.need(p['schema']=='drmundo-retained-owned-process-cleanup-regression-v2' and p['pass_all'] is True and
        p['candidate_sha256']==OWNED_HELPER_SHA and not p['source_native_or_build_qualified'] and
        len(p['cases'])==7 and {row['name']for row in p['cases']}==PROCESS_CASES and
        all(row['pass_all'] is True for row in p['cases']) and p['separate_sentinel_closed_normally'] and
        p['only_candidate_record_and_run_owned_AST_executed'] and p['freeze_spies_isolated_from_actual_build'],
        'Actual seven complete process domains, no source/native qualification')
    rows={row['name']:row for row in p['cases']}
    real=rows['real_venv_tree_timeout_and_separate_sentinel']
    K.need(real['all_retained_real_child_handles_closed'] and real['separate_sentinel_alive'] and
        all(rows[name]['no_real_fake_PID_process_call']for name in PROCESS_CASES-{'normal0','nonzero7',real['name']}),
        'Retained real tree/sentinel and mock-only fake PID boundaries')
    K.need(r['schema']=='drmundo-root-owned-process-and-public-budget-review-v1' and
        r['actual_process_result_sha256']==context.PROCESS_SHA and r['candidate_helper_sha256']==OWNED_HELPER_SHA and
        all(r[key] is True for key in ('all7_expected_process_domains_verified',
            'real_owned_tree_and_separate_sentinel_verified','fakePID_controls_mock_only_verified',
            'postspawn_ledger_guardian_primary_exception_verified','queue_wait_excluded_from_operational_budget',
            'accepted_for_public_build_preparation_only')) and r['source_native_public_or_GPU_qualified'] is False and
        (r['unchanged_phase_caps_sum_seconds'],r['one_failing_phase_cleanup_bound_seconds'],
         r['metadata_and_IO_reserve_seconds'],r['approved_operational_outer_seconds'])==(sum(PHASE_CAPS.values()),45,555,12600) and
        K.sha(K.ROOT/'scripts/drmundo/arrival_owned_process_v1.py')==OWNED_HELPER_SHA,
        'Actual process/root and complete operational deadline envelope required')
    return p,r


def reviewed_install(package,context):
    records,prior,exported=K.outer_guard(package);physical=K.inventory(package)
    install=subject(context.INSTALL_PATH,context.INSTALL_SHA)
    K.need(install['schema']=='drmundo-reversible-first269-install-v1' and install['installed'] is True and
        install['actual269_RAW']==install['expected269_RAW']==physical and
        install['previous265_RAW']==records['authoring']['baseline265_RAW'] and
        len(install['previous265_RAW'])==265 and install['canonical_only_repeat_required_before_public'] and
        install['compiled_File_heap_boot_public_or_GPU_accepted'] is False and
        K.inventory(Path(install['backup']))==install['previous265_RAW'],
        'Actual all269 install and complete original265 backup, no repeat/compiled inference')
    return physical,install,exported


def reviewed_repeat(package,physical,exported,context):
    repeat=subject(context.REPEAT_PATH,context.REPEAT_SHA)
    root=subject(context.REPEAT_ROOT_PATH,context.REPEAT_ROOT_SHA)
    K.need(root['schema']=='drmundo-root-canonical269-repeat-review-v1' and
        root['actual_repeat_sha256']==context.REPEAT_SHA and
        all(root[key] is True for key in ('all269_canonical_stage_and_report_RAW_exact',
            'all60_source_packets_RAW_exact','actual_owned_Blender_returncode_zero',
            'accepted_for_fresh_compiled_public144_preparation_only')) and
        (root['source_actions'],root['native_clips'])==(61,60) and
        root['native_File_heap_boot_public_GPU_or_gameplay_accepted'] is False,
        'Actual complete canonical repeat/root, no compiled or public inference')
    keys={'pass_all','stage','source_sha256','physical_inputs','managed_inputs','source_actions','native_clips',
        'source_export_sha256','report_sha256','files','routine_canonical_only','canonical_inputs_unchanged',
        'installed','compiled_File_heap_boot_public_or_GPU'}
    K.need(set(repeat)==keys and repeat['pass_all'] is True and repeat['routine_canonical_only'] is True and
        repeat['canonical_inputs_unchanged'] is True and repeat['installed'] is False and
        repeat['compiled_File_heap_boot_public_or_GPU'] is False and repeat['source_sha256']==K.SOURCE and
        (repeat['physical_inputs'],repeat['managed_inputs'],repeat['source_actions'],repeat['native_clips'])==(269,265,61,60) and
        repeat['files']==physical,'Exact real canonical-only producer receipt schema and full269 subject')
    stage=Path(repeat['stage']).resolve();out=stage.parent/'actual-source-export'
    K.need(stage.is_relative_to((K.ROOT/'artifacts/drmundo/exports').resolve()) and
        K.inventory(stage)==physical and K.sha(stage/'report.json')==repeat['report_sha256'],
        'Actual report-bearing full269 canonical repeat stage')
    K.validate_stage(stage)
    K.need(K.sha(out/'source-export.json')==repeat['source_export_sha256'] and K.read(out/'source-export.json')==exported and
        (out/'character.bin').read_bytes()==(Path(package)/'character.bin').read_bytes() and
        all(K.sha(out/'animations'/(slot+'.bin'))==value for slot,value in exported['actual60_source_exports'].items()),
        'Actual source61/model/all60 reexport outputs, not a package-only copy')
    process=K.read(stage.parent/'source-export.process.json');argv=process['argv']
    K.need(process['schema']=='drmundo-retained-owned-phase-v1' and process['returncode']==0 and
        process['timeout_seconds']==600 and process['helper_sha256']==OWNED_HELPER_SHA and
        process['source_native_or_build_qualified'] is False and
        all(argv.count(flag)==1 for flag in ('--source','--package','--python','--output-dir')) and
        Path(argv[argv.index('--source')+1]).resolve()==(Path(package)/'drmundo.blend').resolve() and
        Path(argv[argv.index('--package')+1]).resolve()==Path(package).resolve() and
        Path(argv[argv.index('--python')+1]).resolve()==(K.ROOT/'scripts/drmundo/export_arrival_body_v1.py').resolve() and
        Path(argv[argv.index('--output-dir')+1]).resolve()==out.resolve() and
        K.sha(K.ROOT/'scripts/drmundo/export_arrival_body_v1.py')==K.BODY_EXPORT_HELPER_SHA and
        K.sha(K.ROOT/'scripts/drmundo/export_arrival_v3.py')=='69f3887d0b328fc621dec50f18d4e502d230abc3fc1acf692028d16b6e3b84ae',
        'Real canonical Blender child/exit0/unchanged source producer required')
    return repeat


def preflight(package,context=DEFAULT):
    process,review=reviewed_process(context)
    physical,install,exported=reviewed_install(package,context)
    repeat=reviewed_repeat(package,physical,exported,context)
    modules=['tests.'+p.stem for p in sorted((K.ROOT/'tests').glob('test_drmundo*.py'))]
    cases=discover_cases(modules)
    K.need(len(cases)==144 and NEW_IDS<=set(cases) and
        hashlib.sha256(K.encode(sorted(set(cases)-NEW_IDS))).hexdigest()==ORIGINAL142_SHA and
        sum(row['class_skip']for row in cases.values())==73 and not any(row['method_skip']for row in cases.values()),
        'All original142 IDs plus exact two new native cases; actual144/71data/73native')
    return dict(case_inventory=cases,physical269_RAW=physical,actual_install_sha256=context.INSTALL_SHA,
        actual_canonical_repeat_sha256=context.REPEAT_SHA,actual_process_result_sha256=context.PROCESS_SHA,
        actual_canonical_repeat_root_sha256=context.REPEAT_ROOT_SHA,
        actual_process_budget_root_sha256=context.PROCESS_ROOT_SHA,phase_caps_seconds=PHASE_CAPS,
        approved_operational_outer_seconds=12600,actual_parent_exit_zero=None,late_root_qualification_required=True)
