"""Fresh-source wrapper: unchanged four-arm fit, two hand transports, old tail.

All source arrays must match the authenticated failed source65 construction.
The caller owns the archive/file hashes and all source/art/save protections.
"""
import hashlib
import numpy as np
from scripts.subzero import cubic_source_export_v1 as C
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero import transition_canonical_tail_cubic_v1 as T
from scripts.blitz_humanoid.animation import decode_tracks

PACKETS={'RUN':'d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0',
    'DASH':'5b05093cbc414f5abee824180ae229b283787d68ace483fe850f5ef09ad5a688',
    'RUN_BRAKE':'b52a23b013cf52f8c87365961f44c73c073eea4672459ad0c70c05546e0b5325'}
SIX={'DASH':PACKETS['DASH'],'RUN_BRAKE':'6fd6612fe0983cf443272789f8e677b556b7babf843cef8eabbdcf2ff5cc48ed'}


def export(profile,rig,action,slot,archived,canonical):
    base=C.export(profile,rig,action,slot)
    if(not np.array_equal(base['source_native_samples'],np.asarray(archived['source_native_samples'],float))
            or base['linear_reference']!=bytes.fromhex(archived['linear_reference_hex'])
            or base['packet']!=bytes.fromhex(archived['packet_hex'])):
        raise ValueError('Fresh source construction/desired arrays/original four-arm output changed')
    result=dict(base)
    if slot=='RUN':
        result.update(codec='subzero-four-arm-rotation-CUBIC-native16-v1',
            source_writer_integer_packet_codes_exact=True,integer_endpoint_authority='source writer throughout')
    else:
        duration=C.DURATIONS[slot];reference=base['linear_reference'];linear=decode_tracks(reference,26)
        original=R.slices(base['packet']);scripts={j:original[j]for j in R.ARMS};fits=[dict(row)for row in base['fit_rows']]
        for joint in(6,12):
            endpoints=np.asarray([linear[joint].sample(t)[:3]for t in range(duration+1)]);rates=[]
            for interval in range(duration):
                target=base['source_native_samples'][4*interval:4*interval+5,joint,:3]
                if slot=='DASH'and interval==16:packed=np.zeros((2,3),int);kind='exact_constant_native_hold'
                else:packed=R.fit_rates(target,endpoints[interval:interval+2]);kind='one_analytic_two_rate_fit'
                rates.append(packed);fits.append(dict(joint=joint,interval=interval,kind=kind,
                    source_native_quarter_rotations=target.tolist(),fixed_packed_endpoints=endpoints[interval:interval+2].tolist(),packed_start_end_rates=packed.tolist()))
            scripts[joint]=S.encode_arm(slot,linear[joint].sample(0),endpoints,np.asarray(rates))
        six=S.packet(slot,reference,scripts)
        if hashlib.sha256(six).hexdigest()!=SIX[slot]or any(R.slices(six)[j]!=original[j]for j in R.ARMS):raise ValueError('Actual six-script derivation/original four arms changed')
        if slot=='DASH':
            raw=six;quarter=S.sample(slot,raw,reference,step=.25,suffix=8);integer=S.sample(slot,raw,reference,step=1.,suffix=8)
            grammar=S.validate(slot,raw,reference);codec=S.CODEC
        else:
            if hashlib.sha256(canonical).hexdigest()!='ee960a1810b6a3ee6cc42046820a526dd2e5d60be841b210fd553d6c2ffa0a92':raise ValueError('Original canonical BRAKE authority changed')
            raw=T.packet(six,reference,canonical)
            quarter=T.sample(raw,six,reference,canonical,step=.25,suffix=8);integer=T.sample(raw,six,reference,canonical,step=1.,suffix=8)
            grammar=T.validate(raw,six,reference,canonical);codec=T.CODEC
        if not np.array_equal(quarter[::4],integer):raise ValueError('Actual mixed-codec integer/quarter timing changed')
        for row in fits:row['emitted_CUB_interval']=slot!='RUN_BRAKE'or row['interval']<20
        result.update(packet=raw,scalar_quarters=quarter,fit_rows=sorted(fits,key=lambda row:(row['joint'],row['interval'])),
            codec=codec,typed_grammar=grammar,intermediate_six_packet_sha256=hashlib.sha256(six).hexdigest(),
            source_writer_integer_packet_codes_exact=slot!='RUN_BRAKE',
            integer_endpoint_authority='source writer throughout'if slot=='DASH'else'source writer before20; original canonical STEP/LIN from20 through30+suffix')
    if hashlib.sha256(result['packet']).hexdigest()!=PACKETS[slot]:raise ValueError('Actual reviewed transport packet not reproduced')
    result['fit_rows']=[dict(row,emitted_CUB_interval=row.get('emitted_CUB_interval',True))for row in result['fit_rows']]
    result.update(all_source_desired_quarters_exact_to_archived_construction=True,
        source_writer_endpoint_controls_remain_exact=True,
        emitted_CUB_intervals=sum(row['emitted_CUB_interval']for row in result['fit_rows']),
        non_emitted_source_fit_intervals=sum(not row['emitted_CUB_interval']for row in result['fit_rows']))
    return result
