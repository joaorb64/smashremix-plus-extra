"""Read-only native rigid-cut diagnostics; never repairs or installs geometry.

Closed topology and pivot placement are separate questions. A cap can close a
surface while two rigid copies of a boundary still separate when it rotates.
Use exact exported vertices and decoded poses, not a substitute body estimate.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.zangief.pose_coverage import worlds,transform


def components(edges):
    adjacency=defaultdict(set)
    for a,b in edges:adjacency[a].add(b);adjacency[b].add(a)
    remaining=set(adjacency);result=[]
    while remaining:
        start=min(remaining);todo=[start];found=set()
        while todo:
            v=todo.pop()
            if v in found:continue
            found.add(v);todo.extend(adjacency[v]-found)
        remaining-=found
        result.append(dict(vertices=len(found),closed_simple_ring=all(len(adjacency[v])==2 for v in found),
            degree_histogram=dict(Counter(len(adjacency[v]) for v in found)),
            local_centroid=[sum(v[i] for v in found)/len(found) for i in range(3)]))
    return result


def audit(inputs):
    profile=inputs['profile'];triangles=inputs['packed_triangles'];joints=profile['joints']
    # Native packed cap color is distinct from actual textured source surfaces.
    cap_color=(79,41,23,255);edges=defaultdict(Counter);surface=defaultdict(Counter);vertices=defaultdict(set);counts=Counter()
    for triangle in triangles:
        owner=triangle['joint'];points=[tuple(p) for p in triangle['vertices']]
        cap=tuple(triangle['color'])==cap_color;counts[owner,'cap' if cap else 'surface']+=1
        if not cap:vertices[owner].update(points)
        for a,b in zip(points,points[1:]+points[:1]):
            edge=tuple(sorted((a,b)));edges[owner][edge]+=1
            if not cap:surface[owner][edge]+=1
    topology={joints[j]['name']:dict(source_triangles=counts[j,'surface'],cap_triangles=counts[j,'cap'],
        exact_quantized_open_edges=sum(n==1 for n in edges[j].values()),
        exact_quantized_nonmanifold_edges=sum(n>2 for n in edges[j].values()),
        source_boundary_components=components([e for e,n in surface[j].items() if n==1])) for j in sorted(edges)}
    idle=decode_tracks(bytes.fromhex(inputs['animations']['IDLE']),len(joints));rest=worlds(profile,idle,0)
    # Pair actual coincident source-boundary copies across rigid owners. The
    # 2.5-unit tolerance only identifies pairs after native integer packing;
    # reported rest mismatch remains explicit and no geometry is changed.
    tolerance=2.5;grid=defaultdict(list);pairs={}
    for j in sorted(surface):
        boundary={v for e,n in surface[j].items() if n==1 for v in e}
        for local in sorted(boundary):
            point=transform(rest[j],local);cell=tuple(math.floor(v/tolerance) for v in point)
            for delta in itertools.product((-1,0,1),repeat=3):
                for other,other_local,other_point in grid[tuple(cell[i]+delta[i] for i in range(3))]:
                    distance=math.dist(point,other_point)
                    if other!=j and distance<=tolerance:
                        key=(other,j,other_local,local)
                        pairs[key]=dict(rest_distance=distance,rest_point=point,
                            pivot_distances=[math.dist(point,transform(rest[k],(0,0,0))) for k in (other,j)])
            grid[cell].append((j,local,point))
    poses={}
    for slot,frames in (('LARIAT_GROUND',(8,10,16,22,28)),('SPD_HOLD',(6,12,24,32))):
        tracks=decode_tracks(bytes.fromhex(inputs['animations'][slot]),len(joints));rows=[]
        for frame in frames:
            matrices=worlds(profile,tracks,frame);by_pair={}
            for (a,b,la,lb),detail in pairs.items():
                separation=math.dist(transform(matrices[a],la),transform(matrices[b],lb));name=joints[a]['name']+' / '+joints[b]['name']
                if separation>by_pair.get(name,{}).get('posed_separation_native',-1):
                    by_pair[name]=dict(posed_separation_native=separation,source_rest_separation_native=detail['rest_distance'],
                        source_rest_point_native=detail['rest_point'],distance_to_each_native_pivot=detail['pivot_distances'],
                        owner_local_vertices=[la,lb])
            rows.append(dict(frame=frame,pairs=by_pair))
        poses[slot]=rows
    return dict(status='diagnostic_only_no_geometry_changed',units='native',
        exact_topology_note='Counts use exact packed integer coordinates; near-duplicate source/UV seams may differ after quantization.',
        boundary_pair_identification_tolerance=tolerance,boundary_pairs=len(pairs),topology=topology,poses=poses)


def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    original=args.inputs.read_bytes();report=audit(json.loads(original));report['input_sha256']=hashlib.sha256(original).hexdigest()
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    if args.inputs.read_bytes()!=original:raise AssertionError('Read-only audit changed input')
    print(json.dumps(dict(output=str(args.output),boundary_pairs=report['boundary_pairs'],maximum_gap_native=max(
        p['posed_separation_native'] for rows in report['poses'].values() for row in rows for p in row['pairs'].values()))))


if __name__=='__main__':main()
