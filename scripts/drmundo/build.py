"""Export/compile DrMundo signatures; invoke through heavy_resource.py."""
from __future__ import annotations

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


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--skip-export',action='store_true')
    args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run through scripts/heavy_resource.py so shared outputs are serialized')
    if digest(ROOT/'src/InputDelay.asm')!=digest(ROOT/'smashremix/src/InputDelay.asm'):
        raise RuntimeError('InputDelay differs from canonical source')
    prospective_arrival=bool(json.loads((ROOT/'extra_characters/DrMundo/source-manifest.json').read_text(encoding='utf-8')).get('own_original_arrival'))
    arrival_preflight=None
    if prospective_arrival:
        from scripts.drmundo.arrival_public_contract_v2 import preflight
        arrival_preflight=preflight(ROOT/'extra_characters/DrMundo')
    started=datetime.now(timezone.utc)
    folder=ROOT/'artifacts/drmundo/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    def run_phase(command,**kwargs):
        if not prospective_arrival:return subprocess.run(command,**kwargs)
        from scripts.drmundo.arrival_owned_process_v1 import run_owned
        stdout=Path(kwargs['stdout'].name)
        ledger=stdout.with_name(stdout.name.replace('.stdout.log','.process.json'))
        return run_owned(command,ledger=ledger,**kwargs)

    steps=[]
    if not args.skip_export: steps.append(('export',[sys.executable,str(ROOT/'scripts/drmundo_pipeline.py')]))
    steps.extend((('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_drmundo*.py','-v']),
                  ('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','DrMundo']),
                  ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])))
    for name,command in steps:
        if name=='unit':shutil.copytree(ROOT/'extra_characters/DrMundo',folder/'source-inputs')
        timeout=900
        if name=='unit' and json.loads((folder/'source-inputs/source-manifest.json').read_text(encoding='utf-8')).get('own_taunt'):
            # Prior250 took275s; the six253 controls alone measured198s.
            # Nested physical-history guards also run in legacy source tests.
            # Successful discovery still executes every case. On a source
            # failure preserve its first traceback and stop before assembly.
            timeout=1800
            command=[*command,'-f']
            if json.loads((folder/'source-inputs/source-manifest.json').read_text(encoding='utf-8')).get('own_menu_acting'):
                # First261 six controls measured202s; the full old65 source
                # bank also traverses the larger immutable menu history.
                timeout=3600
        with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
            result=run_phase(command,cwd=ROOT,stdout=out,stderr=err,env=env,
                                  timeout=timeout,creationflags=flags)
        if result.returncode: raise RuntimeError(f'{name} failed; see {folder}')
    rom=ROOT/'ssb64asm_extra.z64';log=ROOT/'output.log';symbols=ROOT/'logfile.log'
    for output in (rom,log,symbols):
        if datetime.fromtimestamp(output.stat().st_mtime,timezone.utc)<started:
            raise RuntimeError(f'Build output not fresh: {output}')
    text=log.read_text(errors='replace')
    if re.search(r'NOT ENOUGH ACTION SLOTS|UNSUPPORTED STALING ID|edit_action.*aborted',text,re.I):raise RuntimeError('Invalid action allocation; see '+str(folder))
    match=re.search(r'^DRMUNDO ID: (0x[0-9A-Fa-f]+)',text,re.M)
    if not match or not re.search(r'Added Character:\s*DRMUNDO\b',text):
        raise RuntimeError('Fresh build did not register DrMundo')
    for source,destination in ((rom,'DrMundo-bonesaw-dosage.z64'),(log,'output.log'),(symbols,'symbols.log'),
                               (ROOT/'src/File.asm','File.asm')):
        shutil.copyfile(source,folder/destination)
    shutil.copytree(ROOT/'build/extra_characters/DrMundo',folder/'package')
    frozen_manifest=json.loads((folder/'source-inputs/source-manifest.json').read_text());own_recovery=bool(frozen_manifest.get('own_recovery'));own_attacks=bool(frozen_manifest.get('own_attacks'));own_combat=bool(frozen_manifest.get('own_combat'));own_grabs=bool(frozen_manifest.get('own_grabs'));own_dash=bool(frozen_manifest.get('own_dash'));own_major_motions=bool(frozen_manifest.get('own_major_motions'));own_air_motions=bool(frozen_manifest.get('own_air_motions'))
    own_taunt=bool(frozen_manifest.get('own_taunt'))
    own_source_hud=bool(frozen_manifest.get('own_source_hud'))
    own_menu_acting=bool(frozen_manifest.get('own_menu_acting'))
    own_original_arrival=bool(frozen_manifest.get('own_original_arrival'))
    result=dict(character='DrMundo',fighter_id=match[1],rom=str(folder/'DrMundo-bonesaw-dosage.z64'),
                rom_sha256=digest(rom),symbols=str(folder/'symbols.log'),
                symbols_sha256=digest(symbols),started_utc=started.isoformat(),
                file_definitions_sha256=digest(folder/'File.asm'),
                finished_utc=datetime.now(timezone.utc).isoformat(),
                status='physical_recovery_compiled_callbacks_pending'if own_recovery else'signatures_compiled_callbacks_pending',
                custom_cleaver_implemented=True,custom_regeneration_implemented=True,own_recovery=own_recovery,own_attacks=own_attacks,own_combat=own_combat,own_grabs=own_grabs,own_dash=own_dash,own_major_motions=own_major_motions,own_air_motions=own_air_motions,own_taunt=own_taunt,
                own_source_hud=own_source_hud,own_menu_acting=own_menu_acting,live_gameplay_verified=False,source_manifest_sha256=digest(folder/'source-inputs/source-manifest.json'),
                runtime_sources={p.relative_to(ROOT).as_posix():digest(p)for p in (ROOT/'extra_characters/DrMundo').rglob('*.asm')})
    if own_original_arrival:result.update(own_original_arrival=True,arrival_start_subject=arrival_preflight)
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    with (folder/'callbacks.stdout.log').open('w') as out,(folder/'callbacks.stderr.log').open('w') as err:
        completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_signatures.py'),
            '--rom',result['rom'],'--symbols',result['symbols'],'-v'],cwd=ROOT,stdout=out,stderr=err,
            timeout=180,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Compiled Mundo callback checks failed; see {folder}')
    if own_recovery:
        with (folder/'recovery-callbacks.stdout.log').open('w')as out,(folder/'recovery-callbacks.stderr.log').open('w')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_recovery_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured Mundo recovery checks failed; see '+str(folder))
    result['compiled_callback_checks']='passed'
    if own_attacks:
        with (folder/'attacks-callbacks.stdout.log').open('w')as out,(folder/'attacks-callbacks.stderr.log').open('w')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_attacks_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured Mundo A checks failed; see '+str(folder))
        result['first_A_group_compiled_checks']='passed'
    if own_combat:
        with (folder/'combat-callbacks.stdout.log').open('w')as out,(folder/'combat-callbacks.stderr.log').open('w')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_combat_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured Mundo combat checks failed; see '+str(folder))
        result['combat_group_compiled_checks']='passed'
    if own_grabs:
        with (folder/'grabs-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'grabs-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_grabs_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured classic free-left-palm grab checks failed; see '+str(folder))
        result['grab_group_compiled_checks']='passed'
    if own_dash:
        with (folder/'dash-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'dash-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_dash_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured classic physical C0 dash checks failed; see '+str(folder))
        result['dash_compiled_checks']='passed'
    if own_major_motions:
        with(folder/'motion-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'motion-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_motions_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/'motions-runtime.json'),'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=300,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured classic seven-motion native checks failed; see '+str(folder))
        result['major_ground_motion_compiled_checks']='passed'
    if own_air_motions:
        with(folder/'air-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'air-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_air_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/'air-runtime.json'),'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=1200,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured classic ten-air-motion native checks failed; see '+str(folder))
        result['major_air_motion_compiled_checks']='passed'
    if own_taunt:
        with(folder/'taunt-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'taunt-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_taunt_runtime.py'),'--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/'taunt-runtime.json'),'-v'],
                cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=flags)
        if completed.returncode:raise RuntimeError('Captured classic quiet taunt native checks failed; see '+str(folder))
        taunt_native=json.loads((folder/'taunt-runtime.json').read_text(encoding='utf-8'))
        if not taunt_native['pass_all']or taunt_native['checks']!=6 or taunt_native['skips']or len(set(taunt_native['case_ids']))!=6:raise ValueError('Six actual named quiet-taunt cases required')
        result['quiet_taunt_compiled_checks']='passed';result['quiet_taunt_actual_case_ids']=taunt_native['case_ids']
    if own_menu_acting:
        with(folder/'menus-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'menus-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_menus_runtime.py'),'--capture',str(folder),'--output',str(folder/'menus-runtime.json')],cwd=ROOT,stdout=out,stderr=err,timeout=1200,creationflags=flags)
        if completed.returncode:raise RuntimeError('Actual compiled menu File/player/NULL checks failed; see '+str(folder))
        menus=json.loads((folder/'menus-runtime.json').read_text(encoding='utf-8'))
        if not menus['pass_all']or menus['checks']!=3 or menus['skips']or len(set(menus['successful_ids']))!=3 or menus['prototype_only']or menus['private_prospective_stream_fallback']:raise ValueError('Exactly three actual captured menu methods/no skips/private stream required')
        result.update(original_menu_acting_compiled_checks='passed',original_menu_proof=str(folder/'menus-runtime.json'))
    if own_original_arrival:
        with(folder/'arrival-callbacks.stdout.log').open('w',encoding='utf-8')as out,(folder/'arrival-callbacks.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'tests/test_drmundo_arrival_runtime.py'),'--capture',str(folder),'--output',str(folder/'arrival-runtime.json'),'-v'],cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=flags)
        if completed.returncode:raise RuntimeError('Actual compiled source61 arrival failed; preserve '+str(folder))
        arrival=json.loads((folder/'arrival-runtime.json').read_text(encoding='utf-8'))
        if not arrival['pass_all'] or (arrival['checks'],arrival['body_rows'],arrival['terminal_rows'],arrival['ordinary_updates'],arrival['actual_natural_Wait_calls'],arrival['role_observations'])!=(2,242,4,240,2,6150) or arrival['skips'] or len(arrival['successful_ids'])!=2 or not arrival['captured269_inputs_unchanged']:
            raise ValueError('Actual two compiled entry cases/full242+4/owner controls required')
        result.update(original_arrival_compiled_checks='passed',original_arrival_proof=str(folder/'arrival-runtime.json'))
    if (ROOT/'extra_characters/DrMundo/classic-integration.json').exists():
        result['status']='classic_runtime_and_animation_heap_pending'
        # Helpers verify this exact captured identity before reading resources.
        # Preserve a truthful pending artifact if either later gate fails.
        (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
        for name,helper in (('classic-runtime','verify_classic_runtime.py'),('animation-heap','verify_animation_heap.py')):
            with (folder/f'{name}.stdout.log').open('w') as out,(folder/f'{name}.stderr.log').open('w') as err:
                completed=run_phase([sys.executable,str(ROOT/'scripts/drmundo'/helper),
                    '--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/f'{name}.json')],
                    cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
            if completed.returncode:raise RuntimeError(f'Captured classic {name} checks failed; see {folder}')
        result.update(complete_classic_route_and_constructor_checks='passed',actual_native_animation_heap_checks='passed',
            classic_runtime_proof=str(folder/'classic-runtime.json'),animation_heap_proof=str(folder/'animation-heap.json'))
    if own_source_hud:
        with (folder/'source-hud.stdout.log').open('w',encoding='utf-8') as out,(folder/'source-hud.stderr.log').open('w',encoding='utf-8') as err:
            completed=run_phase([sys.executable,str(ROOT/'scripts/drmundo/verify_hud_runtime.py'),'--capture',str(folder),'--output-dir',str(folder/'source-hud-native')],cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Actual compiled source HUD checks failed; preserve all prior gates in '+str(folder))
        hud=__import__('json').loads((folder/'source-hud-native/hud-draw-probe.json').read_text(encoding='utf-8'))
        if not hud['pass_all'] or not hud['actual_compiled_File_resource_verified'] or hud['prototype_only'] or len(hud['rows'])!=6:raise ValueError('Actual fresh compiled source HUD and six native draw/hide/NULL controls required')
        result.update(source_hud_compiled_checks='passed',source_hud_proof=str(folder/'source-hud-native/hud-draw-probe.json'))
    if own_original_arrival:
        with(folder/'boot.stdout.log').open('w',encoding='utf-8')as out,(folder/'boot.stderr.log').open('w',encoding='utf-8')as err:
            completed=run_phase([sys.executable,str(ROOT/'scripts/drmundo/arrival_boot_check_v1.py'),'--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/'boot-verification.json')],cwd=ROOT,stdout=out,stderr=err,timeout=180,creationflags=flags)
        if completed.returncode:raise RuntimeError('Actual boot audit failed; preserve '+str(folder))
        boot=json.loads((folder/'boot-verification.json').read_text(encoding='utf-8'))
    else:
        from scripts.blitz.boot_check import audit
        boot=audit(Path(result['rom']),Path(result['symbols']));(folder/'boot-verification.json').write_text(json.dumps(boot,indent=2)+'\n')
    result['status']='classic_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified'if own_recovery else'signatures_build_and_compiled_callbacks_passed_gameplay_unverified'
    if own_attacks:result['status']='classic_recovery_and_A_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_combat:result['status']='classic_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_grabs:result['status']='classic_grabs_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_dash:result['status']='classic_dash_grabs_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_major_motions:result['status']='classic_major_ground_motions_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_air_motions:result['status']='classic_ground_air_motions_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_taunt:result['status']='classic_quiet_taunt_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_source_hud:result['status']='classic_source_hud_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'
    if own_menu_acting:result['status']='classic_original_menus_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'
    result['compiled_callback_checks']='passed'
    result['finished_utc']=datetime.now(timezone.utc).isoformat()
    result['tests_sha256']={p.relative_to(ROOT).as_posix():digest(p)for p in (ROOT/'tests').glob('test_drmundo*.py')}
    (folder/'build.json').write_text(json.dumps(result,indent=2)+'\n')
    if not own_original_arrival:(folder.parent/'latest-build.json').write_text(json.dumps(result,indent=2)+'\n')
    # The new269 capture is published only by a separate root review after
    # actual parent exit0/closed owned tree; this child cannot observe its own exit.
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__': main()
