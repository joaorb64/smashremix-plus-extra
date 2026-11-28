"""Matched69 production branch of the existing scoped Rodman public builder.

All34 old cases and six real new captured methods, full19 Files, native98
allocation and boot must finish before a qualified receipt/latest is written.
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
from scripts.rodman import tilt_contract as C
from scripts.rodman import tilt_pipeline as P
from scripts.rodman import tilt_build_support as B

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Rodman'


def run():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--skip-export',action='store_true')
    p.add_argument('--tilt-backup63',type=Path,required=True);p.add_argument('--tilt-repeat',type=Path);p.add_argument('--tilt-repeat-sha256')
    p.add_argument('--baseline-capture',type=Path,default=ROOT/'artifacts/rodman/builds/20261128-081437-256159')
    args=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing public Rodman wrapper sole lease required')
    proof,_=C.guard(PACKAGE);backup=P.backup63(args.tilt_backup63,proof);B.cases();started=datetime.now(timezone.utc)
    if args.skip_export:
        if args.tilt_repeat is None or args.tilt_repeat_sha256 is None:raise ValueError('SkipExport matched69 requires actual installed-canonical repeat and explicit hash')
        repeat,repeat_sha=args.tilt_repeat.resolve(),args.tilt_repeat_sha256
    else:
        if args.tilt_repeat is not None or args.tilt_repeat_sha256 is not None:raise ValueError('Routine matched69 builds produce a new actual canonical repeat; omit saved-repeat overrides')
        actual=P.run(SimpleNamespace(create=False,author_signatures=False,kit_study=None,kit_native_proof=None,tilt_install_staged=None,
                    stage_only=True,tilt_backup63=backup,result_output=None,rom=ROOT/'smashremix/roms/original.z64',
                    blender=Path(os.environ.get('BLENDER_EXE','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))))
        repeat=Path(actual['stage_report']);repeat_sha=C.sha(repeat)
    folder=ROOT/'artifacts/rodman/builds'/started.strftime('%Y%m%d-%H%M%S-%f')
    record=B.begin(PACKAGE,folder,repeat,repeat_sha,backup,args.baseline_capture)
    build=dict(record);build.update(character='Rodman',started_utc=started.isoformat(),source_manifest_sha256=C.sha(PACKAGE/'source-manifest.json'),
                                    canonical_inputdelay_sha256=B.CANONICAL,status='matched69_start_frozen_actual40_native19_heap_boot_pending')
    env=dict(os.environ,PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0);steps=[]
    def save():(folder/'build.json').write_bytes(C.encode(build))
    def step(name,command,timeout=900):
        B.assert_frozen(PACKAGE,folder,record);begin=time.monotonic();code=None
        print('Rodman matched69 '+name+' start '+datetime.now(timezone.utc).isoformat(),flush=True)
        try:
            with(folder/(name+'.stdout.log')).open('w')as stdout,(folder/(name+'.stderr.log')).open('w')as stderr:
                child=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=timeout,creationflags=flags);code=child.returncode
        finally:
            steps.append(dict(name=name,argv=command,returncode=code,seconds=time.monotonic()-begin,
                              stdout_sha256=C.sha(folder/(name+'.stdout.log')),stderr_sha256=C.sha(folder/(name+'.stderr.log'))))
            (folder/'tilt-build-steps.json').write_bytes(C.encode(dict(steps=steps)))
        B.assert_frozen(PACKAGE,folder,record)
        if code:raise RuntimeError('Rodman matched69 '+name+' failed; preserve '+str(folder))
        print('Rodman matched69 '+name+' passed '+datetime.now(timezone.utc).isoformat(),flush=True)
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
        if len(ids)!=1 or'Added Character: RODMAN'not in text:raise ValueError('Actual fresh Rodman identity missing/ambiguous')
        rom,symbols=folder/'Rodman-pass-dunk.z64',folder/'symbols.log'
        build.update(fighter_id=ids[0],rom=str(rom.resolve()),rom_sha256=C.sha(rom),symbols=str(symbols.resolve()),symbols_sha256=C.sha(symbols),
                     file_definitions_sha256=C.sha(folder/'File.asm'),status='matched69_compiled_actual40_resource19_heap_boot_pending')
        save()
        step('callbacks',[sys.executable,'tests/test_rodman_signatures.py','--rom',str(rom),'--symbols',str(symbols),'-v'],300)
        step('kit-callbacks',[sys.executable,'tests/test_rodman_kit_runtime.py','--capture',str(folder),'--output-dir',str(folder/'kit-native')],2400)
        step('tilt-callbacks',[sys.executable,'scripts/rodman/tilt_capture_tests.py','--capture',str(folder),'--output',str(folder/'tilt-native')],2400)
        step('tilt-resource-audit',[sys.executable,'scripts/rodman/tilt_compiled.py','--capture',str(folder),'--output',str(folder/'tilt-resource-audit.json')],300)
        step('heap',[sys.executable,'scripts/rodman/verify_animation_heap.py','--rom',str(rom),'--symbols',str(symbols),'--output',str(folder/'animation-heap.json')],600)
        step('boot',[sys.executable,'scripts/blitz/boot_check.py','--rom',str(rom),'--symbols',str(symbols),'--output-dir',str(folder/'boot-profile')],180)
        named=B.reconcile(PACKAGE,folder,record);native=C.read(folder/'tilt-native/native-tilt-capture.json')
        resources=C.read(folder/'tilt-resource-audit.json');heap=C.read(folder/'animation-heap.json');boot=C.read(folder/'boot-profile/boot.json')
        if (not resources['pass_all']or(resources['actual_resource_count'],resources['actual_unique_native_clips'],resources['actual_parameter_bindings'])!=(19,16,18)
                or resources['actual_all69_inputs_RAW']!=record['source69_RAW']or heap['native_fighters_scanned']!=98
                or not heap['all_motion_and_menu_bindings_accounted']or not boot['offline_boot_checks_passed']):
            raise ValueError('Actual full19 Files/16 clips/18 rows/native98 allocation/boot evidence required')
        if C.sha(rom)!=build['rom_sha256']or C.sha(symbols)!=build['symbols_sha256']:raise ValueError('Actual captured ROM/symbols changed during checks')
        B.assert_frozen(PACKAGE,folder,record)
        qualification=dict(schema='rodman-matched69-complete40-offline-qualification-v1',all_gates_passed=True,
            rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],
            actual_unique_cases=40,actual_data_cases=15,actual_native_cases=25,all34_original_ids_preserved=True,
            actual_resources=19,actual_native_clips=16,actual_action_parameter_bindings=18,actual_source_Actions=25,
            all69_RAW=record['source69_RAW'],original63_backup=str(backup),baseline63_capture=record['baseline63_capture'],
            first_matched69_proof_sha256=C.FIRST_MATCHED_PROOF,actual_canonical_repeat_sha256=repeat_sha,
            named_case_reconciliation=named,actual_native6_receipt_sha256=C.sha(folder/'tilt-native/native-tilt-capture.json'),
            actual19_resource_audit_sha256=C.sha(folder/'tilt-resource-audit.json'),actual_native_heap_receipt_sha256=C.sha(folder/'animation-heap.json'),
            native_fighters_scanned=heap['native_fighters_scanned'],motion_heap_bytes=heap['complete_motion_heap_bytes'],menu_heap_bytes=heap['menu_and_motion_heap_bytes'],
            actual_boot_receipt_sha256=C.sha(folder/'boot-profile/boot.json'),crc1=boot['crc1'],crc2=boot['crc2'],offline_boot_checks_passed=True,
            frozen_helpers=record['frozen_helpers'],finished_utc=datetime.now(timezone.utc).isoformat(),live_gameplay_verified=False,
            boundaries=['Actual new captured69 source25/native16/File19 and40 named checks, native98 animation allocation and boot only',
                        'Native DObj/status resource construction, decoded matrix caches, stock-kind0 one-unit hurtbox/controlled collision positions, terrain/AV services are bounded in receipts',
                        'Source/render/CPU/allocation evidence does not establish VI/GPU/manual likeness/gamefeel or whole battle/knockback emulation'])
        receipt=folder/'tilt-qualification.json';receipt.write_bytes(C.encode(qualification))
        build.update(status='matched69_all40_actual19_native98_heap_boot_qualified_offline_gameplay_unverified',all_gates_passed=True,
                     actual_unique_cases=40,data_checks=15,native_checks=25,actual_resources=19,actual_native_clips=16,
                     new_compiled_tilt_qualification_pending=False,qualification=str(receipt.resolve()),qualification_sha256=C.sha(receipt),finished_utc=qualification['finished_utc'])
        save();(folder.parent/'latest-build.json').write_bytes(C.encode(build));print(C.encode(build).decode(),flush=True);return build
    except BaseException:
        build.update(status='matched69_failed_unqualified',all_gates_passed=False,exception=traceback.format_exc(),finished_utc=datetime.now(timezone.utc).isoformat())
        save();(folder/'exception.txt').write_text(build['exception'],encoding='utf-8',newline='\n');raise
