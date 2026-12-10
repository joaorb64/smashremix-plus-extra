"""Small read-only packed locomotion/tackle boundary audit, not gameplay.

Uses the existing strict Blitz26 linear codec. Joint-origin and rotation deltas
are model-space diagnostics; they are not sole contacts, source-scene samples
or proof of the native constructor's exact entry/exit animation clock.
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
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose

SLOTS=('IDLE','WALK','RUN','DASH','RUN_BRAKE','TURN','TURN_RUN','JUMP_SQUAT',
       'JUMP','JUMP_BACK','JUMP_AERIAL','JUMP_AERIAL_BACK','FALL','LANDING',
       'FALL_SPECIAL','LANDING_SPECIAL','DSP_GROUND','DSP_AIR')


def sha(raw):return hashlib.sha256(raw).hexdigest()


def rotation(x,y,z):
    sx,cx,sy,cy,sz,cz=math.sin(x),math.cos(x),math.sin(y),math.cos(y),math.sin(z),math.cos(z)
    return np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                     [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])


def pose(tracks,joints,tick):
    worlds=[];locals_=[]
    for j in joints:
        v=unpack_pose(tracks[j['index']].sample(tick))
        if any(x is None for x in v):raise ValueError('Complete initial native TRS required')
        m=np.eye(4);m[:3,:3]=rotation(*v[:3])*v[6:];m[:3,3]=v[3:6]
        locals_.append(m);worlds.append(m if j['parent'] is None else worlds[j['parent']]@m)
    return np.array(worlds),np.array(locals_)


def difference(left,right,joints):
    a,al=left;b,bl=right;distance=np.linalg.norm(a[:,:3,3]-b[:,:3,3],axis=1)
    i=int(np.argmax(distance));angles=[]
    for x,y in zip(al,bl):
        xr=x[:3,:3]/np.linalg.norm(x[:3,:3],axis=0);yr=y[:3,:3]/np.linalg.norm(y[:3,:3],axis=0)
        angles.append(math.acos(float(np.clip((np.trace(xr.T@yr)-1)/2,-1,1))))
    k=int(np.argmax(angles))
    return dict(maximum_joint_origin_delta=float(distance[i]),worst_joint=joints[i]['name'],
        maximum_local_rotation_degrees=math.degrees(angles[k]),worst_local_rotation_joint=joints[k]['name'],
        selected_joint_origin_deltas={j['name']:float(distance[j['index']]) for j in joints
            if j['name'] in ('pelvis','spine','head','hand.L','hand.R','foot.L','foot.R')})


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();package=a.source_package.absolute();out=a.output.absolute()
    if out.exists() or package==out or package in out.parents or out in package.parents:
        raise ValueError('Fresh output disjoint from source package required')
    profile=json.loads((package/'profile.json').read_bytes());joints=profile['joints']
    if len(joints)!=26:raise ValueError('Exact Blitz26 profile required')
    watched={n:sha((package/n).read_bytes()) for n in ('blitz.blend','profile.json','animation_sources.json','config.yaml','main.bin','character.bin','main.asm','BlitzDSP.asm','BlitzLocomotion.asm','moves_data.asm','uniforms.bin','uniforms.json')}
    clips={};report=dict(schema='blitz-packed-movement-boundaries-v1',passed=False,space='Model runtime units; no actor TopN/physics/Size applied',clips={},boundaries={})
    for slot in SLOTS:
        raw=(package/f'animations/{slot}.bin').read_bytes();watched[f'animations/{slot}.bin']=sha(raw)
        tracks=decode_tracks(raw,26);duration=next(iter(tracks.values())).duration
        if set(tracks)!=set(range(26)):raise ValueError('Complete Blitz26 body tracks required')
        clips[slot]=(tracks,duration);points=[pose(tracks,joints,t)[0] for t in range(duration+1)]
        report['clips'][slot]=dict(duration=duration,loop=next(iter(tracks.values())).loop,bytes=len(raw),sha256=sha(raw),
            pelvis_Y_range=[min(float(w[1,1,3]) for w in points),max(float(w[1,1,3]) for w in points)],
            pelvis_Z_range=[min(float(w[1,2,3]) for w in points),max(float(w[1,2,3]) for w in points)])
    def get(slot,t):return pose(clips[slot][0],joints,clips[slot][1] if t=='end' else t)
    pairs=(('IDLE',0,'DASH',0),('DASH','end','RUN',0),('RUN',0,'RUN_BRAKE',0),
        ('RUN_BRAKE','end','IDLE',0),('IDLE',0,'JUMP_SQUAT',0),('JUMP_SQUAT','end','JUMP',0),
        ('JUMP','end','FALL',0),('JUMP_BACK','end','FALL',0),('JUMP_AERIAL','end','FALL',0),
        ('FALL','end','LANDING',0),('LANDING','end','IDLE',0),('LANDING_SPECIAL','end','IDLE',0),
        ('IDLE',0,'DSP_GROUND',0),('DSP_GROUND','end','IDLE',0),('FALL',0,'DSP_AIR',0),('DSP_AIR','end','FALL',0))
    for x,t,y,u in pairs:report['boundaries'][f'{x}@{t}->{y}@{u}']=difference(get(x,t),get(y,u),joints)
    for target in ('RUN_BRAKE','DSP_GROUND'):
        values=[difference(get('RUN',i),get(target,0),joints) for i in range(clips['RUN'][1])]
        report['boundaries'][f'RUN@any_integer_phase->{target}@0']=dict(minimum=max(0.,min(v['maximum_joint_origin_delta'] for v in values)),
            maximum=max(v['maximum_joint_origin_delta'] for v in values),actual_native_entry_phase_not_proved=True)
    attr=profile['engine']['attribute_offset'];main=(package/'main.bin').read_bytes()
    import struct
    report['raw_Main_attributes']=dict(offset=attr,run_speed_plus30=struct.unpack_from('>f',main,attr+0x30)[0],
        config_processor_overrides_or_native_actor_speed_not_evaluated=True)
    report['source_inventory_SHA256']=watched
    report.update(passed=all(sha((package/n).read_bytes())==h for n,h in watched.items()),
        source_scene_opened_or_changed=False,native_or_GPU_or_gameplay_acceptance=False,
        limits=['Existing codec validates installed26-track linear packets only; source Action census and parity need Blender.',
            'Boundary comparisons are authored/model-space, not exact native transition clock proof. Running can enter at multiple phases.',
            'Joint origins are not visible mesh vertices or planted soles. No contact, travel-speed or gameplay-feel claim.'])
    out.mkdir(parents=True);(out/'packed-boundaries.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if not report['passed']:raise ValueError('Read-only source inputs changed')
    print(json.dumps(dict(passed=True,output=str(out/'packed-boundaries.json'),clips=len(clips),boundaries=report['boundaries'])))


if __name__=='__main__':main()
