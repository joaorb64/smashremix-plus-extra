"""Matched42 production branch called only by the existing public Cu builder.

All29 original IDs remain. New six actual captured methods,19 Files, complete
native98-fighter allocation and boot must finish before qualification/latest.
The common heavy lease is inherited; no launcher, scheduler or nested wrapper.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
from types import SimpleNamespace
from scripts.cu_chulainn import hurley_contract as C
from scripts.cu_chulainn import hurley_build_support as B
from scripts.cu_chulainn import hurley_pipeline as P

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/CuChulainn'


def run(args):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing public Cu wrapper sole lease required')
    proof,_=C.guard(PACKAGE);backup=P.backup35(args.hurley_backup35,proof)
    B.case_inventory();started=datetime.now(timezone.utc)
    if args.skip_export:
        if args.hurley_repeat is None or args.hurley_repeat_sha256 is None:raise ValueError('SkipExport matched42 requires the actual installed-canonical routine receipt and explicit hash')
        repeat,repeat_sha=Path(args.hurley_repeat).resolve(),args.hurley_repeat_sha256
    else:
        if args.hurley_repeat is not None or args.hurley_repeat_sha256 is not None:raise ValueError('Routine matched42 builds create their own fresh canonical repeat; omit saved-repeat overrides')
        actual=P.run(SimpleNamespace(source=PACKAGE/'cu_chulainn.blend',create_if_missing=False,install_staged=None,stage_only=True,hurley_backup35=backup,result_output=None,rom=ROOT/'smashremix/roms/original.z64',blender=Path(os.environ.get('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')),timeout=600))
        repeat=Path(actual['stage_report']);repeat_sha=C.sha(repeat)
    folder=ROOT/'artifacts/cu_chulainn/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    # begin_snapshot creates the fresh folder and copies every42 input,
    # including scene/PNGs. Do not pre-create it or retain only file suffixes.
    record=B.begin_snapshot(PACKAGE,folder,repeat,repeat_sha,backup)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0)
    env=dict(os.environ,PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
    build=dict(character='CuChulainn',started_utc=started.isoformat(),snapshot_utc=datetime.now(timezone.utc).isoformat(),**record,
        source_manifest_sha256=C.sha(PACKAGE/'source-manifest.json'),package_source_hashes=record['source42_RAW'],
        signature_spear_chariot='implemented_offline_gameplay_unverified',status='reviewed_hurley42_snapshot_checks_pending')
    def save():(folder/'build.json').write_bytes(C.encode(build))
    def step(name,command,timeout=900):
        B.assert_frozen(PACKAGE,folder,record);print('Cu matched42 '+name+' start '+datetime.now(timezone.utc).isoformat(),flush=True)
        with(folder/(name+'.stdout.log')).open('w')as stdout,(folder/(name+'.stderr.log')).open('w')as stderr:
            # Retain the exact owned root handle until timeout cleanup/reap.
            # Windows venv launchers may have a separate real Python child.
            child=subprocess.Popen(command,cwd=ROOT,stdout=stdout,stderr=stderr,env=env,creationflags=flags)
            try:
                child.wait(timeout=timeout)
            except subprocess.TimeoutExpired as timeout_error:
                cleanup=dict(schema='cu-owned-phase-timeout-cleanup-v1',phase=name,owned_root_pid=child.pid,
                    command=[str(x)for x in command],phase_timeout_seconds=timeout,
                    original_timeout_exception=traceback.format_exc(),started_utc=datetime.now(timezone.utc).isoformat(),
                    taskkill_returncode=None,owned_root_returncode=None,tree_kill_command_succeeded=False,
                    further_heavy_work_requires_coordinator_owned_descendant_review=True)
                try:
                    with(folder/(name+'.timeout-cleanup.stdout.log')).open('w')as kill_stdout,(folder/(name+'.timeout-cleanup.stderr.log')).open('w')as kill_stderr:
                        cleanup['owned_root_poll_before_cleanup']=child.poll()
                        # Only TimeoutExpired reaches this branch. The retained
                        # Popen handle and immediate poll protect this PID's
                        # identity; no name/global/other-job termination is used.
                        if child.poll()is None:
                            if os.name!='nt':raise RuntimeError('Owned-tree timeout cleanup requires the declared Windows taskkill path')
                            cleanup['taskkill_argv']=['taskkill.exe','/PID',str(child.pid),'/T','/F']
                            killed=subprocess.run(cleanup['taskkill_argv'],cwd=ROOT,stdout=kill_stdout,stderr=kill_stderr,
                                env=env,creationflags=flags,timeout=30)
                            cleanup['taskkill_returncode']=killed.returncode
                            cleanup['tree_kill_command_succeeded']=killed.returncode==0
                        else:
                            cleanup['tree_kill_skipped_owned_root_already_exited']=True
                except BaseException:
                    cleanup['cleanup_exception']=traceback.format_exc()
                    timeout_error.add_note('Owned phase tree cleanup failed or was unsupported; preserve cleanup logs and verify only this owned tree before further heavy work')
                try:
                    cleanup['owned_root_returncode']=child.wait(timeout=15)
                except BaseException:
                    cleanup['bounded_owned_root_wait_exception']=traceback.format_exc()
                    timeout_error.add_note('Owned phase root was not reaped by the bounded cleanup wait; coordinator review is required')
                cleanup['owned_root_closed_after_bounded_wait']=child.poll()is not None
                cleanup['finished_utc']=datetime.now(timezone.utc).isoformat()
                try:
                    (folder/(name+'.timeout-cleanup.json')).write_bytes(C.encode(cleanup))
                except BaseException:
                    timeout_error.add_note('Could not save owned cleanup JSON: '+traceback.format_exc())
                # A timeout always remains a failed phase, even after cleanup.
                raise
        B.assert_frozen(PACKAGE,folder,record)
        if child.returncode:raise RuntimeError('Cu matched42 '+name+' failed; preserve '+str(folder))
        print('Cu matched42 '+name+' passed '+datetime.now(timezone.utc).isoformat(),flush=True)
    save()
    try:
        step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_cu_chulainn*.py','-v'])
        step('append',[sys.executable,'character_appender.py','--single_character','CuChulainn'])
        assembling=datetime.now(timezone.utc);step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])
        for path,name in((ROOT/'ssb64asm_extra.z64','CuChulainn-signatures.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log')):
            if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<assembling:raise ValueError('Actual fresh Cu output missing/stale: '+str(path))
            shutil.copyfile(path,folder/name)
        shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/CuChulainn',folder/'package')
        text=(folder/'output.log').read_text(errors='replace');matches=re.findall(r'^CUCHULAINN ID:\s*(0x[0-9A-Fa-f]+)',text,re.M)
        if len(matches)!=1 or'Added Character: CUCHULAINN'not in text:raise ValueError('Actual compiled own Cu identity is missing/ambiguous')
        rom=folder/'CuChulainn-signatures.z64';symbols=folder/'symbols.log'
        build.update(fighter_id=matches[0],rom=str(rom.resolve()),rom_sha256=C.sha(rom),symbols=str(symbols.resolve()),symbols_sha256=C.sha(symbols),file_definitions_sha256=C.sha(folder/'File.asm'),status='actual_hurley42_compile_complete_native35_resource_heap_boot_pending')
        save()
        # The original captured CLI runs14 native +three duplicate data cases.
        # It is retained byte-for-byte and is reconciled by named IDs.
        step('callbacks',[sys.executable,'tests/test_cu_chulainn_signatures.py','--rom',str(rom),'--symbols',str(symbols),'-v'],300)
        step('hurley-callbacks',[sys.executable,'scripts/cu_chulainn/hurley_capture_tests.py','--capture',str(folder),'--baseline',str(Path(args.baseline_capture).resolve()),'--output',str(folder/'hurley-native')],3600)
        step('animation-heap',[sys.executable,'scripts/cu_chulainn/verify_hurley_animation_heap.py','--rom',str(rom),'--symbols',str(symbols),'--output',str(folder/'animation-heap.json')],600)
        step('boot',[sys.executable,'scripts/cu_chulainn/check_build.py','--capture',str(folder)],180)
        reconciled=B.reconcile_complete_capture(PACKAGE,folder,record);native=C.read(folder/'hurley-native/native-hurley-capture.json');heap=C.read(folder/'animation-heap.json');boot=C.read(folder/'verify.json')
        if C.sha(rom)!=build['rom_sha256']or C.sha(symbols)!=build['symbols_sha256']:raise ValueError('Captured ROM/symbols changed after actual native checks')
        B.assert_frozen(PACKAGE,folder,record)
        reconciled.update(qualification_receipt_still_required=False,qualified_by_this_actual_complete_receipt=True)
        qualification=dict(schema='cu-reviewed-hurley42-complete35-offline-qualification-v1',all_gates_passed=True,rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
            actual_unique_cases=35,actual_data_cases=15,actual_native_cases=20,all29_original_case_ids_preserved=True,actual_resources=19,actual_animation_bindings=16,actual_source_Actions=27,
            raw_captured_inputs=record['source42_RAW'],baseline35_backup=str(backup),canonical_source_repeat_sha256=repeat_sha,first_matched42_proof_sha256=C.FIRST_MATCHED_PROOF,
            production_context_v7=record['production_context_v7'],actual_native_context_v7=native['native_context_v7'],
            named_case_reconciliation=reconciled,actual_six_native_receipt_sha256=C.sha(folder/'hurley-native/native-hurley-capture.json'),actual19_resource_rows=native['rows']['test_01_actual19_Files_source27_and_native12_constructor_bodies']['actual19_resources'],
            actual_native_heap_receipt_sha256=C.sha(folder/'animation-heap.json'),native_fighters_scanned=heap['native_fighters_scanned'],motion_heap_bytes=heap['complete_motion_heap_bytes'],menu_heap_bytes=heap['menu_and_motion_heap_bytes'],
            actual_boot_receipt_sha256=C.sha(folder/'verify.json'),offline_boot_checks_passed=boot['offline_boot_checks_passed'],crc1=boot['crc1'],crc2=boot['crc2'],
            all_start_frozen_helpers_SHA256=record['frozen_helpers'],finished_utc=datetime.now(timezone.utc).isoformat(),GPU_or_live_gameplay_verified=False,
            boundaries=['Focused actual captured source27/native16/File19/old14+new6 native35 checks and native98-fighter heap/boot only','DObj/status resources, cache/world inputs and AV services remain explicitly bounded in native receipts','Native startup uses exact Main part0, original native RNG and original ovl0 Sin/Cos lookup; script5B/descriptor8012DF4C AV allocators explicitly have zero capacity; particle rendering remains separate','Source/render review, compiled CPU proofs and allocation/boot do not establish VI/GPU/manual gameplay or whole battle emulation'])
        receipt=folder/'hurley-qualification.json';receipt.write_bytes(C.encode(qualification))
        build.update(status='hurley42_all35_resource19_native_heap_boot_qualified_offline_gameplay_unverified',all_gates_passed=True,actual_unique_cases=35,data_checks=15,native_checks=20,expected_resources=19,actual_animation_bindings=16,
            finished_utc=qualification['finished_utc'],qualification=str(receipt.resolve()),qualification_sha256=C.sha(receipt),new_compiled_hurley_qualification_pending=False)
        save();(folder.parent/'latest-build.json').write_bytes(C.encode(build));print(C.encode(build).decode(),flush=True);return build
    except BaseException:
        build.update(status='hurley42_failed_unqualified',all_gates_passed=False,exception=traceback.format_exc(),finished_utc=datetime.now(timezone.utc).isoformat());save();(folder/'exception.txt').write_text(build['exception'],encoding='utf-8',newline='\n');raise
