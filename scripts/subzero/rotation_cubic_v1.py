"""SubZero-only bounded ordinary16 four-arm rotation CUBIC packet grammar.

No source authoring, native execution or shared codec changes. Only actual source
81-quarter targets may drive the one-pass fit. No rate/value saturation.
"""
import math
import numbers
import struct
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.godzilla.motion_samples import sample16
ARMS=(4,5,10,11)
BITS=(0,1,2,4,5,6,7,8,9)
ROT_FLAGS=7
ALL_FLAGS=0x3F7
DURATION=20


def finite_array(value,shape):
    raw=np.asarray(value)
    if raw.shape!=shape or raw.dtype.kind not in'ifu' or raw.dtype.kind=='b':raise ValueError('Exact finite numeric shape required')
    result=np.asarray(value,float)
    if not np.isfinite(result).all():raise ValueError('Nonfinite native curve operand')
    return result


def signed(value,shape):
    a=finite_array(value,shape)
    if not np.equal(a,np.rint(a)).all()or(a<-32768).any()or(a>32767).any():raise ValueError('Signed16 integer required; no saturation')
    return a.astype(int)


def fit_rates(desired,endpoints):
    """Five sourcequarter rotations, two fixed packed integer endpoints ->2rates."""
    desired=finite_array(desired,(5,3));endpoints=signed(endpoints,(2,3))/512.
    t=np.array([.25,.5,.75]);basis=np.column_stack((t**3-2*t*t+t,t**3-t*t))
    fixed=(2*t**3-3*t*t+1)[:,None]*endpoints[0]+(-2*t**3+3*t*t)[:,None]*endpoints[1]
    rates=np.linalg.lstsq(basis,desired[1:4]-fixed,rcond=None)[0]
    return signed(np.rint(rates*512),(2,3))


def header(op,flags,duration=None):
    return struct.pack('>H',op<<11|flags<<1|(duration is not None))+(b''if duration is None else struct.pack('>H',duration))


def words(a):return struct.pack('>'+str(a.size)+'h',*map(int,a.flat))


def encode_arm(initial,endpoints,rates):
    initial=signed(initial,(9,));endpoints=signed(endpoints,(21,3));rates=signed(rates,(20,2,3))
    if not np.array_equal(initial[:3],endpoints[0])or not np.array_equal(endpoints[0],endpoints[-1]):raise ValueError('Exact source0/20 rotation endpoints required')
    out=bytearray(header(10,ALL_FLAGS)+words(initial));first_rate=len(out)
    for interval in range(20):
        out+=header(6,ROT_FLAGS)+words(rates[interval,0])
        out+=header(4,ROT_FLAGS,1)+words(np.column_stack((endpoints[interval+1],rates[interval,1])))
    payload_offset=len(out)+2;displacement=first_rate-payload_offset
    out+=header(13,0)+words(signed([displacement],(1,)))
    if len(out)!=504:raise ValueError('Exact bounded twenty-interval script size changed')
    read_arm(bytes(out))
    return bytes(out)


def read_arm(raw):
    if type(raw)is not bytes or len(raw)!=504:raise ValueError('Exact504-byte rotation-only script required')
    cursor=0
    def take(fmt):
        nonlocal cursor
        size=struct.calcsize(fmt)
        if cursor+size>len(raw):raise ValueError('Truncated bounded event')
        result=struct.unpack_from(fmt,raw,cursor);cursor+=size;return result
    def expect(value):
        if take('>H')[0]!=value:raise ValueError('Unexpected bounded opcode/flags/duration')
    expect(10<<11|ALL_FLAGS<<1);initial=take('>9h');endpoints=[initial[:3]];rates=[];first_rate=cursor
    for interval in range(20):
        expect(6<<11|ROT_FLAGS<<1);start=take('>3h')
        expect(4<<11|ROT_FLAGS<<1|1);expect(1);pairs=take('>6h')
        endpoints.append(pairs[::2]);rates.append((start,pairs[1::2]))
    expect(13<<11);payload_offset=cursor;displacement=take('>h')[0]
    if displacement%2 or payload_offset+displacement!=first_rate or cursor!=len(raw):raise ValueError('LOOP must return exactly to firstRATE; no trailing stream')
    if endpoints[0]!=endpoints[-1]:raise ValueError('Rotation loop endpoint differs')
    return dict(initial=initial,endpoints=endpoints,rates=rates)


def slices(raw):
    if type(raw)is not bytes or len(raw)<104:raise ValueError('Actual complete26-pointer packet required')
    offsets=[]
    for j in range(26):
        word=struct.unpack_from('>I',raw,4*j)[0];nxt,target=word>>16,(word&0xFFFF)*4
        if nxt!=(j+1 if j<25 else 0xFFFF)or target<104 or target>len(raw)-4:
            raise ValueError('Exact acyclic26 nonNULL array-chain contract required')
        offsets.append(target)
    if offsets[0]!=104 or offsets!=sorted(set(offsets)):raise ValueError('Distinct increasing real script spans required')
    return [raw[a:b]for a,b in zip(offsets,offsets[1:]+[len(raw)])]


def packet(reference,replacements):
    if set(replacements)!=set(ARMS):raise ValueError('Exactly four owned arm scripts required')
    scripts=slices(reference)
    for j in ARMS:scripts[j]=replacements[j]
    out=FT.write_file(scripts);validate(out,reference)
    return out


def validate(raw,reference):
    actual,old=slices(raw),slices(reference);linear=decode_tracks(reference,26);rows=[]
    for j in range(26):
        if j not in ARMS:
            if actual[j]!=old[j]:raise ValueError('Protected other22 script bytes changed')
            continue
        parsed=read_arm(actual[j]);initial=tuple(linear[j].sample(0))
        if parsed['initial']!=initial:raise ValueError('Original all9 initial values changed')
        for tick in range(21):
            expected=tuple(linear[j].sample(tick))
            if expected[3:]!=initial[3:]or parsed['endpoints'][tick]!=expected[:3]:raise ValueError('Original endpoint/nonrotation fields changed')
        rows.append(dict(joint=j,script_bytes=len(actual[j]),intervals=20,only_rotation_CUBIC=True))
    return rows


def sample(raw,reference,step=.25,cycles=1):
    validate(raw,reference)
    if step not in(1.,.25)or type(cycles)is not int or cycles not in(1,2):raise ValueError('Only bounded integer/quarter one/two-period sampling')
    scripts=slices(raw);frames=round(20*cycles/step)+1;outputs=[]
    for j,script in enumerate(scripts):
        info={}
        values,end=(FT.simulate16(script,0,frames,info=info)if step==1. else sample16(script,0,frames,info=info,step=step))
        if end!=round(20/step)or info.get('looped')is not True or len(values)!=frames:raise ValueError('Actual20-tick LOOP/continuous sample count differs')
        if any(set(row)!=set(BITS)for row in values):raise ValueError('Every track must be explicitly initialized; no rest defaults')
        outputs.append([[row[b]for b in BITS]for row in values])
    result=np.asarray(outputs,float).transpose(1,0,2)
    linear=decode_tracks(reference,26)
    for i in range(0,frames,round(1/step)):
        t=round(i*step)%20
        if any(tuple(result[i,j])!=tuple(unpack_pose(linear[j].sample(t)))for j in range(26)):
            raise ValueError('Actual CUBIC integer endpoints differ from immutable sourcewriter codes')
    if cycles==2 and not np.array_equal(result[:round(20/step)+1],result[round(20/step):]):raise ValueError('Two native scalar loopperiods differ')
    return result
