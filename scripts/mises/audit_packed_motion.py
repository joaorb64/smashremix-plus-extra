"""Measure real packed boots/book, independently of authored pose targets."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import PACKAGE,display_triangles,sha
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def matrix(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values;a,b,c=math.sin(rx),math.sin(ry),math.sin(rz);x,y,z=math.cos(rx),math.cos(ry),math.cos(rz)
    result=np.array([[y*z,a*b*z-x*c,x*b*z+a*c,tx],[y*c,a*b*c+x*z,x*b*c-a*z,ty],[-b,a*y,x*y,tz],[0,0,0,1]],float)
    result[:3,:3]*=np.asarray((sx,sy,sz))[None,:];return result


def worlds(tracks,frame,profile):
    out=[]
    for joint in profile['joints']:
        local=matrix(unpack_pose(tracks[joint['index']].sample(frame)));out.append(local if joint['parent'] is None else out[joint['parent']]@local)
    return out


def cloud(model,profile,joint):
    field=profile['descriptor']['high_offset']+joint*44+4;display=(struct.unpack_from('>I',model,field)[0]&65535)*4
    return np.array(sorted(set(v[:3] for tri in display_triangles(model,display) for v in tri)),float)


def transform(points,matrix):return points@matrix[:3,:3].T+matrix[:3,3]


def audit(folder):
    report=json.loads((folder/'authoring.json').read_text());profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes()
    default=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    if default!=report['actual_book']['actual_default_size']:raise ValueError('Actual source default size changed')
    feet={s:next(j['index'] for j in profile['joints'] if j['name']=='foot.'+s) for s in 'LR'}
    points={s:cloud(model,profile,j) for s,j in feet.items()};idle=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile)
    baseline={s:float(transform(points[s],idle[j])[:,1].min()*default) for s,j in feet.items()};ground={};book={};radius=report['actual_book']['hitbox_radius']
    for slot,entry in report['animation_reports'].items():
        path=folder/'animations'/f'{slot}.bin';tracks=decode_tracks(path.read_bytes(),26);rows=[];coverage=[]
        if slot in ('NSP_GROUND','NSP_AIR','LANDING_SPECIAL','USP_GROUND'):
            for frame in range(entry['duration_ticks']+1 if slot!='USP_GROUND' else entry['markers']['LAUNCH']):
                pose=worlds(tracks,frame,profile);values={s:float(transform(points[s],pose[j])[:,1].min()*default) for s,j in feet.items()}
                rows.append(dict(frame=frame,sole_y=values,difference_from_installed_idle={s:values[s]-baseline[s] for s in feet}))
            ground[slot]=dict(records=rows,maximum_absolute_native_difference=max(abs(v) for row in rows for v in row['difference_from_installed_idle'].values()))
        if slot.startswith('NSP_'):
            actual=np.array(report['actual_book']['local_vertices'],float);center=np.array(report['actual_book']['hitbox_center'],float)
            for frame in range(entry['markers']['HIT_1_ON'],entry['markers']['HIT_1_OFF']):
                pose=worlds(tracks,frame,profile);hand=pose[report['actual_book']['joint_index']]
                for facing in (-1,1):
                    for size in (.5,1.,2.):
                        prefix=matrix((0,facing*math.pi/2,0,400,600,-120,default*size,default*size,default*size))
                        full=prefix@hand;vertices=transform(actual,full);point=transform(center[None,:],full)[0];maximum=float(np.linalg.norm(vertices-point,axis=1).max())
                        margin=radius*size-maximum
                        if margin<0:raise ValueError('Actual packed book protrudes beyond its physical hit sphere')
                        coverage.append(dict(frame=frame,facing=facing,optional_size=size,maximum_vertex_distance=maximum,radius=radius*size,margin=margin))
            book[slot]=dict(records=coverage,all_actual_vertices_inside=True,minimum_margin_native=min(r['margin'] for r in coverage),actual_default_size_baked_once=default)
    result=dict(schema='mises-packed-motion-audit-v1',installed_model_sha256=sha(PACKAGE/'character.bin'),actual_size=default,
        baseline_installed_idle_sole_y=baseline,ground_contacts=ground,physical_book_coverage=book,
        ground_difference_bound_native=2.,ground_contact_pass=all(v['maximum_absolute_native_difference']<=2 for v in ground.values()),
        ground_measure_is_comparison_not_floor_clamp=True,book_radius_does_not_assume_native_melee_scales_default_size=True,
        compiled_native_prefix_and_radius_behavior_still_requires_capture=True)
    (folder/'packed-motion-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--require-ground',action='store_true');a=p.parse_args();r=audit(a.output_dir.resolve())
    print(json.dumps(dict(ground={k:v['maximum_absolute_native_difference'] for k,v in r['ground_contacts'].items()},book={k:v['minimum_margin_native'] for k,v in r['physical_book_coverage'].items()})))
    if a.require_ground and not r['ground_contact_pass']:raise ValueError('Actual packed ground contact exceeds unchanged two-native-unit bound')
