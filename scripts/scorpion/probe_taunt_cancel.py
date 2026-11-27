"""Read-only inherited TauntBD event-clock and real catch/guard gate witness.

No animation/source is authored. Actual native motion-event parsing and the
Taunt/catch/guard input predicates execute. Sound/controller/model presentation
and successful catch/guard status construction are declared service boundaries.
The full game scheduler and source/body pose clocks are not claimed here.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.source_contract import sha


class Case(A.NativeAirChecks):pass


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Keep first native observations')
    A.CONFIG=SimpleNamespace(capture=args.capture);Case.setUpClass();case=Case('test_01_actual11_common_parameter_files_flags_and_callbacks');c=case.fixture();rows=[];error=None;services=[]
    try:
        words=[case.rom.word(0x80128DD8+0xBD*20+i*4)for i in range(5)];case.assertEqual(words[1:],[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8]);index=words[0]>>22;params=case.rom.word(case.struct+0x64);file,event,flags=[case.rom.word(params+index*12+i*4)for i in range(3)];case.assertEqual((index,file,event,flags),(0xA4,0x630,0xF64,0))
        case.assertEqual([case.rom.word(a)for a in(0x8014E6AC,0x8014E6B0,0x8014E6B8,0x8014E6C8)],[0x8C4E0180,0x51C00008,0x0C052738,0x0C052343])
        original=[int.from_bytes(case.motion[event+i:event+i+4],'big')for i in range(0,40,4)];case.assertEqual(original,[0xBC000003,0xC4000006,0x44000151,0x08000014,0xA0800001,0x08000032,0xA0800000,0x0800003C,0x58000001,0])
        c.write(A.FP+0x24,0xBD);c.write(A.FP+0x28,index);c.write(A.FP+0x180,0);c.write(A.FP+0x86C,A.MOTION+event);c.float_at(A.FP+0x868,1.);c.float_at(A.TOP+0x78,1.);c.write(A.FP+0x34,60)
        c.write(A.FP+0x1B4,0x8000,2);c.write(A.FP+0x1B8,0x2000,2)
        def voice(cpu):services.append(dict(kind='audio_request',clock=cpu.float_at(A.O+0x78),fgm=cpu.r[4]));cpu.r[2]=0
        def rumble(cpu):case.assertEqual(cpu.r[4],A.FP);services.append(dict(kind='rumble',clock=cpu.float_at(A.O+0x78),id=cpu.r[5],length=cpu.r[6]))
        def model(cpu):case.assertEqual(cpu.r[4],A.O);services.append(dict(kind='model_presentation',clock=cpu.float_at(A.O+0x78),joint=cpu.r[5],variant=cpu.r[6]))
        requested=[]
        def catch(cpu):case.assertEqual(cpu.r[4],A.O);requested.append('catch')
        def guard(cpu):case.assertEqual((cpu.r[4],cpu.r[5]),(A.O,0));requested.append('guard')
        c.traps[0x800269C0]=voice;c.traps[0x800E806C]=rumble;c.traps[0x800E8C70]=model;c.traps[0x80149BA8]=catch;c.traps[0x80148BFC]=guard
        for tick in range(62):
            c.float_at(A.O+0x78,float(tick));c.run(0x800E02A8,a0=A.O,limit=100000);flag=c.read(A.FP+0x180);case.assertEqual(flag,1 if tick>=60 else 0)
            for label,hold,tap,want in(('none',0,0,[]),('guard',0x2000,0,['guard']),('catch',0x2000,0x8000,['catch'])):
                requested.clear();c.write(A.FP+0x1BC,hold,2);c.write(A.FP+0x1BE,tap,2);c.run(0x8014E6A0,a0=A.O,limit=100000)
                case.assertEqual(requested,want if flag else[],(tick,label));case.assertEqual(c.read(A.FP+0x24),0xBD)
                rows.append(dict(event_clock=tick,flag1=flag,input=label,requested_status=list(requested),status_construction_is_boundary=True))
        case.assertEqual([(r['clock'],r['fgm'])for r in services if r['kind']=='audio_request'],[(0.,337)])
        case.assertEqual([(r['clock'],r['joint'],r['variant'])for r in services if r['kind']=='model_presentation'],[(20.,16,1),(50.,16,0)])
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),pc=hex(c.pc),ra=hex(c.r[31]),arguments=[hex(c.r[i])for i in range(4,8)])
    result=dict(pass_all=error is None,helper_sha256=sha(__file__),qualified_fixture_sha256=sha(A.__file__),rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(case.package/'source-manifest.json'),rows=rows,services=services,error=error,source_saved=False,production_changed=False,actual_native_motion_event_parser=True,actual_native_taunt_and_catch_guard_input_predicates=True,animation_resource_not_played=True,full_game_update_order_not_claimed=True,explicit_boundaries=['existing qualified fighter/memory fixture construction','rumble, audio allocationNULL and model appearance requests','successful catch/guard status constructors; predicates execute untrapped','native animation/body playback and full game scheduling are outside this event/input witness'])
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],rows=len(rows),error=error)));raise SystemExit(0 if error is None else 1)


if __name__=='__main__':main()
