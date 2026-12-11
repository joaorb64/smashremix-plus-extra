"""One fixed cached recovery-retime screen; no source/packet/native execution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.inspect_current_pose_joins_v1 import inventory,local
from scripts.humanoid.animation import decode_tracks,unpack_pose

ENVELOPE='0120e511fa7846e74805af69c6643d5d1c2e23155771cf2b39106f0885ebf64f'
NATIVE='2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31'
MAP={'JAB1':(9,22,13),'JAB2':(8,20,11)}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def phase(slot,tick):
    off,end,ready=MAP[slot]
    if tick<=off:return tick
    if tick>=ready:return end
    u=(tick-off)/(ready-off)
    return off+(end-off)*u*u*(3-2*u)


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('package','envelope','native-report','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();package=a.package.resolve();out=a.output.resolve()
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris') and
         not out.is_relative_to(package),'Fresh separate ignored report required')
    before=inventory(package);envelope=json.loads(a.envelope.read_bytes())
    need(sha(a.envelope)==ENVELOPE and sha(a.native_report)==NATIVE and
         envelope['native_report_sha256']==NATIVE and envelope['source129_RAW']==before,
         'Exact current129/native legal-domain evidence required')
    profile=json.loads((package/'profile.json').read_bytes())
    clips={s:decode_tracks((package/'animations'/f'{s}.bin').read_bytes(),26)
           for s in('IDLE','JAB1','JAB2','JAB3')}
    def world(slot,tick):
        rows=[]
        for i in range(25):
            m=local(unpack_pose(clips[slot][i].sample(tick)))
            parent=profile['joints'][i]['parent']
            rows.append(m if parent is None else rows[parent]@m)
        return np.asarray(rows)
    def delta(x,y):
        n=np.linalg.norm(x[:,:3,3]-y[:,:3,3],axis=1)
        return dict(all25=float(n.max()),hand_L=float(n[6]),hand_R=float(n[12]),
            pelvis_abs=abs(float(x[1,1,3]-y[1,1,3])),foot_L=float(n[19]),foot_R=float(n[24]))
    comparisons={};all_rows=[]
    for predecessor,target,observed in(('JAB1','JAB2',10),('JAB2','JAB3',12)):
        domain=envelope['moves'][target];destination=world(target,0);rows=[]
        for tick in domain['in_status_legal_pose_clocks']:
            old=delta(world(predecessor,tick),destination)
            new=delta(world(predecessor,phase(predecessor,tick)),destination)
            row=dict(incoming_slot=predecessor,incoming_pose_clock=tick,
                mapped_original_phase=phase(predecessor,tick),old=old,new=new,
                regressed_origin_metrics=[k for k in old if new[k]>old[k]+1e-8])
            rows.append(row);all_rows.append(row)
        waits=[]
        for tick in domain['after_Jab1_Wait_followup_pose_domain']:
            value=delta(world('IDLE',tick),destination)
            waits.append(dict(incoming_slot='IDLE',clock=tick,old=value,new=value,unchanged=True))
        comparisons[target]=dict(predecessor=predecessor,script_open=domain['script_flag_open'],
            actual_observed_SetStatus_incoming_clock=observed,actual_loaded_clock=0,
            actual_observed_previous_completed_GC_clock=observed-1,
            actual_first_completed_receiver_GC_clock=1,
            actual_clock_evidence='The original actual2ad2 raw-A trace; no proposed native execution.',
            rows=rows,Wait_followup=waits,
            maximum_old={k:max(r['old'][k] for r in rows)for k in old},
            maximum_new={k:max(r['new'][k] for r in rows)for k in old},
            no_legal_origin_regression=not any(r['regressed_origin_metrics']for r in rows))
    active_exact={s:all(phase(s,t/4)==t/4 for t in range(MAP[s][0]*4+1))for s in MAP}
    receiver_initials_exact_idle=all(clips[s][i].initial==clips['IDLE'][i].initial
        for s in('JAB2','JAB3')for i in range(25))
    need(all(active_exact.values()) and receiver_initials_exact_idle,'Protected current-domain premise differs')
    result=dict(schema='boris-fixed-existing-recovery-retime-screen-v1',screen_completed=True,
        candidate_accepted=False,source_trial_eligible=all(v['no_legal_origin_regression']for v in comparisons.values()),
        source129_RAW=before,envelope_SHA256=ENVELOPE,native_report_SHA256=NATIVE,
        helper_SHA256=sha(Path(__file__)),fixed_maps=MAP,
        recipe='Preserve through off; existing phase=off+(end-off)*smoothstep((t-off)/(ready-off)); hold original final after ready. One family, no timing grid.',
        comparisons=comparisons,active_through_off_quarters_exact=active_exact,
        receivers_initial25_TRS_exact_IDLE0=receiver_initials_exact_idle,
        limitations=['Cached original native16 LIN pose origins only; no new source/packet/native execution.',
            '25-node maximum includes presentation carriers and is not a visible mesh/surface bound.',
            'Per-origin regression diagnostics are not a universal aesthetic invariant.',
            'JAB1script-open9 pose remains unchanged; observed raw-A incoming10 differs from script-open9.',
            'No mesh, sole, support, source interpolation, serialization or gameplay qualification.'],
        source_or_packet_or_canonical_changed=False,new_native_execution=False)
    need(inventory(package)==before,'Current129 changed')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb')as f:f.write((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out),SHA256=sha(out),source_trial_eligible=result['source_trial_eligible'],
        regressed=[dict(incoming=r['incoming_slot'],clock=r['incoming_pose_clock'],metrics=r['regressed_origin_metrics'])
                   for r in all_rows if r['regressed_origin_metrics']])))


if __name__=='__main__':main()
