"""Retain actual captured native hidden-joint/takeover counterexamples read-only.

The hidden-part selection loop, native catch callback, native capture takeover,
native lose-grip ownership clearing and native throw update execute. Allocation,
status animation loading, initial victim positioning/terrain and AV are explicit
boundaries. This probe never patches ROM/code or changes the fighter package.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_achilles_signatures as kit
from blitz_mips import CompiledRom,MipsMemoryFault,STACK


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();capture=args.capture;kit.CONFIG=SimpleNamespace(rom=capture/'Achilles-charge-shield.z64',symbols=capture/'symbols.log')
    cls=kit.AchillesCompiledTests;cls.setUpClass();case=cls();rom=case.rom
    stock=CompiledRom(ROOT/'smashremix/roms/original.z64');report=dict(capture=str(capture),rom_sha256=hashlib.sha256(kit.CONFIG.rom.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256((ROOT/'artifacts/achilles/research/native/ftmain.c').read_bytes()).hexdigest(),global_code_patched=False)
    words={a:rom.word(a) for a in [0x800E75D0,0x800E75FC,0x800E7628,0x800E7644,0x8014A5F0,0x8014A5F4,0x8014A634,0x8014A638,0x8014A0C0,0x8014A0C4]}
    report['pinned_compiled_and_stock_words']=[dict(vram=hex(a),compiled=hex(w),stock=hex(stock.word(a)),exact=w==stock.word(a))for a,w in words.items()]
    if any(w!=stock.word(a) for a,w in words.items()):raise AssertionError('Existing native hook: review before any code patch')
    # Enter the real hidden-mask selection loop with the actual post-mask words.
    hidden=[]
    for before,after in [(0,0),(0,0x10000000),(0x10000000,0)]:
        c=case.fixture();calls=[]
        for address,name in [(0x800E69C4,'create'),(0x800E6CE0,'retain'),(0x800E6E00,'eject')]:
            c.traps[address]=lambda cpu,name=name:calls.append([name,cpu.r[5]])
        c.r[2]=after;c.r[3]=before;c.r[16]=0;c.r[17]=kit.FP
        c.r[24]=after;c.r[4]=0xFFFFFFE0 # actual delay slot computes v0=t8 & native flag mask
        c.run(0x800E75D0,stop_at=0x800E766C)
        hidden.append(dict(previous_hidden_mask=hex(before),next_hidden_mask=hex(after),native_calls=calls))
    report['native_hidden_loop']=hidden
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(native_hidden_loop=hidden)),flush=True)
    if [r['native_calls'] for r in hidden]!=[[],[['create',3]],[['eject',3]]]:raise AssertionError('Unexpected actual hidden-part ABI')
    c=case.fixture();profile=json.loads((case.package/'profile.json').read_text());attr=profile['engine']['attribute_offset']
    c.map(kit.ATTR,(case.package/'main.bin').read_bytes()[attr:attr+0x348])
    c.write(kit.FP+0x24,0xA6);c.write(kit.FP+0x830,kit.OTHER);c.write(kit.FP+0x95C,0)
    queried=[]
    c.traps[0x800EDF24]=lambda cpu:queried.append(cpu.r[4])
    c.traps[0x80101500]=lambda cpu:None
    c.traps[0x800E806C]=lambda cpu:None
    c.run(0x80149F04,a0=kit.O)
    report['native_catch_without_hidden29']=dict(actual_node_queries=queried,status=c.read(kit.FP+0x24),catch_gobj=hex(c.read(kit.FP+0x840)),
        finding='Own flags1 omit hidden29; native catch requests NULL unless new grab flags explicitly enable its existing fourth hidden entry')
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    if queried!=[0]:raise AssertionError('Baseline native hidden29 query differs: '+str(queried))
    # A genuine native takeover clears the old actor's catch but leaves that
    # actor in its prior throw status with a previously queued release latch.
    third,tfp,ttop=0x81100000,0x81101000,0x81102000
    c=case.fixture();c.map(third,bytes(0x4000));c.write(kit.O+4,kit.OTHER);c.write(kit.OTHER+4,third)
    c.write(third,0x3E8);c.write(third+0x84,tfp);c.write(third+0x74,ttop);c.write(tfp+4,third);c.write(tfp+8,1);c.write(tfp+0x44,1)
    c.write(kit.FP+0x24,0xA9);c.write(kit.FP+0x840,kit.OTHER);c.write(kit.FP+0x184,1)
    c.write(kit.OFP+0x24,0xAB);c.write(kit.OFP+0x844,kit.O);c.write(kit.OFP+0x44,-1&0xFFFFFFFF)
    c.traps[0x800E823C]=lambda cpu:None # voice/damage service at capture entry
    c.traps[0x800E806C]=lambda cpu:None # rumble IO
    c.traps[0x8014ADB0]=lambda cpu:None # separation terrain query only
    c.traps[0x8014A6B4]=lambda cpu:None # initial victim pose; ownership code stays native
    c.traps[0x8014A72C]=lambda cpu:None # floor query
    c.r[5]=third;c.run(0x8014A860,a0=kit.OTHER)
    state=dict(old_actor_status=c.read(kit.FP+0x24),old_catch_gobj=c.read(kit.FP+0x840),old_release_latch=c.read(kit.FP+0x184),new_captor=hex(c.read(kit.OFP+0x844)))
    if state!=dict(old_actor_status=0xA9,old_catch_gobj=0,old_release_latch=1,new_captor=hex(third)):raise AssertionError('Actual takeover behavior differs: '+str(state))
    c.float_at(kit.O+0x78,16.)
    try:c.run(0x8014A0C0,a0=kit.O)
    except MipsMemoryFault as error:state['actual_native_throw_fault']=dict(pc=hex(error.pc),address=hex(error.address),reason='queued native release dereferences cleared catch after actual native takeover')
    else:raise AssertionError('Expected real baseline takeover/queued-release counterexample was not reproduced')
    report['native_takeover_counterexample']=state
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
