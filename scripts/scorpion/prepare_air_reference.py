"""Read actual captured ordinary Fall as an honestly labeled pose reference.

The inherited cubic native resource is not in the authored JA-only subset.
Use the existing engine-order/native interpreter, including hidden tracks and
NULL entries, without changing it or installing/replacing any resource.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.verify_specials import verify
from blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    capture=a.capture.resolve();target=a.output.resolve()
    if target.exists():raise FileExistsError('Preserve reference evidence; use a fresh path')
    verify(PACKAGE);build=json.loads((capture/'build.json').read_text());rom_path=capture/'ssb64asm_extra.z64';sym_path=capture/'symbols.log'
    if sha(rom_path)!=build['rom_sha256'] or sha(sym_path)!=build['symbols_sha256']:raise ValueError('Captured identity differs')
    for name in ('profile.json','main.bin','character.bin','scorpion.blend'):
        if sha(PACKAGE/name)!=sha(capture/'inputs'/name):raise ValueError('Reference does not match accepted body/source: '+name)
    profile=json.loads((PACKAGE/'profile.json').read_text());rom=CompiledRom(rom_path);labels=symbols(sym_path);table=SSBtbl.fromROM(N64(rom.data))
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    action=0x1A;parameter=rom.word(0x80128DD8+action*20)>>22;entry=labels['Character.SCORPION_param_array']+parameter*12
    resource,command,flags=[rom.word(entry+i*4) for i in range(3)];data=bytes(table[resource].extract('data'));motion=FT.load(fighter,data,table[resource].tbl,flags)
    if motion['note']:raise ValueError('Native ordinary Fall tree mismatch: '+motion['note'])
    channels=('rx','ry','rz','tx','ty','tz','sx','sy','sz');samples=[]
    for frame in sorted({0,min(5,motion['frames']-1),motion['frames']-1}):
        poses=[]
        for joint in profile['joints']:
            values=motion['values'].get(f"joint_{joint['index']:02d}");rest=joint['bind_local'];fallback=(*rest['rotation_radians'],*rest['translation'],*rest['scale'])
            poses.append([values[channel][frame] if values else value for channel,value in zip(channels,fallback)])
        samples.append(dict(frame=frame,local_trs=poses))
    result=dict(schema='scorpion-inherited-air-reference-v1',source='Actual inherited Captain ordinary Fall from captured Scorpion route; no MK4 animation import',
        capture_rom_sha256=sha(rom_path),capture_symbols_sha256=sha(sym_path),profile_sha256=sha(PACKAGE/'profile.json'),body_sha256=sha(PACKAGE/'character.bin'),
        action='0x1A',resource_id=resource,resource_sha256=hashlib.sha256(data).hexdigest(),native_flags=flags,native_pointer_count=motion['entries'],native_frames=motion['frames'],
        loop=motion['loop'],samples=samples,channels=channels,installed=False,gameplay_root_motion_not_imported=True,
        note='Only an explicit baseline pose may seed newly authored aerials. All15 accepted native clip files remain unchanged.')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('samples','channels')}))


if __name__=='__main__':main()
