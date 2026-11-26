"""Replay actual owned shield lookup/sectors and quantify classic body coverage."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import shieldpose as SP
import jointanim as JA
from scripts.drmundo.retarget_inherited_bank import CHANNELS,values
from scripts.drmundo.shield_native import load_actual,frame_pose


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','profile','native-cloud','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();profile=json.loads(a.profile.read_text());cloud=json.loads(a.native_cloud.read_text())
    shield=json.loads((a.stage/'shield-retarget.json').read_text());data=(a.stage/'shield_pose.bin').read_bytes()
    f,pose=load_actual(a.stage,profile);parents={c:p for p,ch in SP.guard_tree(f).items() for c in ch}
    radius=struct.unpack_from('>f',f.main,profile['engine']['attribute_offset']+0x74)[0];clips={};coverage=[]
    for sector in range(8):
        samples=[]
        for frame in (0,22,44):
            locals=frame_pose(pose,sector,frame);worlds={0:np.eye(4)}
            for joint in pose['order']:worlds[joint]=worlds[parents[joint]]@JA.matrix(locals[joint])
            body=[]
            for j in profile['joints']:
                value=locals.get(j['engine_id'],values(j['bind_local']))
                if j['parent'] is None:value=JA.decompose(worlds[j['engine_id']])
                body.append([float(value[k]) for k in CHANNELS])
            samples.append(dict(frame=frame,local_trs=body))
            center=worlds[3][:3,3];orb_scale=np.linalg.norm(worlds[3][:3,:3],axis=0)
            points=np.concatenate([np.asarray(v)@worlds[int(k)][:3,:3].T+worlds[int(k)][:3,3] for k,v in cloud['clouds'].items()])
            distances=np.linalg.norm(points-center,axis=1);effective=radius*float(min(orb_scale))
            coverage.append(dict(sector=sector,angle=sector*45+frame,center_native=center.tolist(),native_radius=radius,
                orb_chain_scale=orb_scale.tolist(),effective_radius=effective,max_body_radius=float(distances.max()),
                fraction_vertices_inside=float((distances<=effective).mean()),source_body_vertices=len(points)))
        clips[f'SHIELD_{sector}']=dict(native_frames=46,samples=samples)
    result=dict(profile_sha256=hashlib.sha256(a.profile.read_bytes()).hexdigest(),retargeted=True,
        source='Actual owned native32 shield lookup/eight aiming sectors; source hidden orb behavior preserved',
        native_null_script_baseline=pose['native_null_baseline'],
        clips=clips,coverage=coverage,gameplay_root_motion_not_rendered=True,live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(clips=8,poses=24,maximum_body_radius=max(c['max_body_radius'] for c in coverage),
        minimum_inside_fraction=min(c['fraction_vertices_inside'] for c in coverage),native_radius=radius)))


if __name__=='__main__':main()
