"""Original quiet entry acting over the measured native90+30 lifecycle."""
import hashlib,struct
from scripts.scorpion.air_layout import body_scripts
from scripts.blitz_humanoid.animation import serialize_tracks,decode_tracks

ENTRY={
    'ENTRY_START':dict(action='SCORPION_ENTRY_START_90',slots=[0xE0,0xE1],duration_ticks=90,loop=False),
    'ENTRY_END':dict(action='SCORPION_ENTRY_END_30',slots=[0xE2,0xE3],duration_ticks=30,loop=False)}
MARKERS={'ENTRY_START':dict(START=0,GATHER=20,ACKNOWLEDGE=30,GUARD_HOLD=60,END=90),
         'ENTRY_END':dict(START=0,SETTLE=18,OWNED_IDLE=30,END=30)}
NATIVE_FLAGS=0x40000001


def neutral_root(duration):
    if duration not in(90,30):raise ValueError('Only measured entry90/30 clocks')
    # AObjEvent32 STEP values, WAIT, END. Track3 spline/path is absent.
    # Explicit zero translation/rotation and unit scale replace the car path.
    flags=0x3F7
    return struct.pack('>I9f2I',(11<<25)|(flags<<15),0,0,0,0,0,0,1,1,1,(2<<25)|duration,0)


def native_clip(body,duration):
    chunks=body_scripts(body);root=neutral_root(duration)
    native=serialize_tracks({0:root,**{i+1:chunks[i]for i in range(25)}},26)
    split_body(native,body,duration)
    return native


def split_body(native,body,duration):
    chunks=body_scripts(body);pointers=[(struct.unpack_from('>I',native,i*4)[0]&65535)*4 for i in range(26)]
    if pointers[0]!=104 or pointers!=sorted(set(pointers))or native[pointers[0]:pointers[1]]!=neutral_root(duration):raise ValueError('Neutral32 root/mixed26 native order changed')
    actual={i:native[pointers[i+1]:pointers[i+2]if i<24 else len(native)]for i in range(25)};actual[25]=chunks[25]
    if serialize_tracks(actual,26)!=body:raise ValueError('Mixed entry tree changed one of25 source body scripts or compatibility26')
    return decode_tracks(body,26)
