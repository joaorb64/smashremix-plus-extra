"""Captured native walk-phase and original Turn-event preflight, no new bindings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_scorpion_special_runtime as special
import test_scorpion_attacks_runtime as attacks
from blitz_mips import signed,STOP


class Case(unittest.TestCase):
    def label(self,name,scope='ScorpionSpecial'):return special.ScorpionSpecialRuntimeTests.label(self,name,scope)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve earlier native receipts')
    attacks.CONFIG=SimpleNamespace(capture=args.capture);attacks.ScorpionAttackRuntimeTests.setUpClass.__func__(Case);case=Case();O,FP=special.O,special.FP;walk=[];turn=[]
    try:
        for old in (0xB,0xC,0xD):
            for new,stick in ((0xB,10),(0xC,40),(0xD,70)):
                for facing in (-1,1):
                    for fraction in (0.,.25,.5,.75):
                        c=attacks.ScorpionAttackRuntimeTests.fixture(case,old,facing=facing);lengths={}
                        for state,expected in ((0xB,85.),(0xC,95.),(0xD,64.)):
                            c.r[5]=state;c.run(0x8013E2E0,a0=FP);lengths[state]=special.word_float(c.f[0]);case.assertEqual(lengths[state],expected)
                        frame=lengths[old]*fraction;c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1);c.r[16]=O;c.write(c.r[29]+0x2C,FP);c.write(c.r[29]+0x1C,STOP);changes=[]
                        def change(cpu):changes.append(dict(actor=cpu.r[4],start=special.word_float(cpu.r[5])))
                        c.traps[0x8013E580]=change
                        # Exact fragment after the unrelated input-provider chain;
                        # retain native selector/length reads/div/mul/trunc/call.
                        case.assertEqual(c.rom.word(0x8013E4B0),0x8FAF002C);case.assertEqual(c.rom.word(0x8013E508),0x46062203);case.assertEqual(c.rom.word(0x8013E510),0x4600540D)
                        c.run(0x8013E4B0,stop_at=0x8013E538)
                        expected=[]if new==old else [dict(actor=O,start=float(int(frame/lengths[old]*lengths[new])))];case.assertEqual(changes,expected)
                        walk.append(dict(old=old,new=new,facing=facing,old_frame=frame,old_length=lengths[old],new_length=lengths[new],native_status_requests=changes))
        mainmotion=case.rom.word(case.struct+4);motion=bytes(case.table[mainmotion].extract('data'));params=case.labels['Character.SCORPION_param_array'];state=0x12;index=case.rom.word(0x80128DD8+state*20)>>22;offset=case.rom.word(params+index*12+4)
        case.assertEqual(offset,0x104);case.assertEqual(motion[offset:offset+16],bytes.fromhex('BC000003080000045800000100000000'))
        for facing in (-1,1):
            c=attacks.ScorpionAttackRuntimeTests.fixture(case,state,facing=facing);base=0x81200000;c.map(base,motion);c.write(FP+0x86C,base+offset);c.float_at(FP+0x868,1.);c.float_at(FP+0x60,20.);finishes=[];c.traps[0x8013E1C8]=lambda cpu:finishes.append('wait')
            for tick in range(13):
                c.float_at(O+0x78,tick if tick<12 else 0);c.run(0x800E02A8,a0=O);flag_before=c.read(FP+0x180)
                # Native status initialization parses frame0, but the first
                # ordinary proc_update is next tick. Do not invent initial0
                # callback execution for the inherited common state.
                if tick:c.run(0x8013E690,a0=O)
                lr=signed(c.read(FP+0x44));speed=c.float_at(FP+0x60);case.assertEqual(lr,facing if tick<4 else -facing);case.assertEqual(speed,20. if tick<4 else -20.);case.assertEqual(c.read(FP+0x180),0)
                if tick==4:
                    case.assertEqual(flag_before,1);c.run(0x8013E690,a0=O);case.assertEqual(signed(c.read(FP+0x44)),-facing)
                case.assertEqual(finishes,[]if tick<12 else ['wait']);turn.append(dict(frame=tick,initial_facing=facing,native_flag_before_update=flag_before,actual_facing=lr,ground_velocity=speed,finish_count=len(finishes)))
        result=dict(pass_all=True,rom_sha256=hashlib.sha256(case.rom.data).hexdigest(),source_manifest_sha256=hashlib.sha256((case.package/'source-manifest.json').read_bytes()).hexdigest(),walk_phase_rows=walk,turn_rows=turn,
            inherited_mainmotion_file_id=mainmotion,turn_script_offset=offset,turn_script_hex=motion[offset:offset+16].hex(),original_movement_events_must_be_preserved=True,
            actual_native_functions=['0x8013E2E0','0x8013E340','0x8013E4B0..0x8013E538','0x800E02A8','0x8013E690'],explicit_boundaries=['input-provider chain preceding bounded walk fragment','walk status/resource setter','Turn terminal Wait status loader'],new_motion_bindings_not_installed=True,live_gameplay_verified=False)
    except Exception:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(dict(pass_all=False,walk_phase_rows=walk,turn_rows=turn),indent=2)+'\n');raise
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(pass_all=True,walk_rows=len(walk),turn_rows=len(turn),turn_flip_frame=4)))


if __name__=='__main__':main()
