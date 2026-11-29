"""Held matched41 process/timing authority; no current package is adopted.

Process and timing positives remain None. Observed public-parent completion is
deliberately qualified by a separate, post-execution artifact helper.
"""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'artifacts/mises/attacks-20261128'
PROCESS_RECEIPT = BASE/'production41-completion-process6-v1/process-regression.json'
PROCESS_SHA256 = None
TIMING_RECEIPT = BASE/'production41-completion-timing-v1.json'
TIMING_SHA256 = None
PHASE_CAPS = dict(unit=120, append=600, assemble=600, callbacks=600,
                  **{'normal41-smoke':900, 'normal41-callbacks':9000,
                     'normal41-resources':300, 'heap':600, 'boot':180})
# The existing canonical-only pipeline uses args.timeout + 60 for its child.
EXPORT_CAP = 960
CLEANUP_CAP_PER_PHASE = 45
OUTER_SECONDS = 18000
MINIMUM_OVERHEAD_SECONDS = 300
PROCESS_CASES = ('normal0', 'nonzero7', 'real_venv_tree_timeout_and_separate_sentinel',
                 'already_exited_race', 'taskkill_nonzero', 'taskkill_raises_and_report_fails')


def need(ok, message):
    if not ok:raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def require_process(candidate):
    need(isinstance(PROCESS_SHA256,str) and len(PROCESS_SHA256)==64
         and sha(PROCESS_RECEIPT)==PROCESS_SHA256,
         'Actual six-case retained-Popen process receipt remains unset')
    r=read(PROCESS_RECEIPT)
    need(r['schema']=='mises-real-owned-process-cleanup-regression-v2'
         and r['pass_all'] and r['candidate_sha256']==sha(candidate)
         and len(r['cases'])==6 and tuple(x['name'] for x in r['cases'])==PROCESS_CASES
         and all(x['pass_all'] for x in r['cases'])
         and r['retained_real_Popen_failure_guardian']
         and r['retained_Popen_failure_guardian_completed']
         and r['fake_PID_never_reaches_real_OS_cleanup']
         and r['primary_exception_preserved_if_phase_ledger_fails']
         and r['separate_sentinel_closed_normally']
         and not r['source_native_or_build_qualified'],
         'Exact candidate process6, real owned-tree and isolated fake-PID controls required')
    return r


def require_budget(outer_seconds):
    need(type(outer_seconds)is int and outer_seconds==OUTER_SECONDS,
         'Matched41 outer wrapper must declare the reviewed 300-minute limit')
    required=sum(PHASE_CAPS.values())+EXPORT_CAP+len(PHASE_CAPS)*CLEANUP_CAP_PER_PHASE+MINIMUM_OVERHEAD_SECONDS
    need(required<=outer_seconds, 'All unchanged phase/export/cleanup caps must fit the wrapper')
    need(isinstance(TIMING_SHA256,str) and len(TIMING_SHA256)==64
         and sha(TIMING_RECEIPT)==TIMING_SHA256,
         'Actual reviewed full constructed/contact/input timing record remains unset')
    r=read(TIMING_RECEIPT)
    need(r['schema']=='mises-reviewed-complete41-public-budget-v1'
         and r['phase_caps_seconds']==PHASE_CAPS and r['export_cap_seconds']==EXPORT_CAP
         and r['cleanup_cap_per_phase_seconds']==CLEANUP_CAP_PER_PHASE
         and r['outer_seconds']==outer_seconds and r['minimum_overhead_seconds']==MINIMUM_OVERHEAD_SECONDS
         and r['full_constructed_contact_168_126_reviewed']
         and not r['compiled_public_native29_already_qualified'],
         'Actual full source-native timing evidence required, never compiled29 credit')
    rows=r['actual_phase_timing_evidence']
    need(set(rows)=={'input_full','constructed_contact_full','owned_endpoints'},
         'All three measured source-native runtime contributors required')
    seconds=0.
    for name,row in rows.items():
        need(sha(row['result_path'])==row['result_sha256'], 'Original timing result changed: '+name)
        actual=read(row['result_path'])
        value=actual[row['seconds_field']]
        need(actual[row['exit_code_field']]==0 and type(value)in(int,float)
             and math.isfinite(value) and value>0 and value==row['seconds'],
             'Actual observed successful elapsed time required: '+name)
        seconds+=value
    need(PHASE_CAPS['normal41-callbacks']>=2*seconds,
         'Held native6 cap needs reviewed measured headroom; prepare a new budget if insufficient')
    return r


def runtime_files():
    # Include these dynamically addressed files in the future start snapshot.
    need(PROCESS_SHA256 is not None and TIMING_SHA256 is not None,
         'Process/timing authority is not yet adopted')
    return (PROCESS_RECEIPT,TIMING_RECEIPT,
            *(Path(row['result_path']) for row in read(TIMING_RECEIPT)['actual_phase_timing_evidence'].values()))
