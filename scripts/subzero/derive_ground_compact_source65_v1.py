"""Fresh owned65 derivation with compact immutable array/payload authorities.

No ignored archive or caller-generated expected source arrays. Source/action/
asset/full-visual guards belong to the closed104 producer and contract.
"""
import hashlib
import numpy as np
from scripts.subzero import ground_compact_private_contract_v1 as Q
from scripts.subzero import cubic_source_export_v1 as C
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import transition_six_rotation_cubic_v1 as S
from scripts.subzero import transition_canonical_tail_cubic_v1 as T
from scripts.blitz_humanoid.animation import decode_tracks


def export(profile,rig,action,slot,canonical):
    row=Q.MOTIONS[slot];base=C.export(profile,rig,action,slot)
    if Q.array_digest(base['source_native_samples'])!=Q.ARRAYS[slot]:raise ValueError('Fresh owned source desired-array digest changed')
    reference=base['linear_reference'];fits=[dict(v)for v in base['fit_rows']]
    if slot=='RUN':raw=base['packet'];quarter=base['scalar_quarters'];integer=R.sample(raw,reference,step=1.,cycles=2)
    else:
        linear=decode_tracks(reference,26);old=R.slices(base['packet']);scripts={j:old[j]for j in R.ARMS}
        for joint in(6,12):
            endpoints=np.asarray([linear[joint].sample(t)[:3]for t in range(row['duration']+1)]);rates=[]
            for interval in range(row['duration']):
                target=base['source_native_samples'][4*interval:4*interval+5,joint,:3]
                if slot=='DASH'and interval==16:packed=np.zeros((2,3),int);kind='exact_constant_native_hold'
                else:packed=R.fit_rates(target,endpoints[interval:interval+2]);kind='one_analytic_two_rate_fit'
                rates.append(packed);fits.append(dict(joint=joint,interval=interval,kind=kind))
            scripts[joint]=S.encode_arm(slot,linear[joint].sample(0),endpoints,np.asarray(rates))
        six=S.packet(slot,reference,scripts)
        expected=Q.MOTIONS['DASH']['sha256']if slot=='DASH'else'6fd6612fe0983cf443272789f8e677b556b7babf843cef8eabbdcf2ff5cc48ed'
        if hashlib.sha256(six).hexdigest()!=expected:raise ValueError('Fresh six-rotation source transport differs')
        if slot=='DASH':
            raw=six;quarter=S.sample(slot,raw,reference,step=.25,suffix=8);integer=S.sample(slot,raw,reference,step=1.,suffix=8)
        else:
            if hashlib.sha256(canonical).hexdigest()!='ee960a1810b6a3ee6cc42046820a526dd2e5d60be841b210fd553d6c2ffa0a92':raise ValueError('Owned canonical BRAKE tail authority changed')
            raw=T.packet(six,reference,canonical);quarter=T.sample(raw,six,reference,canonical,step=.25,suffix=8);integer=T.sample(raw,six,reference,canonical,step=1.,suffix=8)
    if not np.array_equal(quarter[::4],integer)or len(raw)!=row['bytes']or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Fresh typed packet, endpoints or time domain differ')
    report=Q.report_for(slot)
    if(len(fits)!=report['source_fit_interval_records']or len(base['writer_endpoint_rows'])!=report['source_writer_control_rows']
            or not all(v['exact']is True for v in base['writer_endpoint_rows'])):raise ValueError('Exact fresh source-writer/fit domains required')
    return raw,report
