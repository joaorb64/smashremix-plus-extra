"""Read-only actual common-entry saved-facing ABI probe, not a Skell ROM build.

Executes the immutable ROM's native entry fragment and its actual Remix Sonic
facing hook. It stops before status/resource services. No preview pose is used.
"""
import argparse
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.skellington.entrance_study import sha
from skellington_mips import CompiledRom,Mips


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--fixture-kind',type=lambda s:int(s,0),required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    rom=CompiledRom(a.rom);fp=0x81001000;rows=[]
    if rom.word(0x8013DC5C)!=0xAE080B1C or rom.word(0x8013DC60)!=0xAE090B20:raise ValueError('Native saved-facing/floor stores changed')
    hook=rom.word(0x8013DC50)
    if hook>>26!=2:raise ValueError('Expected actual Remix common-entry facing hook')
    hook_address=(0x8013DC54&0xF0000000)|((hook&0x3FFFFFF)<<2)
    for facing in (-1,1):
        c=Mips(rom);c.map(fp,bytes(0x1000));c.r[16]=fp
        c.write(fp+8,a.fixture_kind);c.write(fp+0x44,facing);c.write(fp+0xEC,73)
        # This exact fragment reads FP44, executes its compiled facing hook,
        # saves the PRE-hook t0 facing at B1C, and floor ID at B20.
        c.run(0x8013DC40,stop_at=0x8013DC64,limit=1000)
        if c.read(fp+0xB1C)!=(facing&0xFFFFFFFF) or c.read(fp+0x44)!=0 or c.read(fp+0xB20)!=73:
            raise ValueError('Actual common-entry facing/save behavior differs')
        rows.append(dict(initial_facing=facing,saved_B1C=c.read(fp+0xB1C),live_44=c.read(fp+0x44),saved_floor_B20=c.read(fp+0xB20)))
    result=dict(schema='skellington-common-entry-facing-reference-v1',rom=str(a.rom.resolve()),rom_sha256=sha(a.rom),fixture_character_kind=a.fixture_kind,
        native_fragment=['0x8013DC40','0x8013DC64'],actual_compiled_hook_address=hex(hook_address),both_facings_pass=True,
        actual_native_instructions_and_facing_hook_executed=True,no_native_status_resource_or_graphics_service_called=True,
        not_a_skellington_candidate_build=True,no_installed_entrance_change=True,helper_sha256=sha(Path(__file__)),samples=rows)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
