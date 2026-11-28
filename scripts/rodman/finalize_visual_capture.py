"""Receipt-only photographed63 qualification, separate from historical62.

Reads actual start-frozen builder metadata, named fresh logs and two actual
source exports. There was no separate pre-launch readiness receipt. No tests,
native CPU, Blender, export or original finalizer are executed here.
"""
import argparse,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.visual_contract import guard,inventory,sha,encode,SOURCE,OVERLAYS,REVIEW,verify_review
from scripts.rodman import kit_contract as kit
from scripts.rodman.kit_retry_reconcile import ORIGINAL_NATIVE,ORIGINAL_STDERR
from scripts.rodman.kit_case_reconcile import read,reconcile

PREDECESSOR_PLAN='03739e32bbad9ceb675aa8821cfcc177fe7ea3fcc40faec335a3440aee3cdb20'
INPUTDELAY='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'
# Exact current63 public fixture adapters, reviewed before this capture. The old
# predecessor plan remains immutable, with all22 predecessor method IDs retained.
LEGACY_ADAPTERS={
 'test_rodman_package':('ef7f0cf47af5cf5cca3e3dfc2b603e2768f7ba0ccf1f811caea2574eabea2e9c','3d91503e420fb516a2f44469a0b1d77524b3f055ae245388d5cec944390e22c4'),
 'test_rodman_signatures':('bde9a6f3ef8f9833f99dcf09e31bda76311615566c66c9807842f38a9ad4273a','0043e281067d0190edb4d38bb3c862c6a90de8a21ee2c63de5708fddef72e765'),
}


def source_identity(capture,study,repeat):
    study,repeat=Path(study).resolve(),Path(repeat).resolve()
    package=ROOT/'extra_characters/Rodman'
    proof,manifest=guard(capture/'source-inputs')
    raw=inventory(capture/'source-inputs')
    first=study/'matched63-v1';again=repeat/'package';backup=study/'qualified62-backup-v1'
    for path in (first,again,package):
        other,_=guard(path)
        if other!=proof or inventory(path)!=raw:
            raise ValueError('Complete first/repeat/current/captured63 RAW must match: '+str(path))
    old,_=kit.guard(backup)
    before=inventory(backup)
    protected=set(before)-OVERLAYS
    if len(raw)!=63 or len(before)!=62 or before!=proof['predecessor62_RAW'] or len(protected)!=52:
        raise ValueError('Complete qualified62 backup and declared52 protected predecessors required')
    if any(raw[n]!=before[n] for n in protected) or old!=read(package/'kit-source.json'):
        raise ValueError('Immutable old kit history/protected RAW changed')
    installed=read(study/'matched63-install-v1.json')
    staged=read(study/'matched63-v1-stage-report.json')
    repeated=read(repeat/'stage-report.json')
    if not installed['pass_all'] or not installed['installed'] or installed['first_stage63_RAW']!=raw or installed['complete62_backup_RAW']!=before:
        raise ValueError('Actual once-only first63 install/full62 backup receipt required')
    if not staged['pass_all'] or staged['physical_inputs']!=63 or staged['matched_inputs']!=raw:
        raise ValueError('Actual complete matched63 first stage receipt required')
    if (not repeated['pass_all'] or not repeated['routine_canonical_only'] or repeated['physical_inputs']!=63
            or (repeated['actual_source_Action_count'],repeated['owned_clips'])!=(21,12)
            or {n:r['sha256'] for n,r in repeated['files'].items()}!=raw):
        raise ValueError('Actual canonical-only full63 repeat receipt required')
    exports=(study/'matched63-source-reexport-v1',repeat/'actual-visual-source-export')
    for folder in exports:
        report=read(folder/'visual-reexport.json')
        if (not report['pass_all'] or report['source_sha256']!=SOURCE or not report['source_not_saved']
                or (report['actual_source_Action_count'],report['actual_clip_reexports'])!=(21,12)
                or not report['original17_reference_Actions_exact'] or not report['all12_V7_native_BINs_exact']
                or not report['actual_model_ball_moves_and_all12_RAW_exact']
                or report['visual_source_record_sha256']!=raw['visual-source.json']):
            raise ValueError('Both actual source21/12 model/ball/move exports must pass')
        if any(sha(folder/n)!=r['sha256'] or r['sha256']!=raw[n] for n,r in report['files'].items()):
            raise ValueError('Actual source export payload differs from complete matched63')
    if installed['source_reexport_sha256']!=sha(exports[0]/'visual-reexport.json') or repeated['source_reexport_proof_sha256']!=sha(exports[1]/'visual-reexport.json'):
        raise ValueError('Actual first/repeat source receipts differ')
    review_path=study/'root-full-visual-review-v1.json'
    if sha(review_path)!=REVIEW or review_path.read_bytes().decode('utf-8')!=proof['accepted_review_RAW']:
        raise ValueError('Actual pinned full188+188 coordinator review required')
    verify_review(read(review_path),proof['encoding_sha256'])
    encoding=read(study/'encoded-full-v1/encoding.json')
    if not encoding['pass_all'] or sha(study/'encoded-full-v1/encoding.json')!=proof['encoding_sha256']:
        raise ValueError('Actual eight full encoded source/packed timelines required')
    for movie in encoding['movies']:
        if sha(movie['GIF'])!=movie['GIF_sha256']:
            raise ValueError('Reviewed actual timed GIF changed')
    # Preserve original failed62 native receipt and stderr byte for byte. They
    # stay historical; no retained rows are counted as fresh63 execution.
    historical=ROOT/'artifacts/rodman/builds/20261128-002521-536271'
    if sha(historical/'kit-native/native-kit-fresh.json')!=ORIGINAL_NATIVE or sha(historical/'kit-callbacks.stderr.log')!=ORIGINAL_STDERR:
        raise ValueError('Original failed62 native evidence must remain untouched')
    return raw,manifest,dict(first_stage=str(first),repeat_stage=str(again),complete62_backup=str(backup),
        root_review_sha256=REVIEW,source_export_sha256=[sha(f/'visual-reexport.json') for f in exports],
        first_install_sha256=sha(study/'matched63-install-v1.json'),repeat_receipt_sha256=sha(repeat/'stage-report.json'),
        predecessor62_RAW=before,original_failed62_native_sha256=ORIGINAL_NATIVE,
        original_failed62_stderr_sha256=ORIGINAL_STDERR,readiness_receipt_existed_before_launch=False)

def finalize(capture,study,repeat,predecessor_path):
    capture=Path(capture).resolve();predecessor_path=Path(predecessor_path).resolve()
    target=capture/'visual-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once; never rerun an accepted finalizer')
    if sha(predecessor_path)!=PREDECESSOR_PLAN:raise ValueError('Exact preserved old15 captured+seven source case plan required')
    previous=read(predecessor_path);build=read(capture/'build.json');captured,manifest,source_proof=source_identity(capture,study,repeat)
    if build['status']!='original_boxout_delayed_jabs_fresh_checks_passed_pending_qualification'or not build.get('own_physical_kit'):raise ValueError('Fresh standard actual63 visual build with completed gates required')
    for key in('compiled_callback_checks','physical_kit_compiled_checks','actual_resources_and_boot_checks','actual_native_animation_heap_checks'):
        if build.get(key)!='passed':raise ValueError('Fresh captured gate missing: '+key)
    wrapper=Path(study).resolve().parent/'root-fresh34-job-v1'
    invocation,observed=read(wrapper/'job.json'),read(wrapper/'wrapper-result-v1.json')
    if (not observed['actual_exit_handle_observed'] or observed['exit_code']!=0
            or invocation['argv']!=observed['argv'] or invocation['pid']!=observed['pid']
            or invocation['started_utc']!=observed['started_utc']
            or invocation['argv']!=['-NoProfile','-ExecutionPolicy','Bypass','-File','scripts/build-rodman.ps1','-SkipExport']):
        raise ValueError('Actual public wrapper invocation and independently observed successful process exit required')
    source_proof['actual_public_wrapper_records']={n:sha(wrapper/n) for n in('job.json','wrapper-result-v1.json')}
    steps=read(capture/'kit-build-steps.json')['steps']
    if [r['name']for r in steps]!=['unit','append','assemble','callbacks','kit-callbacks','kit-audit','heap']:
        raise ValueError('Exact actual fresh34 public phase sequence required, without replayed or missing phases')
    for row in steps:
        if row['returncode'] or any(sha(capture/(row['name']+'.'+kind+'.log'))!=row[kind+'_sha256'] for kind in('stdout','stderr')):
            raise ValueError('Actual successful phase logs changed: '+row['name'])
    for name,key in(('Rodman-pass-dunk.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(capture/name)!=build[key]:raise ValueError('Fresh immutable captured identity differs: '+name)
    if (not build.get('own_photo_visual_layer') or build.get('physical_input_count')!=63
            or len(manifest['animations'])!=12 or manifest['blend_sha256']!=SOURCE or captured!=build['source63_RAW']):
        raise ValueError('Exact captured start-frozen63/current source21/native12 identity required')
    for collection in('frozen_helpers','tests_sha256','runtime_sources'):
        if any(sha(ROOT/n.replace('\\','/'))!=h for n,h in build[collection].items()):raise ValueError('Actual captured helper/runtime changed: '+collection)
    if sha(ROOT/'src/InputDelay.asm')!=INPUTDELAY or sha(ROOT/'smashremix/src/InputDelay.asm')!=INPUTDELAY:raise ValueError('Canonical InputDelay required')

    declared=read(capture/'case-inventory.json');actual=reconcile(ROOT/'tests',capture,declared)
    if actual!=build['actual_named_cases']:raise ValueError('Build counts differ from independently reread named successful logs')
    if set(actual['predecessor_ids'])!=set(previous['data_ids'])|set(previous['native_ids']):raise ValueError('Old captured15 plus seven source IDs were not retained exactly')
    for module,row in previous['modules'].items():
        current=sha(ROOT/'tests'/(module+'.py'))
        if current!=row['sha256']and LEGACY_ADAPTERS.get(module)!=(row['sha256'],current):raise ValueError('Preserved old test implementation changed outside exact typed current63 fixture adapter')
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
    result=dict(schema='rodman-photo-visual-qualified63-v1',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],**actual,source_sha256=SOURCE,source_Actions=21,native_clips=12,actual_resources=15,actual_bindings=12,native_fighters_scanned=heap['native_fighters_scanned'],motion_heap_bytes=motion,menu_heap_bytes=menu,boot_crc=[boot['crc1'],boot['crc2']],all52_protected_predecessor_RAW_exact=True,all63_first_repeat_current_captured_RAW_exact=True,complete62_backup_and_old_kit_history_exact=True,source_and_visual_evidence=source_proof,raw_captured_inputs=captured,predecessor_case_plan_sha256=PREDECESSOR_PLAN,canonical_inputdelay_sha256=INPUTDELAY,qualifier_sha256=sha(__file__),actual_gate_receipt_sha256={n:sha(capture/n)for n in('kit-native/native-kit-fresh.json','kit-resource-audit.json','animation-heap.json','case-inventory.json','kit-build-steps.json')},live_gameplay_verified=False,GPU_output_verified=False)
    latest=capture.parent/'latest-build.json';latest_before=latest.read_bytes()if latest.exists()else None
    if latest_before is not None and json.loads(latest_before.decode('utf-8-sig'))['rom_sha256']not in(build['rom_sha256'],previous['ROM_sha256']):raise ValueError('Unexpected other Rodman candidate in latest metadata')
    archive=capture/'pre-visual-qualification-metadata'
    if archive.exists():raise FileExistsError('Preserve the first qualification attempt metadata; coordinator must inspect before retry')
    archive.mkdir();(archive/'build.json').write_bytes((capture/'build.json').read_bytes())
    if latest_before is not None:(archive/'latest-build.json').write_bytes(latest_before)
    target.write_bytes(encode(result))
    build.update(status='photo_visual63_qualified_offline_gameplay_unverified',visual_qualification_sha256=sha(target),actual_named_cases=actual,qualified_utc=result['qualified_utc'])
    (capture/'build.json').write_bytes(encode(build));latest.write_bytes(encode(build))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--study',type=Path,required=True)
    p.add_argument('--repeat',type=Path,required=True)
    p.add_argument('--predecessor-cases',type=Path,required=True)
    a=p.parse_args()
    r=finalize(a.capture,a.study,a.repeat,a.predecessor_cases)
    print(json.dumps({k:r[k]for k in('all_gates_passed','unique_checks','data_checks','native_checks','fighter_id','actual_resources','motion_heap_bytes','boot_crc')}))
