"""Actual56 integer audit; typed ordinary24/grab25/capturedXRotN25 domains."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import struct
import numpy as np
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.bomberman.prepare import load_folder,PACKAGE


def matrix(v):
    M=np.eye(4);M[:3,:3]=MF.rot_zyx(v['rx'],v['ry'],v['rz'])*np.array([v['sx'],v['sy'],v['sz']])
    M[:3,3]=[v['tx'],v['ty'],v['tz']];return M


def worlds(f,values,t,flags=1):
    out=[];prefix=np.eye(4)
    for mask,name in ((0x40000000,'TransN'),(0x80000000,'XRotN')):
        if flags&mask:
            v=dict(rx=0.,ry=0.,rz=0.,tx=0.,ty=0.,tz=0.,sx=1.,sy=1.,sz=1.)
            v.update({k:seq[min(t,len(seq)-1)]for k,seq in values.get(name,{}).items()})
            prefix=prefix@matrix(v)
    for j in f.details['hi']['joints']:
        rest=JA.rest_values(j);v=values.get(f'joint_{j.index:02d}')
        if v:rest.update({k:seq[min(t,len(seq)-1)]for k,seq in v.items()})
        M=matrix(rest);out.append(prefix@M if j.parent is None else out[j.parent]@M)
    return out


def verify(folder,source_actions=None,source_blend=None):
    receipt=json.loads((folder/'source-manifest.json').read_text())
    for n,h in receipt['files'].items():
        if hashlib.sha256((folder/n).read_bytes()).hexdigest()!=h:raise ValueError('Matched file changed: '+n)
    if hashlib.sha256((Path(source_blend)if source_blend else folder/'bomberman.blend').read_bytes()).hexdigest()!=receipt['blend_sha256']:raise ValueError('Saved source scene changed')
    f=load_folder(folder);joints=f.details['hi']['joints']
    if len(joints)!=25:raise ValueError('Native ABI changed')
    hurtboxes=[struct.unpack_from('>iii6f',f.main,f.attr+0x104+36*i)for i in range(11)]
    active=[row for row in hurtboxes if row[0]!=-1]
    if len(active)!=10 or {row[0]-4 for row in active}!={2,8,4,5,10,11,15,16,20,21}:
        raise ValueError('Measured body hurtboxes are absent or incomplete')
    if any(not all(math.isfinite(x)for x in row[3:])or min(row[6:])<=0 for row in active):
        raise ValueError('Invalid measured hurtbox bounds')
    requests=[line for line in (folder/'main_reqlist.txt').read_text().splitlines() if line and not line.startswith('END OF')]
    config=yaml.safe_load((folder/'config.yaml').read_text())
    pending=config.get('extend_main_reqlist',0)
    if type(pending) is not int or pending not in (0,2):raise ValueError('Unsupported pending character dependency contract')
    if pending==2:
        from scripts.bomberman.aux_root_contract_v1 import select_aux_contract
        if select_aux_contract(folder,receipt)['producer']!='export_v9':
            raise ValueError('Exact supported deferred raw source contract required')
        if requests[-2:]!=['${FILE_6}','${FILE_7}'] or any(line in ('${FILE_6}','${FILE_7}') for line in requests[:-2]):
            raise ValueError('Only the two explicit owned auxiliary root slots are supported')
        if [config['files'][i][0] for i in (0,1)]!=['bomb','sprites']:
            raise ValueError('Pending auxiliary roots do not name owned bomb/sprites')
    if len(f.main_ext)+pending!=len(requests):raise ValueError('Main source versus declared stock-processor dependency count differs')
    if any(s and not s.startswith('END OF')for s in (folder/'character_reqlist.txt').read_text().splitlines()):raise ValueError('Stale model dependencies')
    geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    if len(geo.tris)!=286:raise ValueError('Static source triangle count differs: '+str(len(geo.tris)))
    sources=json.loads((folder/'animation_sources.json').read_text());rows={};max_error=0.;poses=0
    action_data=json.loads(Path(source_actions).read_text())if source_actions else None
    grouped={}
    for tri in geo.tris:
        for corner in tri.corners:grouped.setdefault(corner[0],set()).add(tuple(float(v)for v in corner[1]))
    points={j:np.column_stack((np.array(list(v)),np.ones(len(v)))).T for j,v in grouped.items()}
    for slot,meta in sources['owned'].items():
        raw=(folder/'animations'/meta.get('file',f'{slot}.bin')).read_bytes();flags=meta.get('flags',1)
        if flags not in (1,0x10000001,0x80000001):raise ValueError('Only declared ordinary24/grab25/capturedXRotN25 resources allowed')
        p=FT.load(f,raw,flags=flags)
        expected=[2,*range(4,28)]if flags==0x80000001 else list(range(4,29 if flags==0x10000001 else 28))
        if FT.joint_order(f,flags)!=expected:raise ValueError('Actual typedbody/commonprefix traversal differs')
        if p['note']:raise ValueError(slot+': '+p['note'])
        if p['frames']!=meta['ticks']+1:raise ValueError(f'{slot}: length {p["frames"]} != {meta["ticks"]+1}')
        if p['loop']!=meta['loop']:raise ValueError(slot+': loop contract differs')
        worst=0.
        if action_data:
            source=action_data[slot]
            for t in range(meta['ticks']+1):
                a=worlds(f,source['values'],t,flags);b=worlds(f,p['values'],t,flags)
                for owner,v in points.items():
                    error=float(np.max(np.abs(((a[owner]-b[owner])@v)[:3])))
                    worst=max(worst,error)
                poses+=1
            if worst>2.:raise ValueError(slot+': source/packed drift exceeds2 model units: '+str(worst))
        if meta['loop']:
            start=worlds(f,p['values'],0,flags);end=worlds(f,p['values'],meta['ticks'],flags)
            if max(float(np.max(np.abs(a-b)))for a,b in zip(start,end))>1e-5:raise ValueError(slot+': loop does not close')
        rows[slot]=dict(frames=p['frames'],loop=p['loop'],max_model_error=worst);max_error=max(max_error,worst)
    return dict(schema='bomberman-actual56-typed-source-packed-integer-audit-v1',passed=True,own_animations=len(rows),
                compatibility_animations=len(sources['compatibility']),source_poses=poses,
                max_model_error=max_error,static_triangles=len(geo.tris),source_sprite_triangles=6,
                native_body_joints=25,model_bytes=len(f.char),own_clips=rows,
                active_hurtboxes=len(active),pending_stock_processor_aux_anchor_slots=pending,
                compiled_dependency_graph_and_native_publication_accepted=False,
                boundaries=['CPU decoder and mathematical transforms','no live emulator or GPU evidence'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=PACKAGE)
    p.add_argument('--source-actions',type=Path);p.add_argument('--source-blend',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=verify(a.package,a.source_actions,a.source_blend);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='own_clips'},indent=2))
