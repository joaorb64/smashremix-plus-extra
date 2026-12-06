"""Check Bomberman's packed strike directions and flat-floor boot contact.

Only native body vertices and decoded figatree channels drive these positions.
The source motion author, Blender Actions and source pose formulas are unused.
This is a bounded CPU pose check, not stage physics, hitboxes or GPU evidence.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import yaml

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF

# Reviewed source face/toes point +Z. Joint indices are native descriptor
# indices, before the fighter's four special common joints are added.
CONTACTS=(('JAB1',12,5,'forward'),('JAB2',6,7,'forward'),
          ('JAB3',12,9,'forward'),('FTILT',12,8,'forward'),
          ('FSMASH',12,14,'forward'),('DASH_ATTACK',18,10,'forward'),
          ('FAIR',18,12,'forward'),('KICK_GROUND',18,9,'forward'),
          ('BAIR',23,10,'backward'),('UAIR',18,10,'upward'))
GROUND=('IDLE','WALK','RUN','DASH','BRAKE','TURN','RUN_TURN','JUMP_SQUAT',
        'LAND','LAND_SPECIAL','CROUCH_DOWN','CROUCH','CROUCH_UP',
        'NSP_GROUND','DSP_GROUND','KICK_GROUND','JAB1','JAB2','JAB3',
        'DASH_ATTACK','FTILT','UTILT','DTILT','FSMASH','USMASH','DSMASH',
        'GRAB','THROW_F','THROW_B','TAUNT','VICTORY','LOSE','ENTRY')
CADENCE={'WALK':64,'RUN':32,'DASH':16}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def worlds(f,decoded):
    """Native local channel composition, using actual packed/rest values."""
    joints=f.details['hi']['joints'];frames=decoded['frames']
    world=np.zeros((frames,len(joints),4,4),dtype=np.float64)
    for j in joints:
        rest=JA.rest_values(j);channels=decoded['values'].get(f'joint_{j.index:02d}',{})
        values={k:np.asarray(channels.get(k,[v]*frames))for k,v in rest.items()}
        if any(len(v)!=frames for v in values.values()):raise ValueError('Truncated native channel')
        # Assemble all ticks in one batch; this is the decoder's native ZYX
        # matrix order, not an approximation from the authored world deltas.
        local=np.zeros((frames,4,4));local[:,3,3]=1
        for t in range(frames):
            local[t,:3,:3]=MF.rot_zyx(values['rx'][t],values['ry'][t],values['rz'][t])*[
                values['sx'][t],values['sy'][t],values['sz'][t]]
        local[:,:3,3]=np.stack([values[k]for k in ('tx','ty','tz')],axis=1)
        world[:,j.index]=local if j.parent is None else world[:,j.parent]@local
    return world


def audit(package):
    package=Path(package).resolve();profile_raw=(package/'profile.json').read_bytes()
    profile=json.loads(profile_raw)
    if profile['schema']!='bomberman-mario-25-v1':raise ValueError('Unreviewed native rig profile')
    cfg=yaml.safe_load((package/'config.yaml').read_text());offsets=cfg['offsets']
    mi,me=[int(str(v),16)for v in offsets['main']]
    ci,ce=[int(str(v),16)for v in offsets['character']]
    if ce!=0x3FFFC:raise ValueError('Unexpected external body dependencies')
    f=MF.load(package/'main.bin',package/'character.bin',mi,me,ci)
    joints=f.details['hi']['joints']
    if len(joints)!=25 or len(profile['joints'])!=25:raise ValueError('Native25 joint contract changed')
    for j,row in zip(joints,profile['joints']):
        if j.index!=row['index']or j.parent!=row['parent']:
            raise ValueError('Profile/native joint ownership mismatch')
        if np.max(np.abs(j.world-np.array(row['world'])))>1e-4:
            raise ValueError('Profile/native bind pose mismatch')
    geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    feet={}
    for joint in (18,23):
        points=sorted({tuple(corner[1])for tri in geo.tris if tri.joint==joint for corner in tri.corners if corner[0]==joint})
        if not points:raise ValueError('Native boot has no decoded rigid vertices')
        feet[joint]=np.c_[np.asarray(points),np.ones(len(points))]
    sources_raw=(package/'animation_sources.json').read_bytes();sources=json.loads(sources_raw)['owned']
    clips={};identities={};fail=[]
    selected=set(GROUND)|{row[0]for row in CONTACTS}|{'DAIR'}
    for slot in sorted(selected):
        meta=sources[slot];raw=(package/'animations'/f'{slot}.bin').read_bytes()
        if sha(raw)!=meta['sha256']:raise ValueError('Packed animation differs from its manifest:'+slot)
        decoded=FT.load(f,raw,flags=meta['flags'])
        if decoded.get('note')or decoded['frames']!=meta['frames']or decoded['frames']!=meta['ticks']+1:
            raise ValueError('Malformed native figatree:'+slot)
        clips[slot]=worlds(f,decoded)
        identities[slot]=dict(sha256=sha(raw),frames=decoded['frames'],ticks=decoded['frames']-1,flags=meta['flags'])
    contacts=[]
    for slot,joint,tick,direction in CONTACTS:
        neutral=clips[slot][0,joint,:3,3];contact=clips[slot][tick,joint,:3,3];delta=contact-neutral
        actual=float(delta[1]if direction=='upward'else delta[2])
        passed=actual< -20 if direction=='backward'else actual>20
        if not passed:fail.append('strike direction:'+slot)
        contacts.append(dict(clip=slot,joint=joint,tick=tick,direction=direction,
                             neutral_anchor=neutral.tolist(),contact_anchor=contact.tolist(),
                             delta=delta.tolist(),required_delta='<-20'if direction=='backward'else'>20',passed=passed))
    tuck=clips['DAIR'][7,18,:3,3];stamp=clips['DAIR'][13,18,:3,3]
    descent=float(tuck[1]-stamp[1]);dair_pass=descent>8
    if not dair_pass:fail.append('DAIR tuck-to-stamp descent')
    ground=[]
    for slot in GROUND:
        by_foot={j:np.min(np.einsum('tij,vj->tvi',clips[slot][:,j],v)[:,:,1],axis=1)for j,v in feet.items()}
        low=np.minimum(by_foot[18],by_foot[23]);worst=int(np.argmax(np.abs(low)))
        bad=np.flatnonzero(np.abs(low)>2.)
        if len(bad):fail.append('flat-floor boot contact:'+slot)
        ground.append(dict(clip=slot,frames=len(low),floor_y=0.,tolerance=2.,
                           passed=len(bad)==0,failed_frames=len(bad),worst_tick=worst,
                           worst_minimum_y=float(low[worst]),min_y=float(min(low)),max_y=float(max(low)),
                           per_tick_lowest_boot_y=low.tolist()))
    cadence=[]
    for slot,ticks in CADENCE.items():
        actual=len(clips[slot])-1;passed=actual==ticks
        if not passed:fail.append('native cadence:'+slot)
        cadence.append(dict(clip=slot,expected_ticks=ticks,actual_ticks=actual,passed=passed))
    return dict(schema='bomberman-packed-pose-contacts-v1',package=str(package),passed=not fail,failures=fail,
                main_sha256=sha(f.main),character_sha256=sha(f.char),profile_sha256=sha(profile_raw),
                animation_sources_sha256=sha(sources_raw),fixture_sha256=sha(Path(__file__).read_bytes()),
                native_joint_count=len(joints),static_triangles=len(geo.tris),
                native_boot_vertex_counts={str(j):len(v)for j,v in feet.items()},forward_axis='+Z',
                contacts=contacts,dair=dict(joint=18,tuck_tick=7,stamp_tick=13,tuck=tuck.tolist(),stamp=stamp.tolist(),
                                          descent=descent,required_descent='>8',passed=dair_pass),
                ground_clips=ground,cadence=cadence,animations=identities,
                total_ground_frames=sum(len(clips[s])for s in GROUND),
                limits=['actual packed channels evaluated by generic CPU decoder; native MIPS parser not executed',
                        'joint anchors are contact targets; actual hitbox reach and opponent collision not executed',
                        'boot vertices test a flat model-space floor, without stage IK or fighter motion',
                        'no source pose sampling, native GPU rendering or live gameplay'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();report=audit(args.package);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in ('passed','static_triangles','total_ground_frames','failures')}))
    raise SystemExit(0 if report['passed']else 1)
