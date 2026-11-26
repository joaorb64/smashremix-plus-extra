"""Independent decoded boot contacts and actual fist/boot hit-volume bounds."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,display_triangles
from scripts.scorpion.attack_data import ATTACKS,markers
from scripts.scorpion.audit_specials import worlds,transform,joint_cloud
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def audit(folder):
    folder=Path(folder).resolve();report=json.loads((folder/'authoring.json').read_text())
    if any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Canonical package changed during source study')
    profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes();joints={j['name']:j['index'] for j in profile['joints']}
    size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    old=decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26);reference=worlds(old,0,profile)
    clouds={name:joint_cloud(model,profile,index) for name,index in joints.items() if name in ('hand.L','hand.R','foot.L','foot.R','pelvis','spine','neck','head')}
    soles={s:float(transform(clouds['foot.'+s],reference[joints['foot.'+s]])[:,1].min()*size) for s in 'LR'}
    bounds={}
    for name in {row['limb'] for row in ATTACKS.values()}:
        points=clouds[name];center=np.rint((points.min(0)+points.max(0))/2);radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=joints[name],engine_joint=profile['joints'][joints[name]]['engine_id'],center_local_native=center.tolist(),radius_native=radius,
            actual_native_vertices=len(points),default_actor_size_baked_into_radius_once=True,center_is_unscaled_hand_or_boot_local=True,
            minimum_native_margin=float(radius-np.linalg.norm(points-center,axis=1).max()*size))
    clips={};maximum_ground=0.;minimum_free_clearance=math.inf;maximum_link_error=0.
    for slot,row in ATTACKS.items():
        entry=report['animation_reports'][slot]
        if entry['duration_ticks']!=row['duration'] or entry['markers']!=markers(slot) or entry['loop']:raise ValueError('Source/tick contract differs: '+slot)
        tracks=decode_tracks((folder/'animations'/f'{slot}.bin').read_bytes(),26);contacts=[];reach=[];joins=[]
        for frame in range(row['duration']+1):
            pose=worlds(tracks,frame,profile);support='L' if row['limb']=='foot.R' and frame not in (0,row['duration']) else 'LR'
            actual={s:float(transform(clouds['foot.'+s],pose[joints['foot.'+s]])[:,1].min()*size) for s in 'LR'}
            errors={s:actual[s]-soles[s] for s in support};maximum_ground=max(maximum_ground,*map(abs,errors.values()))
            minimum_free_clearance=min(minimum_free_clearance,*(actual[s]-soles[s] for s in 'LR'))
            contacts.append(dict(frame=frame,support_sides=list(support),actual_native_sole_y=actual,support_difference=errors))
            for joint in profile['joints']:
                values=unpack_pose(tracks[joint['index']].sample(frame))
                if max(abs(v-1) for v in values[6:])>1e-6:raise ValueError('Attack changes limb scale')
                if joint['index'] not in profile['authoring']['translation_joints']:
                    maximum_link_error=max(maximum_link_error,float(np.abs(np.asarray(values[3:6])-joint['bind_local']['translation']).max()))
            if frame in (0,row['duration'],row.get('combo',-1)):
                joins.append(dict(frame=frame,rotation_error=max(float(np.abs(a[:3,:3]-b[:3,:3]).max()) for a,b in zip(pose,reference)),
                    translation_error_native=max(float(np.abs(a[:3,3]-b[:3,3]).max()) for a,b in zip(pose,reference))))
            if row['on']<=frame<row['off']:
                points=transform(clouds[row['limb']],pose[joints[row['limb']]])*size
                torso=np.concatenate([transform(clouds[n],pose[joints[n]]) for n in ('pelvis','spine','neck')])*size
                head=transform(clouds['head'],pose[joints['head']])*size
                reach.append(dict(frame=frame,forward_clearance_native=float(points[:,2].max()-torso[:,2].max()),
                    above_head_native=float(points[:,1].max()-head[:,1].max()),limb_vertical_bounds_native=[float(points[:,1].min()),float(points[:,1].max())]))
        clips[slot]=dict(contacts=contacts,active_reach=reach,joins=joins,physical_bound=bounds[row['limb']])
    joins_pass=all(v['rotation_error']<=.004 and v['translation_error_native']<=.25 for clip in clips.values() for v in clip['joins'])
    result=dict(schema='scorpion-original-A-packed-audit-v1',canonical_source_unchanged=True,default_actor_size=size,existing_stance_sole_y=soles,
        physical_bounds=bounds,clips=clips,maximum_support_sole_difference_native=maximum_ground,support_bound_native=2.,
        minimum_any_boot_clearance_from_existing_stance_native=minimum_free_clearance,maximum_fixed_link_translation_component_error_native=maximum_link_error,
        decoded_clips_all_nonlooping=True,source_or_gameplay_animation_imported=False,joins_pass=joins_pass,
        pass_all=maximum_ground<=2 and minimum_free_clearance>=-2 and maximum_link_error<=.1251 and joins_pass,
        manual_gameplay_unobserved=True)
    (folder/'packed-attack-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    if not result['pass_all']:raise ValueError('Packed foot/link/endpoint guard failed: '+json.dumps({k:result[k] for k in ('maximum_support_sole_difference_native','minimum_any_boot_clearance_from_existing_stance_native','maximum_fixed_link_translation_component_error_native','joins_pass')}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();r=audit(a.output_dir)
    print(json.dumps(dict(support_sole_error_native=r['maximum_support_sole_difference_native'],free_boot_clearance_native=r['minimum_any_boot_clearance_from_existing_stance_native'],bounds=r['physical_bounds'],joins_pass=r['joins_pass'])))
