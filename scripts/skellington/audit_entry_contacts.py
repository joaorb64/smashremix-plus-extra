"""Read actual packed boots against actual packed hill triangles (no Blender).

Both geometry streams share model-native coordinates before the same proposed
TopN matrix. The hill never inherits the actor descriptor's root bind twice.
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
from scripts.skellington import refine_entrance as refined
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose
from scripts.skellington_humanoid.profile import load_profile,target


def matrix(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values
    a,b,c=math.cos(rx),math.cos(ry),math.cos(rz);d,e,f=math.sin(rx),math.sin(ry),math.sin(rz)
    return np.array(((b*c*sx,(d*e*c-a*f)*sy,(a*e*c+d*f)*sz,tx),
        (b*f*sx,(d*e*f+a*c)*sy,(a*e*f-d*c)*sz,ty),(-e*sx,d*b*sy,a*b*sz,tz),(0,0,0,1)))


def native_vertices(data,display):
    points=[];active=set()
    def walk(start):
        if start in active:raise ValueError('Recursive native boot display')
        active.add(start)
        for address in range(start,len(data)-7,8):
            first,second=struct.unpack_from('>II',data,address);op=first>>24
            if op==1:
                count=first>>12&255;offset=(second&65535)*4
                if not 0<count<=30 or offset+count*16>len(data):raise ValueError('Native boot Vtx outside body')
                points.extend(struct.unpack_from('>hhh',data,offset+i*16) for i in range(count))
            elif op==0xDE:
                walk((second&65535)*4)
                if first>>16&255:active.remove(start);return
            elif op==0xDF:active.remove(start);return
            elif op in (0xDA,0xD8):raise ValueError('Unexpected matrix in actual boot display')
        raise ValueError('Unterminated native boot display')
    walk(display);return np.array(sorted(set(points)))


def height(point,triangle):
    a,b,c=triangle[:,[0,2]];v=point[[0,2]];v0=b-a;v1=c-a;v2=v-a
    determinant=v0[0]*v1[1]-v0[1]*v1[0]
    if abs(determinant)<1e-9:raise ValueError('Vertical/degenerate walking top triangle')
    u=(v2[0]*v1[1]-v2[1]*v1[0])/determinant;w=(v0[0]*v2[1]-v0[1]*v2[0])/determinant
    if min(u,w,1-u-w)<-1e-7:return None
    return (1-u-w)*triangle[0,1]+u*triangle[1,1]+w*triangle[2,1]


def audit(folder):
    manifest=json.loads((folder/'study.json').read_text());base.verify(manifest)
    if manifest.get('refinement_revision')=='fuller-forward-material-roll-v7-option':
        from scripts.skellington import fuller_roll_option as presentation
        presentation.configure()
    elif manifest.get('refinement_revision')=='forward-material-roll-v6':
        from scripts.skellington import forward_roll_entrance as presentation
        presentation.configure()
    elif manifest.get('refinement_revision')=='forward-roll-down-inward-v5':
        from scripts.skellington import forward_entrance as presentation
        presentation.configure()
    elif manifest.get('presentation_yaw_degrees'):
        from scripts.skellington import diagonal_entrance as presentation
        presentation.configure()
    else:refined.configure()
    prop=(folder/'hill-native-feasibility.bin').read_bytes();prop_report=manifest['native_prop']
    if base.sha(folder/'hill-native-feasibility.bin')!=prop_report['sha256']:raise ValueError('Packed prop differs from study')
    lookup={base.runtime_xyz(v):i for i,v in enumerate(base.hill_vertices(0))}
    mapping=[lookup[struct.unpack_from('>hhh',prop,o)] for o in range(64,64+prop_report['vertex_buffer_bytes'],16)]
    profile=load_profile();body=(base.PACKAGE/'character.bin').read_bytes();tracks=decode_tracks((folder/'ENTRY_STUDY.bin').read_bytes(),26)
    boots={j['index']:native_vertices(body,target(body,profile['descriptor']['high_offset']+j['index']*44+4))
        for j in profile['joints'] if j['name'] in ('foot.L','foot.R')}
    # Profile already resolves FTData+0x60 to the FTAttributes struct. Size is
    # its FIRST float, not FTAttributes+0x60 (that is a different attribute).
    size=struct.unpack_from('>f',(base.PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    if not math.isfinite(size) or size<=0:raise ValueError('Invalid actual default FTAttributes.size')
    records=[];minimum=math.inf;outside=[];motion=(struct.unpack_from('>I',prop,12)[0]&65535)*4
    for frame in range(48):
        world=[]
        for joint in profile['joints']:
            local=matrix(unpack_pose(tracks[joint['index']].sample(frame)));p=joint['parent'];world.append(local if p is None else world[p]@local)
        vertices={}
        for cache,index in enumerate(mapping):
            point=np.array(struct.unpack_from('>hhh',prop,motion+(frame*len(mapping)+cache)*6))
            if index in vertices and not np.array_equal(vertices[index],point):raise ValueError('Duplicate native prop cache copies disagree')
            vertices[index]=point
        top=[]
        for section in range(6):
            i=section*4;top.extend((np.array([vertices[k] for k in face]) for face in ((i,i+1,i+5),(i,i+5,i+4))))
        frame_min=math.inf;frame_out=[]
        yaw=math.radians(manifest.get('presentation_yaw_degrees',0))*(1-base.smooth((frame-42)/12))
        for joint,cloud in boots.items():
            posed=np.column_stack((cloud,np.ones(len(cloud))))@world[joint].T
            for i,point in enumerate(posed[:,:3]):
                heights=[h for triangle in top if (h:=height(point,triangle)) is not None]
                if heights:surface=max(heights)
                else:
                    # Outside the anchor end the existing stage plane, not a
                    # phantom extension of the hill, supports the arrival.
                    unrotated_source_y=(-math.sin(yaw)*point[0]-math.cos(yaw)*point[2])*3/1000
                    if unrotated_source_y>.004:frame_out.append(dict(joint=joint,vertex=i,point=point.tolist()));continue
                    surface=0.
                frame_min=min(frame_min,float(point[1]-surface))
        if frame_out:outside.extend(dict(frame=frame,**r) for r in frame_out)
        minimum=min(minimum,frame_min);records.append(dict(frame=frame,minimum_actual_boot_hill_clearance_native=frame_min,outside_support_count=len(frame_out)))
    result=dict(schema='skellington-packed-boot-packed-hill-v1',body_sha256=base.sha(base.PACKAGE/'character.bin'),
        entry_sha256=base.sha(folder/'ENTRY_STUDY.bin'),prop_sha256=base.sha(folder/'hill-native-feasibility.bin'),helper_sha256=base.sha(Path(__file__)),
        actual_native_boot_vertices={str(k):len(v) for k,v in boots.items()},actual_quantized_prop_top_triangles=12,guarded_frames=48,
        minimum_actual_packed_boot_hill_clearance_native=minimum,unchanged_guard_native=-2,
        actual_default_FTAttributes_size=size,minimum_after_shared_default_size=minimum*size,
        size_source='profile-resolved FTAttributes pointer (FTData+0x60), then FTAttributes+0x00',
        body_and_prop_use_same_proposed_TopN_prefix=True,descriptor_root_not_applied_to_prop=True,
        unsupported_vertices=outside,pass_all=not outside and minimum>=-2,installed=False,samples=records)
    output=folder/'packed-boot-hill-audit.json';output.write_text(json.dumps(result,indent=2)+'\n')
    base.verify(manifest)
    if not result['pass_all']:raise ValueError(f'Actual packed boot/hill support failed; see {output}: minimum={minimum}, unsupported={len(outside)}')
    print(json.dumps({k:v for k,v in result.items() if k not in ('samples','unsupported_vertices')}))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);a=p.parse_args();audit(a.study_dir.resolve())
