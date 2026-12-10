"""Light, read-only inspection of Boris's actual installed sampled packets.

This decodes the declared native16 subset and evaluates ideal rigid matrices.
It does not open Blender, execute MIPS, infer a native transition clock, or
decide that a measured pose discontinuity is an aesthetic/gameplay failure.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.humanoid.animation import decode_tracks, unpack_pose

SOURCE = 'b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286'
PROFILE = '1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {x.relative_to(p).as_posix():sha(x) for x in sorted(p.rglob('*')) if x.is_file()}


def local(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz = values
    cx,sx_,cy,sy_,cz,sz_ = math.cos(rx),math.sin(rx),math.cos(ry),math.sin(ry),math.cos(rz),math.sin(rz)
    x=np.array([[1,0,0],[0,cx,-sx_],[0,sx_,cx]])
    y=np.array([[cy,0,sy_],[0,1,0],[-sy_,0,cy]])
    z=np.array([[cz,-sz_,0],[sz_,cz,0],[0,0,1]])
    m=np.eye(4);m[:3,:3]=z@y@x@np.diag([sx,sy,sz]);m[:3,3]=[tx,ty,tz]
    return m


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('--package',type=Path,default=ROOT/'extra_characters/Boris')
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();package=a.package.resolve();output=a.output.resolve()
    if output.exists() or not output.is_relative_to(ROOT/'artifacts/boris') or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored report path required')
    before=inventory(package)
    if before['boris.blend']!=SOURCE or before['profile.json']!=PROFILE:
        raise ValueError('This inspection is scoped to the actual current Boris source/profile')
    profile=json.loads((package/'profile.json').read_bytes());bindings=json.loads((package/'animation_sources.json').read_bytes())
    if len(profile['joints'])!=26 or len(bindings)!=82:
        raise ValueError('Expected current26-joint/82-binding subject')
    clips={};summaries={}
    for slot,binding in bindings.items():
        path=package/'animations'/f'{slot}.bin';tracks=decode_tracks(path.read_bytes(),26)
        if set(tracks)!=set(range(26)) or len({t.duration for t in tracks.values()})!=1:
            raise ValueError('Incomplete or unequal26-track domain: '+slot)
        if any(t.loop is not binding['loop'] for t in tracks.values()):
            raise ValueError('Packet loop mode differs from active binding: '+slot)
        if any(any(x is None for x in t.initial+t.final) for t in tracks.values()):
            raise ValueError('Missing explicit initial/final native channel: '+slot)
        if binding['loop'] and any(t.initial!=t.final for t in tracks.values()):
            raise ValueError('Serialized loop endpoint differs: '+slot)
        duration=tracks[0].duration
        if 'duration_ticks'in binding and duration!=binding['duration_ticks']:
            raise ValueError('Retimed native duration differs: '+slot)
        clips[slot]=tracks
        summaries[slot]=dict(action=binding['action'],bytes=path.stat().st_size,sha256=before[f'animations/{slot}.bin'],
            duration=duration,loop=binding['loop'],source_range={k:binding[k]for k in('start','end','duration_ticks')if k in binding})
    def worlds(slot,tick):
        out=[]
        for joint in profile['joints']:
            m=local(unpack_pose(clips[slot][joint['index']].sample(tick)))
            out.append(m if joint['parent']is None else out[joint['parent']]@m)
        return out
    def comparison(sa,ta,sb,tb,scope):
        wa,wb=worlds(sa,ta),worlds(sb,tb);positions=[float(np.linalg.norm(x[:3,3]-y[:3,3]))for x,y in zip(wa,wb)]
        k=max(range(26),key=positions.__getitem__)
        return dict(from_slot=sa,from_tick=ta,to_slot=sb,to_tick=tb,scope=scope,
            maximum_joint_origin_delta=positions[k],maximum_joint=profile['joints'][k]['name'],
            pelvis_vertical_delta=float(wb[1][1,3]-wa[1][1,3]),
            hand_origin_deltas={profile['joints'][i]['name']:positions[i]for i in(6,12)},
            foot_origin_deltas={profile['joints'][i]['name']:positions[i]for i in(19,24)})
    joins=[]
    for s,t,d,u in [('DASH',0,'IDLE',0),('DASH',16,'RUN',0),('DASH',29,'IDLE',0),
            ('RUN_BRAKE',0,'RUN',0),('RUN_BRAKE',30,'IDLE',0),('JUMP_SQUAT',0,'IDLE',0),
            ('JUMP_SQUAT',4,'JUMP',0),('JUMP',35,'FALL',0),('JUMP_BACK',40,'FALL',0),
            ('JUMP_AERIAL',50,'FALL',0),('JUMP_AERIAL_BACK',35,'FALL',0),('LANDING',11,'IDLE',0)]:
        joins.append(comparison(s,t,d,u,'Declared pose boundary; native dispatch/loading convention not executed'))
    chains=[]
    for s,t,d in [('JAB1',9,'JAB2'),('JAB2',11,'JAB3'),('JAB3',16,'RAPID_START')]:
        chains.append(comparison(s,t,d,0,'First scripted chain-open pose versus successor initial packet; actual accepted-input/status clock remains unproved'))
    for s,d in [('RAPID_START','RAPID_LOOP'),('RAPID_LOOP','RAPID_END')]:
        chains.append(comparison(s,summaries[s]['duration'],d,0,'Packet endpoint comparison only; actual rapid dispatch boundary remains unproved'))
    scale=float(np.linalg.norm(np.asarray(profile['authoring_to_runtime'])[:,2]))
    idle=worlds('IDLE',0)
    contacts=[]
    for slot,tick in [('JAB1',5),('JAB1',9),('JAB2',4),('JAB2',11),('JAB3',5),('JAB3',16),('DTILT',8)]:
        w=worlds(slot,tick)
        contacts.append(dict(slot=slot,tick=tick,pelvis_vertical_model_units=float(w[1][1,3]),
            pelvis_change_from_Idle=float(w[1][1,3]-idle[1][1,3]),
            equivalent_authoring_meters=float((w[1][1,3]-idle[1][1,3])/scale),
            hand_origins={profile['joints'][i]['name']:[float(v)for v in w[i][:3,3]]for i in(6,12)}))
    report=dict(schema='boris-current82-codec-and-pose-join-inspection-v1',codec_inspection_passed=True,
        source_SHA=SOURCE,profile_SHA=PROFILE,complete_package_RAW=before,physical_files=len(before),
        current82=summaries,declared_pose_joins=joins,scripted_chain_pose_comparisons=chains,measured_contacts=contacts,
        units='Unscaled native model coordinates; authoring equivalents use the existing profile transform, not actor/world Size.',
        native_CPU_or_Blender_or_source_sampling=False,live_pop_or_gameplay_cause_proved=False,
        proposed_kick_or_gameplay_or_source_change=False,all_inputs_unchanged=inventory(package)==before,
        helper_sha256=sha(Path(__file__)),codec_sha256=sha(ROOT/'scripts/humanoid/animation.py'))
    if not report['all_inputs_unchanged']:raise ValueError('Read-only inputs changed')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb')as stream:stream.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(output),sha256=sha(output),packets=len(clips),physical_files=len(before),
        chain_comparisons=chains,contacts=contacts),indent=2))


if __name__=='__main__':main()
