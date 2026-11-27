"""Actual packed fractional-clock contact policy measurements, no actor snapping.

This is a geometry-policy analysis, not execution of a native draw callback.
Records model-native and world-scaled results separately without hiding the
existing two-native packing bound behind an automatically enlarged threshold.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington import fuller_roll_option as source
from scripts.skellington.audit_entry_contacts import matrix,native_vertices
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose
from scripts.skellington_humanoid.profile import load_profile,target


def clearances(points,faces):
    support=np.full(len(points),-np.inf)
    for triangle in faces:
        a,b,c=triangle[:,[0,2]];v0=b-a;v1=c-a;v2=points[:,[0,2]]-a
        det=v0[0]*v1[1]-v0[1]*v1[0]
        if abs(det)<1e-9:continue
        u=(v2[:,0]*v1[1]-v2[:,1]*v1[0])/det;v=(v0[0]*v2[:,1]-v0[1]*v2[:,0])/det
        inside=np.minimum(np.minimum(u,v),1-u-v)>=-1e-7
        heights=(1-u-v)*triangle[0,1]+u*triangle[1,1]+v*triangle[2,1]
        support=np.maximum(support,np.where(inside,heights,-np.inf))
    # Native entry rejoins the existing local stage plane when the hill sinks.
    support=np.maximum(support,0.)
    return points[:,1]-support


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--substeps',type=int,default=4);p.add_argument('--half-boundaries',action='store_true',help='Also measure just before and after every nearest-pose switch')
    a=p.parse_args();folder=a.study_dir.resolve()
    if not 1<=a.substeps<=64:raise ValueError('Use 1..64 subdivisions per native tick')
    manifest=json.loads((folder/'study.json').read_text());base.verify(manifest)
    if manifest.get('refinement_revision')!=source.REVISION:raise ValueError('Requires the qualified fuller source')
    raw=(folder/'hill-native-feasibility.bin').read_bytes();meta=manifest['native_prop'];lookup={base.runtime_xyz(v):i for i,v in enumerate(source.hill_vertices(0))}
    mapping=[lookup[struct.unpack_from('>hhh',raw,o)] for o in range(64,64+meta['vertex_buffer_bytes'],16)]
    offset=(struct.unpack_from('>I',raw,12)[0]&65535)*4;poses=[]
    for t in range(61):
        vertices=np.zeros((68,3))
        for i,index in enumerate(mapping):vertices[index]=struct.unpack_from('>hhh',raw,offset+(t*len(mapping)+i)*6)
        poses.append(vertices)
    profile=load_profile();body=(base.PACKAGE/'character.bin').read_bytes();tracks=decode_tracks((folder/'ENTRY_STUDY.bin').read_bytes(),26)
    feet={j['index']:native_vertices(body,target(body,profile['descriptor']['high_offset']+j['index']*44+4)) for j in profile['joints']if j['name'] in ('foot.L','foot.R')}
    default_size=struct.unpack_from('>f',(base.PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    indices=[f[:3] for i,f in enumerate(base.hill_faces())if i<48 and i%8<2]
    stats={policy:dict(minimum_model_clearance_native=math.inf,worst_frame=None,maximum_planted_sole_gap_native=-math.inf,worst_planted_gap_frame=None,minimum_world_by_size={str(s):math.inf for s in (.5,default_size,2.)}) for policy in ('floor','nearest','lerp-round')}
    records=[]
    clocks={i/a.substeps for i in range(48*a.substeps)}
    if a.half_boundaries:
        clocks.update(i+.5+delta for i in range(48) for delta in (-.0001,0,.0001))
    for t in sorted(clocks):
        lo=int(t);alpha=t-lo;native=[]
        for joint in profile['joints']:
            local=matrix(unpack_pose(tracks[joint['index']].sample(t)));parent=joint['parent'];native.append(local if parent is None else native[parent]@local)
        points=np.concatenate([(np.column_stack((q,np.ones(len(q))))@native[joint].T)[:,:3] for joint,q in feet.items()])
        candidates=dict(floor=poses[lo],nearest=poses[min(60,int(math.floor(t+.5)))],**{'lerp-round':np.rint(poses[lo]*(1-alpha)+poses[min(60,lo+1)]*alpha)})
        for policy,vertices in candidates.items():
            faces=[vertices[list(face)]for face in indices];all_clearances=clearances(points,faces);minimum=float(all_clearances.min());row=stats[policy]
            cursor=0
            for joint,q in feet.items():
                side=profile['joints'][joint]['name'][-1];sole=float(all_clearances[cursor:cursor+len(q)].min());cursor+=len(q)
                if not source.step(side,t)[2] and sole>row['maximum_planted_sole_gap_native']:
                    row['maximum_planted_sole_gap_native']=sole;row['worst_planted_gap_frame']=t
            if minimum<row['minimum_model_clearance_native']:row['minimum_model_clearance_native']=minimum;row['worst_frame']=t
            # Applying either saved-facing Y rotation/translation to BOTH
            # streams preserves the measured signed vertical separation.
            world={}
            for size in (.5,default_size,2.):
                values=[]
                for facing in (-1,1):
                    prefix=matrix((0,facing*math.pi/2,0,700,250,20,size,size,size))
                    wp=(np.column_stack((points,np.ones(len(points))))@prefix.T)[:,:3]
                    wf=[(np.column_stack((face,np.ones(3)))@prefix.T)[:,:3]for face in faces]
                    # Translate existing stage-plane reference consistently.
                    wp[:,1]-=250
                    for f in wf:f[:,1]-=250
                    values.append(float(clearances(wp,wf).min()))
                world[str(size)]=min(values);row['minimum_world_by_size'][str(size)]=min(row['minimum_world_by_size'][str(size)],min(values))
            records.append(dict(frame=t,policy=policy,minimum_model_clearance_native=minimum,minimum_world_by_size=world))
    for row in stats.values():
        row['model_guard_minus2_pass']=row['minimum_model_clearance_native']>=-2
        row['planted_gap_plus2_pass']=row['maximum_planted_sole_gap_native']<=2
        row['absolute_world_guard_minus2_by_size']={s:v>=-2 for s,v in row['minimum_world_by_size'].items()}
    result=dict(schema='skellington-fractional-actual-packed-contact-v1',entry_sha256=base.sha(folder/'ENTRY_STUDY.bin'),prop_sha256=base.sha(folder/'hill-native-feasibility.bin'),
        helper_sha256=base.sha(Path(__file__)),sampled_clocks=dict(start=0,end=max(clocks),substeps=a.substeps,half_boundary_epsilon=.0001 if a.half_boundaries else None,count=len(clocks)),actor_pose_always_actual_fractional_decode=True,
        actor_snapped=False,old_model_guard_native=-2,world_guard_is_model_guard_times_actual_size=True,actual_default_size=default_size,both_facing_prefixes_and_sizes_measured=True,
        actual_native_draw_callback_not_yet_executed=True,policies=stats,samples=records)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');base.verify(manifest)
    print(json.dumps({k:v for k,v in result.items()if k!='samples'}))


if __name__=='__main__':main()
