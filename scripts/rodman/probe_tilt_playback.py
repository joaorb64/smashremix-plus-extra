"""Actual native angle/input/constructor/full-player/parser/finite joins.

Prospective source-resource service only. No new compiled File19, collision,
victim damage, heap, GPU or live acceptance is inferred from this partial gate.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.rodman import tilt_contract as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.tilt_native_player import TiltPlayback,NEW_ACTIONS,STICKS
from scripts.rodman.kit_native_fixture import O,FP,body_pose,dispatch_callbacks,fault_context
from scripts.blitz_humanoid.animation import unpack_pose


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('capture','export','reference','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-export-sha256',required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,constructors=[],input_rows=[],body_rows=[],end_rows=[],
                complete_native_gate=False,physical_victim_contact_complete=False)
    cpu=None;active=None
    def save():(out/'native-tilt-playback.json').write_bytes(C.encode(result))
    try:
        exported=a.export.resolve();receipt=C.read(exported/'tilt-export.json');proof=C.read(exported/'tilt-proof-base.json')
        C.validate_base(proof)
        if (C.sha(exported/'tilt-export.json')!=a.source_export_sha256 or not receipt['pass_all']
                or(receipt['source_Actions'],receipt['native_clips'])!=(25,16) or receipt['source_sha256']!=C.SOURCE
                or any(C.sha(exported/n)!=r['sha256']for n,r in receipt['files'].items())):
            raise ValueError('Actual completed same-source25/model/ball/native16 export required')
        before=C.inventory(ROOT/'extra_characters/Rodman')
        if before!=proof['predecessor63_RAW']:raise ValueError('Canonical63 must remain exact/uninstalled')
        x=TiltPlayback(a.capture.resolve(),exported,proof,a.reference.resolve(),out)
        for facing in(-1,1):
            for expected,stick_x,stick_y in STICKS:
                slot=NEW_ACTIONS[expected];row=TILTS[slot]
                active=dict(group='actual_constructor',action=expected,slot=slot,facing=facing)
                cpu=x.fixture(facing=facing);cpu.write(FP+0x1C2,stick_x&255,1);cpu.write(FP+0x1C3,stick_y&255,1)
                cpu.run(0x8014FA50 if expected==0xC7 else 0x8014F760,a0=O,limit=240000)
                error=max(abs(v-w)for i,values in enumerate(body_pose(cpu))for v,w in zip(values,unpack_pose(x.tracks[slot][i].sample(1))))
                if ([r['action']for r in cpu.status_requests]!=[expected] or cpu.current['action']!=expected
                        or cpu.float_at(O+0x78)!=1. or cpu.read(FP+0x198)!=0 or error>1e-4):
                    raise ValueError('Actual native angle constructor/ordinary0/body extra tick1 differs')
                result['constructors'].append(dict(**active,statuses=cpu.status_requests,actual25_TRS_error=error,actual_clock=1.))
                for control,tap,held in(('fresh_A',0x8000,0),('held_A_only',0,0x8000),('wrong_tap',0x4000,0),('none',0,0)):
                    active=dict(group='actual_native_tilt_input',action=expected,slot=slot,facing=facing,control=control)
                    cpu=x.fixture(facing=facing);cpu.write(FP+0x1C2,(stick_x*facing)&255,1);cpu.write(FP+0x1C3,stick_y&255,1)
                    cpu.write(FP+0x1BE,tap,2);cpu.write(FP+0x1BC,held,2)
                    cpu.run(0x8014FB1C if expected==0xC7 else 0x8014F8C0,a0=O,limit=240000)
                    wanted=[expected]if control=='fresh_A'else[]
                    if [r['action']for r in cpu.status_requests]!=wanted or bool(cpu.r[2])!=bool(wanted):
                        raise ValueError('Actual own fresh/held/wrong-mask native tilt input differs')
                    result['input_rows'].append(dict(**active,statuses=cpu.status_requests,native_return=cpu.r[2],ready_queue_timer_not_fabricated=True))
                active=dict(group='full_actual_body_parser',action=expected,slot=slot,facing=facing)
                cpu=x.fixture(expected,facing)
                on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
                for tick in range(row['duration']+1):
                    if tick:x.advance(cpu,callbacks=False)
                    target=np.asarray([unpack_pose(x.tracks[slot][i].sample(tick))for i in range(25)])
                    error=float(np.abs(np.asarray(body_pose(cpu))-target).max())
                    hits=[bool(cpu.read(FP+0x294+i*0xC4))for i in range(4)]
                    wanted=[on<=tick<off]*len(row['sides'])+[False]*(4-len(row['sides']))
                    if error>1e-4 or hits!=wanted:raise ValueError('Actual25-node playback or source10..14/14..20 parser window differs')
                    result['body_rows'].append(dict(**active,tick=tick,actual25_TRS_error=error,actual_clock=cpu.float_at(O+0x78),active_hitboxes=hits))
                for control,tap,held in(('fresh_A',0x8000,0),('held_A_only',0,0x8000),('none',0,0)):
                    active=dict(group='actual_finite_recovery',action=expected,slot=slot,facing=facing,control=control)
                    cpu=x.fixture(expected,facing)
                    for tick in range(1,row['duration']+3):
                        x.advance(cpu,tap=tap,held=held)
                        if cpu.status_requests:break
                    if ([r['action']for r in cpu.status_requests]!=[0xA] or tick!=row['duration']
                            or any(cpu.read(FP+0x294+i*0xC4)for i in range(4))):
                        raise ValueError('Actual NULL interrupt/finite native Idle endpoint differs')
                    result['end_rows'].append(dict(**active,actual_end_tick=tick,statuses=cpu.status_requests,source_endpoint_is_current_corrected_Idle=True))
                save()
        if tuple(len(result[k])for k in('constructors','input_rows','body_rows','end_rows'))!=(12,48,392,36):
            raise ValueError('All12 constructors/48 native input/392 body/36 finite endpoint rows required')
        if C.inventory(ROOT/'extra_characters/Rodman')!=before:raise ValueError('Prospective test changed canonical63')
        result.update(pass_all=True,source_sha256=C.SOURCE,source_export_sha256=a.source_export_sha256,
                      helper_sha256=C.sha(__file__),player_helper_sha256=C.sha(ROOT/'scripts/rodman/tilt_native_player.py'),
                      assembled_sha256=x.assembled_sha256,rom_sha256=x.context.build['rom_sha256'],
                      symbols_sha256=x.context.build['symbols_sha256'],fighter_id=hex(x.own_id),all63_RAW_unchanged=True,
                      boundaries=['Actual original own ROM angle/input constructors/common finite callbacks/native player/parser/existing Rodman hook execute; original shared rows/cells/code are not overlaid',
                                  'Same-source ordinary0 body/event resource lookup and DObj/AObj construction are supplied; new compiled File19 loading is pending',
                                  'FTParts/GPU matrix-cache refresh and independent fresh-unstaled damage input are declared services; no collision/victim/stat or native input function is trapped',
                                  'All own jabs/boxout/disabled rapid/B runtime remain unchanged; no new ready flag/queue/projectile/armor or input route'],live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,constructors=12,inputs=48,body=392,ends=36)))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else fault_context(cpu,'Rodman tilt playback failure'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
