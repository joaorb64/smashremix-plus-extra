"""Capture scoped Sub-Zero builds and actual callbacks using the existing lease."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.unittest_success_log import read_successful_cases


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def executed_cases(path):
    """Count only complete named successes from this captured verbose run."""
    return read_successful_cases(path)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--skip-export',action='store_true');args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing scripts/heavy_resource.py lease, never nest wrappers')
    if sha(ROOT/'src/InputDelay.asm')!=sha(ROOT/'smashremix/src/InputDelay.asm'):raise RuntimeError('Canonical InputDelay differs')
    start=datetime.now(timezone.utc);folder=ROOT/'artifacts/subzero/builds'/start.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1');flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    for name in ('SUBZERO_ICE_ROM','SUBZERO_ICE_SYMBOLS'):env.pop(name,None)
    def step(label,command,timeout=900):
        with (folder/(label+'.stdout.log')).open('w',encoding='utf-8')as out,(folder/(label+'.stderr.log')).open('w',encoding='utf-8')as err:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout,creationflags=flags)
        if result.returncode:raise RuntimeError(label+' failed; retained evidence '+str(folder))
    if not args.skip_export:step('export',[sys.executable,'scripts/subzero_pipeline.py'])
    package=ROOT/'extra_characters/SubZero';shutil.copytree(package,folder/'source-inputs')
    step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_subzero*.py'],1800)
    ui_source=json.loads((folder/'source-inputs/export-manifest.json').read_text(encoding='utf-8'))
    owned_ui=bool(ui_source.get('own_source_head_UI'))
    owned_menu=bool(ui_source.get('own_original_menus'))
    if owned_menu:
        from scripts.subzero.menu_contract import outer_guard as menu_guard
        menu_guard(folder/'source-inputs')
        step('menu-data',[sys.executable,'scripts/subzero/check_menu_layer.py','--stage',str(folder/'source-inputs'),'--output',str(folder/'menu-data.json')],900)
        checked=json.loads((folder/'menu-data.json').read_text(encoding='utf-8'))
        if not checked['pass_all']or(checked['checks'],checked['skips'],checked['failures'],checked['errors'])!=(6,0,0,0):raise ValueError('Actual six menu95 physical-data cases required, no skips')
    if owned_ui:
        step('head-UI-data',[sys.executable,'scripts/subzero/check_head_ui_layer.py','--stage',str(folder/'source-inputs'),'--output',str(folder/'head-UI-data.json')],600)
        checked=json.loads((folder/'head-UI-data.json').read_text(encoding='utf-8'))
        if not checked['pass_all']or(checked['checks'],checked['skips'],checked['failures'],checked['errors'])!=(4,0,0,0):raise ValueError('Actual four UI88 physical-data cases required, no skips')
    step('append',[sys.executable,'character_appender.py','--single_character','SubZero'])
    step('assemble',['cmd.exe','/d','/c','patch_extra.bat'])
    log=(ROOT/'output.log').read_text(errors='replace')
    if re.search(r'NOT ENOUGH ACTION SLOTS|UNSUPPORTED STALING ID|edit_action.*aborted',log,re.I):raise RuntimeError('Invalid action allocation; see '+str(folder))
    match=re.search(r'^SUBZERO ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not match or not re.search(r'Added Character:\s*SUBZERO\b',log):raise RuntimeError('Fresh SubZero registration missing')
    for name in ('ssb64asm_extra.z64','output.log','logfile.log'):
        source=ROOT/name
        if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<start:raise RuntimeError('Stale build output '+name)
        shutil.copyfile(source,folder/name)
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/SubZero',folder/'package')
    shutil.copyfile(ROOT/'build/extra_imports/Freeze/textures.bin',folder/'freeze-textures.bin')
    rom,symbols=folder/'ssb64asm_extra.z64',folder/'logfile.log'
    frozen=json.loads((folder/'source-inputs/export-manifest.json').read_text());owned_specials=bool(frozen.get('own_specials'));owned_attacks=bool(frozen.get('own_attacks'));owned_combat=bool(frozen.get('own_combat'));owned_grabs=bool(frozen.get('own_grabs'));owned_air=bool(frozen.get('own_air_motions'));owned_taunt=bool(frozen.get('own_taunt'))
    result=dict(character='Sub-Zero',fighter_id=match[1],captured_rom=str(rom),rom_sha256=sha(rom),symbols=str(symbols),symbols_sha256=sha(symbols),own_specials=owned_specials,own_attacks=owned_attacks,own_combat=owned_combat,own_grabs=owned_grabs,
        started_utc=start.isoformat(),source_manifest_sha256=sha(folder/'source-inputs/export-manifest.json'),file_definitions_sha256=sha(folder/'File.asm'),
        freeze_texture_reference_sha256=sha(folder/'freeze-textures.bin'),status=('physical_specials_build_compiled_callbacks_pending'if owned_specials else'lifecycle_build_compiled_callbacks_pending'),live_gameplay_verified=False,
        signature_ice_shot='implemented_offline_runtime_unverified',
        runtime_sources={p.relative_to(ROOT).as_posix():sha(p)for p in package.rglob('*.asm')})
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    env.update(SUBZERO_ICE_ROM=str(rom),SUBZERO_ICE_SYMBOLS=str(symbols))
    focused=['tests.test_subzero_ice','tests.test_subzero_lifecycle','tests.test_subzero_package','tests.test_subzero_install','tests.test_subzero_specials','tests.test_subzero_special_runtime']
    if owned_attacks:focused.extend(('tests.test_subzero_attacks','tests.test_subzero_attacks_runtime'))
    if owned_combat:focused.extend(('tests.test_subzero_combat','tests.test_subzero_combat_runtime'))
    if owned_grabs:focused.extend(('tests.test_subzero_grabs','tests.test_subzero_grabs_runtime'))
    if frozen.get('own_dash'):focused.extend(('tests.test_subzero_dash','tests.test_subzero_dash_runtime'))
    if frozen.get('own_motions'):focused.append('tests.test_subzero_motions')
    if owned_air:focused.append('tests.test_subzero_air')
    if owned_taunt:focused.append('tests.test_subzero_taunt')
    step('focused-tests',[sys.executable,'-m','unittest',*focused,'-v'],1200 if owned_air else 360)
    if frozen.get('own_motions'):
        step('motions-runtime',[sys.executable,'tests/test_subzero_motions_runtime.py','--rom',str(rom),'--symbols',str(symbols),'--output',str(folder/'motions-runtime.json'),'-v'],360)
    if owned_air:
        step('air-runtime',[sys.executable,'tests/test_subzero_air_runtime.py','--capture',str(folder),'--output',str(folder/'air-runtime.json'),'-v'],1800)
        air_result=json.loads((folder/'air-runtime.json').read_text(encoding='utf-8'))
        if not air_result['pass_all']or (air_result['checks'],air_result['skips'],air_result['failures'],air_result['errors'])!=(8,0,0,0):raise ValueError('Fresh actual eight air cases required, without skips')
    if owned_taunt:
        step('taunt-runtime',[sys.executable,'tests/test_subzero_taunt_runtime.py','--capture',str(folder),'--output',str(folder/'taunt-runtime.json'),'-v'],900)
        taunt_result=json.loads((folder/'taunt-runtime.json').read_text(encoding='utf-8'))
        if not taunt_result['pass_all']or(taunt_result['checks'],taunt_result['skips'],taunt_result['failures'],taunt_result['errors'])!=(4,0,0,0):raise ValueError('Fresh actual four quiet-taunt cases required, without skips')
    if owned_ui:
        step('head-UI-runtime',[sys.executable,'scripts/subzero/verify_head_ui_capture.py','--capture',str(folder),'--output',str(folder/'head-UI-runtime.json')],900)
        ui_result=json.loads((folder/'head-UI-runtime.json').read_text(encoding='utf-8'))
        if not ui_result['pass_all']or(ui_result['checks'],ui_result['skips'],ui_result['failures'],ui_result['errors'])!=(3,0,0,0):raise ValueError('Fresh actual three UI File/pixel/native draw cases required, no skips')
    if owned_menu:
        step('menu-runtime',[sys.executable,'scripts/subzero/verify_menu_capture.py','--capture',str(folder),'--output',str(folder/'menu-runtime.json')],1800)
        menu_result=json.loads((folder/'menu-runtime.json').read_text(encoding='utf-8'))
        if not menu_result['pass_all']or(menu_result['checks'],menu_result['skips'],menu_result['failures'],menu_result['errors'])!=(3,0,0,0):raise ValueError('Actual three fresh menu95 native cases required, no skips')
    step('ice-audit',[sys.executable,'scripts/subzero/check_ice_build.py','--capture',str(folder)],180)
    if frozen.get('own_motions'):
        step('motion-heap',[sys.executable,'scripts/subzero/verify_motion_heap.py','--rom',str(rom),'--symbols',str(symbols),'--output',str(folder/'motion-heap.json')],120)
    result.update(status=('physical_specials_build_callbacks_and_resources_passed_gameplay_unverified'if owned_specials else'lifecycle_build_callbacks_and_resources_passed_gameplay_unverified'),compiled_callback_checks='passed',finished_utc=datetime.now(timezone.utc).isoformat(),
        tests_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in (ROOT/'tests').glob('test_subzero*.py')})
    if owned_attacks:result.update(status='physical_A_specials_callbacks_and_resources_passed_gameplay_unverified',first_A_group_compiled_checks='passed')
    if owned_combat:result.update(status='physical_combat_A_specials_callbacks_and_resources_passed_gameplay_unverified',combat_group_compiled_checks='passed')
    if owned_grabs:result.update(status='native_grabs_combat_A_specials_callbacks_resources_passed_gameplay_unverified',native_grab_group_compiled_checks='passed')
    if frozen.get('own_dash'):result.update(status='physical_dash_grabs_combat_A_specials_callbacks_resources_passed_gameplay_unverified',native_dash_group_compiled_checks='passed',own_dash=True)
    if frozen.get('own_motions'):
        old_and_data=executed_cases(folder/'focused-tests.stderr.log');new=executed_cases(folder/'motions-runtime.stderr.log')
        air_cases=executed_cases(folder/'air-runtime.stderr.log')if owned_air else []
        taunt_cases=executed_cases(folder/'taunt-runtime.stderr.log')if owned_taunt else []
        ui_data_cases=executed_cases(folder/'head-UI-data.stderr.log')if owned_ui else []
        ui_native_cases=executed_cases(folder/'head-UI-runtime.stderr.log')if owned_ui else []
        menu_data_cases=executed_cases(folder/'menu-data.stderr.log')if owned_menu else []
        menu_native_cases=executed_cases(folder/'menu-runtime.stderr.log')if owned_menu else []
        all_cases=old_and_data+new+air_cases+taunt_cases+ui_data_cases+ui_native_cases+menu_data_cases+menu_native_cases
        case_ids={'.'.join(name.split('.')[-2:])for name in all_cases}
        if len(case_ids)!=len(all_cases):raise ValueError('Unexpected repeated captured motion/UI cases')
        native_classes={'IceCompiledTests','SubZeroLifecycleTests','SubZeroSpecialCompiledTests','SubZeroAttackCompiledTests',
            'SubZeroCombatCompiledTests','SubZeroGrabRuntimeTests','SubZeroDashCompiledTests','SubZeroMotionsCompiledTests','SubZeroAirCompiledTests','SubZeroTauntCompiledTests','HeadUICompiledChecks','SubZeroMenuCompiledTests'}
        native_ids=sorted(n for n in case_ids if n.split('.')[0]in native_classes);data_ids=sorted(case_ids-set(native_ids))
        expected=(129,50,79,6,8,4)if owned_menu else(120,44,76,6,8,4)if owned_ui else(113,40,73,6,8,4)if owned_taunt else(104,35,69,6,8,0)if owned_air else(90,29,61,6,0,0)
        if (len(case_ids),len(data_ids),len(native_ids),len(new),len(air_cases),len(taunt_cases))!=expected:
            raise ValueError('Actual captured case inventory differs from the declared old/new scope')
        if owned_ui and (len(ui_data_cases),len(ui_native_cases))!=(4,3):raise ValueError('Exactly four new data and three new native IDs required')
        if owned_menu:
            from scripts.subzero.menu_contract import outer_guard as actual95_guard
            prior=actual95_guard(folder/'source-inputs')['records']['qualified88']
            new_data={'.'.join(name.split('.')[-2:])for name in menu_data_cases}
            new_native={'.'.join(name.split('.')[-2:])for name in menu_native_cases}
            if (len(new_data),len(new_native))!=(6,3)or set(prior['data_case_ids'])!=set(data_ids)-new_data or set(prior['native_case_ids'])!=set(native_ids)-new_native:
                raise ValueError('Every actual120 predecessor ID plus exact6data/3native menu IDs required')
        elif owned_ui:
            from scripts.subzero.head_ui_contract import outer_guard as actual88_guard
            prior=actual88_guard(folder/'source-inputs')['records']['qualified87']
            if set(prior['data_case_ids']) != set(data_ids)-{'.'.join(name.split('.')[-2:])for name in ui_data_cases}or set(prior['native_case_ids']) != set(native_ids)-{'.'.join(name.split('.')[-2:])for name in ui_native_cases}:
                raise ValueError('Every actual113 predecessor named check must remain, without replacement')
        case_logs=['focused-tests.stderr.log','motions-runtime.stderr.log']
        if owned_air:case_logs.append('air-runtime.stderr.log')
        if owned_taunt:case_logs.append('taunt-runtime.stderr.log')
        if owned_ui:case_logs.extend(('head-UI-data.stderr.log','head-UI-runtime.stderr.log'))
        if owned_menu:case_logs.extend(('menu-data.stderr.log','menu-runtime.stderr.log'))
        result.update(status='ground_motions_dash_grabs_kit_callbacks_resources_heap_passed_gameplay_unverified',own_motions=True,
            native_ground_motions_compiled_checks='passed',native_ground_motion_heap='passed',unique_checks=len(case_ids),data_checks=len(data_ids),native_checks=len(native_ids),
            executed_native_case_ids=native_ids,executed_data_case_ids=data_ids,
            captured_case_logs_sha256={name:sha(folder/name)for name in case_logs})
        if owned_air:
            result.update(status='air_ground_motions_dash_grabs_kit_callbacks_resources_heap_passed_gameplay_unverified',own_air_motions=True,
                native_air_motions_compiled_checks='passed',native_air_fixture_sha256=sha(ROOT/'scripts/subzero/native_air_fixture.py'),
                native_air_result_sha256=sha(folder/'air-runtime.json'),source_air_proof_sha256=sha(folder/'source-inputs/air-source.json'))
        if owned_taunt:
            result.update(status='quiet_taunt_air_ground_kit_callbacks_resources_heap_passed_gameplay_unverified',own_taunt=True,
                native_quiet_taunt_compiled_checks='passed',native_quiet_taunt_result_sha256=sha(folder/'taunt-runtime.json'),
                source_taunt_proof_sha256=sha(folder/'source-inputs/taunt-source.json'))
        if owned_ui:
            result.update(status='actual_head_UI_quiet_taunt_air_ground_kit_callbacks_resources_heap_passed_gameplay_unverified',own_source_head_UI=True,
                head_UI_data_checks='passed',head_UI_native_checks='passed',head_UI_original113_named_checks='passed',
                head_UI_data_result_sha256=sha(folder/'head-UI-data.json'),head_UI_native_result_sha256=sha(folder/'head-UI-runtime.json'),
                source_head_UI_proof_sha256=sha(folder/'source-inputs/head-ui-source.json'))
    if owned_menu:
        result.update(status='original_menus_actual_head_UI_quiet_taunt_air_ground_kit_callbacks_resources_heap_passed_gameplay_unverified',own_original_menus=True,
            menu_data_checks='passed',native_original_menu_checks='passed',menu_original120_named_checks='passed',
            menu_data_result_sha256=sha(folder/'menu-data.json'),native_menu_result_sha256=sha(folder/'menu-runtime.json'),
            source_menu_proof_sha256=sha(folder/'source-inputs/menu-source.json'),
            same_fresh_capture_UI_pixel_draw_Freeze_heap_boot_required_and_executed=True)
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n');(folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
