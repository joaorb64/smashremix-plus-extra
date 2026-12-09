"""Read saved V3 codec ledgers without refitting or external study packets."""
import hashlib
import numpy as np
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero import transition_canonical_tail_cubic_v1 as T
from scripts.blitz_humanoid.animation import decode_tracks


def read_samples(slot,raw,reference,proof,canonical):
    if slot=='RUN':
        if proof['source_writer_integer_packet_codes_exact']is not True:raise ValueError('RUN source authority changed')
        return R.sample(raw,reference,step=.25,cycles=2)
    duration=29 if slot=='DASH'else 30
    if slot not in('DASH','RUN_BRAKE'):raise ValueError('Actual scoped role required')
    linear=decode_tracks(reference,26);fits=proof['fit_rows'];expected={(j,t)for j in S.CHANGED for t in range(duration)};by={}
    for row in fits:
        key=(row['joint'],row['interval'])
        if key not in expected or key in by:raise ValueError('Missing/duplicate six-rotation saved fit identity')
        if row['emitted_CUB_interval']is not(slot!='RUN_BRAKE'or key[1]<20):raise ValueError('Source-fit/emitted-interval authority changed')
        if row['kind']!=('exact_constant_native_hold'if slot=='DASH'and key[1]==16 else'one_analytic_two_rate_fit'):raise ValueError('Saved source fit kind changed')
        if row['fixed_packed_endpoints']!=[list(linear[key[0]].sample(t)[:3])for t in(key[1],key[1]+1)]:raise ValueError('Saved fixed source endpoints changed')
        by[key]=R.signed(row['packed_start_end_rates'],(2,3))
    if set(by)!=expected:raise ValueError('Incomplete saved six-rotation fit domain')
    scripts={}
    for joint in S.CHANGED:
        endpoints=np.asarray([linear[joint].sample(t)[:3]for t in range(duration+1)])
        scripts[joint]=S.encode_arm(slot,linear[joint].sample(0),endpoints,np.asarray([by[joint,t]for t in range(duration)]))
    six=S.packet(slot,reference,scripts)
    if hashlib.sha256(six).hexdigest()!=proof['intermediate_six_packet_sha256']:raise ValueError('Saved six-codec ledger does not reconstruct its actual intermediate packet')
    if slot=='DASH':
        if raw!=six or proof['source_writer_integer_packet_codes_exact']is not True:raise ValueError('DASH packet/source authority changed')
        return S.sample(slot,raw,reference,step=.25,suffix=8)
    if proof['source_writer_integer_packet_codes_exact']is not False:raise ValueError('Declared BRAKE chart switch missing')
    return T.sample(raw,six,reference,canonical,step=.25,suffix=8)
