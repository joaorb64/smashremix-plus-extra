"""Decoded grounded soles, fixed links, phase directions and actual limb data."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.audit_specials import worlds,transform,joint_cloud
from scripts.scorpion.combat_data import COMBAT,AERIALS,markers
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def support_sides(slot,frame,duration):
    if slot in AERIALS:return ''
    if slot=='FSMASH'and frame not in (0,duration):return 'L'
    if slot=='DSMASH'and 8<frame<20:return 'L'
    if slot=='DSMASH'and 20<frame<duration:return 'R'
    return 'LR'


def active_limbs(slot,frame):
    row=COMBAT[slot]
    for phase,(on,off)in enumerate(row['windows']):
        if on<=frame<off:return (row['limbs'][phase],)if slot=='DSMASH'else row['limbs']
    return ()


def audit(folder):
    folder=Path(folder).resolve();report=json.loads((folder/'authoring.json').read_text());profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
    if any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Canonical package changed')
    names={j['name']:j['index']for j in profile['joints']};size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    cloud={n:joint_cloud(model,profile,names[n])for n in ('foot.L','foot.R','hand.L','hand.R','head','pelvis','spine','neck')}
    ground=worlds(decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26),0,profile)
    soles={s:float(transform(cloud['foot.'+s],ground[names['foot.'+s]])[:,1].min()*size)for s in 'LR'};bounds={}
    for name in ('foot.L','foot.R','hand.L','hand.R'):
        points=cloud[name];center=np.rint((points.min(0)+points.max(0))/2);radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=names[name],engine_joint=profile['joints'][names[name]]['engine_id'],center_local_native=center.tolist(),radius_native=radius,actual_native_vertices=len(points),
            default_actor_size_baked_into_radius_once=True,minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))
    clips={};max_support=0.;min_boot=math.inf;max_link=0.;all_joins=True
    for slot,row in COMBAT.items():
        entry=report['animation_reports'][slot]
        if entry['loop']or entry['duration_ticks']!=row['duration']or entry['markers']!=markers(slot):raise ValueError('Combat source timing differs: '+slot)
        tracks=decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26);first=worlds(tracks,0,profile);records=[];reach=[];joins=[]
        for frame in range(row['duration']+1):
            pose=worlds(tracks,frame,profile);support=support_sides(slot,frame,row['duration'])
            actual={s:float(transform(cloud['foot.'+s],pose[names['foot.'+s]])[:,1].min()*size)for s in 'LR'}
            errors={s:actual[s]-soles[s]for s in support}
            if errors:max_support=max(max_support,*map(abs,errors.values()))
            if slot not in AERIALS:min_boot=min(min_boot,*(actual[s]-soles[s]for s in 'LR'))
            records.append(dict(frame=frame,support_sides=list(support),sole_y=actual,support_difference=errors))
            for joint in profile['joints']:
                v=unpack_pose(tracks[joint['index']].sample(frame))
                if max(abs(x-1)for x in v[6:])>1e-6:raise ValueError('Combat changes joint scale')
                if joint['index']not in profile['authoring']['translation_joints']:max_link=max(max_link,float(np.abs(np.asarray(v[3:6])-joint['bind_local']['translation']).max()))
            if frame in (0,row['duration']):
                reference=first if slot in AERIALS else ground
                # Landing begins in a planted crouch; only its recovery is an
                # exact stance endpoint. Air endpoints use that same clip's
                # explicit inherited angular baseline, without floor clamps.
                if not slot.startswith('LANDING_')or frame==row['duration']:
                    r=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(pose,reference));t=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(pose,reference))
                    joins.append(dict(frame=frame,rotation_error=r,translation_error_native=t));all_joins&=r<=.004 and t<=.25
            for limb in active_limbs(slot,frame):
                points=transform(cloud[limb],pose[names[limb]])*size;torso=np.concatenate([transform(cloud[n],pose[names[n]])for n in ('pelvis','spine','neck')])*size;head=transform(cloud['head'],pose[names['head']])*size
                reach.append(dict(frame=frame,limb=limb,forward_clearance_native=float(points[:,2].max()-torso[:,2].max()),rear_clearance_native=float(torso[:,2].min()-points[:,2].min()),
                    above_head_native=float(points[:,1].max()-head[:,1].max()),vertical_bounds_native=[float(points[:,1].min()),float(points[:,1].max())]))
        clips[slot]=dict(contacts=records,active_reach=reach,joins=joins)
    result=dict(schema='scorpion-combat-packed-audit-v1',canonical_package_unchanged=True,default_actor_size=size,actual_native_body_sha256=sha(PACKAGE/'character.bin'),
        physical_bounds=bounds,baseline_sole_y=soles,clips=clips,maximum_support_sole_difference_native=max_support,minimum_grounded_boot_clearance_native=min_boot,
        support_bound_native=2,maximum_fixed_link_translation_error_native=max_link,joins_pass=all_joins,pass_all=max_support<=2 and min_boot>=-2 and max_link<=.1251 and all_joins,
        airborne_boots_not_floor_clamped=True,manual_gameplay_unobserved=True)
    (folder/'packed-combat-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['pass_all']:raise ValueError('Combat native soles/link/joins failed: '+json.dumps({n:result[n]for n in ('maximum_support_sole_difference_native','minimum_grounded_boot_clearance_native','maximum_fixed_link_translation_error_native','joins_pass')}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();r=audit(a.output_dir)
    print(json.dumps({n:r[n]for n in ('physical_bounds','maximum_support_sole_difference_native','minimum_grounded_boot_clearance_native','joins_pass')}))
