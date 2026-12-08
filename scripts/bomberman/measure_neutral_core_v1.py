"""Measure packed neutral head/torso bounds; never edit package physics."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.prepare import load_folder,PACKAGE
import model_files as MF
import figatree as FT
import jointanim as JA


def measure(package):
    package=Path(package);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest=json.loads((package/'source-manifest.json').read_bytes())
    if any(sha(package/name)!=digest for name,digest in manifest['files'].items()):raise ValueError('Matched package changed')
    f=load_folder(package);metadata=json.loads((package/'animation_sources.json').read_bytes())['owned']['IDLE']
    raw=(package/'animations/IDLE.bin').read_bytes();decoded=FT.load(f,raw,flags=metadata['flags'])
    if decoded.get('note')or decoded['frames']!=metadata['frames']:raise ValueError('Actual native neutral packet domain differs')
    scale,jostle_width,jostle_x=[struct.unpack_from('>f',f.main,f.attr+off)[0]for off in(0,0x80,0x84)]
    rows=[];core={2,8};geometry={}
    for detail in ('hi','lo'):
        d=f.details[detail];joints=d['joints']
        geo,_=MF.decode_model(f,joints,d['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
        selected=[tri for tri in geo.tris if tri.joint in core]
        if not selected or set(tri.joint for tri in selected)!=core:raise ValueError('Actual torso2/head8 geometry absent')
        records=[]
        for tri in selected:
            corners=[]
            for owner,point,*_ in tri.corners:
                if any(float(x)!=int(x)for x in point):raise ValueError('Core coordinates are not actual packed integer vertices')
                corners.append((int(owner),*[int(x)for x in point]))
            cycle=min(tuple(corners),tuple(corners[1:]+corners[:1]),tuple(corners[2:]+corners[:2]))
            records.append((tri.joint,cycle))
        geometry[detail]=dict(semantic_sha256=hashlib.sha256(json.dumps(dict(detail=detail,triangles=sorted(records)),sort_keys=True,separators=(',',':')).encode()).hexdigest(),core_DL_offsets={str(j):d['joints'][j].dl for j in sorted(core)},core_triangles=len(selected))
        for frame in range(decoded['frames']):
            world=[]
            for j in joints:
                v=JA.rest_values(j)
                for k,seq in decoded['values'].get(f'joint_{j.index:02d}',{}).items():v[k]=seq[frame]
                m=np.eye(4);m[:3,:3]=MF.rot_zyx(v['rx'],v['ry'],v['rz'])*[v['sx'],v['sy'],v['sz']];m[:3,3]=[v['tx'],v['ty'],v['tz']]
                world.append(m if j.parent is None else world[j.parent]@m)
            for lr in (1,-1):
                root=MF.rot_zyx(0,lr*math.pi/2,0)*scale
                points=np.array([root@(world[owner]@np.r_[position,1])[:3]for tri in selected for owner,position,*_ in tri.corners])
                low,high=points.min(axis=0),points.max(axis=0);center=jostle_x*lr
                rows.append(dict(detail=detail,frame=frame,LR=lr,core_triangles=len(selected),low=low.tolist(),high=high.tolist(),gameplay_X_from_jostle_center=[float(low[0]-center),float(high[0]-center)]))
    largest=max(max(abs(v)for v in row['gameplay_X_from_jostle_center'])for row in rows)
    # Study margin declared in world units before any opponent/opportunity run.
    margin=1.0;proposed=math.ceil(largest+margin)
    report=dict(passed=True,schema='bomberman-packed-C0-neutral-core-bounds-v1',package_manifest_sha256=sha(package/'source-manifest.json'),main_sha256=sha(package/'main.bin'),model_sha256=sha(package/'character.bin'),IDLE_sha256=sha(package/'animations/IDLE.bin'),source_blend_sha256=manifest['blend_sha256'],source_core_descriptor_joints=sorted(core),body_source='selected Hero solid torso/head; hands/Jet/effects excluded',native_actor_root_rotation_Y_radians=[math.pi/2,-math.pi/2],actor_scale_applied_once=scale,current_raw_jostle_halfwidth=jostle_width,current_jostle_offset=jostle_x,maximum_core_halfextent_world=largest,predeclared_world_margin=margin,proposed_symmetric_study_halfwidth=proposed,rows=rows,geometry=geometry,package_modified=False,all_costume_variants_native_contacts_or_gameplay_accepted=False)
    if any(sha(package/name)!=digest for name,digest in manifest['files'].items()):raise ValueError('Read-only study changed package')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Sole heavy lease and fresh output required')
    a.output.mkdir(parents=True);report=measure(PACKAGE)
    (a.output/'measurement.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in('passed','maximum_core_halfextent_world','current_raw_jostle_halfwidth','proposed_symmetric_study_halfwidth','package_modified')}),flush=True)


if __name__=='__main__':main()
