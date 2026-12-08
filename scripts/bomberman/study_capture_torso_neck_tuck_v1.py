"""One torso90 plus neck15 chin tuck; geometry only, no authoring."""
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

OUT=ROOT/'artifacts/bomberman/capture-torso90-neck15-feasibility-20261208-v1'


def main():
    if OUT.exists():raise ValueError('Fresh feasibility directory required')
    sha=lambda b:hashlib.sha256(b).hexdigest()
    if sha(Path(S.__file__).read_bytes())!='dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5':
        raise ValueError('Exact audited helmet-distance implementation required')
    tracked=[Path(__file__),Path(S.__file__),S.NATIVE,S.CAPTURE/'main.bin',S.CAPTURE/'character.bin',
        S.CAPTURE/'sprites.bin',S.DECODE/'model.gltf',S.DECODE/'model.bin']
    before={str(p):p.read_bytes()for p in tracked}
    if sha(before[str(S.NATIVE)])!=S.V.NATIVE_SHA:raise ValueError('Exact native V7 carrier required')
    native=json.loads(before[str(S.NATIVE)])
    f=S.V.R.native_fighter(S.CAPTURE);model=S.V.R.AnimatedModel(S.CAPTURE,S.DECODE,f,0)
    sprites=S.V.R.AttachedSprites(S.CAPTURE,f)
    joints=f.details['hi']['joints'];desc={2}
    for j in joints:
        if j.parent in desc:desc.add(j.index)
    if desc!=set(range(2,14)):raise ValueError('Unexpected spine/arms/head subtree')
    def geometry(world,draws=None):
        out=[]
        for pr in model.primitives:
            if pr.variant is not None or(draws is not None and pr.draw_joint not in draws):continue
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
        op=ns['graph_pose'](row['actors']['owner'],f)
        tp=ns['graph_pose'](row['actors']['target'],f)
        prepared.append((row,op[0][0],tp[0][0]))
    # Positive anatomical Rx rotates local-up toward local-forward(+Z).
    # Verify its actual head-centroid displacement along that forward axis at
    # the held endpoint, independent of whether it makes collision tests pass.
    endpoint=next(x for x in prepared if x[0]['tick']==20)
    world=endpoint[2];pivot=world[2];head=geometry(world,{8})
    r=np.eye(4);r[:3,:3]=S.V.R.MF.rot_zyx(np.pi/2,0.,0.)
    q=pivot@r@np.linalg.inv(pivot)
    moved=np.einsum('ij,nkj->nki',q,np.concatenate((head,np.ones((*head.shape[:2],1))),axis=2))[...,:3]
    forward=pivot[:3,2]/np.linalg.norm(pivot[:3,2])
    forward_shift=float(np.dot(moved.mean(axis=(0,1))-head.mean(axis=(0,1)),forward))
    if forward_shift<=0:raise ValueError('Declared positive Rx is not an actual forward fold')
    folded_endpoint=world.copy()
    for joint in desc:folded_endpoint[joint]=q@world[joint]
    neck_positive=np.eye(4);neck_positive[:3,:3]=S.V.R.MF.rot_zyx(np.deg2rad(15.),0.,0.)
    nq=folded_endpoint[7]@neck_positive@np.linalg.inv(folded_endpoint[7])
    before_head=geometry(folded_endpoint,{8})
    after_head=np.einsum('ij,nkj->nki',nq,np.concatenate((before_head,np.ones((*before_head.shape[:2],1))),axis=2))[...,:3]
    positive_Y_shift=float(after_head[...,1].mean()-before_head[...,1].mean())
    if abs(positive_Y_shift)<1e-8:raise ValueError('Chin-tuck direction is undefined')
    neck_sign=1 if positive_Y_shift<0 else -1
    neck=np.eye(4);neck[:3,:3]=S.V.R.MF.rot_zyx(neck_sign*np.deg2rad(15.),0.,0.)
    rows=[]
    hand_center=next(center for joint,center,pieces in sprites.parts if joint==12)
    for row,owner,target in prepared:
        changed=target.copy();q=target[2]@r@np.linalg.inv(target[2])
        for joint in desc:changed[joint]=q@target[joint]
        nq=changed[7]@neck@np.linalg.inv(changed[7])
        for joint in(7,8):changed[joint]=nq@changed[joint]
        if any(not np.array_equal(changed[j],target[j])for j in{0,1,24,*range(14,24)}):
            raise ValueError('Root/pelvis/legs/heavy anchor changed')
        oh,th,ch=geometry(owner,{8}),geometry(target,{8}),geometry(changed,{8})
        torso,folded_torso=geometry(target,{2}),geometry(changed,{2})
        if(len(oh),len(th),len(ch),len(torso))!=(88,88,88,42):raise ValueError('Original geometry domain differs')
        full,folded=geometry(target),geometry(changed)
        if len(full)!=286:raise ValueError('Original full body domain differs')
        anchor=owner[24,:3,3]
        hand=(owner[12]@np.r_[hand_center,1.])[:3]
        def closest(point,tris):
            distances=S.point_triangles(point[None,None,:],tris[None,...])
            return float(np.sqrt(max(0.,distances.min())))
        foot=geometry(target,{18,23})
        views={}
        for name,yaw in S.V.VIEWS.items():
            camera=S.V.R.PV.rotation(yaw,0.)
            projected=(folded@camera.T).reshape(-1,3)
            views[name]=dict(full_body_projected_min=projected.min(axis=0).tolist(),
                full_body_projected_max=projected.max(axis=0).tolist())
        rows.append(dict(tick=row['tick'],status=row['actors']['target']['status'],inherited_facing_flip_sample=row['tick']==18,
            actual_spine2_pivot=target[2,:3,3].tolist(),
            computed_pivot_error=float(np.max(np.abs(changed[2,:3,3]-target[2,:3,3]))),
            native_helmet_surface=S.surfaces(oh,th),folded_helmet_surface=S.surfaces(oh,ch),
            owner_capture_anchor_world=anchor.tolist(),owner_original_hand_sprite_center_world=hand.tolist(),
            owner_anchor_to_torso_surface_before=closest(anchor,torso),
            owner_anchor_to_torso_surface_after=closest(anchor,folded_torso),
            owner_hand_center_to_torso_surface_before=closest(hand,torso),
            owner_hand_center_to_torso_surface_after=closest(hand,folded_torso),
            minimum_world_Y_before=float(full[...,1].min()),minimum_world_Y_after=float(folded[...,1].min()),
            unchanged_feet_minimum_world_Y=float(foot[...,1].min()),
            folded_upper_body_minimum_world_Y=float(geometry(changed,desc)[...,1].min()),
            folded_upper_body_below_unchanged_feet=bool(geometry(changed,desc)[...,1].min()<foot[...,1].min()),
            full_body_world_bounds_after=[folded.reshape(-1,3).min(axis=0).tolist(),folded.reshape(-1,3).max(axis=0).tolist()],
            camera_silhouette_bounds_only=views,source_local_translation_scale_and_bone_rest_unchanged=True))
    if any(Path(n).read_bytes()!=b for n,b in before.items()):raise ValueError('Protected feasibility input changed')
    report=dict(schema='bomberman-one-spine90-neck15-chin-tuck-feasibility-v1',completed=True,
        source_authored=False,candidate_selected=False,native_or_GPU_accepted=False,
        predeclared_source_spine2_local_X_degrees=90,predeclared_neck_tuck_magnitude_degrees=15,
        signed_source_neck7_local_X_degrees=neck_sign*15,
        neck_direction_basis=dict(tick=20,positive15_helmet_centroid_world_Y_shift=positive_Y_shift,
            sign_rule='Choose actual downward chin tuck after the fixed90torso fold; no clearance/amplitude search'),
        normal_samples=[x for x in rows if not x['inherited_facing_flip_sample']],
        inherited_flip_sample=[x for x in rows if x['inherited_facing_flip_sample']],
        actual_held20_forward_axis=forward.tolist(),
        actual_held20_helmet_centroid_forward_shift=forward_shift,
        source_recipe='Postmultiply native baseline spine02 Rx(+90) then neck07 Rx(signed15) at all4 source clocks. No whole-body15 stacking.',
        affected_descriptors=sorted(desc),unchanged_root_pelvis_legs_and_hidden_anchor=[0,1,*range(14,25)],
        inputs_sha256={n:sha(b)for n,b in before.items()},rows=rows,
        limits=['Actual torso pivot is unchanged; natural descendant arms/head follow. Source T/S/rest/bone lengths are unchanged by the proposed local rotation.',
            'Torso distances use actual owner hidden28 anchor and actual original hand-sprite center as separate geometric proxies.',
            'WorldY/unchanged-foot comparisons expose floor debt, but a native floor/MP collision pass is not claimed from this captured graph.',
            'Camera bounds are not rendered silhouette quality or GPU acceptance. Attached knob is excluded from camera-independent helmet mesh intersections.',
            'Inherited tick18 facing is retained. No new source/native animation or result was modified.'])
    OUT.mkdir();p=OUT/'torso-fold-feasibility.json';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(p),sha256=sha(p.read_bytes()),forward_shift=forward_shift,
        rows=[{k:x[k]for k in('tick','inherited_facing_flip_sample','computed_pivot_error','folded_helmet_surface','owner_anchor_to_torso_surface_before',
        'owner_anchor_to_torso_surface_after','minimum_world_Y_after','unchanged_feet_minimum_world_Y',
        'folded_upper_body_below_unchanged_feet')}for x in rows])))


if __name__=='__main__':main()
