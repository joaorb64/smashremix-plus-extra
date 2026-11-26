"""Decoded real soles, unchanged links and catch/pull/held/throw joins."""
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
from scripts.scorpion.grab_data import GRABS,markers
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def support_sides(slot,frame):return 'L'if slot=='THROW_F'and 5<frame<GRABS[slot]['duration']else 'LR'


def active_limbs(slot,frame):return ('hand.R',)if slot=='GRAB'and GRABS[slot]['on']<=frame<GRABS[slot]['off']else ()


def audit(folder):
    folder=Path(folder).resolve();report=json.loads((folder/'authoring.json').read_text());profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
    if any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Canonical package changed during source study')
    size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];names={j['name']:j['index']for j in profile['joints']}
    cloud={n:joint_cloud(model,profile,names[n])for n in ('foot.L','foot.R','hand.R')};ground=worlds(decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26),0,profile)
    soles={s:float(transform(cloud['foot.'+s],ground[names['foot.'+s]])[:,1].min()*size)for s in 'LR'};bounds={}
    for name,points in cloud.items():
        center=np.rint((points.min(0)+points.max(0))/2);radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=names[name],engine_joint=profile['joints'][names[name]]['engine_id'],center_local_native=center.tolist(),radius_native=radius,actual_native_vertices=len(points),
            default_actor_size_baked_into_radius_once=True,minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))
    tracks={};clips={};max_support=0.;min_boot=math.inf;max_link=0.;joins=[]
    for slot,row in GRABS.items():
        entry=report['animation_reports'][slot]
        if entry['loop']or entry['duration_ticks']!=row['duration']or entry['markers']!=markers(slot):raise ValueError('Saved grab timing differs: '+slot)
        tracks[slot]=decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26);records=[];attachments=[]
        for frame in range(row['duration']+1):
            pose=worlds(tracks[slot],frame,profile);support=support_sides(slot,frame);actual={s:float(transform(cloud['foot.'+s],pose[names['foot.'+s]])[:,1].min()*size)for s in 'LR'}
            errors={s:actual[s]-soles[s]for s in support};max_support=max(max_support,*map(abs,errors.values()));min_boot=min(min_boot,*(actual[s]-soles[s]for s in 'LR'))
            records.append(dict(frame=frame,support_sides=list(support),sole_y=actual,support_difference=errors))
            for joint in profile['joints']:
                v=unpack_pose(tracks[slot][joint['index']].sample(frame))
                if max(abs(x-1)for x in v[6:])>1e-6:raise ValueError('Grab source changes a joint scale')
                if joint['index']not in profile['authoring']['translation_joints']:max_link=max(max_link,float(np.abs(np.asarray(v[3:6])-joint['bind_local']['translation']).max()))
            if frame in (0,row['duration'],row.get('release',-1),row.get('on',-1)):
                attachments.append(dict(frame=frame,desired_hand_joint_engine=16,hand_native_world=pose[names['hand.R']].tolist(),original_hidden29_native_world=pose[names['item_heavy']].tolist(),
                    measured_native_vertex_bounds=[(transform(cloud['hand.R'],pose[names['hand.R']])*size).min(0).tolist(),(transform(cloud['hand.R'],pose[names['hand.R']])*size).max(0).tolist()],
                    native_victim_attachment_verified=False))
        clips[slot]=dict(contacts=records,attachment_candidates=attachments)
    def compare(left,right,label):
        r=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(left,right));t=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(left,right))
        joins.append(dict(join=label,rotation_error=r,translation_error_native=t))
    for slot in GRABS:
        if slot=='GRAB' or slot.startswith('THROW_'):compare(worlds(tracks[slot],GRABS[slot]['duration'],profile),ground,slot+'→stance')
    compare(worlds(tracks['GRAB'],0,profile),ground,'stance→GRAB')
    compare(worlds(tracks['GRAB'],GRABS['GRAB']['on'],profile),worlds(tracks['GRAB_PULL'],0,profile),'search→pull')
    for slot in ('THROW_F','THROW_B'):compare(worlds(tracks['GRAB_PULL'],GRABS['GRAB_PULL']['duration'],profile),worlds(tracks[slot],0,profile),'held→'+slot)
    joins_pass=all(v['rotation_error']<=.004 and v['translation_error_native']<=.25 for v in joins)
    result=dict(schema='scorpion-grab-packed-audit-v1',default_actor_size=size,physical_bounds=bounds,clips=clips,joins=joins,joins_pass=joins_pass,
        maximum_support_sole_difference_native=max_support,minimum_grounded_boot_clearance_native=min_boot,maximum_fixed_link_translation_error_native=max_link,
        support_bound_native=2,native_attachment_and_target_ownership_pending=True,native_hidden29_source_contract_unchanged=True,
        pass_all=max_support<=2 and min_boot>=-2 and max_link<=.1251 and joins_pass)
    (folder/'packed-grab-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['pass_all']:raise ValueError('Native grab sole/link/join guard failed: '+json.dumps({n:result[n]for n in ('maximum_support_sole_difference_native','minimum_grounded_boot_clearance_native','maximum_fixed_link_translation_error_native','joins_pass')}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);r=audit(p.parse_args().output_dir)
    print(json.dumps({n:r[n]for n in ('maximum_support_sole_difference_native','minimum_grounded_boot_clearance_native','maximum_fixed_link_translation_error_native','joins_pass','physical_bounds')}))
