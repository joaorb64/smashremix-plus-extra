"""Root-only read-only46 metadata replay of the immutable failed V5 capture.

Imports actual unittest inventory but executes no test/setup/native/build.
Tamper controls change log strings only. This never qualifies the old capture.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.achilles import identity_build_v6 as B
from scripts.unittest_success_log import START,SUMMARY

CAPTURE=ROOT/'artifacts/achilles/builds/20261129-045254-614018'
BUILD_SHA='53ee7438c0df1c21e9dc6fa0bbe5b2a42798cb91fa35c19df4d4cd39a7048431'


def write(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')


def rejection_controls(unit_text,callbacks,declared):
    """Malformed evidence controls; none of these strings is a real run."""
    controls=[]
    unit_lines=unit_text.splitlines()
    starts=[(i,START.fullmatch(line))for i,line in enumerate(unit_lines)if START.fullmatch(line)]
    data_index=next(i for i,m in starts if not declared['.'.join(m[2].split('.')[-2:])]['native'])
    skip_index=next(i for i,m in starts if declared['.'.join(m[2].split('.')[-2:])]['native'])
    callback_lines=callbacks['callbacks'].splitlines()
    native_index=next(i for i,line in enumerate(callback_lines)if(m:=START.fullmatch(line))and
                      declared['.'.join(m[2].split('.')[-2:])]['native'])
    def call(name,unit,logs,description):
        try:B.reconcile_texts(unit,logs,declared)
        except ValueError as exc:controls.append(dict(control=name,rejected=True,exception=str(exc),
            synthetic_tampering_only=True,description=description,
            changed_unit_text_sha256=hashlib.sha256(unit.encode()).hexdigest(),
            changed_callback_text_sha256={n:hashlib.sha256(t.encode()).hexdigest()for n,t in logs.items()}))
        else:raise ValueError('Invalid evidence accepted by46 metadata reconciler: '+name)
    def adjust_summary(lines,delta):
        result=list(lines)
        for i,line in enumerate(result):
            if match:=SUMMARY.fullmatch(line):
                result[i]=re.sub(r'^Ran \d+ tests','Ran '+str(int(match[1])+delta)+' tests',line)
        return '\n'.join(result)+'\n'
    missing=list(unit_lines);missing.pop(data_index)
    call('missing_unit_data','\n'.join(missing)+'\n',dict(callbacks),'Remove one real data row while retaining claimed46 summary')
    missing=list(callback_lines);missing.pop(native_index);logs=dict(callbacks);logs['callbacks']=adjust_summary(missing,-1)
    call('missing_captured_native',unit_text,logs,'Remove one native row and make the remaining callback summary internally consistent')
    duplicate=list(callback_lines);duplicate.insert(native_index+1,duplicate[native_index]);logs=dict(callbacks);logs['callbacks']=adjust_summary(duplicate,1)
    call('duplicated_captured_native',unit_text,logs,'Duplicate a real native row and adjust summary; duplicate identity must still fail')
    wrong=list(unit_lines);m=START.fullmatch(wrong[skip_index]);wrong[skip_index]=wrong[skip_index][:wrong[skip_index].index(' ... ')+5]+"skipped 'unexpected different native skip'"
    call('wrong_native_discovery_skip','\n'.join(wrong)+'\n',dict(callbacks),'Change one native skip reason without changing counts')
    unknown=list(callback_lines);unknown.insert(native_index,'test_unrecognized_identity_probe (__main__.UnknownAchillesTests.test_unrecognized_identity_probe) ... ok')
    logs=dict(callbacks);logs['callbacks']=adjust_summary(unknown,1)
    call('unknown_callback_case',unit_text,logs,'Add an unknown successful callback row with an internally consistent summary')
    B.need(len(controls)==5,'All five meaningful rejection controls required')
    return controls


def main():
    B.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required for focused metadata replay')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();capture=a.capture.resolve();out=a.output.resolve()
    B.need(capture==CAPTURE.resolve()and B.sha(capture/'build.json')==BUILD_SHA,'Only the exact immutable failed V5 metadata subject')
    B.need(out!=capture and capture not in out.parents and not out.exists(),'Fresh external output only; never mutate the failed capture')
    build=json.loads((capture/'build.json').read_text())
    phases=['export','unit','append','assemble','callbacks','recovery-callbacks','identity-files','identity-native','animation-heap','boot']
    B.need(build['status']=='failed'and [s['name']for s in build['steps']]==phases and all(s['exit_code']==0 for s in build['steps']),
           'Actual ten completed phases precede the failed metadata reconciliation')
    B.need(B.sha(build['rom'])==build['rom_sha256']and B.sha(build['symbols'])==build['symbols_sha256']and
           B.inventory(capture/'source-inputs')==build['source86_RAW']==B.inventory(B.PACKAGE),'Exact ROM/symbols/current/captured86')
    B.need(len(build['frozen_helpers'])==114 and all(B.sha(ROOT/n)==B.sha(capture/'frozen-helpers'/n)==h for n,h in build['frozen_helpers'].items()),
           'All actual old114 current/archive bytes remain exact')
    declared=B.declared_cases()
    unit=(capture/'unit.stderr.log').read_text(encoding='utf-8-sig')
    callbacks={name:(capture/(name+'.stderr.log')).read_text(encoding='utf-8-sig')for name in('callbacks','recovery-callbacks')}
    raw_before={name:B.sha(capture/name)for name in('build.json','unit.stderr.log','callbacks.stderr.log','recovery-callbacks.stderr.log')}
    out.mkdir(parents=True,exist_ok=False)
    reconciliation=B.reconcile_cases(capture,declared,out)
    controls=rejection_controls(unit,callbacks,declared)
    write(out/'rejection-controls.json',controls)
    existing={name:dict(sha256=B.sha(capture/name),actual_existing_receipt=True)for name in
              ('identity-compiled-files-v2.json','identity-native.json','animation-heap.json','verification.json')}
    for name in existing:
        proof=json.loads((capture/name).read_text())
        B.need(proof['rom_sha256']==build['rom_sha256']and proof['symbols_sha256']==build['symbols_sha256'],
               'Existing gate receipts must name this exact failed capture')
    added_tests={p:B.sha(ROOT/p)for p in B.TESTS if p not in build['frozen_helpers']}
    B.need(set(added_tests)=={'tests/test_achilles_source.py','tests/test_achilles_package.py'},'Two omitted test files, not a historical/inheritance assumption')
    B.need(all(B.sha(capture/name)==h for name,h in raw_before.items())and B.inventory(capture/'source-inputs')==build['source86_RAW'],
           'Read-only replay changed immutable source or logs')
    result=dict(schema='achilles-actual46-readonly-metadata-replay-v1',pass_all_metadata_replay=True,
        actual_failed_capture=str(capture),actual_build_sha256=BUILD_SHA,actual_original_capture_status='failed',
        rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
        actual_reconciliation=reconciliation,negative_controls_count=5,negative_controls_sha256=B.sha(out/'rejection-controls.json'),
        reconciliation_core_sha256=B.reconciliation_core_sha256(),helper_sha256=B.sha(__file__),
        builder_v6_sha256=B.sha(ROOT/'scripts/achilles/identity_build_v6.py'),
        shared_inventory_helper_sha256=B.sha(ROOT/'scripts/unittest_case_inventory.py'),
        all_six_current_test_files={p:B.sha(ROOT/p)for p in B.TESTS},
        newly_recorded_two_test_files_current_provenance_only=added_tests,
        old114_archive_exact=True,omitted_test_file_bytes_not_claimed_historically_archived=True,
        raw_logs_unchanged=raw_before,existing_gate_receipts_observed_only=existing,
        no_tests_native_build_or_original_capture_mutation=True,old_capture_qualified=False,
        actual_fresh_public46_or_parent0=False,live_GPU_or_gameplay_verified=False)
    write(out/'metadata-replay46.json',result)
    print(json.dumps(dict(pass_all_metadata_replay=True,unique_checks=46,data=18,native=28,raw_callback_successes=35,
        repeated_data=7,rejection_controls=5,old_capture_qualified=False)))


if __name__=='__main__':main()
