"""Receipt-only taunt qualification; no tests, native execution or export.

Actual logs and frozen named methods establish counts. The pinned117-case
predecessor must be a subset of the fresh case set. Writes occur only after
source/resource/native/boot/portable proofs have all reconciled.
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


def finalize(capture,install_receipt,readiness):
    capture=Path(capture).resolve();install_receipt=Path(install_receipt).resolve();readiness=Path(readiness).resolve();target=capture/'taunt-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once; preserve the existing receipt')
    package=ROOT/'extra_characters/DrMundo';source=capture/'source-inputs';build=read(capture/'build.json');manifest=read(source/'source-manifest.json');portable=read(install_receipt);pins=read(readiness)['helpers']
    if build.get('status')!='classic_quiet_taunt_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified' or not build.get('own_taunt') or not manifest.get('own_taunt'):
        raise ValueError('Complete fresh quiet-taunt standard build required')
    for key in ('compiled_callback_checks','first_A_group_compiled_checks','combat_group_compiled_checks','grab_group_compiled_checks','dash_compiled_checks','major_ground_motion_compiled_checks','major_air_motion_compiled_checks','quiet_taunt_compiled_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks'):
        if build.get(key)!='passed':raise ValueError('Fresh captured gate missing: '+key)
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
    for collection in ('tests_sha256','runtime_sources'):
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
    modules=(('callbacks','test_drmundo_signatures'),('recovery-callbacks','test_drmundo_recovery_runtime'),('attacks-callbacks','test_drmundo_attacks_runtime'),('combat-callbacks','test_drmundo_combat_runtime'),('grabs-callbacks','test_drmundo_grabs_runtime'),('dash-callbacks','test_drmundo_dash_runtime'),('motion-callbacks','test_drmundo_motions_runtime'),('air-callbacks','test_drmundo_air_runtime'),('taunt-callbacks','test_drmundo_taunt_runtime'))
    groups=[];executed=set();duplicate_data=set()
    for stem,module in modules:
        methods=method_ids(ROOT/'tests'/(module+'.py'));actual=summary(capture/(stem+'.stderr.log'))
        if actual['checks']!=len(methods) or actual['skips']:raise ValueError('Actual complete native command differs: '+stem)
        native_methods=methods&native;duplicates=methods&data
        if native_methods|duplicates!=methods:raise ValueError('Unclassified native command method: '+module)
        executed|=native_methods;duplicate_data|=duplicates;groups.append(dict(group=stem,source=module,native_ids=sorted(native_methods),duplicate_data_ids=sorted(duplicates),**actual))
    if executed!=native or not old_native<=executed or not old_data<=data or len(duplicate_data)!=3:raise ValueError('All117 original named intents must execute fresh; deduplicate only the original three signature data methods')
    taunt=read(capture/'taunt-runtime.json')
    actual_new={name.replace('__main__.','test_drmundo_taunt_runtime.',1) for name in taunt['case_ids']}
    if not taunt['pass_all'] or taunt['checks']!=len(new_native) or taunt['skips'] or taunt['errors'] or taunt['failures'] or actual_new!=new_native or taunt['rom_sha256']!=build['rom_sha256'] or taunt['symbols_sha256']!=build['symbols_sha256'] or taunt['fixture_sha256']!=sha(ROOT/'tests/test_drmundo_taunt_runtime.py'):
        raise ValueError('Fresh actual six named same-ROM taunt cases required')
    counts={name:len(taunt[name]) for name in ('body_rows','input_rows','size_rows','reset_rows','isolation_rows')}
    if counts!=dict(body_rows=122,input_rows=372,size_rows=4,reset_rows=4,isolation_rows=1):raise ValueError('Fresh complete native taunt trace coverage required')
    if any(not row['actual_entrytail_itemhook_clears_poison'] or not row['FP180_clear_not_attributed_to_body_loader'] for row in taunt['reset_rows']):raise ValueError('Real entry clear must remain separate from bounded Idle body loading')

    runtime=read(capture/'classic-runtime.json');heap=read(capture/'animation-heap.json');boot=read(capture/'boot-verification.json')
    for row in (runtime,heap,boot):
        if row['rom_sha256']!=build['rom_sha256']:raise ValueError('Actual resource/heap/boot ROM differs')
    resources=len(runtime['processed_owned_resources']);animations=runtime['all_registered_animation_resources_checked'];routes=runtime['animation_routes_checked']
    if (resources,animations,routes)!=(217,213,214):raise ValueError('Actual full217 resources/213 animations/214 routes required')
    if heap['native_fighters_scanned']!=98 or heap['complete_motion_heap_bytes']!=51488 or heap['menu_and_motion_heap_bytes']!=51488 or not heap['all_motion_and_menu_bindings_accounted']:raise ValueError('Actual fresh98-fighter motion/menu capacity required')
    if not boot['offline_boot_checks_passed'] or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Actual same-symbol boot/CRC required')
    for name in ('air-runtime.json','motions-runtime.json'):
        row=read(capture/name)
        if not row['pass_all'] or row['skips'] or row['errors'] or row['failures'] or row['rom_sha256']!=build['rom_sha256']:raise ValueError('Fresh full prior motion/air evidence required: '+name)
    result=dict(schema='drmundo-classic-quiet-taunt-qualification-v1',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
                unique_checks=len(data|native),data_checks=len(data),native_checks=len(native),data_ids=sorted(data),native_ids=sorted(native),all117_predecessor_named_intents_preserved=True,signature_data_duplicates_excluded=sorted(duplicate_data),unit=unit,native_groups=groups,
                resources=resources,registered_animations=animations,routes=routes,native_fighters_scanned=heap['native_fighters_scanned'],heap_bytes=heap['complete_motion_heap_bytes'],menu_heap_bytes=heap['menu_and_motion_heap_bytes'],boot_crc=[boot['crc1'],boot['crc2']],
                source_sha256=SOURCE_SHA,source_actions=55,native_clips=54,old54_Actions53_clips_exact=True,quiet_taunt_trace_counts=counts,taunt_runtime_sha256=sha(capture/'taunt-runtime.json'),native_constructor_and_GPU_boundaries=taunt['boundaries'],
                raw_captured_input_hashes=raw,portable253_RAW_exact=True,portable_exceptions=[],protected245_RAW_exact=True,install_repeat_receipt_sha256=sha(install_receipt),reviewed_stage_readiness_sha256=sha(readiness),canonical_inputdelay_sha256=inputdelay,
                previous117_qualification_raw_sha256=__import__('hashlib').sha256(proof['subjects']['qualified117'].encode('utf-8')).hexdigest(),current_source_and_full_visual_proof_sha256=manifest['taunt_source_sha256'],qualifier_sha256=sha(__file__),live_gameplay_verified=False)
    latest_path=capture.parent/'latest-build.json';latest=read(latest_path)
    if latest['rom_sha256']!=build['rom_sha256']:raise ValueError('Unexpected latest capture; preserve metadata')
    archive=capture/'pre-taunt-qualification';archive.mkdir(exist_ok=False)
    for name,path in (('build.json',capture/'build.json'),('latest-build.json',latest_path)):(archive/name).write_bytes(path.read_bytes())
    target.write_bytes(json_bytes(result));build.update(unique_checks=result['unique_checks'],data_checks=result['data_checks'],native_checks=result['native_checks'],taunt_qualification=str(target),taunt_qualification_sha256=sha(target),portable_raw_files=253,offline_qualified=True)
    payload=json_bytes(build);(capture/'build.json').write_bytes(payload);latest_path.write_bytes(payload)
    return {k:v for k,v in result.items() if k not in ('data_ids','native_ids','raw_captured_input_hashes','native_groups')}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--install-repeat-receipt',type=Path,required=True);p.add_argument('--stage-readiness',type=Path,required=True);a=p.parse_args()
    print(json.dumps(finalize(a.capture,a.install_repeat_receipt,a.stage_readiness),indent=2))
