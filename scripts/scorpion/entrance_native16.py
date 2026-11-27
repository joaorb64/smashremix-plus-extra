"""Native flags40000001 select16-bit scripts for TransN AND body joints.

The original32-bit neutral-root experiment remains in entrance_data and its
preserved failed MIPS evidence. No shared parser or source body is changed.
"""
import struct
from scripts.blitz_humanoid.animation import encode_track,pack_pose,serialize_tracks,decode_tracks
from scripts.scorpion.air_layout import body_scripts


def neutral_root(duration):
    if duration not in(90,30):raise ValueError('Only measured native entrance90/30 clocks')
    identity=pack_pose((0,0,0,0,0,0,1,1,1))
    return encode_track([identity]*(duration+1),loop=False)


def root_track(duration):
    track=decode_tracks(serialize_tracks({0:neutral_root(duration)},1),1)[0]
    for tick in range(duration*4+1):
        if track.sample(tick/4)!=(0,0,0,0,0,0,4096,4096,4096):raise ValueError('Explicit16-bit neutral root is not identity at every quarter')
    return track


def native_clip(body,duration):
    chunks=body_scripts(body);root_track(duration)
    native=serialize_tracks({0:neutral_root(duration),**{i+1:chunks[i]for i in range(25)}},26)
    split_body(native,body,duration)
    return native


def split_body(native,body,duration):
    chunks=body_scripts(body);pointers=[(struct.unpack_from('>I',native,i*4)[0]&65535)*4 for i in range(26)]
    if pointers[0]!=104 or pointers!=sorted(set(pointers))or native[pointers[0]:pointers[1]]!=neutral_root(duration):raise ValueError('Neutral16 TransN/mixed26 pointer contract changed')
    actual={i:native[pointers[i+1]:pointers[i+2]if i<24 else len(native)]for i in range(25)};actual[25]=chunks[25]
    if serialize_tracks(actual,26)!=body:raise ValueError('One of25 native source-body scripts or compatibility26 changed')
    root_track(duration)
    return decode_tracks(body,26)
