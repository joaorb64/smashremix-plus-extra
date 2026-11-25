"""Bounded reader for Riot's documented SKN4.1 basic skinned mesh layout.

Reference: https://wiki.leaguetoolkit.dev/reference/file-formats/skn/
Source influences are retained as data; the native rig fit is a separate step.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from pathlib import Path
import struct


@dataclass(frozen=True)
class Vertex:
    position: tuple[float,float,float]
    bones: tuple[int,int,int,int]
    weights: tuple[float,float,float,float]
    normal: tuple[float,float,float]
    uv: tuple[float,float]


@dataclass(frozen=True)
class Range:
    name: str
    first_vertex: int
    vertex_count: int
    first_index: int
    index_count: int


def read_skn(path: Path):
    data=Path(path).read_bytes()
    if len(data)<72 or struct.unpack_from('<I2H',data)!= (0x00112233,4,1):
        raise ValueError('Expected SKN4.1')
    count=struct.unpack_from('<I',data,8)[0]
    if not 1<=count<=128 or 12+count*80+60>len(data):
        raise ValueError('Invalid SKN range count')
    ranges=[]
    for i in range(count):
        offset=12+i*80
        raw_name=data[offset:offset+64].split(b'\0')[0]
        name=raw_name.decode('ascii')
        first_vertex,vertices,first_index,indices=struct.unpack_from('<4i',data,offset+64)
        ranges.append(Range(name,first_vertex,vertices,first_index,indices))
    offset=12+count*80
    flags,index_count,vertex_count,vertex_size,vertex_type=struct.unpack_from('<5I',data,offset)
    if vertex_size!=52 or vertex_type!=0: raise ValueError('Only documented basic52 vertices are supported')
    if index_count%3 or not 0<index_count<=3_000_000 or not 0<vertex_count<=65536:
        raise ValueError('Invalid SKN counts')
    index_offset=offset+60
    vertex_offset=index_offset+index_count*2
    end=vertex_offset+vertex_count*vertex_size
    if end>len(data) or len(data)-end>16 or any(data[end:]):
        raise ValueError('Truncated or unexpected trailing SKN data')
    indices=struct.unpack_from('<'+str(index_count)+'H',data,index_offset)
    if max(indices)>=vertex_count: raise ValueError('Index outside vertex buffer')
    vertices=[]
    for i in range(vertex_count):
        row=vertex_offset+i*52
        position=struct.unpack_from('<3f',data,row)
        bones=struct.unpack_from('<4B',data,row+12)
        weights=struct.unpack_from('<4f',data,row+16)
        normal=struct.unpack_from('<3f',data,row+32)
        uv=struct.unpack_from('<2f',data,row+44)
        if not all(math.isfinite(v) for v in (*position,*weights,*normal,*uv)):
            raise ValueError('Nonfinite source vertex')
        if any(w<0 or w>1.00001 for w in weights) or abs(sum(weights)-1)>1e-3:
            raise ValueError('Invalid source skin weights')
        vertices.append(Vertex(position,bones,weights,normal,uv))
    for r in ranges:
        if (r.first_vertex<0 or r.vertex_count<0 or r.first_vertex+r.vertex_count>vertex_count or
            r.first_index<0 or r.index_count<0 or r.index_count%3 or r.first_index+r.index_count>index_count):
            raise ValueError('Range outside source buffers')
    return ranges,vertices,indices


def owner(bone: int):
    """Recorded first-pass anatomical mapping of source influence IDs.

    The source SKL was not available. This is an explicit rigid-fit calibration,
    not a claim to have extracted the original bone names or animation rig.
    """
    if bone==0 or bone in (65,111): return 'pelvis'
    if bone==1:return 'thigh.R'
    if bone==2:return 'shin.R'
    if bone in (3,4,118):return 'foot.R'
    if bone==5:return 'thigh.L'
    if bone==6:return 'shin.L'
    if bone in (7,8):return 'foot.L'
    if bone in (9,10,11,63,64):return 'spine'
    if bone==12:return 'neck'
    if bone in (*range(13,18),*range(42,49),*range(50,55),70,71,72):return 'head'
    if bone in (18,19,57,58):return 'upper_arm.R'
    if bone==55:return 'forearm.R'
    if bone in (*range(20,30),56):return 'hand.R'
    if bone in (30,31,60,61):return 'upper_arm.L'
    if bone==59:return 'forearm.L'
    if bone in (*range(32,42),62):return 'hand.L'
    if bone==49:return 'hand.R' # Detached source weapon is fitted to the native hand.
    raise ValueError(f'Unmapped source influence {bone}; inspect before assigning')
