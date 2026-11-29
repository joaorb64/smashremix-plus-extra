"""Real unittest metadata and held complete51 process/budget prerequisites.

Discovery constructs cases without running tests or setup. Process evidence is
separate from native/body evidence. No future proof is synthesized here.
"""
import hashlib
import json
from pathlib import Path

from scripts.unittest_case_inventory import discover_cases
from scripts.zangief import punch_public_contract_v2 as PUBLIC
from scripts.zangief import punch_contract_v2 as C
from scripts.unittest_success_log import parse_text

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/zangief/jabs-20261128'
PROCESS='0d0a564ef5b2d2d5e3e9ab27210e7bda8d5dfb0b2c8d30b2b883554221d86302'
TIMING_REVIEW=None
PROCESS_PATH=BASE/'production-metadata-v3/owned-process-v4/process-regression.json'
TIMING_PATH=BASE/'production-metadata-v3/root-phase-budget-review-v1.json'
REGRESSION_HELPER=ROOT/'scripts/zangief/owned_process_regression_v4.py'
PHASE_CAPS=dict([('canonical-repeat',1200),('unit',600),('append',1200),
    ('assemble',1200),('callbacks',1800),('ground-kit-native',1800),
    ('punch-native',3600),('animation-heap',600),('boot',300)])
PUBLIC_TIMEOUT_SECONDS=13500
SETUP_RECONCILIATION_ALLOWANCE_SECONDS=1200
CLASSES={
    'ZangiefSourceTests':'unit','ZangiefExportTests':'unit',
    'ZangiefInstallTests':'unit','ZangiefDataTests':'unit',
    'ZangiefPunchDataTests':'unit','ZangiefCompiledTests':'callbacks',
    'ZangiefGroundKitNativeTests':'ground-kit-native',
    'ZangiefPunchCapturedTests':'punch-native'}
NATIVE_PHASES={'callbacks','ground-kit-native','punch-native'}
DISCOVERY_NATIVE_SKIPS={
    'ZangiefCompiledTests':'Requires matching captured --rom and --symbols',
    'ZangiefGroundKitNativeTests':'Explicit fresh43 capture required'}


def need(ok,message):
    if not ok:raise ValueError(message)


def inventory():
    paths=sorted((ROOT/'tests').glob('test_zangief*.py'))
    modules=['tests.'+p.stem for p in paths]+[
        'scripts.zangief.ground_kit_native_checks',
        'scripts.zangief.punch_data_checks_v2',
        'scripts.zangief.punch_native_checks_v3']
    rows=discover_cases(modules)
    groups={p:[]for p in('unit','callbacks','ground-kit-native','punch-native')}
    for key,row in rows.items():
        name=row['class_name']
        need(name in CLASSES,'Unclassified actual Zangief case: '+key)
        need(not row['method_skip'],'Actual method skip cannot qualify: '+key)
        reason=DISCOVERY_NATIVE_SKIPS.get(name)
        need(row['class_skip']==(reason is not None)and
            (reason is None or row['class_skip_reason']==reason),
            'Unexpected discovery skip policy: '+key)
        groups[CLASSES[name]].append(key)
    for values in groups.values():values.sort()
    need(tuple(len(groups[p])for p in groups)==(9,13,6,3),
        'Reviewed actual 9 data/22 native inventory changed; prepare a named transition')
    legacy=[k for p in groups for k in groups[p]
        if rows[k]['class_name']not in('ZangiefPunchDataTests','ZangiefPunchCapturedTests')]
    need(C.digest(json.dumps(sorted(legacy),separators=(',',':')).encode())==
        PUBLIC.LEGACY26_CASE_IDS_SHA256,'An original26 case identity changed')
    need(len(rows)==31 and len(set(k for v in groups.values()for k in v))==31,
        'All actual unique cases must belong to one public phase')
    # The explicit callback CLI selects only CompiledTests; no data repeat
    # is inferred from another character's whole-module callback command.
    return dict(schema='zangief-real-unittest31-inventory-v3',
        matching_test_files=[str(p.relative_to(ROOT)).replace('\\','/')for p in paths],
        modules=modules,rows=rows,phase_cases=groups,actual_unique_cases=len(rows),
        actual_data_cases=len(groups['unit']),actual_native_cases=22,
        callback_data_repeat_ids=[],tests_or_setup_executed=False)


def case_sets():return inventory()['phase_cases']


def parse_phase(text,phase,metadata):
    expected=metadata['phase_cases'][phase]
    parsed=parse_text(text,len(expected),expected)
    actual_full=dict(zip(parsed['case_ids'],parsed['full_ids']))
    for key in expected:
        row=metadata['rows'][key]
        full=row['full_id']if phase=='unit'else '__main__.'+key
        need(actual_full[key]==full,'Wrong actual unittest module context: '+key)
    native=[k for k in parsed['case_ids']if CLASSES[metadata['rows'][k]['class_name']]in NATIVE_PHASES]
    data=[k for k in parsed['case_ids']if k not in native]
    need((phase in NATIVE_PHASES and len(native)==len(expected)and not data)or
        (phase=='unit'and not native and len(data)==len(expected)),
        'Data/native successes cannot be relabeled')
    return dict(parsed,actual_native_ids=native,actual_data_ids=data,
        declared_data_repeat_ids=[])


def assert_frozen(package,folder,record):
    need(C.inventory(package)==record['source51_RAW']and
        C.inventory(folder/'source-inputs')==record['source51_RAW'],
        'Current/captured complete51 physical inputs changed')
    for name,h in record['helpers_RAW'].items():
        need(C.sha(ROOT/name)==C.sha(folder/'helpers'/name)==h,
            'Actual current/archive helper changed: '+name)
    need(C.sha(ROOT/'src/InputDelay.asm')==C.sha(ROOT/'smashremix/src/InputDelay.asm')==
        PUBLIC.INPUT_DELAY,'Canonical InputDelay changed')


def require_process(candidate):
    need(isinstance(PROCESS,str)and len(PROCESS)==64,'Actual owned-process six-case pin is unset')
    need(C.sha(PROCESS_PATH)==PROCESS,'Actual process regression RAW changed')
    r=C.read(PROCESS_PATH)
    expected={'normal0','nonzero7','real_venv_tree_timeout_and_separate_sentinel',
        'already_exited_race','taskkill_nonzero','taskkill_raises_and_report_fails'}
    need(r['schema']=='zangief-real-owned-process-cleanup-regression-v3'and r['pass_all']and
        r['candidate_sha256']==C.sha(candidate)and r['helper_sha256']==C.sha(REGRESSION_HELPER)and len(r['cases'])==6 and
        {x['name']for x in r['cases']}==expected and all(x['pass_all']for x in r['cases'])and
        r['separate_sentinel_closed_normally']and r['only_candidate_step_AST_executed']and
        r['source_native_or_build_qualified']is False,'Actual exact-candidate process6 required')
    return r


def require_budget():
    need(sum(PHASE_CAPS.values())==12300 and
        PUBLIC_TIMEOUT_SECONDS==sum(PHASE_CAPS.values())+SETUP_RECONCILIATION_ALLOWANCE_SECONDS,
        'Complete phase-cap sum plus explicit overhead must fit outer budget')
    need(isinstance(TIMING_REVIEW,str)and len(TIMING_REVIEW)==64,
        'Actual reviewed prospective51 public budget pin is unset')
    need(C.sha(TIMING_PATH)==TIMING_REVIEW,'Actual budget review RAW changed')
    r=C.read(TIMING_PATH)
    need(r['schema']=='zangief-complete51-phase-budget-review-v3'and
        r['accepted_for_fresh_public']and r['phase_caps_seconds']==PHASE_CAPS and
        r['public_timeout_seconds']==PUBLIC_TIMEOUT_SECONDS and
        r['setup_reconciliation_allowance_seconds']==SETUP_RECONCILIATION_ALLOWANCE_SECONDS and
        r['actual_full_playback_sha256']==C.E.PLAYBACK and C.E.PLAYBACK is not None and
        r['actual_full_contacts_sha256']==C.E.CONTACT and C.E.CONTACT is not None,
        'Full source timing review must precede fresh public budget adoption')
    return r


def authority_paths():return {PROCESS_PATH,TIMING_PATH,REGRESSION_HELPER}
