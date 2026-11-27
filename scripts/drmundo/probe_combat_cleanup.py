"""Read-only captured proc_status reachability versus an unregistered direct call."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests import test_drmundo_combat_runtime as combat
from tests import test_drmundo_recovery_runtime as native


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    if args.output.exists():raise FileExistsError('Retain preceding diagnostic')
    config=SimpleNamespace(rom=args.capture/'DrMundo-bonesaw-dosage.z64',symbols=args.capture/'symbols.log');combat.CONFIG=config;native.CONFIG=config;combat.attacks.CONFIG=config
    case=combat.MundoCombatCompiledTests();case.setUpClass();O,FP=combat.O,combat.FP
    words={0x800E6F9C:0xAE2B0024,0x800E74B4:0x8E220A0C,0x800E74B8:0x50400005,0x800E74C0:0x0040F809,0x800E74C8:0xAE200A0C,0x800E74D0:0x0C03A9EC}
    for address,expected in words.items():case.assertEqual(case.rom.word(address),expected)
    rows=[]
    def snapshot(c):return bytes(c.read(FP+i,1)for i in range(0xC00))
    def flags(c):return {hex(i):c.read(FP+i)for i in (0x24,0x17C,0x180,0x184,0x188,0xA0C)}
    def dispatch(c):
        # BEQL at74B8 skips directly to74D0 for NULL; nonNULL reaches the
        # same boundary after real JALR/clear. Stop before unrelated stats.
        c.r[17]=FP;c.write(c.r[29]+0x90,O);c.run(0x800E74B4,stop_at=0x800E74D0)
    # Reproduce exactly which unregistered function writes which bytes.
    for name in ('DrMundoSpecials.throw_main_','DrMundoSpecials.dosage_main_','DrMundoSpecials.cleanup_','DrMundoRecovery.main_','DrMundoRecovery.cleanup_'):
        c=case.fixture();case.begin(c,0xD1)
        for unused in range(7):c.run(0x800E02A8,a0=O)
        c.write(FP+0x24,0x28);c.run(0x800E8518,a0=O);before=snapshot(c);before_flags=flags(c);c.run(case.labels[name],a0=O);after=snapshot(c)
        rows.append(dict(scenario='unregistered_direct_function_call',callback=name,before=before_flags,after=flags(c),changed_bytes=[dict(offset=hex(i),before=a,after=b)for i,(a,b)in enumerate(zip(before,after))if a!=b]))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.with_suffix('.partial.json').write_text(json.dumps(dict(rows=rows),indent=2)+'\n')
    # Execute the actual compiled NEWstatus store and registered dispatcher;
    # new source event parsing then occurs after old callback consumption.
    c=case.fixture();c.run(case.labels['DrMundoSpecials.dosage_ground_'],a0=O);old=flags(c);c.r[17]=FP;c.r[11]=0xD1;c.run(0x800E6F9C,stop_at=0x800E6FA0);new_status=flags(c);dispatch(c);after_cleanup=flags(c)
    case.assertEqual(c.read(FP+0x24),0xD1);case.assertEqual(c.read(FP+0xA0C),0);case.assertEqual(c.read(FP+0x180),0)
    case.begin(c,0xD1)
    for unused in range(7):c.run(0x800E02A8,a0=O)
    case.assertEqual(c.read(FP+0x180),100);new_init=flags(c);before=snapshot(c);dispatch(c);case.assertEqual(snapshot(c),before)
    rows.append(dict(scenario='actual_registered_dispatch_order',old=old,new_status_before_cleanup=new_status,after_registered_cleanup=after_cleanup,after_new_aerial_parser=new_init,after_second_dispatch=flags(c),second_dispatch_all_FP_bytes_unchanged=True))
    result=dict(rom_sha256=hashlib.sha256(config.rom.read_bytes()).hexdigest(),fixture_sha256=hashlib.sha256((ROOT/'tests/test_drmundo_combat_runtime.py').read_bytes()).hexdigest(),source_saved=False,runtime_changed=False,native_dispatch_words={hex(a):hex(v)for a,v in words.items()},rows=rows)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
