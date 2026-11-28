"""Draft receipt-only62 qualification. No tests, native CPU or export run.

Reconciles actual15data/19native IDs, the old captured15+seven source intents,
actual resources/heap/boot and all first/repeat/current/captured physical bytes.
The coordinator runs this once only after every actual gate has passed.
"""
import argparse,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_contract import guard,inventory,sha,encode,SOURCE,OVERLAYS
from scripts.rodman.kit_case_reconcile import read,reconcile

PREDECESSOR_PLAN='03739e32bbad9ceb675aa8821cfcc177fe7ea3fcc40faec335a3440aee3cdb20'
INPUTDELAY='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'
# Exact prepared current62-first fixture adapters. Bodies/named old22 intents
# stay unchanged; physical current files are never replaced by historical54.
# Coordinator review of these two diffs is required before fresh execution.
LEGACY_ADAPTERS={
 'test_rodman_package':('ef7f0cf47af5cf5cca3e3dfc2b603e2768f7ba0ccf1f811caea2574eabea2e9c','61f3c056ea777506a1e1e318465d00e93bfb27fce5f6d5470173503a63c55159'),
 'test_rodman_signatures':('bde9a6f3ef8f9833f99dcf09e31bda76311615566c66c9807842f38a9ad4273a','3766b83d8ffa6794c050358309439906aed52487a5fc24c96ac4688e164ca212'),
}

def finalize(capture,portable_path,readiness_path,predecessor_path):
    capture=Path(capture).resolve();portable_path=Path(portable_path).resolve();readiness_path=Path(readiness_path).resolve();predecessor_path=Path(predecessor_path).resolve()
    target=capture/'kit-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once; never rerun an accepted finalizer')
    if sha(predecessor_path)!=PREDECESSOR_PLAN:raise ValueError('Exact preserved old15 captured+seven source case plan required')
    previous=read(predecessor_path);build=read(capture/'build.json');records,manifest=guard(capture/'source-inputs');portable=read(portable_path);ready=read(readiness_path)
    if build['status']!='original_boxout_delayed_jabs_fresh_checks_passed_pending_qualification'or not build.get('own_physical_kit'):raise ValueError('Fresh standard actual62 build with completed gates required')
    for key in('compiled_callback_checks','physical_kit_compiled_checks','actual_resources_and_boot_checks','actual_native_animation_heap_checks'):
        if build.get(key)!='passed':raise ValueError('Fresh captured gate missing: '+key)
    for name,key in(('Rodman-pass-dunk.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(capture/name)!=build[key]:raise ValueError('Fresh immutable captured identity differs: '+name)
    captured=inventory(capture/'source-inputs');package=ROOT/'extra_characters/Rodman';guard(package)
    if len(captured)!=62 or len(manifest['animations'])!=12 or manifest['blend_sha256']!=SOURCE or captured!=build['source62_RAW']:raise ValueError('Exact actual source62/12 identity required')
    if not portable['pass_all']or not portable['all62_first_current_repeat_RAW_exact']or not portable['all50_predecessor_RAW_exact']or portable['portable_exceptions']:raise ValueError('Accepted canonical-only62 repeat with zero exceptions required')
    if captured!=portable['first62_RAW']or any(inventory(path)!=captured for path in(Path(portable['first_stage']),Path(portable['repeat_stage']),package)):raise ValueError('All first/repeat/current/captured62 files must match RAW, no exclusions')
    baseline=records['baseline54_RAW'];protected=set(baseline)-OVERLAYS
    if len(protected)!=50 or any(captured[n]!=baseline[n]for n in protected):raise ValueError('Every protected predecessor physical input must remain RAW exact')
    backup=Path(portable['baseline54_backup'])
    if inventory(backup)!=baseline:raise ValueError('Full retained original54 backup must match exact historical inputs')
    pins=ready['frozen_helpers']
    required=set(build['frozen_helpers'])|set(build['tests_sha256'])
    if not required<=set(pins)or any(sha(ROOT/n.replace('\\','/'))!=h for n,h in pins.items()):raise ValueError('Reviewed complete fresh helper/test pin set changed')
    for collection in('frozen_helpers','tests_sha256','runtime_sources'):
        if any(sha(ROOT/n.replace('\\','/'))!=h for n,h in build[collection].items()):raise ValueError('Actual captured helper/runtime changed: '+collection)
    if sha(ROOT/'src/InputDelay.asm')!=INPUTDELAY or sha(ROOT/'smashremix/src/InputDelay.asm')!=INPUTDELAY:raise ValueError('Canonical InputDelay required')

    declared=read(capture/'case-inventory.json');actual=reconcile(ROOT/'tests',capture,declared)
    if actual!=build['actual_named_cases']:raise ValueError('Build counts differ from independently reread named successful logs')
    if set(actual['predecessor_ids'])!=set(previous['data_ids'])|set(previous['native_ids']):raise ValueError('Old captured15 plus seven source IDs were not retained exactly')
    for module,row in previous['modules'].items():
        current=sha(ROOT/'tests'/(module+'.py'))
        if current!=row['sha256']and LEGACY_ADAPTERS.get(module)!=(row['sha256'],current):raise ValueError('Preserved old test implementation changed outside exact typed current62 fixture adapter')
    native=read(capture/'kit-native/native-kit-fresh.json');audit=read(capture/'kit-resource-audit.json');heap=read(capture/'animation-heap.json');boot=audit['boot']
    for name,receipt in(('new native',native),('resource',audit),('heap',heap),('boot',boot)):
        if receipt['rom_sha256']!=build['rom_sha256']:raise ValueError('Same actual fresh ROM required: '+name)
    if native['symbols_sha256']!=build['symbols_sha256']or audit['symbols_sha256']!=build['symbols_sha256']or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Same captured symbols required')
    native_ids={s.replace('__main__.','test_rodman_kit_runtime.',1)if s.startswith('__main__.')else s for s in native['actual_case_ids']}
    if not native['pass_all']or native['actual_cases']!=6 or any(native[k]for k in('actual_skips','actual_errors','actual_failures'))or native_ids!=set(declared['new_native_ids']):raise ValueError('Actual complete zero-skip six-case native gate required')
    if not audit['pass_all']or(audit['actual_resource_count'],audit['actual_owned_bindings'])!=(15,12)or len(audit['resources'])!=15 or len(audit['bindings'])!=12 or audit['source_inputs_RAW']!=captured:raise ValueError('Actual15 complete resources and12 bindings required')
    if any(not audit[key]for key in('all_compiled_File_payloads_exact','all_processed_Main_bytes_independently_derived','complete_original_reqlist_and_footer_order_exact')):raise ValueError('Independent exact processed Main/model/ball/resources proof missing')
    if not boot['offline_boot_checks_passed']or heap['fighter_id'].lower()!=build['fighter_id'].lower()or audit['fighter_id'].lower()!=build['fighter_id'].lower():raise ValueError('Actual boot and own printed/native ID proof required')
    if heap['native_fighters_scanned']!=98 or not heap['all_motion_and_menu_bindings_accounted']or heap['actual_native_wp_initializer_scale']!=[1,1,1]:raise ValueError('Actual all98-fighter allocator and native projectile scale proof required')
    motion=heap['complete_motion_heap_bytes'];menu=heap['menu_and_motion_heap_bytes'];routes=heap['animation_routes']
    animation_files={r['file']for r in audit['resources']if r['name'].startswith('RODMAN_ANIM_')}
    if len(animation_files)!=12 or not animation_files<={r['resource']for r in routes if r['kind']=='motion'}:raise ValueError('Every registered owned12 body must participate in actual native motion scan')
    if motion!=max(r['allocated_bytes']for r in routes if r['kind']=='motion')or menu!=max(r['allocated_bytes']for r in routes):raise ValueError('Native capacities differ from actual independently sized complete routes')
    if len(heap['allocations'])!=3:raise ValueError('Actual battle/menu/both allocation requests required')
    for row in heap['allocations']:
        expected=motion if row['flags']==2 else menu
        if row['flags']not in(1,2,3)or row['ftdata_0x74']!=expected or row['malloc']['bytes']!=expected or row['malloc']['alignment']!=16:raise ValueError('Actual FTData74/malloc does not fit the complete selected native bank')
    result=dict(schema='rodman-original-boxout-delayed-jabs-qualification-v1',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],**actual,source_sha256=SOURCE,source_Actions=13,native_clips=12,actual_resources=15,actual_bindings=12,native_fighters_scanned=heap['native_fighters_scanned'],motion_heap_bytes=motion,menu_heap_bytes=menu,boot_crc=[boot['crc1'],boot['crc2']],all50_predecessor_RAW_exact=True,all62_first_repeat_current_captured_RAW_exact=True,portable_exceptions=[],raw_captured_inputs=captured,portable_receipt_sha256=sha(portable_path),readiness_sha256=sha(readiness_path),predecessor_case_plan_sha256=PREDECESSOR_PLAN,canonical_inputdelay_sha256=INPUTDELAY,qualifier_sha256=sha(__file__),actual_gate_receipt_sha256={n:sha(capture/n)for n in('kit-native/native-kit-fresh.json','kit-resource-audit.json','animation-heap.json','case-inventory.json','kit-build-steps.json')},live_gameplay_verified=False,GPU_output_verified=False)
    latest=capture.parent/'latest-build.json';latest_before=latest.read_bytes()if latest.exists()else None
    if latest_before is not None and json.loads(latest_before.decode('utf-8-sig'))['rom_sha256']not in(build['rom_sha256'],previous['ROM_sha256']):raise ValueError('Unexpected other Rodman candidate in latest metadata')
    archive=capture/'pre-kit-qualification-metadata'
    if archive.exists():raise FileExistsError('Preserve the first qualification attempt metadata; coordinator must inspect before retry')
    archive.mkdir();(archive/'build.json').write_bytes((capture/'build.json').read_bytes())
    if latest_before is not None:(archive/'latest-build.json').write_bytes(latest_before)
    target.write_bytes(encode(result))
    build.update(status='original_boxout_delayed_jabs_qualified_offline_gameplay_unverified',kit_qualification_sha256=sha(target),actual_named_cases=actual,qualified_utc=result['qualified_utc'])
    (capture/'build.json').write_bytes(encode(build));latest.write_bytes(encode(build))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--portable-proof',type=Path,required=True);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--predecessor-cases',type=Path,required=True);a=p.parse_args()
    r=finalize(a.capture,a.portable_proof,a.readiness,a.predecessor_cases);print(json.dumps({k:r[k]for k in('all_gates_passed','unique_checks','data_checks','native_checks','fighter_id','actual_resources','motion_heap_bytes','boot_crc')}))
