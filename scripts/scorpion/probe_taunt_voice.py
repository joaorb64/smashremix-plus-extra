"""Non-NULL native nonloop voice versus normal-status/real damage cleanup.

The prototype VOICE command uses the existing compiled spear callout ID.
Native voice/event/SetStatus cleanup/OnHit/Peach paths execute. Sound handle
allocation and stop IO are service boundaries, not an audible playback claim.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.scorpion import air_native_checks as A
from scripts.scorpion.source_contract import sha

SCRIPT,VOICE,LOOP,MATCH=0x81740000,0x81750000,0x81750100,0x81760000


class Case(A.NativeAirChecks):pass


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve first audio/ABI observations')
    A.CONFIG=SimpleNamespace(capture=args.capture);Case.setUpClass();case=Case('test_01_actual11_common_parameter_files_flags_and_callbacks');rows=[];error=None;active=None;c=None
    try:
        fire=case.label('fire_','ScorpionSpear');end=case.label('owner_','ScorpionSpear');calls=[pc for pc in range(fire,end,4)if case.rom.word(pc)==0x0C009A70];case.assertEqual(len(calls),1);word=case.rom.word(calls[0]+4);case.assertIn(word>>16,(0x3404,0x2404));fgm=word&65535
        case.assertEqual([case.rom.word(a)for a in(0x800E8114,0x800E8118,0x800E8120,0x800E81C0,0x800E81C4,0x800E81CC)],[0xACC20A18,0x944F0026,0xA4CF0A1C,0xACC20A20,0x94580026,0xA4D80A24])
        case.assertEqual([case.rom.word(a)for a in(0x800E7240,0x800E72B0,0x800E72B8,0x800E72BC)],[0x320E0800,0x55C00004,0x0C03A079,0x02202025])
        for preserve in(0,0x800):
            active=dict(preserve_flags=preserve,phase='construct_positive_voice');c=case.fixture();events=[];c.map(SCRIPT,struct.pack('>2I',0x44000000|fgm,0));c.map(VOICE,bytes(0x80));c.map(LOOP,bytes(0x80));c.write(VOICE+0x26,fgm,2);c.write(LOOP+0x26,7,2)
            def allocation(cpu):case.assertEqual(cpu.r[4],fgm);events.append(dict(service='allocate',fgm=cpu.r[4],handle=VOICE));cpu.r[2]=VOICE
            def stop(cpu):case.assertIn(cpu.r[4],(VOICE,LOOP));events.append(dict(service='stop',handle=cpu.r[4]))
            c.traps[0x800269C0]=allocation;c.traps[0x80026738]=stop;c.float_at(A.O+0x78,12.);c.write(A.FP+0x24,0xBD);c.float_at(A.FP+0x868,1.);c.write(A.FP+0x86C,SCRIPT);c.run(0x800E02A8,a0=A.O,limit=250000)
            case.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(VOICE,fgm));case.assertEqual(c.read(A.FP+0xA20),0);case.assertEqual(events,[dict(service='allocate',fgm=fgm,handle=VOICE)])
            c.write(A.FP+0xA20,LOOP);c.write(A.FP+0xA24,7,2)
            # Exact current-screen/match-info fixture for the real Camera
            # hook inside this captured SetStatus fragment: VS, stage0.
            c.map(0x800A4AD0,b'\x16');c.map(0x800A50E8,struct.pack('>I',MATCH));c.map(MATCH,bytes(0x40))
            active['phase']='actual_setstatus_loop_cleanup_fragment';c.r[16]=preserve;c.r[17]=A.FP;c.r[24]=c.read(A.FP+0x191,1);c.r[1]=0;c.run(0x800E7240,stop_at=0x800E72C8,limit=250000)
            case.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(VOICE,fgm));case.assertEqual(c.read(A.FP+0xA20),LOOP if preserve else 0)
            case.assertEqual([e['handle']for e in events if e['service']=='stop'],[]if preserve else[LOOP]);normal=dict(voice_handle=c.read(A.FP+0xA18),voice_id=c.read(A.FP+0xA1C,2),loop_handle=c.read(A.FP+0xA20))
            # Execute the real damage entry through actual OnHit and Peach
            # wrappers; stop before its separate proc_damage dispatch.
            active['phase']='actual_damage_voice_stop_entry';onhit=case.labels['Character.on_hit.table'];case.assertEqual(case.rom.word(onhit+case.own_id*4),0);stack=c.r[29];c.run(0x800E823C,a0=A.O,stop_at=0x800E8254,limit=250000)
            case.assertEqual(c.r[29],stack-0x20);case.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(0,0));case.assertEqual([e['handle']for e in events if e['service']=='stop'],[VOICE]if preserve else[LOOP,VOICE])
            rows.append(dict(group='nonloop_voice_normal_status_and_damage',preserve_flags=preserve,actual_fgm_from_compiled_spear=fgm,actual_voice_command=hex(0x44000000|fgm),normal_status_voice_retained=normal,damage_voice_pointer_after=0,damage_voice_id_after=0,events=events,actual_onhit_and_peach_wrappers_executed=True))
        active=dict(phase='recycled_sound_handle_negative');c=case.fixture();c.map(VOICE,bytes(0x80));c.write(VOICE+0x26,fgm+1,2);c.write(A.FP+0xA18,VOICE);c.write(A.FP+0xA1C,fgm,2);stops=[];c.traps[0x80026738]=lambda cpu:stops.append(cpu.r[4]);c.run(0x800E8138,a0=A.FP,limit=250000);case.assertEqual(stops,[]);case.assertEqual((c.read(A.FP+0xA18),c.read(A.FP+0xA1C,2)),(0,0));rows.append(dict(group='recycled_sound_handle_not_stopped',stopped_handles=stops,voice_reference_cleared=True))
        active=None
    except Exception as exc:error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),active_case=active,pc=None if c is None else hex(c.pc),ra=None if c is None else hex(c.r[31]))
    result=dict(pass_all=error is None,helper_sha256=sha(__file__),qualified_fixture_sha256=sha(A.__file__),rom_sha256=sha(args.capture/'ssb64asm_extra.z64'),source_manifest_sha256=sha(case.package/'source-manifest.json'),rows=rows,error=error,source_saved=False,production_changed=False,prototype_event_only_not_installed_taunt=True,audible_playback_not_claimed=True,explicit_boundaries=['qualified actor/resource/descriptor fixture construction','non-NULL sound allocation and stop IO with real0x26 sound IDs','actual normal-SetStatus cleanup fragment7240..72C8; earlier unrelated status bookkeeping excluded','actual damage entry823C..8254; later proc_damage and full damage physics excluded','no audio device/sample progression/full game scheduling claim'])
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=result['pass_all'],cases=len(rows),error=error)));raise SystemExit(0 if error is None else 1)


if __name__=='__main__':main()
