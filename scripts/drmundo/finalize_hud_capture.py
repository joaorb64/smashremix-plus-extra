"""Receipt-only255 qualification after the standard fresh133 and compiled HUD.

The129-case predecessor and every252 protected physical input remain explicit.
Six supplementary native UI controls are recorded separately from unittest IDs.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.hud_contract import guard,subject,QUAL_SHA,PNG_SHA
from scripts.drmundo.taunt_contract import sha,json_bytes
from scripts.drmundo.finalize_taunt_capture import summary,method_ids

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def finalize(capture,repeat_receipt,readiness):
    capture=Path(capture).resolve();repeat_receipt=Path(repeat_receipt).resolve();readiness=Path(readiness).resolve();target=capture/'hud-qualification.json'
    if target.exists():raise FileExistsError('Qualification is write-once')
    build=read(capture/'build.json');source=capture/'source-inputs';package=ROOT/'extra_characters/DrMundo';manifest=read(source/'source-manifest.json');view=guard(source,manifest)
    previous=subject(view['proof'],'qualified253');prototype=subject(view['proof'],'native_prototype');portable=read(repeat_receipt);ready=read(readiness)
    if build.get('status')!='classic_source_hud_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified' or not build.get('own_source_hud'):raise ValueError('Complete actual standard source-HUD build required')
    for key in ('compiled_callback_checks','first_A_group_compiled_checks','combat_group_compiled_checks','grab_group_compiled_checks','dash_compiled_checks','major_ground_motion_compiled_checks','major_air_motion_compiled_checks','quiet_taunt_compiled_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks','source_hud_compiled_checks'):
        if build.get(key)!='passed':raise ValueError('Actual captured gate missing: '+key)
    for name,key in (('DrMundo-bonesaw-dosage.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(capture/name)!=build[key]:raise ValueError('Captured identity differs: '+name)
    if not portable['pass_all'] or not portable['all255_first_current_repeat_RAW_exact'] or not portable['all252_predecessor_RAW_exact'] or portable['portable_exceptions'] or not portable['all81_helpers_unchanged']:raise ValueError('Accepted canonical-only255 reproduction required')
    names=set(manifest['generated_files'])|{'source-manifest.json'};first=Path(portable['first_stage']);repeat=Path(portable['repeat'])
    if len(names)!=255 or set(portable['first255_RAW'])!=names or len(manifest['animations'])!=54 or manifest['blend_sha256']!=previous['source_sha256']:raise ValueError('Exact255/54 unchanged-source inventory required')
    raw={n:sha(source/n) for n in sorted(names)}
    if raw!=portable['first255_RAW'] or raw!=ready['installed255_RAW'] or any(sha(p/n)!=h for p in (first,repeat,package) for n,h in raw.items()):raise ValueError('Every first/repeat/current/captured255 RAW input must match')
    protected=set(previous['raw_captured_input_hashes'])-{'source-manifest.json'}
    if len(protected)!=252 or any(raw[n]!=previous['raw_captured_input_hashes'][n] for n in protected):raise ValueError('All252 predecessor RAW inputs required')
    pins=ready['frozen_helpers']
    if len(pins)!=82 or any(sha(ROOT/n)!=h for n,h in pins.items()):raise ValueError('All82 reviewed fresh-build dependencies must remain exact')
    for collection in ('runtime_sources','tests_sha256'):
        if any(sha(ROOT/n.replace('\\','/'))!=h for n,h in build[collection].items()):raise ValueError('A fresh captured helper/runtime changed')
    inputdelay=sha(ROOT/'src/InputDelay.asm')
    if inputdelay!=sha(ROOT/'smashremix/src/InputDelay.asm') or inputdelay!=previous['canonical_inputdelay_sha256']:raise ValueError('Canonical InputDelay required')

    old_data=set(previous['data_ids']);native=set(previous['native_ids']);new_data=method_ids(ROOT/'tests/test_drmundo_hud.py');data=old_data|new_data
    declared=set().union(*(method_ids(p) for p in (ROOT/'tests').glob('test_drmundo*.py')))
    if len(old_data)!=61 or len(native)!=68 or len(new_data)!=4 or data&native or declared!=data|native or (len(data|native),len(data),len(native))!=(133,65,68):raise ValueError('Exact129 predecessor intents plus four new HUD data methods required')
    unit=summary(capture/'unit.stderr.log')
    if (unit['checks'],unit['skips'])!=(133,68):raise ValueError('Actual133 discovery with68 expected native skips required')
    modules=(('callbacks','test_drmundo_signatures'),('recovery-callbacks','test_drmundo_recovery_runtime'),('attacks-callbacks','test_drmundo_attacks_runtime'),('combat-callbacks','test_drmundo_combat_runtime'),('grabs-callbacks','test_drmundo_grabs_runtime'),('dash-callbacks','test_drmundo_dash_runtime'),('motion-callbacks','test_drmundo_motions_runtime'),('air-callbacks','test_drmundo_air_runtime'),('taunt-callbacks','test_drmundo_taunt_runtime'))
    executed=set();duplicates=set();groups=[]
    for stem,module in modules:
        methods=method_ids(ROOT/'tests'/(module+'.py'));actual=summary(capture/(stem+'.stderr.log'))
        if actual['checks']!=len(methods) or actual['skips'] or methods-(native|data):raise ValueError('Actual complete native group differs: '+stem)
        executed|=methods&native;duplicates|=methods&data;groups.append(dict(group=stem,native_ids=sorted(methods&native),duplicate_data_ids=sorted(methods&data),**actual))
    if executed!=native or len(duplicates)!=3:raise ValueError('Every68 old native method must pass fresh; deduplicate only original three signature data methods')
    for name,expected in (('motions-runtime.json',6),('air-runtime.json',8),('taunt-runtime.json',6)):
        r=read(capture/name)
        if not r['pass_all'] or r['checks']!=expected or r['failures'] or r['errors'] or ('skips' in r and r['skips']) or r['rom_sha256']!=build['rom_sha256']:raise ValueError('Fresh full native trace differs: '+name)
    runtime=read(capture/'classic-runtime.json');heap=read(capture/'animation-heap.json');boot=read(capture/'boot-verification.json');hudpath=capture/'source-hud-native/hud-draw-probe.json';hud=read(hudpath)
    if any(r['rom_sha256']!=build['rom_sha256'] for r in (runtime,heap,boot,hud)) or hud['symbols_sha256']!=build['symbols_sha256'] or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Same fresh ROM/symbols required for all resource/UI/boot evidence')
    if (len(runtime['processed_owned_resources']),runtime['all_registered_animation_resources_checked'],runtime['animation_routes_checked'])!=(217,213,214):raise ValueError('Actual217 resources/213 animations/214 routes required')
    if (heap['native_fighters_scanned'],heap['complete_motion_heap_bytes'],heap['menu_and_motion_heap_bytes'])!=(98,51488,51488) or not heap['all_motion_and_menu_bindings_accounted'] or not boot['offline_boot_checks_passed']:raise ValueError('Actual native motion/menu heaps and boot required')
    if not hud['pass_all'] or hud['prototype_only'] or not hud['actual_compiled_File_resource_verified'] or len(hud['rows'])!=6 or not hud['all_non_HUD_geometry_palette_bytes_exact'] or not hud['Main_headers_pointers_reqlist_unchanged'] or (hud['HUD_buffer_start'],hud['HUD_buffer_bytes'])!=(50936,320) or hud['old_processed_model_sha256']!=prototype['old_processed_model_sha256'] or hud['actual_compiled_model_sha256']!=prototype['temporary_processed_model_sha256'] or hud['input_png_sha256']!=PNG_SHA or hud['decoded_native_I4_sha256']!='166593ef3af32723515f20fb6c69d85eeceb2e0e5c17b5d98bd739a858f69add':raise ValueError('Actual compiled320-byte-only source HUD pixel/draw/hide/NULL gate required')
    result=dict(schema='drmundo-classic-source-hud-qualification-v1',all_gates_passed=True,qualified_utc=datetime.now(timezone.utc).isoformat(),rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],unique_checks=133,data_checks=65,native_checks=68,data_ids=sorted(data),native_ids=sorted(native),all129_predecessor_named_intents_preserved=True,signature_data_duplicates_excluded=sorted(duplicates),unit=unit,native_groups=groups,supplemental_native_HUD_controls=6,resources=217,registered_animations=213,routes=214,native_fighters_scanned=98,heap_bytes=51488,menu_heap_bytes=51488,boot_crc=[boot['crc1'],boot['crc2']],source_sha256=manifest['blend_sha256'],source_actions=55,native_clips=54,source_HUD_sha256=raw['hud.png'],source_HUD_proof_sha256=raw['hud-source.json'],actual_compiled_HUD_sha256=sha(hudpath),HUD_texture_byte_window=[50936,51256],all252_predecessor_RAW_exact=True,raw_captured_input_hashes=raw,portable255_RAW_exact=True,portable_exceptions=[],install_repeat_receipt_sha256=sha(repeat_receipt),readiness_sha256=sha(readiness),previous129_qualification_raw_sha256=QUAL_SHA,canonical_inputdelay_sha256=inputdelay,qualifier_sha256=sha(__file__),live_gameplay_verified=False,GPU_output_verified=False)
    latest_path=capture.parent/'latest-build.json'
    if read(latest_path)['rom_sha256']!=build['rom_sha256']:raise ValueError('Expected standard successful fresh capture as latest')
    archive=capture/'pre-hud-qualification';archive.mkdir(exist_ok=False)
    for name,p in (('build.json',capture/'build.json'),('latest-build.json',latest_path)):(archive/name).write_bytes(p.read_bytes())
    target.write_bytes(json_bytes(result));build.update(unique_checks=133,data_checks=65,native_checks=68,supplemental_native_HUD_controls=6,hud_qualification=str(target),hud_qualification_sha256=sha(target),portable_raw_files=255,offline_qualified=True)
    payload=json_bytes(build);(capture/'build.json').write_bytes(payload);latest_path.write_bytes(payload)
    return {k:v for k,v in result.items() if k not in ('data_ids','native_ids','native_groups','raw_captured_input_hashes')}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--install-repeat-receipt',type=Path,required=True);p.add_argument('--readiness',type=Path,required=True);a=p.parse_args()
    print(json.dumps(finalize(a.capture,a.install_repeat_receipt,a.readiness),indent=2))
