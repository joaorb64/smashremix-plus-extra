"""Decode a bounded actual Hangtime dunk reference strip from the pinned archive."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[2]


def main():
    from PIL import Image,ImageDraw
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    source=ROOT/'artifacts/rodman/source/IMG_ARC_DUNKS.IMG';data=source.read_bytes()
    lock=json.loads((ROOT/'scripts/rodman/source-lock.json').read_text())
    expected=next(v['sha256'] for v in lock['files'] if v['local']==source.name)
    if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Expected pinned original Hangtime dunk container')
    count,palettes,table,version=struct.unpack_from('<HHIH',data)
    if version!=0x634 or struct.unpack_from('<H',data,16)[0]!=0xabcd or table+count*50+palettes*26>len(data):
        raise ValueError('Unsupported bounded source IMG layout')
    palette_base=table+count*50;records=[];images=[]
    for i in range(count):
        offset=table+i*50;name=data[offset:offset+16].split(b'\0',1)[0].decode('ascii')
        if not name.startswith('thangdu'):continue
        flags,_,_,width,height,palette,payload=struct.unpack_from('<hhhHHhI',data,offset+16);palette-=3
        if not 0<=palette<palettes or not 0<width<=512 or not 0<height<=512:raise ValueError('Dunk source record outside bounds')
        header=palette_base+palette*26;colors,color_offset=struct.unpack_from('<hI',data,header+12);stride=(width+3)&~3
        if payload+stride*height>len(data) or color_offset+colors*2>len(data):raise ValueError('Dunk pixel/palette outside source')
        rgba=bytearray()
        for y in range(height):
            for x in range(width):
                entry=data[payload+y*stride+x]
                if entry>=colors:raise ValueError('Dunk source palette index invalid')
                value=struct.unpack_from('<H',data,color_offset+entry*2)[0]
                rgba.extend((8*((value>>10)&31),8*((value>>5)&31),8*(value&31),255 if entry else 0))
        images.append(Image.frombytes('RGBA',(width,height),bytes(rgba)))
        records.append(dict(name=name,width=width,height=height,flags=flags,palette=palette,payload=payload,rgba_sha256=hashlib.sha256(rgba).hexdigest()))
    if len(records)!=11:raise ValueError('Expected11actual thangdu reference frames')
    sheet=Image.new('RGB',(11*144,230),(20,26,39));draw=ImageDraw.Draw(sheet)
    for i,(record,image) in enumerate(zip(records,images)):
        image.thumbnail((138,190),Image.Resampling.NEAREST)
        sheet.paste(image,(i*144+(144-image.width)//2,28+(190-image.height)//2),image)
        draw.text((i*144+8,8),record['name'],fill=(230,235,245))
    draw.text((8,214),'Actual archived Hangtime 2D dunk reference; original palette; not native fighter animation',fill=(190,210,231))
    args.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(args.output)
    args.output.with_suffix('.json').write_text(json.dumps(dict(source=str(source),source_sha256=expected,
        source_container_version=hex(version),records=records,original_game_sprite_reference=True,
        native_animation_imported=False,gameplay_evidence=False),indent=2)+'\n')


if __name__=='__main__':main()
