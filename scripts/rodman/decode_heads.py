"""Bounded decoder for the pinned Hangtime HDS9 IMG's named Rodman records.

Format reference: tinktinp/img-viewer commit
623108ee0dda83b3a794b01f2d074ffb22702382, parse-image-header.ts.
No downloaded program is executed. Original dimensions and palette indices stay
intact; only derived runtime textures are resized separately.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
import struct

SOURCE_SHA256='394ab4687dd717e0bf8f21c0d96dd19c48bc8d1ab6611d402d50f5b5ff069875'


def decode(data):
    from PIL import Image
    if hashlib.sha256(data).hexdigest()!=SOURCE_SHA256:
        raise ValueError('Expected the pinned original HDS9.IMG')
    images,palettes,table,version=struct.unpack_from('<HHIH',data)
    if version!=0x634 or struct.unpack_from('<H',data,16)[0]!=0xabcd:
        raise ValueError('Unsupported IMG format')
    if table+images*50+palettes*26>len(data):raise ValueError('Header tables outside file')
    palette_base=table+images*50
    result={}
    for index in range(images):
        offset=table+index*50
        name=data[offset:offset+16].split(b'\0',1)[0].decode('ascii')
        if not(name.startswith('RODMAN') or name.startswith('RODCLR')):continue
        flags,_,_,width,height,palette,payload=struct.unpack_from('<hhhHHhI',data,offset+16)
        palette-=3
        if not(0<=palette<palettes and 0<width<=512 and 0<height<=512):
            raise ValueError('Invalid Rodman record bounds')
        p=palette_base+palette*26
        colors,color_offset=struct.unpack_from('<hI',data,p+12)
        stride=(width+3)&~3
        if payload+stride*height>len(data) or color_offset+colors*2>len(data):
            raise ValueError('Pixel/palette payload outside file')
        rgba=bytearray()
        for y in range(height):
            for x in range(width):
                entry=data[payload+y*stride+x]
                if entry>=colors:raise ValueError('Pixel outside palette')
                value=struct.unpack_from('<H',data,color_offset+entry*2)[0]
                rgba.extend((8*((value>>10)&31),8*((value>>5)&31),8*(value&31),255 if entry else 0))
        result[name]=(Image.frombytes('RGBA',(width,height),bytes(rgba)),dict(
            width=width,height=height,palette=data[p:p+10].split(b'\0',1)[0].decode('ascii'),
            palette_index=palette,payload_offset=payload,flags=flags))
    if len(result)!=25:raise ValueError('Expected exactly 25 named Rodman records')
    return result
