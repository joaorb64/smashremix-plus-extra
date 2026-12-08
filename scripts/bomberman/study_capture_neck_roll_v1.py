"""One fixed30-degree neck-roll geometry hypothesis, no source authoring."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import analyze_capture_helmet_surfaces_v1 as S

OUT=ROOT/'artifacts/bomberman/capture-neck-roll-feasibility-20261208-v1'


def main():
    if OUT.exists():raise ValueError('Fresh feasibility output required')
    digest=lambda b:hashlib.sha256(b).hexdigest()
    if digest(Path(S.__file__).read_bytes())!='dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5':
        raise ValueError('Exact audited surface function required')
    tracked=[Path(__file__),Path(S.__file__),S.NATIVE,S.AUTHOR,S.PREVIEW,S.CAPTURE/'main.bin',S.CAPTURE/'character.bin',
        S.DECODE/'model.gltf',S.DECODE/'model.bin']
    before={str(p):p.read_bytes()for p in tracked}
    native=json.loads(before[str(S.NATIVE)])
    if digest(before[str(S.NATIVE)])!=S.V.NATIVE_SHA:raise ValueError('Exact native context required')
    f=S.V.R.native_fighter(S.CAPTURE);model=S.V.R.AnimatedModel(S.CAPTURE,S.DECODE,f,0)
    joints=f.details['hi']['joints'];desc={7}
    for j in joints:
        if j.parent in desc:desc.add(j.index)
    if desc!={7,8}:raise ValueError('Neck articulation affects an unexpected source subtree')
    head=[pr for pr in model.primitives if pr.draw_joint==8 and pr.variant is None]
    if sum(len(pr.triangles)for pr in head)!=88 or any(set(pr.owners)!={8}for pr in head):
        raise ValueError('Exact rigid helmet geometry required')
    def geometry(world):
        out=[]
        for pr in head:
            p=np.einsum('nij,nj->ni',world[pr.owners],np.c_[pr.points,np.ones(len(pr.points))])[:,:3]
            out.extend(p[pr.triangles])
        return np.array(out)
    tree,_=S.V.ADAPTER.adapted_tree(S.V.ADAPTER.BASE.read_bytes(),S.V.ADAPTER.PRIMARY.read_bytes())
    ns=dict(np=np,struct=struct,R=S.V.R)
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)
        and n.name in{'need','vector','graph_pose','marker'}],type_ignores=[]),str(S.V.ADAPTER.BASE),'exec'),ns)
    prepared=[]
    for row in native['paired_pose_snapshots']:
        if row['actors']['target']['status']not in(171,172):continue
        owner=ns['graph_pose'](row['actors']['owner'],f)[0][0]
        target=ns['graph_pose'](row['actors']['target'],f)[0][0]
        prepared.append((row,owner,target,geometry(owner),geometry(target)))
    row,owner,target,og,tg=next(x for x in prepared if x[0]['tick']==20)
    delta=tg.mean(axis=(0,1))-og.mean(axis=(0,1));v=tg.mean(axis=(0,1))-target[7,:3,3]
    axis=target[7,:3,2]/np.linalg.norm(target[7,:3,2])
    derivative=float(np.dot(delta,np.cross(axis,v)))
    if abs(derivative)<1e-8:raise ValueError('No defined away-gradient for this single-pose roll hypothesis')
    sign=1 if derivative>0 else -1
    angle=sign*np.deg2rad(30.)
    rotate=np.eye(4);rotate[:3,:3]=S.V.R.MF.rot_zyx(0.,0.,angle)
    results=[]
    for row,owner,target,og,tg in prepared:
        changed=target.copy();q=target[7]@rotate@np.linalg.inv(target[7])
        for j in desc:changed[j]=q@target[j]
        if any(not np.array_equal(changed[i],target[i])for i in(0,1,2,6,12,24)):
            raise ValueError('Torso/hand/root/anchor changed outside neck subtree')
        cg=geometry(changed)
        results.append(dict(tick=row['tick'],native_baseline=S.surfaces(og,tg),
            neck_roll_host_counterfactual=S.surfaces(og,cg),
            helmet_centroid_distance_before=float(np.linalg.norm(tg.mean(axis=(0,1))-og.mean(axis=(0,1)))),
            helmet_centroid_distance_after=float(np.linalg.norm(cg.mean(axis=(0,1))-og.mean(axis=(0,1)))),
            fixed_neck_pivot=target[7,:3,3].tolist(),source_torso_hands_and_anchor_unchanged=True))
    if any(Path(n).read_bytes()!=b for n,b in before.items()):raise ValueError('Read-only feasibility inputs changed')
    report=dict(schema='bomberman-one-neck-roll30-helmet-surface-feasibility-v1',completed=True,
        candidate_selected=False,source_authored=False,native_or_GPU_accepted=False,
        inputs_sha256={n:digest(b)for n,b in before.items()},
        predeclared_angle_magnitude_degrees=30,signed_source_neck_local_Z_degrees=sign*30,
        one_pose_direction_association=dict(tick=20,half_squared_centroid_distance_derivative_per_radian=derivative,
            rule='Sign only from actual held20 away-gradient; magnitude fixed30, no angle search'),
        intended_source_recipe='Postmultiply joint07 rotation by constant signed Rz30 at all4 captured clocks; other source local channels unchanged.',
        affected_native_body_descriptors=sorted(desc),rows=results,
        limitations=['Geometric host counterfactual only; no native callbacks or source Action executed.',
            'One held-pose sign association does not prove a generally useful posture or all-matchup clearance.',
            'Helmet mesh includes face/stem; camera-facing knob sprite excluded from camera-independent surface distances.',
            'Native inherited tick18 facing change is not altered or compensated.',
            'Transverse crossings are surface intersections, not a closed-volume penetration-depth measure.'])
    OUT.mkdir();p=OUT/'neck-roll-feasibility.json';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(p),sha256=digest(p.read_bytes()),angle_degrees=sign*30,rows=results)))


if __name__=='__main__':main()
