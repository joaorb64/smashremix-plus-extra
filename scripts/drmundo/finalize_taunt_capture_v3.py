"""Receipt-only129 qualification from four initial taunt passes plus two targets.

Actual logs and frozen named methods establish counts. The pinned117-case
predecessor must be a subset of the fresh case set. Writes occur only after
source/resource/native/boot/portable proofs have all reconciled. The original
failed six-case log is preserved, and no successful full-six rerun is claimed.
"""
import argparse
import ast
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.taunt_contract import SOURCE_SHA,OVERLAYS,outer_guard,subject,sha,json_bytes


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def summary(path):
    text=Path(path).read_text(encoding='utf-8');found=re.findall(r'^Ran (\d+) tests? in ([0-9.]+)s$',text,re.M)
    if len(found)!=1 or re.search(r'^(FAILED|ERROR:|FAIL:)',text,re.M) or not re.search(r'^OK(?: \(skipped=\d+\))?$',text,re.M):raise ValueError('One successful actual suite required: '+str(path))
    skipped=re.search(r'^OK \(skipped=(\d+)\)$',text,re.M)
    return dict(checks=int(found[0][0]),seconds=float(found[0][1]),skips=int(skipped[1]) if skipped else 0,stderr_sha256=sha(path))


def method_ids(path):
    tree=ast.parse(Path(path).read_text(encoding='utf-8'));module=Path(path).stem
    return {module+'.'+cls.name+'.'+fn.name for cls in tree.body if isinstance(cls,ast.ClassDef) for fn in cls.body if isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) and fn.name.startswith('test_')}


FIX='tests/test_drmundo_taunt_runtime.py'
TARGETS={'test_05_real_entry_tail_clears_poison_and_separate_Idle_body_handoff','test_06_actual_event_parser_is_actor_local_and_no_new_cleanup_callback'}


def fixed_context(path):
    tree=ast.parse(Path(path).read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node,ast.ClassDef) and node.name=='MundoTauntCompiledTests':
            for fn in node.body:
                if isinstance(fn,ast.FunctionDef) and fn.name in TARGETS:fn.body=[ast.Pass()]
    return ast.dump(tree,include_attributes=False)


def recovered(capture,build):
    folder=capture/'taunt-timer-recovery-v2';failure=capture/'taunt-failure-v1'
    receipt=read(folder/'receipt.json');old=read(capture/'taunt-runtime.json');target=read(folder/'target.json');diagnosis=read(failure/'diagnosis.json')
    if not receipt['pass_all'] or not receipt['all253_RAW_unchanged'] or not receipt['all78_executed_helpers_unchanged'] or not receipt['original_first_four_and_all_other_fixture_AST_exact']:
        raise ValueError('Actual closed targeted recovery and all preservation guards required')
    if receipt['original_failed_suite_sha256']!=sha(capture/'taunt-runtime.json') or receipt['target_sha256']!=sha(folder/'target.json') or receipt['original_diagnosis_sha256']!=sha(failure/'diagnosis.json'):
        raise ValueError('Original failed and targeted receipt identities differ')
    initial=diagnosis['original_helpers78'];current=receipt['helpers78']
    if len(initial)!=78 or set(initial)!=set(current) or {n for n in initial if initial[n]!=current[n]}!={FIX} or initial[FIX]!='8fb3e89939f9b3baf1a0d21631ea23c43223b60de03a2f97a20a7c95ff9e9bfe' or current[FIX]!='3ee9902470805b0388d8b0651b25702099ed9fae56f0f99937fff15e6f39332c':
        raise ValueError('Only the diagnosed native timer fixture may differ among78 helpers')
    for name,identity in initial.items():
        if sha(failure/'helpers'/name)!=identity or sha(ROOT/name)!=current[name] or sha(folder/'helpers'/name)!=current[name]:raise ValueError('Exact original/current helper archives required: '+name)
    if fixed_context(ROOT/FIX)!=fixed_context(failure/'helpers'/FIX):raise ValueError('First four cases or shared fixture algorithms changed')
    for name,identity in diagnosis['closed_log_hashes'].items():
        if sha(capture/name)!=identity or sha(failure/name)!=identity:raise ValueError('Original closed attempt changed: '+name)
    if (old['checks'],old['failures'],old['errors'],old['skips'],old['pass_all'])!=(6,2,0,0,False):raise ValueError('Exact original four-pass/two-failure attempt required')
    old_log=(capture/'taunt-callbacks.stderr.log').read_text(encoding='utf-8')
    observed=re.findall(r'^(test_\w+) \(__main__\.MundoTauntCompiledTests\.\w+\) \.\.\. (ok|FAIL)$',old_log,re.M)
    names=sorted(n.rsplit('.',1)[-1] for n in method_ids(ROOT/FIX))
    if observed!=[(n,'FAIL' if n in TARGETS else 'ok') for n in names]:raise ValueError('Actual six-case pass/failure lines differ')
    normalize=lambda n:n.removeprefix('tests.').replace('__main__.','test_drmundo_taunt_runtime.',1)
    if {normalize(n) for n in old['case_ids']}!=method_ids(ROOT/FIX) or {normalize(n).rsplit('.',1)[-1] for n in target['case_ids']}!=TARGETS:raise ValueError('Exact original six and targeted two method IDs required')
    actual=summary(folder/'target.stderr.log')
    if actual['checks']!=2 or actual['skips'] or not target['pass_all'] or (target['checks'],target['failures'],target['errors'],target['skips'])!=(2,0,0,0) or target['fixture_sha256']!=current[FIX]:raise ValueError('Actual two targeted cases must pass without skips')
    for row in (old,target,receipt):
        if row['rom_sha256']!=build['rom_sha256'] or row['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Same unchanged ROM and symbols required')
    for name,identity in receipt['remaining_proof_sha256'].items():
        if sha(capture/name)!=identity:raise ValueError('Remaining compiled gate identity differs')
    if [r['name'] for r in receipt['steps']]!=['classic-runtime','animation-heap'] or any(r['returncode'] for r in receipt['steps']):raise ValueError('Both actual remaining resource/heap commands required')
    counts={name:len(old[name]) for name in ('body_rows','input_rows','size_rows')}
    counts.update({name:len(target[name]) for name in ('reset_rows','isolation_rows')})
    if counts!=dict(body_rows=122,input_rows=372,size_rows=4,reset_rows=4,isolation_rows=1):raise ValueError('Complete four-plus-two taunt trace coverage required')
    if any(not r['actual_entrytail_itemhook_clears_poison'] or not r['FP180_clear_not_attributed_to_body_loader'] or r['actual_event_countdown_calls_after_frame0']!=r['old_taunt_clock'] for r in target['reset_rows']) or target['isolation_rows'][0]['actual_event_countdown_calls_after_frame0']!=60:raise ValueError('Real native timer progression/entry reset/ownership witnesses required')
    group=dict(group='taunt-callbacks',source='test_drmundo_taunt_runtime',native_ids=sorted(method_ids(ROOT/FIX)),duplicate_data_ids=[],checks=6,skips=0,execution_kind='four_original_passes_plus_two_targeted_passes',full_six_successful_rerun_claimed=False,original_attempt_checks=6,original_attempt_failures=2,original_stderr_sha256=sha(capture/'taunt-callbacks.stderr.log'),targeted_run=actual)
    return old,target,receipt,counts,group


def finalize(capture,install_receipt,readiness):
    capture=Path(capture).resolve();install_receipt=Path(install_receipt).resolve();readiness=Path(readiness).resolve();target=capture/'taunt-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once; preserve the existing receipt')
    package=ROOT/'extra_characters/DrMundo';source=capture/'source-inputs';build=read(capture/'build.json');manifest=read(source/'source-manifest.json');portable=read(install_receipt);pins=read(readiness)['helpers']
    if build.get('status')!='physical_recovery_compiled_callbacks_pending' or not build.get('own_taunt') or not manifest.get('own_taunt'):
        raise ValueError('Original pending metadata from the preserved failed attempt required')
    taunt,targeted,recovery,counts,taunt_group=recovered(capture,build)
    for name,key in (('DrMundo-bonesaw-dosage.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(capture/name)!=build[key]:raise ValueError('Fresh capture identity differs: '+name)
    proof=outer_guard(source,manifest);previous=subject(proof,'qualified117')
    if not portable['pass_all'] or not portable['first_current_repeat253_RAW_exact'] or portable['portable_exceptions'] or not portable['all245_predecessor_RAW_exact']:raise ValueError('Exact accepted canonical-only253 repeat required')
    first=Path(portable['stage']);repeat=Path(portable['repeat']);names=set(manifest['generated_files'])|{'source-manifest.json'}
    if len(names)!=253 or set(portable['first253_RAW'])!=names or len(manifest['animations'])!=54 or manifest['blend_sha256']!=SOURCE_SHA:raise ValueError('Exact253/54 same-source inventory required')
    raw={}
    for name in sorted(names):
        identity=sha(source/name)
        if portable['first253_RAW'][name]!=identity or any(sha(p/name)!=identity for p in (first,repeat,package)):raise ValueError('All253 first/repeat/current/captured RAW must match: '+name)
        raw[name]=identity
    old=subject(proof,'authoring')['baseline250_RAW'];protected=set(old)-OVERLAYS
    if len(protected)!=245 or any(raw[n]!=old[n] for n in protected):raise ValueError('All245 protected predecessor RAW required')
    for name,identity in pins.items():
        if sha(ROOT/name)!=identity:raise ValueError('Frozen reviewed stage helper changed: '+name)
    for collection in ('runtime_sources',):
        for name,identity in build[collection].items():
            if sha(ROOT/name.replace('\\','/'))!=identity:raise ValueError('Fresh captured source helper changed: '+name)
    inputdelay=sha(ROOT/'src/InputDelay.asm')
    if inputdelay!=sha(ROOT/'smashremix/src/InputDelay.asm') or inputdelay!=previous['canonical_inputdelay_sha256']:raise ValueError('Canonical InputDelay required')

    old_data=set(previous['data_ids']);old_native=set(previous['native_ids'])
    new_data=method_ids(ROOT/'tests/test_drmundo_taunt.py');new_native=method_ids(ROOT/'tests/test_drmundo_taunt_runtime.py')
    if len(old_data)!=55 or len(old_native)!=62 or len(new_data)!=6 or len(new_native)!=6:raise ValueError('Exact117 predecessor plus six data/six native methods required')
    data=old_data|new_data;native=old_native|new_native
    declared=set().union(*(method_ids(p) for p in (ROOT/'tests').glob('test_drmundo*.py')))
    if declared!=data|native or data&native:raise ValueError('Frozen named discovery differs from predecessor plus new six/six')
    unit=summary(capture/'unit.stderr.log')
    if (unit['checks'],unit['skips'])!=(len(declared),len(native)):raise ValueError('Actual unit log does not reconcile named data/native discovery')
    modules=(('callbacks','test_drmundo_signatures'),('recovery-callbacks','test_drmundo_recovery_runtime'),('attacks-callbacks','test_drmundo_attacks_runtime'),('combat-callbacks','test_drmundo_combat_runtime'),('grabs-callbacks','test_drmundo_grabs_runtime'),('dash-callbacks','test_drmundo_dash_runtime'),('motion-callbacks','test_drmundo_motions_runtime'),('air-callbacks','test_drmundo_air_runtime'))
    groups=[];executed=set();duplicate_data=set()
    for stem,module in modules:
        methods=method_ids(ROOT/'tests'/(module+'.py'));actual=summary(capture/(stem+'.stderr.log'))
        if actual['checks']!=len(methods) or actual['skips']:raise ValueError('Actual complete native command differs: '+stem)
        native_methods=methods&native;duplicates=methods&data
        if native_methods|duplicates!=methods:raise ValueError('Unclassified native command method: '+module)
        executed|=native_methods;duplicate_data|=duplicates;groups.append(dict(group=stem,source=module,native_ids=sorted(native_methods),duplicate_data_ids=sorted(duplicates),**actual))
    executed|=new_native;groups.append(taunt_group)
    if executed!=native or not old_native<=executed or not old_data<=data or len(duplicate_data)!=3:raise ValueError('All117 original named intents must execute fresh; deduplicate only the original three signature data methods')

    runtime=read(capture/'classic-runtime.json');heap=read(capture/'animation-heap.json');boot=read(capture/'boot-verification.json')
    for row in (runtime,heap,boot):
        if row['rom_sha256']!=build['rom_sha256']:raise ValueError('Actual resource/heap/boot ROM differs')
    resources=len(runtime['processed_owned_resources']);animations=runtime['all_registered_animation_resources_checked'];routes=runtime['animation_routes_checked']
    if (resources,animations,routes)!=(217,213,214):raise ValueError('Actual full217 resources/213 animations/214 routes required')
    if heap['native_fighters_scanned']!=98 or heap['complete_motion_heap_bytes']!=51488 or heap['menu_and_motion_heap_bytes']!=51488 or not heap['all_motion_and_menu_bindings_accounted']:raise ValueError('Actual fresh98-fighter motion/menu capacity required')
    if not boot['offline_boot_checks_passed'] or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Actual same-symbol boot/CRC required')
    for name in ('air-runtime.json','motions-runtime.json'):
        row=read(capture/name)
        actual_log=summary(capture/('air-callbacks.stderr.log' if name=='air-runtime.json' else 'motion-callbacks.stderr.log'))
        if not row['pass_all'] or actual_log['skips'] or row['checks']!=actual_log['checks'] or ('skips' in row and row['skips']) or row['errors'] or row['failures'] or row['rom_sha256']!=build['rom_sha256']:raise ValueError('Fresh full prior motion/air evidence required: '+name)
    result=dict(schema='drmundo-classic-quiet-taunt-qualification-v2-targeted',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
                unique_checks=len(data|native),data_checks=len(data),native_checks=len(native),data_ids=sorted(data),native_ids=sorted(native),all117_predecessor_named_intents_preserved=True,signature_data_duplicates_excluded=sorted(duplicate_data),unit=unit,native_groups=groups,
                resources=resources,registered_animations=animations,routes=routes,native_fighters_scanned=heap['native_fighters_scanned'],heap_bytes=heap['complete_motion_heap_bytes'],menu_heap_bytes=heap['menu_and_motion_heap_bytes'],boot_crc=[boot['crc1'],boot['crc2']],
                source_sha256=SOURCE_SHA,source_actions=55,native_clips=54,old54_Actions53_clips_exact=True,quiet_taunt_trace_counts=counts,original_failed_taunt_runtime_sha256=sha(capture/'taunt-runtime.json'),targeted_taunt_runtime_sha256=sha(capture/'taunt-timer-recovery-v2/target.json'),recovery_receipt_sha256=sha(capture/'taunt-timer-recovery-v2/receipt.json'),full_six_successful_rerun_claimed=False,native_constructor_and_GPU_boundaries=taunt['boundaries'],
                raw_captured_input_hashes=raw,portable253_RAW_exact=True,portable_exceptions=[],protected245_RAW_exact=True,install_repeat_receipt_sha256=sha(install_receipt),reviewed_stage_readiness_sha256=sha(readiness),canonical_inputdelay_sha256=inputdelay,
                previous117_qualification_raw_sha256=__import__('hashlib').sha256(proof['subjects']['qualified117'].encode('utf-8')).hexdigest(),current_source_and_full_visual_proof_sha256=manifest['taunt_source_sha256'],qualifier_sha256=sha(__file__),live_gameplay_verified=False)
    latest_path=capture.parent/'latest-build.json';latest=read(latest_path)
    if latest['rom_sha256']!=previous['rom_sha256']:raise ValueError('Expected the still-qualified250 latest capture before this recovery')
    archive=capture/'pre-taunt-qualification';archive.mkdir(exist_ok=False)
    for name,path in (('build.json',capture/'build.json'),('latest-build.json',latest_path)):(archive/name).write_bytes(path.read_bytes())
    target.write_bytes(json_bytes(result));build.update(unique_checks=result['unique_checks'],data_checks=result['data_checks'],native_checks=result['native_checks'],taunt_qualification=str(target),taunt_qualification_sha256=sha(target),portable_raw_files=253,offline_qualified=True,status='classic_quiet_taunt_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified',execution_kind='standard_source_and_old_native_groups_plus_four_original_taunt_passes_and_two_targeted_passes',full_six_successful_rerun_claimed=False,finished_utc=datetime.now(timezone.utc).isoformat(),tests_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/'tests').glob('test_drmundo*.py')})
    for key in ('compiled_callback_checks','first_A_group_compiled_checks','combat_group_compiled_checks','grab_group_compiled_checks','dash_compiled_checks','major_ground_motion_compiled_checks','major_air_motion_compiled_checks','quiet_taunt_compiled_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks'):build[key]='passed'
    payload=json_bytes(build);(capture/'build.json').write_bytes(payload);latest_path.write_bytes(payload)
    return {k:v for k,v in result.items() if k not in ('data_ids','native_ids','raw_captured_input_hashes','native_groups')}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--install-repeat-receipt',type=Path,required=True);p.add_argument('--stage-readiness',type=Path,required=True);a=p.parse_args()
    print(json.dumps(finalize(a.capture,a.install_repeat_receipt,a.stage_readiness),indent=2))
