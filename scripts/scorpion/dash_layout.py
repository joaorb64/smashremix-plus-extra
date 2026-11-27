"""Dash-only native TransN +descriptor4..28 layout; no profile/node changes."""
import hashlib
import struct
from scripts.blitz_humanoid.animation import decode_tracks,serialize_tracks

FLAGS=0x40000001
ROOT_SHA='6c0cc2f462e4782ea97987a3e261b4e47aad0f4a7ac8c214f9a350bc89cb4b8c'
DASH=dict(duration=40,on=8,off=14,damage=10,angle=45,kbg=80,bkb=25)


def markers():return dict(END=40,HIT_ON=8,HIT_OFF=14,INHERITED_ROOT_END=40)


def native_clip(body,root_script):
    if hashlib.sha256(root_script).hexdigest()!=ROOT_SHA or len(root_script)!=48:raise ValueError('Pinned original TransN48B required')
    decode_tracks(body,26) # strict owned codec, including unused immutable29
    offsets=[(struct.unpack_from('>I',body,i*4)[0]&65535)*4 for i in range(26)]
    if offsets!=sorted(set(offsets))or offsets[0]!=104:raise ValueError('Expected strict ordered26-pointer source body layout')
    tracks={0:root_script}
    for i in range(25):tracks[i+1]=body[offsets[i]:offsets[i+1]]
    data=serialize_tracks(tracks,26)
    offsets=[(struct.unpack_from('>I',data,i*4)[0]&65535)*4 for i in range(26)]
    if data[offsets[0]:offsets[1]]!=root_script:raise ValueError('Root script copy changed')
    return data
