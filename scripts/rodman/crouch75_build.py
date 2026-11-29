"""Complete75 public branch: original34 plus nine actual captured native cases.

This successor is inert until the actual source/full-native/install/repeat pins
are adopted. It inherits the public sole lease and never installs a package.
"""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
from scripts.rodman import crouch75_contract as C
from scripts.rodman import crouch75_pipeline as P
from scripts.rodman import crouch75_build_support as B

ROOT=C.ROOT
PACKAGE=C.PACKAGE


def run():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--skip-export',action='store_true')
    p.add_argument('--crouch-backup63',type=Path,required=True)
    p.add_argument('--crouch-repeat',type=Path);p.add_argument('--crouch-repeat-sha256')
    p.add_argument('--baseline-capture',type=Path,default=ROOT/'artifacts/rodman/builds/20261128-081437-256159')
    args=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing public Rodman wrapper sole lease required')
    proof,_=C.guard(PACKAGE);backup=P.backup63(args.crouch_backup63,proof);B.cases();started=datetime.now(timezone.utc)
    if args.skip_export:
        if args.crouch_repeat is None or args.crouch_repeat_sha256 is None:
            raise ValueError('SkipExport complete75 requires actual installed-canonical repeat and explicit SHA')
        repeat,repeat_sha=args.crouch_repeat.resolve(),args.crouch_repeat_sha256
    else:
        if args.crouch_repeat is not None or args.crouch_repeat_sha256 is not None:
            raise ValueError('Default complete75 creates its own fresh canonical repeat; omit saved-repeat overrides')
        actual=P.run(SimpleNamespace(create=False,author_signatures=False,kit_study=None,kit_native_proof=None,
            tilt_install_staged=None,crouch_backup63=backup,
            rom=ROOT/'smashremix/roms/original.z64',
            blender=Path(os.environ.get('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))))
        repeat=Path(actual['stage_report']);repeat_sha=C.sha(repeat)
    folder=ROOT/'artifacts/rodman/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    # begin creates the fresh capture and snapshots every75 physical inputs.
    record=B.begin(PACKAGE,folder,repeat,repeat_sha,backup,args.baseline_capture)
    build=dict(record);build.update(character='Rodman',started_utc=started.isoformat(),
        source_manifest_sha256=C.sha(PACKAGE/'source-manifest.json'),canonical_inputdelay_sha256=B.CANONICAL,
        status='complete75_start_frozen_actual43_resource23_heap_boot_pending')
    env=dict(os.environ,PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0);steps=[]
    def save():(folder/'build.json').write_bytes(C.encode(build))
    def step(name,command,timeout=900):
        B.assert_frozen(PACKAGE,folder,record);begin=time.monotonic();code=None
        print('Rodman complete75 '+name+' start '+datetime.now(timezone.utc).isoformat(),flush=True)
        timeout_error=None
        try:
            with(folder/(name+'.stdout.log')).open('w')as stdout,(folder/(name+'.stderr.log')).open('w')as stderr:
                # Retain the exact root handle: a Windows venv launcher can
                # own a separate Python child. Cleanup never targets a name.
                child=subprocess.Popen(command,cwd=ROOT,stdout=stdout,stderr=stderr,env=env,creationflags=flags)
                try:
                    child.wait(timeout=timeout);code=child.returncode
                except subprocess.TimeoutExpired as error:
                    timeout_error=error
                    cleanup=dict(schema='rodman-owned-phase-timeout-cleanup-v1',phase=name,owned_root_pid=child.pid,
                        command=[str(x)for x in command],phase_timeout_seconds=timeout,
                        original_timeout_exception=traceback.format_exc(),started_utc=datetime.now(timezone.utc).isoformat(),
                        taskkill_returncode=None,owned_root_returncode=None,tree_kill_command_succeeded=False,
                        further_heavy_work_requires_coordinator_owned_descendant_review=True)
                    try:
                        with(folder/(name+'.timeout-cleanup.stdout.log')).open('w')as kill_stdout,(folder/(name+'.timeout-cleanup.stderr.log')).open('w')as kill_stderr:
                            cleanup['owned_root_poll_before_cleanup']=child.poll()
                            if child.poll()is None:
                                if os.name!='nt':raise RuntimeError('Declared owned-tree cleanup requires Windows taskkill')
                                cleanup['taskkill_argv']=['taskkill.exe','/PID',str(child.pid),'/T','/F']
                                killed=subprocess.run(cleanup['taskkill_argv'],cwd=ROOT,stdout=kill_stdout,stderr=kill_stderr,
                                    env=env,creationflags=flags,timeout=30)
                                cleanup['taskkill_returncode']=killed.returncode
                                cleanup['tree_kill_command_succeeded']=killed.returncode==0
                            else:cleanup['tree_kill_skipped_owned_root_already_exited']=True
                    except BaseException:
                        cleanup['cleanup_exception']=traceback.format_exc()
                        error.add_note('Owned phase tree cleanup failed; preserve logs and review only this owned tree')
                    try:cleanup['owned_root_returncode']=child.wait(timeout=15)
                    except BaseException:
                        cleanup['bounded_owned_root_wait_exception']=traceback.format_exc()
                        error.add_note('Owned phase root not reaped within bounded cleanup wait; coordinator review required')
                    cleanup['owned_root_closed_after_bounded_wait']=child.poll()is not None
                    cleanup['finished_utc']=datetime.now(timezone.utc).isoformat()
                    try:(folder/(name+'.timeout-cleanup.json')).write_bytes(C.encode(cleanup))
                    except BaseException:error.add_note('Could not save cleanup JSON: '+traceback.format_exc())
                    # A timeout remains failure even when its owned tree closes.
                    raise
        finally:
            try:
                steps.append(dict(name=name,argv=[str(x)for x in command],returncode=code,seconds=time.monotonic()-begin,
                    stdout_sha256=C.sha(folder/(name+'.stdout.log')),stderr_sha256=C.sha(folder/(name+'.stderr.log'))))
                (folder/'crouch75-build-steps.json').write_bytes(C.encode(dict(steps=steps)))
            except BaseException:
                if timeout_error is None:raise
                timeout_error.add_note('Could not save phase ledger: '+traceback.format_exc())
        B.assert_frozen(PACKAGE,folder,record)
        if code:raise ValueError('Rodman complete75 '+name+' failed; preserve '+str(folder))
        print('Rodman complete75 '+name+' passed '+datetime.now(timezone.utc).isoformat(),flush=True)
    save()
    try:
        step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_rodman*.py','-v'])
        step('append',[sys.executable,'character_appender.py','--single_character','Rodman'])
        assembling=datetime.now(timezone.utc);step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])
        for source,name in((ROOT/'ssb64asm_extra.z64','Rodman-pass-dunk.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log')):
            if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<assembling:raise ValueError('Actual fresh scoped output missing/stale: '+str(source))
            shutil.copyfile(source,folder/name)
        shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/Rodman',folder/'package')
        text=(folder/'output.log').read_text();ids=re.findall(r'^RODMAN ID:\s*(0x[0-9A-Fa-f]+)',text,re.M)
        if len(ids)!=1 or'Added Character: RODMAN'not in text:raise ValueError('Actual fresh own fighter identity missing/ambiguous')
        rom,symbols=folder/'Rodman-pass-dunk.z64',folder/'symbols.log'
        build.update(fighter_id=ids[0],rom=str(rom.resolve()),rom_sha256=C.sha(rom),symbols=str(symbols.resolve()),symbols_sha256=C.sha(symbols),
            file_definitions_sha256=C.sha(folder/'File.asm'),status='complete75_compiled_actual43_resource23_heap_boot_pending')
        save()
        step('callbacks',[sys.executable,'tests/test_rodman_signatures.py','--rom',str(rom),'--symbols',str(symbols),'-v'],300)
        step('kit-callbacks',[sys.executable,'tests/test_rodman_kit_runtime.py','--capture',str(folder),'--output-dir',str(folder/'kit-native')],2400)
        # Same-capture smoke is compulsory; no stop/resume or skip fallback.
        step('crouch75-smoke',[sys.executable,'scripts/rodman/crouch75_smoke_v2.py','--capture',str(folder),'--output',str(folder/'crouch75-smoke')],1800)
        smoke=folder/'crouch75-smoke/native-crouch75-smoke.json'
        step('crouch75-callbacks',[sys.executable,'scripts/rodman/crouch75_tests_v2.py','--capture',str(folder),
            '--output',str(folder/'crouch75-native'),'--smoke-proof',str(smoke),'--smoke-sha256',C.sha(smoke)],7200)
        step('crouch75-resource-audit',[sys.executable,'scripts/rodman/crouch75_compiled.py','--capture',str(folder),'--output',str(folder/'crouch75-resource-audit.json')],300)
        step('heap',[sys.executable,'scripts/rodman/crouch75_heap.py','--capture',str(folder),'--output',str(folder/'animation-heap.json')],600)
        step('boot',[sys.executable,'scripts/blitz/boot_check.py','--rom',str(rom),'--symbols',str(symbols),'--output-dir',str(folder/'boot-profile')],180)
        named=B.reconcile(PACKAGE,folder,record);resources=C.read(folder/'crouch75-resource-audit.json')
        heap=C.read(folder/'animation-heap.json');boot=C.read(folder/'boot-profile/boot.json')
        if (not resources['pass_all']or(resources['actual_resource_count'],resources['actual_unique_native_clips'],resources['actual_parameter_bindings'])!=(23,20,22)
                or resources['actual_all75_inputs_RAW']!=record['source75_RAW']or heap['native_fighters_scanned']!=98
                or not heap['all20_owned_animation_Files_scanned']or not heap['all23_resources_verified']
                or not heap['all_motion_and_menu_bindings_accounted']or not boot['offline_boot_checks_passed']):
            raise ValueError('Actual full23 Files/20clips/22rows/native98 allocation and boot required')
        if C.sha(rom)!=build['rom_sha256']or C.sha(symbols)!=build['symbols_sha256']:raise ValueError('Captured ROM/symbols changed')
        B.assert_frozen(PACKAGE,folder,record)
        qualification=dict(schema='rodman-complete75-actual43-offline-qualification-v1',all_gates_passed=True,
            rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
            actual_unique_cases=43,actual_data_cases=15,actual_native_cases=28,all34_original_ids_preserved=True,
            actual_resources=23,actual_native_clips=20,actual_action_parameter_bindings=22,actual_source_Actions=29,
            all75_RAW=record['source75_RAW'],original63_backup=str(backup),baseline63_capture=record['baseline63_capture'],
            first_matched75_proof_sha256=C.S.FIRST_MATCHED_PROOF,production_authority_sha256=record['production_prerequisites_sha256'],
            actual_canonical_repeat_sha256=repeat_sha,named_case_reconciliation=named,
            actual_native9_receipt_sha256=C.sha(folder/'crouch75-native/native-crouch75-capture.json'),
            actual_same_capture_smoke_sha256=C.sha(smoke),actual23_resource_audit_sha256=C.sha(folder/'crouch75-resource-audit.json'),
            actual_native_heap_receipt_sha256=C.sha(folder/'animation-heap.json'),native_fighters_scanned=heap['native_fighters_scanned'],
            motion_heap_bytes=heap['complete_motion_heap_bytes'],menu_heap_bytes=heap['menu_and_motion_heap_bytes'],
            actual_boot_receipt_sha256=C.sha(folder/'boot-profile/boot.json'),crc1=boot['crc1'],crc2=boot['crc2'],offline_boot_checks_passed=True,
            frozen_helpers=record['frozen_helpers'],finished_utc=datetime.now(timezone.utc).isoformat(),live_gameplay_verified=False,
            boundaries=['Actual75/source29/native20/File23 plus43 named checks, native98 animation allocation and offline boot only.',
                'Status resource/DObj construction, decoded caches, controlled collision positions, terrain and AV services remain explicit.',
                'Old19 native checks retain their historical fixture boundaries; new9 use the typed24 stale environment and actual A0C pending C9 invoker.',
                'No VI/GPU/manual likeness/gamefeel, full battle or knockback acceptance. Observed public parent exit is separate coordinator evidence.'])
        receipt=folder/'crouch75-qualification.json';receipt.write_bytes(C.encode(qualification))
        build.update(status='complete75_all43_actual23_native98_heap_boot_qualified_offline_gameplay_unverified',all_gates_passed=True,
            actual_unique_cases=43,data_checks=15,native_checks=28,actual_resources=23,actual_native_clips=20,
            new_compiled_crouch75_qualification_pending=False,qualification=str(receipt.resolve()),qualification_sha256=C.sha(receipt),finished_utc=qualification['finished_utc'])
        save();(folder.parent/'latest-build.json').write_bytes(C.encode(build));print(C.encode(build).decode(),flush=True);return build
    except BaseException:
        build.update(status='complete75_failed_unqualified',all_gates_passed=False,exception=traceback.format_exc(),finished_utc=datetime.now(timezone.utc).isoformat())
        save();(folder/'exception.txt').write_text(build['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':run()
