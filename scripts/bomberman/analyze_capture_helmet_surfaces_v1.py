"""Actual/held-pitch helmet surface geometry only; no render or pose adoption."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import render_captured_body_pitch_v2 as V

NATIVE=ROOT/'artifacts/bomberman/lower-grab-native-mirror-20261208-v7/lower-grab-control.json'
AUTHOR=ROOT/'artifacts/bomberman/captured-body-pitch-source-study-20261208-v4/capture-body-study.json'
PREVIEW=ROOT/'artifacts/bomberman/captured-body-pitch-source-and-paired-preview-20261208-v2/capture-body-preview.json'
CAPTURE=ROOT/'artifacts/bomberman/lower-grab-matched-build-20261208-v2/capture/package'
DECODE=ROOT/'artifacts/bomberman/lower-grab-native-mirror-paired-preview-20261208-v1/compiled-model-decode'
OUT=ROOT/'artifacts/bomberman/capture-helmet-surface-geometry-20261208-v1'


def point_triangles(p, tri):
    """Squared distance from each point to every closed triangle, broadcast."""
    b,e0,e1=tri[...,0,:],tri[...,1,:]-tri[...,0,:],tri[...,2,:]-tri[...,0,:]
    q=p-b;a=np.sum(e0*e0,axis=-1);b01=np.sum(e0*e1,axis=-1);c=np.sum(e1*e1,axis=-1)
    d=np.sum(q*e0,axis=-1);e=np.sum(q*e1,axis=-1);den=a*c-b01*b01
    valid=den>1e-20;safe=np.where(valid,den,1.)
    s=(c*d-b01*e)/safe;t=(a*e-b01*d)/safe
    n=np.cross(e0,e1);nn=np.sum(n*n,axis=-1)
    distance=np.where(valid&(s>=0)&(t>=0)&(s+t<=1),np.sum(q*n,axis=-1)**2/np.maximum(nn,1e-30),np.inf)
    for i,j in ((0,1),(1,2),(2,0)):
        start=tri[...,i,:];edge=tri[...,j,:]-start
        u=np.clip(np.sum((p-start)*edge,axis=-1)/np.maximum(np.sum(edge*edge,axis=-1),1e-30),0,1)
        distance=np.minimum(distance,np.sum((p-start-u[...,None]*edge)**2,axis=-1))
    return distance


def surfaces(a,b):
    a=a[:,None,:,:];b=b[None,:,:,:]
    distance=np.full((a.shape[0],b.shape[1]),np.inf);crossed=np.zeros(distance.shape,dtype=bool)
    for i in range(3):
        distance=np.minimum(distance,point_triangles(a[...,i,:],b))
        distance=np.minimum(distance,point_triangles(b[...,i,:],a))
    for x,y in ((a,b),(b,a)):
        origin=y[...,0,:];e1=y[...,1,:]-origin;e2=y[...,2,:]-origin
        for i,j in ((0,1),(1,2),(2,0)):
            start=x[...,i,:];direction=x[...,j,:]-start
            h=np.cross(direction,e2);det=np.sum(e1*h,axis=-1);valid=np.abs(det)>1e-9
            inv=np.where(valid,1/np.where(valid,det,1.),0.)
            rel=start-origin;u=inv*np.sum(rel*h,axis=-1);q=np.cross(rel,e1)
            v=inv*np.sum(direction*q,axis=-1);t=inv*np.sum(e2*q,axis=-1)
            crossed|=valid&(u>1e-8)&(v>1e-8)&(u+v<1-1e-8)&(t>1e-8)&(t<1-1e-8)
    # Interior edge/edge nearest points; boundary cases are already covered by
    # vertex/triangle distances above. This also handles coplanar edge crossing.
    for i,j in ((0,1),(1,2),(2,0)):
        for k,l in ((0,1),(1,2),(2,0)):
            u=a[...,j,:]-a[...,i,:];v=b[...,l,:]-b[...,k,:];w=a[...,i,:]-b[...,k,:]
            aa=np.sum(u*u,axis=-1);bb=np.sum(u*v,axis=-1);cc=np.sum(v*v,axis=-1)
            dd=np.sum(u*w,axis=-1);ee=np.sum(v*w,axis=-1);den=aa*cc-bb*bb
            valid=den>1e-12;s=(bb*ee-cc*dd)/np.where(valid,den,1.);t=(aa*ee-bb*dd)/np.where(valid,den,1.)
            d2=np.sum((w+s[...,None]*u-t[...,None]*v)**2,axis=-1)
            distance=np.minimum(distance,np.where(valid&(s>=0)&(s<=1)&(t>=0)&(t<=1),d2,np.inf))
    distance=np.where(crossed,0.,distance)
    closest=np.unravel_index(np.argmin(distance),distance.shape)
    return dict(triangle_pair_count=int(distance.size),
        transverse_surface_crossing_pairs=int(crossed.sum()),
        touching_or_intersecting_surface_pairs_at1e6=int((distance<=1e-12).sum()),
        minimum_triangle_surface_distance=float(np.sqrt(max(0.,distance[closest]))),
        closest_triangle_indices=[int(x)for x in closest])


def main():
    if OUT.exists():raise ValueError('Fresh geometry output required')
    tracked=[Path(__file__),NATIVE,AUTHOR,PREVIEW,CAPTURE/'main.bin',CAPTURE/'character.bin',
        DECODE/'model.gltf',DECODE/'model.bin']
    before={str(p):p.read_bytes()for p in tracked}
    digest=lambda raw:hashlib.sha256(raw).hexdigest()
    if digest(before[str(NATIVE)])!=V.NATIVE_SHA or digest(before[str(AUTHOR)])!=V.AUTHOR_RECEIPT_SHA:
        raise ValueError('Exact completed native/source context required')
    native,author,preview=(json.loads(before[str(p)])for p in(NATIVE,AUTHOR,PREVIEW))
    if digest(before[str(PREVIEW)])!='1f33f1a7b384d3219ef0307d7bc461adabc50c8e8b53b9e08a5e3c38d6d96aaa' or not preview['passed']:
        raise ValueError('Exact completed held preview required')
    f=V.R.native_fighter(CAPTURE);model=V.R.AnimatedModel(CAPTURE,DECODE,f,0)
    head=[p for p in model.primitives if p.draw_joint==8 and p.variant is None]
    if sum(len(p.triangles)for p in head)!=88 or any(set(p.owners)!={8}for p in head):
        raise ValueError('Exact original88-triangle rigid head/stem domain required')
    def geometry(pose):
        world,_=pose;out=[]
        for pr in head:
            points=np.einsum('nij,nj->ni',world[pr.owners],np.c_[pr.points,np.ones(len(pr.points))])[:,:3]
            out.extend(points[pr.triangles])
        return np.array(out)
    tree,_=V.ADAPTER.adapted_tree(V.ADAPTER.BASE.read_bytes(),V.ADAPTER.PRIMARY.read_bytes())
    ns=dict(np=np,struct=struct,R=V.R)
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)
        and n.name in{'need','vector','graph_pose','marker'}],type_ignores=[]),str(V.ADAPTER.BASE),'exec'),ns)
    mapping={m['tick']:m['source_clock']for m in preview['source_tick_mapping']}
    result=[]
    for row in native['paired_pose_snapshots']:
        if row['tick']not in mapping:continue
        actors=row['actors'];op=ns['graph_pose'](actors['owner'],f);tp=ns['graph_pose'](actors['target'],f)
        clock=mapping[row['tick']];top=tp[1][actors['target']['TopN']]
        candidate=V.source_pose(author['saved_source_samples'][clock]['source_local'],f,top,float(np.linalg.norm(top[:3,0])))
        own=geometry(op[0]);actual=geometry(tp[0]);pitched=geometry(candidate)
        result.append(dict(tick=row['tick'],source_clock=clock,
            native_baseline=surfaces(own,actual),held15_body_pitch_host_counterfactual=surfaces(own,pitched),
            owner_helmet_centroid=own.mean(axis=(0,1)).tolist(),
            native_victim_helmet_centroid=actual.mean(axis=(0,1)).tolist(),
            pitched_victim_helmet_centroid=pitched.mean(axis=(0,1)).tolist(),
            actual_victim_neck7_pivot=tp[0][0][7,:3,3].tolist(),
            actual_victim_head8_pivot=tp[0][0][8,:3,3].tolist()))
    report=dict(schema='bomberman-capture-helmet88-native-and-held-pitch-surface-study-v1',
        completed=True,new_pose_selected=False,source_authored=False,native_or_GPU_accepted=False,
        inputs_sha256={n:digest(raw)for n,raw in before.items()},helmet_triangles_each=88,rows=result,
        geometry_scope='Actual rigid native head/face/stem triangles on coherent actual graphs; held15 target is host counterfactual.',
        limitations=['No closed-volume penetration-depth claim; transverse edge/triangle crossings identify intersecting surfaces.',
            'No camera projection/bbox is used in triangle distances. No texture alpha/cull/GPU claim.',
            'Knob is an attached camera-facing sprite, excluded from this camera-independent3D helmet mesh test.',
            'Native inherited tick18 facing reset is preserved. No new articulation or amplitude selected.'])
    if any(Path(n).read_bytes()!=raw for n,raw in before.items()):raise ValueError('Protected geometry input changed')
    OUT.mkdir()
    p=OUT/'helmet-surfaces.json';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(p),sha256=digest(p.read_bytes()),rows=result)))


if __name__=='__main__':main()
