"""Seal an actual immutable51/31 public capture only with observed wrapper0.

Receipt-only: executes no source export/test/native/build and reuses no old
rows. Missing/incomplete source/native/resources/heap/boot/logs fail closed.
"""
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import punch_contract_v2 as C
from scripts.zangief.punch_public_contract_v2 import require,INPUT_DELAY
from scripts.unittest_success_log import parse_text
from scripts.zangief.punch_build_v2 import case_sets


def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--wrapper-result',type=Path,required=True);p.add_argument('--wrapper-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();capture=a.capture.resolve()
    require(not a.output.exists(),'Preserve every qualification attempt')
    build=C.read(capture/'build.json');require(build['state']=='ACTUAL31_NATIVE_RESOURCES_HEAP_BOOT_COMPLETE_WRAPPER_EXIT_UNOBSERVED','Every actual public phase must complete first')
    require(build['declared_cases']==case_sets(),'Original26/new5 exact declared identities changed')
    require(C.sha(a.wrapper_result)==a.wrapper_sha256,'Actual reviewed native public-wrapper observation required');wrapper=C.read(a.wrapper_result)
    require(type(wrapper['exit_code'])is int and wrapper['exit_code']==0 and Path(wrapper['capture']).resolve()==capture,'Actual observed wrapper0 must name this exact capture')
    proof,raw=C.guard(capture/'source-inputs');require(raw==build['source51_RAW']and len(raw)==51,'Complete captured51 source including images/support required')
    require(C.inventory(ROOT/'extra_characters/Zangief')==raw,'Current canonical51 differs from this candidate')
    require((C.sha(build['rom']),C.sha(build['symbols']),C.sha(capture/'File.asm'))==(build['rom_sha256'],build['symbols_sha256'],build['file_definitions_sha256']),'Exact captured ROM/symbols/File metadata required')
    for name,h in build['helpers_RAW'].items():require(C.sha(capture/'helpers'/name)==h and C.sha(ROOT/name)==h,'Executed/current frozen helper changed: '+name)
    actual=[]
    for phase,row in build['phase_results'].items():
        require(row['exit_code']==0,'An original public phase failed')
        for stream in('stdout','stderr'):require(C.sha(capture/(phase+'.'+stream+'.log'))==row[stream+'_sha256'],'Raw public phase log changed')
        if phase in build['declared_cases']:
            expected=build['declared_cases'][phase];parsed=parse_text((capture/(phase+'.stderr.log')).read_text(encoding='utf-8-sig'),len(expected),expected);require(parsed['case_ids']==row['ordered_case_ids']and parsed['full_ids']==row['ordered_full_ids'],'Actual ordered full case rows differ');actual+=parsed['case_ids']
    require(len(actual)==len(set(actual))==31 and set(actual)==set(build['executed_case_ids']),'All31 distinct actual public checks, no skipped/missing/duplicate cases')
    native=C.read(capture/'punch-native/native-punch-captured.json');ground=C.read(capture/'ground-kit-native/native-ground-kit.json');heap=C.read(capture/'animation-heap.json');boot=C.read(capture/'verify.json')
    require(native['schema']=='zangief-actual51-current-context-A0C-stale24-captured3-v3'and native['helper_sha256']==C.sha(ROOT/'scripts/zangief/punch_native_checks_v3.py')and native['current_context_short_sha256']==C.E.SHORT and native['current_execution_ready_sha256']==C.E.READY_SHA and native['stock0_one_box_victim_scope']and not native['own11_victim_scope']and native['pass_all']and native['actual_cases']==3 and not native['skipped']and len(native['actual25_resource_rows'])==25 and native['source51_RAW']==raw,'Actual complete25 resource and new3 native checks required')
    require(ground['pass_all']and ground['actual_native_cases']==6 and not ground['skipped'],'All old6 actual ground behaviors required')
    require(heap['pass_all']and heap['native_fighters_scanned']==98 and heap['all_motion_and_menu_bindings_accounted']and heap['source51_RAW']==raw,'Actual full98 native scan/maximum/FTData/malloc and complete source51 required')
    require(boot['matches_build_manifest']and boot['rom_sha256'].lower()==build['rom_sha256'].lower()and int(native['actual_fighter_id'],16)==int(heap['fighter_id'],16)==int(build['fighter_id'],16),'Actual boot/CRC/current native fighter identity must agree')
    require(C.sha(ROOT/'src/InputDelay.asm')==C.sha(ROOT/'smashremix/src/InputDelay.asm')==INPUT_DELAY,'Exact canonical InputDelay required')
    result=dict(pass_all=True,schema='zangief-complete51-current-context-A0C-stale24-public31-offline-qualification-v2',actual_capture=str(capture),observed_public_wrapper_exit_code=0,actual_wrapper_receipt_sha256=a.wrapper_sha256,actual_source51_RAW=raw,actual_unique_cases=31,actual_data_cases=9,actual_native_cases=22,all_old26_case_identities_retained=True,actual25_resources=native['actual25_resource_rows'],native_heap_sha256=C.sha(capture/'animation-heap.json'),boot_sha256=C.sha(capture/'verify.json'),ROM_sha256=build['rom_sha256'],fighter_id=build['fighter_id'],live_GPU_or_gameplay_accepted=False)
    a.output.write_bytes(C.encode(result));print(C.encode(result).decode())


if __name__=='__main__':main()
