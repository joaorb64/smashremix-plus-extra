"""Decode actual inherited Falcon locomotion clips for classic fit review."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.profile import load_profile

ACTIONS={'WALK':0x0D,'RUN':0x10,'JUMP_F':0x16,'FALL':0x1A}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--donor',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();rom=args.rom.read_bytes();table=SSBtbl.fromROM(N64(rom))
    profile=load_profile(ROOT/'extra_characters/DrMundo/profile.json')
    fighter=MF.load(args.donor/'main.bin',args.donor/'character.bin',
        main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    def offset(address):
        if 0x80400000<=address<0x80800000:return 0x2C00000+address-0x80400000
        if 0x80084800<=address<0x80400000:return address-0x80084800
        raise ValueError('Native pointer outside known ROM segments')
    word=lambda address:struct.unpack_from('>I',rom,offset(address))[0]
    captain=struct.unpack_from('>I',rom,0x92610+7*4)[0];params=word(captain+0x64);clips={}
    channels=('rx','ry','rz','tx','ty','tz','sx','sy','sz')
    for slot,action in ACTIONS.items():
        index=struct.unpack_from('>H',rom,0xA45D8+action*20)[0]>>6
        resource,_,flags=struct.unpack_from('>III',rom,offset(params+index*12))
        data=bytes(table[resource].extract('data'));motion=FT.load(fighter,data,table[resource].tbl,flags)
        if motion['note']:raise ValueError(slot+': '+motion['note'])
        count=motion['frames'];frames=sorted({round((count-1)*i/7) for i in range(8)})
        samples=[]
        for frame in frames:
            poses=[]
            for joint in profile['joints']:
                values=motion['values'].get(f"joint_{joint['index']:02d}")
                rest=joint['bind_local'];fallback=(*rest['rotation_radians'],*rest['translation'],*rest['scale'])
                poses.append([values[channel][frame] if values else value for channel,value in zip(channels,fallback)])
            samples.append(dict(frame=frame,local_trs=poses))
        clips[slot]=dict(action=action,resource_id=resource,flags=flags,resource_sha256=hashlib.sha256(data).hexdigest(),
            native_frames=count,loop=motion['loop'],samples=samples)
    result=dict(rom_sha256=hashlib.sha256(rom).hexdigest(),source='actual inherited Falcon parameter table and original packed FigaTree; native cubic/rate interpreter',
        profile_sha256=hashlib.sha256((ROOT/'extra_characters/DrMundo/profile.json').read_bytes()).hexdigest(),
        channels=channels,gameplay_root_motion_not_rendered=True,clips=clips)
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:{x:v[x] for x in ('resource_id','flags','native_frames')} for k,v in clips.items()}))


if __name__=='__main__':main()
