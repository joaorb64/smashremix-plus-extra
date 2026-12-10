"""Read-only diagnosis of the preserved V1 active native-chart counterexample.

Euler chart candidates are analytic host diagnostics only, not an encoded
packet repair or source pose. No Blender/native/model decode is run.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.blitz.audit_movement_boundaries_v1 import rotation


def sha(raw):return hashlib.sha256(raw).hexdigest()


def compatible(e,hint):
    e=np.asarray(e,float);hint=np.asarray(hint,float)
    options=[]
    for v in (e,np.array([e[0]+math.pi,math.pi-e[1],e[2]+math.pi])):
        v=v+np.round((hint-v)/(2*math.pi))*(2*math.pi)
        if np.max(np.abs(rotation(*e)-rotation(*v)))>1e-10:raise ValueError('Euler identity failed')
        options.append(v)
    return min(options,key=lambda v:float(np.sum((v-hint)**2)))


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--study-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();root=a.study_root.absolute();out=a.output.absolute()
    if out.exists() or root in out.parents or out in root.parents:raise ValueError('Fresh disjoint output required')
    outer_raw=(root/'movement-study.json').read_bytes();outer=json.loads(outer_raw)
    sr=(root/'study/study.json').read_bytes();study=json.loads(sr)
    if outer['passed'] or study['error']['message']!='Active native tackle quarter values changed' or not all(outer['protections'].values()):
        raise ValueError('Exact protected V1 negative required')
    files={};results={};profile=json.loads((root/'Blitz/profile.json').read_bytes())
    def load(domain,slot):
        n=f'study/{domain}-export/animations/{slot}.bin';raw=(root/n).read_bytes();files[n]=sha(raw)
        return decode_tracks(raw,26)
    for slot in ('DSP_GROUND','DSP_AIR'):
        old,new=load('baseline',slot),load('candidate',slot)
        entry=load('baseline','IDLE') if slot=='DSP_GROUND' else load('candidate','FALL')
        differences=[];summary={};boundaries=[]
        for q in range(36,101):
            for i in range(26):
                for c,(x,y) in enumerate(zip(old[i].sample(q/4),new[i].sample(q/4))):
                    if x!=y:
                        row=dict(tick=q/4,joint=i,name=profile['joints'][i]['name'],channel=CHANNELS[c],old=x,new=y,delta=y-x)
                        if len(differences)<16:differences.append(row)
                        k=row['name']+'/'+row['channel'];s=summary.setdefault(k,dict(count=0,min_delta=y-x,max_delta=y-x))
                        s['count']+=1;s['min_delta']=min(s['min_delta'],y-x);s['max_delta']=max(s['max_delta'],y-x)
        for i in range(26):
            prefix=[None]*9;hint=np.asarray(unpack_pose(old[i].sample(9))[:3])
            for t in range(8,-1,-1):
                hint=compatible(unpack_pose(new[i].sample(t))[:3],hint);prefix[t]=hint
            hint=np.asarray(unpack_pose(old[i].sample(25))[:3]);suffix=[]
            for t in range(26,47):
                hint=compatible(unpack_pose(new[i].sample(t))[:3],hint);suffix.append(hint)
            target=np.asarray(unpack_pose(entry[i].sample(0))[:3])
            d0=prefix[0]-target;d1=suffix[-1]-target
            if max(np.max(np.abs(d0)),np.max(np.abs(d1)))>.01:
                boundaries.append(dict(joint=i,name=profile['joints'][i]['name'],
                    prefix0_rotation=list(prefix[0]),suffix46_rotation=list(suffix[-1]),
                    target_rotation=list(target),prefix0_chart_delta=list(d0),suffix46_chart_delta=list(d1)))
        results[slot]=dict(first_native_differences=differences,all_changed_joint_channels=summary,
            unchanged_source_active_quarters=study['active_tackle_source'][slot],
            backward_prefix_forward_suffix_host_chart_boundaries=boundaries)
    report=dict(schema='blitz-V1-native-tackle-chart-and-terminal-boundary-diagnosis-v1',passed=True,
        outer_negative_sha256=sha(outer_raw),source_negative_sha256=sha(sr),inputs=files,results=results,
        source_or_packet_repaired=False,native_or_visual_acceptance=False,
        limits=['Chart replay starts from quantized candidate matrices; true-source V2 sampling still required.',
                'An equivalent +/-2pi endpoint can spin under a native transition blend; not excused as physical equality.'])
    out.mkdir(parents=True);(out/'chart-diagnosis.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':True,'results':results,'receipt_sha256':sha((out/'chart-diagnosis.json').read_bytes())}))


if __name__=='__main__':main()
