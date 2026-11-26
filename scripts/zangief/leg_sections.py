"""Read pinned acquired-source leg sections for geometry-only fit candidates."""
import argparse
from collections import Counter,defaultdict
import hashlib
import math
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.zangief.obj_source import read_obj


def section(source,height=None,*,origin=None,normal=None):
    origin=(0,height,0) if origin is None else origin
    normal=(0,1,0) if normal is None else normal
    length=math.sqrt(sum(v*v for v in normal));normal=tuple(v/length for v in normal)
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    basis=cross(normal,(0,0,1));length=math.sqrt(dot(basis,basis));basis=tuple(v/length for v in basis);other=cross(normal,basis)
    def project(point):return tuple(dot(tuple(point[i]-origin[i] for i in range(3)),axis) for axis in (basis,other))
    adjacency=defaultdict(set);points={};edges={}
    for index,face in enumerate(source['faces']):
        corners=[(source['vertices'][v],source['uvs'][uv]) for v,uv in face['corners']];hits=[]
        for (a,uva),(b,uvb) in zip(corners,corners[1:]+corners[:1]):
            da=dot(tuple(a[i]-origin[i] for i in range(3)),normal);db=dot(tuple(b[i]-origin[i] for i in range(3)),normal)
            if da*db<0:
                t=da/(da-db);point=tuple(a[i]+t*(b[i]-a[i]) for i in range(3));uv=tuple(uva[i]+t*(uvb[i]-uva[i]) for i in range(2))
                hits.append((point,uv))
        if len(hits)!=2:continue
        a,b=hits;ka,kb=[tuple(round(v,6) for v in p) for p,uv in hits]
        if ka==kb:continue
        points.setdefault(ka,a);points.setdefault(kb,b);adjacency[ka].add(kb);adjacency[kb].add(ka)
        edges[tuple(sorted((ka,kb)))]=dict(source_face=index,material=face['material'])
    if any(len(v)!=2 for v in adjacency.values()):return dict(passed=False,height=height,plane_origin=origin,plane_normal=normal,degree_histogram=dict(Counter(len(v) for v in adjacency.values())))
    remaining=set(adjacency);rings=[]
    while remaining:
        start=min(remaining);loop=[start];previous=None;current=start
        while True:
            following=next(v for v in sorted(adjacency[current]) if v!=previous)
            if following==start:break
            if following in loop:raise ValueError('Source leg section is not simple topology')
            loop.append(following);previous,current=current,following
        remaining-=set(loop)
        projected=[project(point) for point in loop]
        signed_area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(projected,projected[1:]+projected[:1]))/2
        if abs(signed_area)<1e-10:raise ValueError('Acquired section has zero enclosed area')
        centroid=[sum((a[i]+b[i])*(a[0]*b[1]-b[0]*a[1]) for a,b in zip(projected,projected[1:]+projected[:1]))/(6*signed_area) for i in (0,1)]
        center=[origin[i]+basis[i]*centroid[0]+other[i]*centroid[1] for i in range(3)]
        rings.append(dict(side='L' if center[0]>0 else 'R',vertices=len(loop),area=abs(signed_area),
            centroid=center,points=[points[k][0] for k in loop],corner_uvs=[points[k][1] for k in loop],
            source_edges=[edges[tuple(sorted((a,b)))] for a,b in zip(loop,loop[1:]+loop[:1])]))
    primary={side:(max((r for r in rings if r['side']==side),key=lambda r:r['area'])['centroid']
                   if any(r['side']==side for r in rings) else None) for side in ('L','R')}
    return dict(passed=True,height=height,plane_origin=origin,plane_normal=normal,rings=rings,primary_section_centroids=primary,
                separate_left_and_right=all(primary.values()))


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    path=ROOT/'artifacts/zangief/source/cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj';source=read_obj(path)
    lock=json.loads((ROOT/'scripts/zangief/source-lock.json').read_text())
    if source['sha256']!=lock['files']['cadnav.com_model/GameCharacter_A1017425/ZANGIEF.obj']['sha256']:raise ValueError('Source lock mismatch')
    report=dict(source_sha256=source['sha256'],status='original-source-section-diagnostic-no-fit-changes',
        sections=dict(HIP=section(source,-.4),KNEE_L=section(source,origin=(.50,-.61,0),normal=(.20,-.41,0)),
            KNEE_R=section(source,origin=(-.50,-.61,0),normal=(-.20,-.41,0)),ANKLE=section(source,-1.077)))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({name:dict(passed=row['passed'],rings=len(row.get('rings',[])),centroids=row.get('primary_section_centroids')) for name,row in report['sections'].items()}))


if __name__=='__main__':main()
