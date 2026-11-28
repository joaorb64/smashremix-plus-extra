"""Prepared receipt-only261/142 qualification; no gate is executed here."""
import argparse,ast,hashlib,json,re,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.menu_contract import outer_guard,inventory,sha,encode,SOURCE,OVERLAYS
from scripts.drmundo.finalize_taunt_capture import method_ids

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def suite(path,module=None):
    text=Path(path).read_text(encoding='utf-8-sig');rows=[]
    for method,who,state in re.findall(r'^(test_\w+) \(([^)]+)\) \.\.\. (ok|skipped[^\r\n]*)$',text,re.M):
        name=who if who.endswith('.'+method)else who+'.'+method
        if name.startswith('__main__.'):
            if module is None:raise ValueError('Explicit native module required')
            name=module+name[len('__main__'):]
        rows.append((name,state))
    counts=re.findall(r'^Ran (\d+) tests? in ',text,re.M)
    if len(counts)!=1 or int(counts[0])!=len(rows)or len({n for n,s in rows})!=len(rows)or not re.search(r'^OK(?: \(skipped=\d+\))?$',text,re.M):raise ValueError('Actual complete successful verbose method inventory required: '+str(path))
    return dict(success={n for n,s in rows if s=='ok'},skips={n for n,s in rows if s.startswith('skipped')},log_sha256=sha(path))

def finalize(capture,portable_path,readiness):
    capture=Path(capture).resolve();target=capture/'menus-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once')
    build=read(capture/'build.json');package=ROOT/'extra_characters/DrMundo';records,prior=outer_guard(capture/'source-inputs');outer_guard(package)
    old=records['qualified133'];portable=read(portable_path);ready=read(readiness)
    if build['status']!='classic_original_menus_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'or not build.get('own_menu_acting'):raise ValueError('Complete actual standard original-menu capture required')
    keys=('compiled_callback_checks','first_A_group_compiled_checks','combat_group_compiled_checks','grab_group_compiled_checks','dash_compiled_checks','major_ground_motion_compiled_checks','major_air_motion_compiled_checks','quiet_taunt_compiled_checks','original_menu_acting_compiled_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks','source_hud_compiled_checks')
    if any(build.get(k)!='passed'for k in keys):raise ValueError('Every fresh gate must actually pass')
    for name,key in [('DrMundo-bonesaw-dosage.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')]:
        if sha(capture/name)!=build[key]:raise ValueError('Captured immutable identity differs: '+name)
    if not portable['pass_all']or not portable['all261_first_current_repeat_RAW_exact']or not portable['all250_predecessor_RAW_exact']or not portable['all255_backup_RAW_exact']or portable['portable_exceptions']or not portable['all95_current_helpers_before_after_exact']:raise ValueError('Accepted actual canonical261 repetition/250 predecessor preservation required')
    correction=portable['manifest_serialization_fix']
    if not portable['original_other94_helpers_RAW_exact']or portable['original_all95_unchanged_claimed']or not correction['only_sorted_iterator_changed']or not correction['only_original_manifest_JSON_key_order_changed']or not correction['all260_other_physical_files_RAW_equal']:raise ValueError('Explicit one-helper/manifest-order transition must stay truthful')
    raw=inventory(capture/'source-inputs')
    if len(raw)!=261 or raw!=portable['first261_RAW']or raw!=ready['installed261_RAW']or any(inventory(p)!=raw for p in(package,Path(portable['first_stage']),Path(portable['repeat_stage']))):raise ValueError('All first/current/repeat/captured261 physical RAW required')
    if inventory(Path(portable['baseline255_backup']))!=records['authoring']['baseline255_RAW']:raise ValueError('Full original255 backup required')
    protected=set(records['authoring']['baseline255_RAW'])-OVERLAYS
    if len(protected)!=250 or any(raw[n]!=records['authoring']['baseline255_RAW'][n]for n in protected):raise ValueError('Every250 protected physical predecessor input required')
    if any(sha(ROOT/n)!=h for n,h in ready['frozen_helpers'].items()):raise ValueError('Fresh frozen helper changed')
    for collection in ('tests_sha256','runtime_sources'):
        if any(sha(ROOT/n.replace('\\','/'))!=h for n,h in build[collection].items()):raise ValueError('Actual captured helper/runtime differs')
    inputdelay=sha(ROOT/'src/InputDelay.asm')
    if inputdelay!=old['canonical_inputdelay_sha256']or inputdelay!=sha(ROOT/'smashremix/src/InputDelay.asm'):raise ValueError('Canonical InputDelay required')
    data=set(old['data_ids'])|method_ids(ROOT/'tests/test_drmundo_menus.py');native=set(old['native_ids'])|method_ids(ROOT/'tests/test_drmundo_menus_runtime.py')
    declared=set().union(*(method_ids(p)for p in(ROOT/'tests').glob('test_drmundo*.py')))
    if data&native or declared!=data|native or (len(data|native),len(data),len(native))!=(142,71,71):raise ValueError('All133 old intents plus exact new6data/3native required')
    unit=suite(capture/'unit.stderr.log')
    if unit['success']!=data or unit['skips']!=native:raise ValueError('Actual complete142 discovery/data71/native71 skips required')
    groups=[('callbacks','test_drmundo_signatures'),('recovery-callbacks','test_drmundo_recovery_runtime'),('attacks-callbacks','test_drmundo_attacks_runtime'),('combat-callbacks','test_drmundo_combat_runtime'),('grabs-callbacks','test_drmundo_grabs_runtime'),('dash-callbacks','test_drmundo_dash_runtime'),('motion-callbacks','test_drmundo_motions_runtime'),('air-callbacks','test_drmundo_air_runtime'),('taunt-callbacks','test_drmundo_taunt_runtime'),('menus-callbacks','test_drmundo_menus_runtime')]
    executed=set();duplicates=set();logs={}
    for stem,module in groups:
        row=suite(capture/(stem+'.stderr.log'),module);wanted=method_ids(ROOT/'tests'/(module+'.py'))
        if row['success']!=wanted or row['skips']or wanted-(data|native):raise ValueError('Actual complete captured native group required: '+stem)
        executed|=wanted&native;duplicates|=wanted&data;logs[stem]=row['log_sha256']
    if executed!=native or len(duplicates)!=3:raise ValueError('Actual fresh71 native with only original3 data duplicates required')
    menus=read(capture/'menus-runtime.json');runtime=read(capture/'classic-runtime.json');heap=read(capture/'animation-heap.json');boot=read(capture/'boot-verification.json');hud=read(capture/'source-hud-native/hud-draw-probe.json')
    for r in(menus,runtime,heap,boot,hud):
        if r['rom_sha256']!=build['rom_sha256']:raise ValueError('Every native/resource/UI/boot receipt must use same ROM')
    if not menus['pass_all']or menus['prototype_only']or menus['checks']!=3 or menus['skips']or menus['failures']or menus['errors']or menus['private_prospective_stream_fallback']:raise ValueError('Actual compiled menu3 gate required')
    tables,player=menus['tables'],menus['player']
    if len(tables['actual_registered217'])!=217 or len(tables['actual15_menu_rows'])!=15 or not tables['other9_parameters_and_payloads_exact']or not tables['actual3_4_alias']or not tables['new_File_binding_verified']or len(player['initializers'])!=12 or sum(len(r['body_rows'])for r in player['rows'])!=1032:raise ValueError('Complete217 Files/15parameters/12initializers/1032 actual body observations required')
    if(len(runtime['processed_owned_resources']),runtime['all_registered_animation_resources_checked'],runtime['animation_routes_checked'])!=(221,217,214):raise ValueError('Actual221 resources/217 registered/214 routes required')
    if heap['native_fighters_scanned']!=98 or not heap['all_motion_and_menu_bindings_accounted']or not boot['offline_boot_checks_passed']:raise ValueError('Actual complete native heaps and boot required')
    motion,menu=heap['complete_motion_heap_bytes'],heap['menu_and_motion_heap_bytes']
    if len(heap['allocations'])!=3 or any(r['ftdata_0x74']!=(motion if r['flags']==2 else menu)or r['malloc']['bytes']!=r['ftdata_0x74']or r['malloc']['alignment']!=16 for r in heap['allocations']):raise ValueError('Actual selected native capacities/malloc required')
    from scripts.drmundo.hud_contract import subject as hud_subject
    from scripts.drmundo.menu_contract import hud_view
    hud_prototype=hud_subject(hud_view(capture/'source-inputs')['proof'],'native_prototype')
    if not hud['pass_all']or hud['prototype_only']or not hud['actual_compiled_File_resource_verified']or len(hud['rows'])!=6 or not hud['all_non_HUD_geometry_palette_bytes_exact']or not hud['Main_headers_pointers_reqlist_unchanged']or(hud['HUD_buffer_start'],hud['HUD_buffer_bytes'])!=(50936,320)or hud['actual_compiled_model_sha256']!=hud_prototype['temporary_processed_model_sha256']:raise ValueError('Actual previous HUD320 pixels/draw/hide/NULL remain required')
    result=dict(schema='drmundo-original-menu-qualification-v1',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],unique_checks=142,data_checks=71,native_checks=71,data_ids=sorted(data),native_ids=sorted(native),all133_predecessor_intents_preserved=True,signature_data_duplicates_excluded=sorted(duplicates),actual_native_log_sha256=logs,resources=221,registered_animations=217,routes=214,native_fighters_scanned=98,heap_bytes=motion,menu_heap_bytes=menu,source_sha256=SOURCE,source_actions=59,native_clips=58,raw_captured_input_hashes=raw,portable261_RAW_exact=True,all250_predecessor_RAW_exact=True,portable_exceptions=[],actual_menu_initializers=12,actual_menu_body_observations=1032,supplemental_native_HUD_controls=6,boot_crc=[boot['crc1'],boot['crc2']],canonical_inputdelay_sha256=inputdelay,qualifier_sha256=sha(__file__),live_gameplay_verified=False,GPU_output_verified=False)
    latest=capture.parent/'latest-build.json'
    if read(latest)['rom_sha256']!=build['rom_sha256']:raise ValueError('Expected this successful standard capture as latest')
    archive=capture/'pre-menu-qualification';archive.mkdir(exist_ok=False)
    for name,p in(('build.json',capture/'build.json'),('latest-build.json',latest)):(archive/name).write_bytes(p.read_bytes())
    target.write_bytes(encode(result));build.update(offline_qualified=True,unique_checks=142,data_checks=71,native_checks=71,portable_raw_files=261,menus_qualification_sha256=sha(target));(capture/'build.json').write_bytes(encode(build));latest.write_bytes(encode(build));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--install-repeat-receipt',type=Path,required=True);p.add_argument('--readiness',type=Path,required=True);a=p.parse_args();print(json.dumps(finalize(a.capture,a.install_repeat_receipt,a.readiness)))
