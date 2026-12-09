"""Tick6 saved native operands versus cached decoded DK triangle surfaces; host math only."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import render_owned_grab46_DK_pair_v2 as VIEW

PREVIEW_SHA='7dd4072d85159ab6e01dd41805bb482ffff0017cf0fc0255aefaaa717ea6a6c7'
CONTROL_SHA='0237fbfd05173b1f5cebd00897023a7405a3ef7888e731331b241237efc0e8c8'
ACTOR_SHA='aed44f04015142f15c0e1449bfa2d681ce71d89dec6d5b6f92422c9c66a364f1'
VIEW_SHA='4e63050c6a41f1c65153b6dbe9331a04ab424aa61066c7fb5adf188d62446e5c'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def closest_triangle(p,triangle):
    a,b,c=triangle;u,v=b-a,c-a;normal=np.cross(u,v);norm=float(normal@normal)
    candidates=[]
    if norm>1e-20:
        q=p-normal*float((p-a)@normal)/norm
        bary=np.linalg.lstsq(np.column_stack((u,v)),q-a,rcond=None)[0]
        if min(bary)>=0 and sum(bary)<=1:candidates.append(q)
    for start,end in ((a,b),(b,c),(c,a)):
        edge=end-start;denom=float(edge@edge)
        t=0. if denom==0 else min(1.,max(0.,float((p-start)@edge)/denom))
        candidates.append(start+t*edge)
    q=min(candidates,key=lambda q:float((q-p)@(q-p)))
    return q,float(np.linalg.norm(q-p))


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--preview',type=Path,default=ROOT/'artifacts/bomberman/owned-grab46-native-DK-paired-preview-20261208-v3')
    p.add_argument('--native',type=Path,default=ROOT/'artifacts/bomberman/owned-grab46-native-DK-20261208-v1')
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    preview,native=OWN.chain(args.preview),OWN.chain(args.native);out=OWN.chain(args.output,missing=True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own host report required')
    for folder in(preview,native,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==folder or out.is_relative_to(folder)or folder.is_relative_to(out)),'Output overlaps input')
    paths=dict(preview=preview/'paired-preview.json',control=native/'lower-grab-control.json',actor=native/'actor.json')
    raw={k:v.read_bytes()for k,v in paths.items()};data={k:json.loads(v)for k,v in raw.items()}
    OWN.need({k:sha(v)for k,v in raw.items()}==dict(preview=PREVIEW_SHA,control=CONTROL_SHA,actor=ACTOR_SHA)
        and sha(Path(VIEW.__file__).read_bytes())==VIEW_SHA,'Exact actual pair/geometry evidence required')
    report=data['preview'];OWN.need(report['passed']is True and report['final_protection']['all_exact']is True,'Complete paired decode required')
    sealed={str(path):sha(path.read_bytes())for path in paths.values()}
    for role in('owner','target'):
        for path in(preview/(role+'-native-pair')).iterdir():
            if path.is_file():sealed[str(path)]=sha(path.read_bytes())
        for path in(preview/(role+'-model-decode')).rglob('*'):
            if path.is_file():sealed[str(path)]=sha(path.read_bytes())
    frame=next(row for row in data['control']['paired_pose_snapshots']if row['tick']==6)
    graph,_=VIEW.observed_graph();graph.__dict__['_owned_descriptor_counts']={5456:25,317:26}
    models={};poses={};worlds={}
    for role,metadata in report['model_metadata'].items():
        package=preview/(role+'-native-pair');main=package/'main.bin';char=package/'character.bin'
        OWN.need(sha(main.read_bytes())==metadata['Main_sha256']and sha(char.read_bytes())==metadata['decode_expanded_model_sha256'],
            'Cached exact native model pair changed')
        files=json.loads((preview/(role+'-model-decode')/'manifest.json').read_bytes())['fighter_files']
        kwargs={key:files[key]for key in('main_int_head','main_ext_head','char_int_head')}
        kwargs['char_ext']={int(k):v for k,v in files['char_ext'].items()}
        OWN.need(kwargs['char_ext']=={int(k):v for k,v in metadata['external_pointer_map'].items()},
            'Actual model external pointer maps differ')
        fighter=VIEW.R.MF.load(main,char,**kwargs)
        poses[role],worlds[role],_info=graph.graph_pose(frame['actors'][role],fighter)
        if role=='target':models[role]=VIEW.NativeRigidModel(package,preview/(role+'-model-decode'),fighter)
    model=models['target'];triangles=model.geometry(poses['target'],0,{})
    labels=[]
    for pr in model.primitives:
        if pr.variant is None:
            labels.extend(dict(mesh=pr.name,draw_joint=pr.draw_joint,native_game_owners=sorted(set(int(x)+4 for x in pr.owners[t])))for t in pr.triangles)
    OWN.need(len(labels)==len(triangles),'Exact default-triangle ownership order required')
    event=next(e for e in data['actor']['events']if e['kind']=='rectangle'and e['id']==13)
    actual=np.array(struct.unpack('>3f',bytes.fromhex(event['current_position'])))
    sprites=VIEW.R.AttachedSprites(preview/'owner-native-pair',None)
    joint,local,_pieces=next(row for row in sprites.parts if row[0]==12)
    glove=(poses['owner'][0][joint]@np.r_[local,1.])[:3]
    points={'actual_search_point_cached_native':actual,'derived_postGC_glove_centroid':glove}
    result={}
    for name,point in points.items():
        index,(q,distance)=min(enumerate(closest_triangle(point,tri[0])for tri in triangles),key=lambda pair:pair[1][1])
        result[name]=dict(point=point.tolist(),closest_DK_triangle_surface_distance=distance,
            closest_surface_point=q.tolist(),closest_triangle_index=index,closest_triangle_world=triangles[index][0].tolist(),
            **labels[index])
    OWN.need(all(sha(Path(name).read_bytes())==digest for name,digest in sealed.items()),'Cached native inputs changed')
    out.parent.mkdir(parents=True,exist_ok=True)
    result=dict(schema='bomberman-actual-negative-tick6-DK-triangle-surface-distance-v1',passed=True,
        results=result,default_DK_triangles=len(triangles),input_readset=sealed,helper_sha256=sha(Path(__file__).read_bytes()),
        closed_volume_inside_test_performed=False,source_or_radius_or_native_changed=False,
        limits=['Point-to-triangle surface distance on derived CPU geometry, not GPU/raster or a closed-volume inside/outside test.',
            'Actual catch point comes from search; glove centroid uses same-GC post-update local TRS. They are deliberately separate observations.',
            'A small visible-surface distance does not replace the actual native grabbable-box rejection or prescribe a gameplay radius.'])
    with out.open('xb')as f:f.write(OWN.encode(result))
    print(json.dumps(result['results'],indent=2))


if __name__=='__main__':main()
