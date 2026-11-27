"""Bounded native TransN fixture; only GC allocation/part-cache construction are services."""
import math
import struct
from scripts.blitz_humanoid.profile import target

TRANS,PARTS,HIDDEN,COMMON,PARAM,AOBJS,SCRIPT=0x81008000,0x81008500,0x81008800,0x81008900,0x81008A00,0x81009000,0x8100A000


def root_fixture(case,c,main,attrs,*,O,FP,TOP,root_script):
    # Root-only execution witness. Body FK is proven independently from the
    # complete5295-face mixed tree; no fake nonzero body motion is introduced.
    for i in range(30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.)
    status=0x80128DD8+0xC0*20;case.assertEqual(c.rom.word(status)>>22,0xA7)
    c.write(FP+0x28,0xA7);c.write(FP+0x198,0);c.write(FP+0x14C,0);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    attr=c.read(FP+0x9C8);hidden=target(main,attrs+0x2D0);common=target(main,attrs+0x2D4)
    c.map(HIDDEN,main[hidden:hidden+64]);c.map(COMMON,main[common-4:common+32]);c.write(attr+0x2D0,HIDDEN);c.write(attr+0x2D4,COMMON+4);c.write(FP+0xE,1,1)
    # The inherited general fixture zeros mixed80130000 work/data memory.
    # Restore only the two actual readonly16-bit parser jump tables and four
    # wait/end literals (10track cases,15opcodes), not a broad RAM fallback.
    case.assertEqual(c.rom.word(0x800EC3F0),0x8C290134)
    case.assertEqual([c.rom.word(a)for a in (0x80130128,0x8013012C,0x80130130,0x80130170)],[0xFF7FFFFF,0xFEFFFFFF,0xFEAAAAAA,0xFEAAAAAA])
    c.map(0x80130100,c.rom.block(0x80130100,0x74))
    events=[]
    def allocate(cpu):
        case.assertEqual(cpu.r[4],O);case.assertEqual(cpu.r[5],0)
        cpu.write(TRANS+4,O);cpu.write(TRANS+0xC,TOP);cpu.write(TOP+8,TRANS);cpu.write(TRANS+0x14,1)
        cpu.write(TRANS+0x74,0xFF7FFFFF);cpu.float_at(TRANS+0x78,1.)
        for off in (0x40,0x44,0x48):cpu.float_at(TRANS+off,1.)
        cpu.r[2]=TRANS;events.append(('gc_allocate',TRANS))
    c.traps[0x800092D0]=allocate
    c.traps[0x800D7604]=lambda cpu:cpu.r.__setitem__(2,PARTS)
    c.traps[0x800D767C]=lambda cpu:events.append(('parts_free',cpu.r[4]))
    c.traps[0x8000948C]=lambda cpu:events.append(('gc_eject',cpu.r[4]))
    # ClearAnimLocks operates the real FTParts/xobj fields on existing TopN.
    c.write(TOP+0x84,PARTS+0x100);c.write(PARTS+0x100,3);c.write(TOP+0x58,PARTS+0x200);c.write(PARTS+0x200+5,1,1)
    c.map(SCRIPT,root_script);c.write(TRANS+0x6C,AOBJS);c.write(TRANS+0x70,SCRIPT)
    for i in range(10):
        node=AOBJS+i*0x24;c.write(node,node+0x24 if i<9 else 0);c.write(node+4,i+1,1)
    c.write(TRANS+0x74,0xFEFFFFFF);c.float_at(TRANS+0x7C,0.)
    return events


def hidden_transition(case,c,FP,flags):
    # Actual SetStatus hidden-part selector from old/current descriptor words.
    # The loader/resource lookup leading into this fragment is stated separately.
    case.assertEqual(c.rom.word(0x800E75A8),0x8E2B09CC)
    case.assertEqual(c.rom.word(0x800E75AC),0x8FAE0024)
    case.assertEqual(c.rom.word(0x800E75B0),0x00008025)
    c.write(FP+0x9CC,SCRIPT);c.write(PARAM+8,flags);c.write(c.r[29]+0x24,PARAM);c.r[17]=FP
    try:c.run(0x800E75A8,stop_at=0x800E766C)
    except Exception as exc:raise AssertionError(f'Native selector PC={c.pc:#x}, t6={c.r[14]:#x}, s1={c.r[17]:#x}, sp={c.r[29]:#x}: {exc}')from exc



def detach_transn(case,c,FP,TOP,body):
    # Original post-FigaTree loading code moves TransN out of the render path.
    # The first body child is a real model node witness, not another carrier.
    c.write(TOP+0x10,TRANS);c.write(TRANS+0x14,TOP);c.write(TRANS+0x10,body);c.write(body+0x14,TRANS)
    c.r[17]=FP;c.run(0x800E7808,stop_at=0x800E7844)
    case.assertEqual(c.read(TOP+0x10),body);case.assertEqual(c.read(body+0x14),TOP)
    case.assertEqual(c.read(body+8),TRANS);case.assertEqual(c.read(TRANS+0x14),TOP);case.assertEqual(c.read(TRANS+0x10),0)
