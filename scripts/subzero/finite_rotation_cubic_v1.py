"""Typed SubZero finite DASH29/BRAKE30 rotation-only native16 CUBIC grammar.

Read/write math only; no authoring/native execution. The existing Run-loop codec
stays frozen. DASH16..17 is an exact native hold, with zero rotation rates.
"""
import struct
import numpy as np
from scripts.subzero import rotation_cubic_v1 as R
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.godzilla.motion_samples import sample16
DURATIONS={'DASH':29,'RUN_BRAKE':30}


def duration(slot):
    if slot not in DURATIONS:raise ValueError('Only actualDASH29/RUN_BRAKE30 are supported')
    return DURATIONS[slot]


def encode_arm(slot,initial,endpoints,rates):
    d=duration(slot);initial=R.signed(initial,(9,));endpoints=R.signed(endpoints,(d+1,3));rates=R.signed(rates,(d,2,3))
    if not np.array_equal(initial[:3],endpoints[0]):raise ValueError('Initial rotation endpoints differ')
    if slot=='DASH'and(not np.array_equal(endpoints[16],endpoints[17])or np.any(rates[16])):
        raise ValueError('DASH16..17 requires identical codes and exactzero rates')
    data=bytearray(R.header(10,R.ALL_FLAGS)+R.words(initial))
    for t in range(d):
        data+=R.header(6,R.ROT_FLAGS)+R.words(rates[t,0])
        data+=R.header(4,R.ROT_FLAGS,1)+R.words(np.column_stack((endpoints[t+1],rates[t,1])))
    data+=R.header(0,0);data+=bytes(-len(data)%4)
    if len(data)!=24*(d+1):raise ValueError('Exact finite script size changed')
    read_arm(slot,bytes(data));return bytes(data)


def read_arm(slot,raw):
    d=duration(slot)
    if type(raw)is not bytes or len(raw)!=24*(d+1):raise ValueError('Exact declared finite stream size required')
    cursor=0
    def take(fmt):
        nonlocal cursor
        n=struct.calcsize(fmt)
        if cursor+n>len(raw):raise ValueError('Truncated finite native event')
        value=struct.unpack_from(fmt,raw,cursor);cursor+=n;return value
    def expect(v):
        if take('>H')[0]!=v:raise ValueError('Unknown finite opcode/flag/duration')
    expect(10<<11|R.ALL_FLAGS<<1);initial=take('>9h');endpoints=[initial[:3]];rates=[]
    for t in range(d):
        expect(6<<11|R.ROT_FLAGS<<1);start=take('>3h')
        expect(4<<11|R.ROT_FLAGS<<1|1);expect(1);pairs=take('>6h')
        endpoints.append(pairs[::2]);rates.append((start,pairs[1::2]))
    expect(0)
    if cursor!=len(raw)-2 or raw[cursor:]!=b'\0\0':raise ValueError('Finite END/trailingbytes differ')
    if slot=='DASH'and(endpoints[16]!=endpoints[17]or any(v for a in rates[16]for v in a)):
        raise ValueError('NativeDASH hold is not constant')
    return dict(initial=initial,endpoints=endpoints,rates=rates)


def validate(slot,raw,reference):
    d=duration(slot);actual,old=R.slices(raw),R.slices(reference);linear=decode_tracks(reference,26)
    for j in range(26):
        if j not in R.ARMS:
            if actual[j]!=old[j]:raise ValueError('Other22 scriptRAW changed')
            continue
        row=read_arm(slot,actual[j]);initial=tuple(linear[j].sample(0))
        if row['initial']!=initial:raise ValueError('Original all9 initial values changed')
        for t in range(d+1):
            expected=tuple(linear[j].sample(t))
            if expected[3:]!=initial[3:]or row['endpoints'][t]!=expected[:3]:raise ValueError('Finite endpoint/nonrotation values changed')
    return True


def packet(slot,reference,replacements):
    if set(replacements)!=set(R.ARMS):raise ValueError('Exactlyfour arm replacements required')
    scripts=R.slices(reference)
    for j in R.ARMS:scripts[j]=replacements[j]
    raw=R.FT.write_file(scripts);validate(slot,raw,reference);return raw


def sample(slot,raw,reference,step=.25,suffix=8):
    d=duration(slot);validate(slot,raw,reference)
    if step not in(1.,.25)or type(suffix)is not int or suffix not in(0,8):raise ValueError('Only bounded integer/quarter+eight-update suffix')
    frames=round((d+suffix)/step)+1;outputs=[]
    for script in R.slices(raw):
        info={};values,end=(R.FT.simulate16(script,0,frames,info=info)if step==1. else sample16(script,0,frames,info=info,step=step))
        if end!=round(d/step)or info.get('looped',False)is not False or len(values)!=frames:raise ValueError('Actualfinite END/domain differs')
        if any(set(row)!=set(R.BITS)for row in values):raise ValueError('Explicitall9 initialization required')
        outputs.append([[row[b]for b in R.BITS]for row in values])
    out=np.asarray(outputs,float).transpose(1,0,2);linear=decode_tracks(reference,26)
    for i in range(0,frames,round(1/step)):
        t=min(round(i*step),d)
        if any(tuple(out[i,j])!=tuple(unpack_pose(linear[j].sample(t)))for j in range(26)):
            raise ValueError('Actualfinite CUBIC integer endpoints differ')
    if not np.array_equal(out[round(d/step):],np.repeat(out[round(d/step)][None],round(suffix/step)+1,axis=0)):
        raise ValueError('Finite terminal does not hold through suffix')
    if slot=='DASH'and not np.array_equal(out[round(16/step):round(17/step)+1],np.repeat(out[round(16/step)][None],round(1/step)+1,axis=0)):
        raise ValueError('Actualfull26 nativeDASH16..17 hold changed')
    return out
