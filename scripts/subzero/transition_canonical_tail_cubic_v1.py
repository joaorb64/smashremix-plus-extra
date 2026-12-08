"""Transition-only native16 prefix CUBIC, declared canonical BRAKE20..30 LIN.

The source-writer authority governs ticks before20. An explicit zero-time STEP
at20 selects the original canonical chart/codes; original LIN tail bytes follow.
The earlier six-CUBIC and four-arm codecs remain unchanged.
"""
import struct
import numpy as np

from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import finite_rotation_cubic_v1 as F
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.godzilla.motion_samples import sample16

SWITCH=20
PREFIX_BYTES=20+24*SWITCH
CODEC='subzero-six-rotation-CUBIC-prefix-canonical-BRAKE20-LIN-v1'


def linear_tail(script):
    if type(script)is not bytes or len(script)<24:raise ValueError('Actual canonical linear script required')
    if struct.unpack_from('>H',script)[0]!=(10<<11|R.ALL_FLAGS<<1):raise ValueError('Explicit canonical all9 STEP initializer required')
    initial=struct.unpack_from('>9h',script,2);cur=list(initial);rows=[initial];ptr=20;tail=None
    for tick in range(30):
        if tick==SWITCH:tail=ptr
        if ptr+4>len(script):raise ValueError('Truncated canonical LIN tail')
        word,duration=struct.unpack_from('>HH',script,ptr);ptr+=4
        flags=(word>>1)&0x3ff
        if word>>11!=2 or not word&1 or duration!=1 or not flags or flags&~R.ALL_FLAGS:
            raise ValueError('Only actual finite one-tick canonical LIN_BLOCK grammar allowed')
        for index,bit in enumerate(R.BITS):
            if flags&(1<<bit):
                if ptr+2>len(script):raise ValueError('Truncated canonical LIN values')
                cur[index]=struct.unpack_from('>h',script,ptr)[0];ptr+=2
        rows.append(tuple(cur))
    if ptr+2>len(script)or struct.unpack_from('>H',script,ptr)[0]!=0 or script[ptr+2:]!=bytes(-((ptr+2)%4)%4):
        raise ValueError('Exact canonical END30/padding required')
    if any(row[3:]!=initial[3:]for row in rows):raise ValueError('Canonical arm/hand translation/scale must stay constant')
    return rows,script[tail:]


def validate(raw,source_six,reference,canonical):
    S.validate('RUN_BRAKE',source_six,reference)
    actual,source,old=map(R.slices,(raw,source_six,canonical));rows=[]
    for joint in range(26):
        if joint not in S.CHANGED:
            if actual[joint]!=source[joint]or actual[joint]!=old[joint]:raise ValueError('Protected other20 RAW changed')
            continue
        original=F.read_arm('RUN_BRAKE',source[joint]);endpoints,tail=linear_tail(old[joint])
        if tuple(original['initial'][3:])!=endpoints[0][3:]:raise ValueError('Source/canonical T/S authority differs')
        step=R.header(10,R.ALL_FLAGS)+R.words(R.signed(endpoints[SWITCH],(9,)))
        expected=source[joint][:PREFIX_BYTES]+step+tail
        if actual[joint]!=expected:raise ValueError('Exact CUB-prefix/STEP20/canonical-LIN-tail grammar changed')
        rows.append(dict(joint=joint,source_CUB_intervals_before_switch=SWITCH,
            canonical_STEP_clock=SWITCH,canonical_LIN_tail_start=SWITCH,canonical_END_tick=30,
            source_prefix_bytes=PREFIX_BYTES,zero_time_STEP_bytes=len(step),canonical_tail_bytes=len(tail),script_bytes=len(expected),
            original_canonical_tail_RAW_exact=True,all_integer_codes_have_one_unchanged_authority=False))
    return rows


def packet(source_six,reference,canonical):
    source,old=R.slices(source_six),R.slices(canonical);scripts=list(source)
    for joint in S.CHANGED:
        endpoints,tail=linear_tail(old[joint])
        scripts[joint]=source[joint][:PREFIX_BYTES]+R.header(10,R.ALL_FLAGS)+R.words(R.signed(endpoints[SWITCH],(9,)))+tail
    raw=R.FT.write_file(scripts);validate(raw,source_six,reference,canonical);return raw


def sample(raw,source_six,reference,canonical,step=.25,suffix=8):
    validate(raw,source_six,reference,canonical)
    if step not in(1.,.25)or type(suffix)is not int or suffix not in(0,8):raise ValueError('Bounded integer/quarter finite suffix only')
    frames=round((30+suffix)/step)+1;outputs=[];old_outputs=[]
    for packet_raw,bank in((raw,outputs),(canonical,old_outputs)):
        for script in R.slices(packet_raw):
            info={};values,end=(R.FT.simulate16(script,0,frames,info=info)if step==1. else sample16(script,0,frames,info=info,step=step))
            if end!=round(30/step)or info.get('looped',False)is not False or len(values)!=frames:raise ValueError('Actual finite END30/suffix timing differs')
            if any(set(row)!=set(R.BITS)for row in values):raise ValueError('Explicit9 channel initialization required')
            bank.append([[row[bit]for bit in R.BITS]for row in values])
    result=np.asarray(outputs,float).transpose(1,0,2);old=np.asarray(old_outputs,float).transpose(1,0,2)
    six=S.sample('RUN_BRAKE',source_six,reference,step=step,suffix=suffix);boundary=round(SWITCH/step)
    if not np.array_equal(result[:boundary],six[:boundary]):raise ValueError('Source-authority CUB prefix changed before20')
    if not np.array_equal(result[boundary:],old[boundary:]):raise ValueError('All26 canonical20..30+suffix scalar path changed')
    if not np.array_equal(result[:,:,3:],six[:,:,3:]):raise ValueError('Original all26 translation/scale changed')
    if not np.array_equal(result[round(30/step):],np.repeat(result[round(30/step)][None],round(suffix/step)+1,axis=0)):raise ValueError('Finite END terminal does not hold')
    linear=decode_tracks(reference,26)
    for index in range(0,boundary,round(1/step)):
        tick=round(index*step)
        if any(tuple(result[index,j])!=tuple(unpack_pose(linear[j].sample(tick)))for j in range(26)):raise ValueError('Source-writer integer authority changed before20')
    return result
