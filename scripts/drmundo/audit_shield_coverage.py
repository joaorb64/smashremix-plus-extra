"""Check actual eleven hurt descriptors through all shield aiming body poses."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo.shield_native import load_actual,frame_pose,JA
from scripts.drmundo.derive_body_coverage import GROUPS


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','profile','native-cloud','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();p=json.loads(a.profile.read_text());cloud=json.loads(a.native_cloud.read_text());f,guard=load_actual(a.stage,p)
    if hashlib.sha256((a.stage/'character.bin').read_bytes()).hexdigest()!=cloud['native_model_sha256']:raise ValueError('Shield body cloud differs from actual stage')
    parents={j['engine_id']:None if j['parent'] is None else p['joints'][j['parent']]['engine_id'] for j in p['joints']}
    points={int(k):np.asarray(v,dtype=float) for k,v in cloud['clouds'].items()};boxes={};paths={}
    for index in range(11):
        joint,placement,grab,*values=struct.unpack_from('>3i6f',f.main,p['engine']['attribute_offset']+0x104+index*36)
        center=np.asarray(values[:3]);half=np.asarray(values[3:])*.5;boxes[joint]=(center-half,center+half)
        for child in GROUPS[joint]:
            path=[];current=child
            while current!=joint:path.insert(0,current);current=parents[current]
            paths[(joint,child)]=path
    worst=-float('inf');where=None;count=0;minimum_padding=float('inf')
    for strength in (0,.25,.5,.75,1):
        for sector in range(8):
            for frame in range(45):
                pose=frame_pose(guard,sector,frame,strength);count+=1
                for (joint,child),path in paths.items():
                    matrix=np.eye(4)
                    for node in path:matrix=matrix@JA.matrix(pose[node])
                    actual=points[child]@matrix[:3,:3].T+matrix[:3,3];low,high=boxes[joint]
                    violation=max(float((low-actual).max()),float((actual-high).max()));minimum_padding=min(minimum_padding,-violation)
                    if violation>worst:worst=violation;where=dict(joint=joint,source_child=child,strength=strength,sector=sector,angle=sector*45+frame)
    result=dict(schema='drmundo-actual-shield-hurt-coverage-v1',poses=count,angles=360,stick_strengths=[0,.25,.5,.75,1],hurt_descriptors=11,
        profile_sha256=hashlib.sha256(a.profile.read_bytes()).hexdigest(),model_sha256=cloud['native_model_sha256'],
        main_sha256=hashlib.sha256(f.main).hexdigest(),minimum_vertex_margin_native=minimum_padding,
        maximum_outside_distance_native=max(0,worst),worst=where,actual_native_null_script_baseline=guard['native_null_baseline'],
        source='Actual saved/packed body vertices excluding cleaver; native32 sector interpolation plus final actual packedGuardOn poses for NULL scripts',
        body_root_translation_not_used_to_assume_angular_coverage=True,live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
    if worst>1e-3:raise ValueError('Actual shield aiming body vertex lies outside owned native hurt descriptor')


if __name__=='__main__':main()
