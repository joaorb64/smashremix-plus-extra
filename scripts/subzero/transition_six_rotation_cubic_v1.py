"""Explicit DASH/BRAKE native16 rotation CUBIC for four arms plus hands6/12.

Separate from the frozen four-arm protocol: exactly six scripts may change;
all other20 script bytes, every integer endpoint and every T/S field stay exact.
No source authoring, native execution, or shared-code mutation.
"""
import numpy as np

from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import finite_rotation_cubic_v1 as F
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.godzilla.motion_samples import sample16

CHANGED=(4,5,6,10,11,12)
CODEC='subzero-transition-six-rotation-CUBIC-native16-v1'


def encode_arm(slot,initial,endpoints,rates):
    return F.encode_arm(slot,initial,endpoints,rates)


def validate(slot,raw,reference):
    duration=F.duration(slot);scripts,old=R.slices(raw),R.slices(reference);linear=decode_tracks(reference,26)
    rows=[]
    for joint in range(26):
        if joint not in CHANGED:
            if scripts[joint]!=old[joint]:raise ValueError('Protected other20 script RAW changed')
            continue
        parsed=F.read_arm(slot,scripts[joint]);initial=tuple(linear[joint].sample(0))
        if parsed['initial']!=initial:raise ValueError('Exact all9 source initializer changed')
        for tick in range(duration+1):
            expected=tuple(linear[joint].sample(tick))
            if expected[3:]!=initial[3:]or parsed['endpoints'][tick]!=expected[:3]:
                raise ValueError('Fixed integer endpoints or T/S fields changed')
        rows.append(dict(joint=joint,script_bytes=len(scripts[joint]),rotation_channels=(0,1,2),finite_END_tick=duration))
    return rows


def packet(slot,reference,replacements):
    if set(replacements)!=set(CHANGED):raise ValueError('Exactly four arms and two hands required')
    scripts=R.slices(reference)
    for joint in CHANGED:scripts[joint]=replacements[joint]
    raw=R.FT.write_file(scripts);validate(slot,raw,reference)
    return raw


def sample(slot,raw,reference,step=.25,suffix=8):
    duration=F.duration(slot);validate(slot,raw,reference)
    if step not in(1.,.25)or type(suffix)is not int or suffix not in(0,8):raise ValueError('Only bounded integer/quarter plus8suffix samples')
    frames=round((duration+suffix)/step)+1;outputs=[]
    for script in R.slices(raw):
        info={}
        values,end=(R.FT.simulate16(script,0,frames,info=info)if step==1. else sample16(script,0,frames,info=info,step=step))
        if end!=round(duration/step)or info.get('looped',False)is not False or len(values)!=frames:raise ValueError('Finite END/row domain changed')
        if any(set(row)!=set(R.BITS)for row in values):raise ValueError('All9 native channels must be explicitly initialized')
        outputs.append([[row[bit]for bit in R.BITS]for row in values])
    result=np.asarray(outputs,float).transpose(1,0,2);linear=decode_tracks(reference,26)
    for index in range(0,frames,round(1/step)):
        tick=min(round(index*step),duration)
        if any(tuple(result[index,j])!=tuple(unpack_pose(linear[j].sample(tick)))for j in range(26)):
            raise ValueError('Actual six-script finite integer endpoints changed')
    terminal=round(duration/step)
    if not np.array_equal(result[terminal:],np.repeat(result[terminal][None],round(suffix/step)+1,axis=0)):
        raise ValueError('Finite terminal does not hold through8suffix')
    if slot=='DASH':
        hold=result[round(16/step):round(17/step)+1]
        if not np.array_equal(hold,np.repeat(hold[0][None],round(1/step)+1,axis=0)):
            raise ValueError('Full26 native DASH16..17 hold changed')
    return result
