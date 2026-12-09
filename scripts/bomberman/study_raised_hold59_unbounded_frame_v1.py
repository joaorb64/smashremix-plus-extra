"""Stock DK transport control, then the same held fit over all real offsets.

No ahead-of-root/palm condition is a native requirement. This does not select
a new angle or pose. Any single prototype remains host-only and needs native
map/throw/attachment review, especially when its graphics root lies behind Hero.
"""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import sys
import traceback
import types

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_raised_hold59_frame_v1 as BASE

BASE_SHA='0706198ed9a74a7ea8d12a14d0af155acc1e1c8e1faddad0a4dcfa2523041295'
PLAN=Path(__file__).with_name('raised_hold59_unbounded_frame_plan_v1.json')
PLAN_SHA='8de1bf56349b4f139e4c56d21b58a4c3bc6c5739a7871caa95ee75f9f5e33416'
OWN,S,D=BASE.OWN,BASE.S,BASE.D
SCHEMA='bomberman-source59-stock-transport-gated-unbounded-held-frame-fit-v1'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def matrix_difference(a,b):
    diff=a-b;indices=np.argwhere(diff!=0.)
    raw=np.argwhere(a.astype('>f8').view('>u8')!=b.astype('>f8').view('>u8'))
    return dict(numerically_exact=bool(np.array_equal(a,b)),max_absolute_difference=float(np.max(abs(diff))),
        nonzero_differences=[dict(row=int(i),column=int(j),left=float(a[i,j]),right=float(b[i,j]),delta=float(diff[i,j])) for i,j in indices],
        binary_difference_indices=raw.tolist(),left=a.tolist(),right=b.tolist())


def transport_control(item,stock,template,rotation):
    OWN.need(item['case']=='DK','Transport reference must run on DK before any proposed case')
    rows=[r for r in stock['paired_pose_snapshots'] if r['tick']==8]
    snaps=[r for r in stock['capture_alignment_snapshots'] if r['tick']==8]
    OWN.need(len(rows)==len(snaps)==1,'Unique recorded stock held8 reference required')
    actual=item['states']['target'];reference=rows[0]['actors']['target'];model,_sprite,fighter,meta=item['models']['target']
    OWN.need(actual['kind']==reference['kind']==2 and actual['model_file_id']==reference['model_file_id']==meta['model_id'],'Actual same compiled DK model required')
    stock_pose,stock_worlds,stock_details=BASE.ROUTE.observed_pose(item['graph'],reference,fighter)
    current_root=item['worlds']['target'][actual['TopN']];stock_root=stock_worlds[reference['TopN']]
    roots={}
    for label,actor,world in (('current_Hero_DK',actual,current_root),('recorded_stock_Kirby_DK',reference,stock_root)):
        node=actor['dobjs'][str(actor['TopN'])]
        local=D.local(*(D.vec(bytes.fromhex(node[n])) for n in ('translate','rotate','scale')))
        roots[label]=matrix_difference(local,world)
    local_changes=[];observed_slots=[];absent=[]
    for slot in range(1,32):
        a,b=actual['joint_slots32'][slot],reference['joint_slots32'][slot]
        if a in (0,1) or b in (0,1):
            OWN.need(a in (0,1) and b in (0,1),'Observed joint domains differ')
            absent.append(dict(slot=slot,current=a,stock=b));continue
        OWN.need(str(a) in actual['dobjs'] and str(b) in reference['dobjs'],'Live indexed DObj is absent from the snapshot')
        observed_slots.append(slot)
        for field in ('translate','rotate','scale'):
            va,vb=actual['dobjs'][str(a)][field],reference['dobjs'][str(b)][field]
            if va!=vb:local_changes.append(dict(slot=slot,field=field,current_RAW=va,stock_RAW=vb))
    OWN.need(actual['joint_slots32'][0]==actual['TopN'] and reference['joint_slots32'][0]==reference['TopN'],'TopN slot0 identity differs')
    parts_equal=item['details']['target']['selected_model_parts']==stock_details['selected_model_parts']
    # Reuse the stock world C9 frame with current DK's actual consumed neighbor
    # and scale. These arithmetic inputs, not all pointer-bearing header bytes,
    # must match the original recorded stock receiver.
    stock_snap=snaps[0];current_snap=item['snapshot']
    neighbor_current=bytes.fromhex(current_snap['victim_neighbor_RAW']);neighbor_stock=bytes.fromhex(stock_snap['victim_neighbor_RAW'])
    top_current=bytes.fromhex(current_snap['victim_TopN_RAW']);top_stock=bytes.fromhex(stock_snap['victim_TopN_RAW'])
    arithmetic_inputs_equal=neighbor_current[0x1C:0x28]==neighbor_stock[0x1C:0x28] and top_current[0x40:0x4C]==top_stock[0x40:0x4C]
    matrix=bytes.fromhex(stock_snap['matrix_after_actual_C9A38_RAW'])
    OWN.need(matrix[:0x30]==template[:0x30] and reference['dobjs'][str(reference['TopN'])]['rotate']==rotation,'Recorded stock frame/Euler authority differs')
    output=S.alignment_from_actual_matrix(matrix,neighbor_current,top_current)
    position=np.array(output['transformed_point']);position[1]=current_root[1,3]
    scale=D.vec(top_current,0x40);predicted=D.local(position,D.vec(bytes.fromhex(rotation)),scale)
    root_replay=matrix_difference(predicted,stock_root)
    transported,proof=BASE.M.TRANSPORT.transport_pose(item['poses']['target'],current_root,predicted)
    live=[];ignored=[];joints=fighter.details['hi']['joints']
    used={int(i) for p in model.primitives for i in p.owners}
    for joint in joints:
        slot=joint.index+4
        if actual['joint_slots32'][slot] in (0,1):
            OWN.need(joint.dl is None and joint.index not in used,'Unobserved node owns geometry')
            ignored.append(dict(index=joint.index,slot=slot,no_DL=True,no_rigid_vertex_ownership=True));continue
        live.append(joint.index)
    OWN.need([x['index'] for x in ignored]==[25], 'Exact known unbound unused DK descriptor25 differs')
    all_world=[]
    delta=predicted@np.linalg.inv(current_root)
    for slot in observed_slots:
        ca,sa=actual['joint_slots32'][slot],reference['joint_slots32'][slot]
        OWN.need(ca in item['worlds']['target'] and sa in stock_worlds,'Observed live world matrix missing')
        metric=matrix_difference(delta@item['worlds']['target'][ca],stock_worlds[sa])
        all_world.append(dict(slot=slot,**metric))
    pose_error=max(float(np.max(abs(transported[0][i]-stock_pose[0][i]))) for i in live)
    current_geometry,current_tri,_features=S.solid(model,transported,item['details']['target']['selected_model_parts'])
    stock_geometry,stock_tri,_features=S.solid(model,stock_pose,stock_details['selected_model_parts'])
    OWN.need(current_tri.shape==stock_tri.shape,'Selected solid geometry domains differ')
    vertex_error=float(np.linalg.norm(current_tri-stock_tri,axis=2).max())
    max_world=max(x['max_absolute_difference'] for x in all_world)
    passed=(all(x['numerically_exact'] for x in roots.values()) and not local_changes and parts_equal and arithmetic_inputs_equal
        and root_replay['numerically_exact'] and max_world<=1e-9 and pose_error<=1e-9 and vertex_error<=1e-9)
    result=dict(passed=bool(passed),scope='Pure replay/geometry transport between two already-recorded native DK states; no new CPU/draw/GPU execution.',
        root_D_local_vs_graph=roots,nonTopN_local_TRS_changes=local_changes,observed_live_slots=observed_slots,absent_or_sentinel_slots=absent,
        selected_parts_equal=parts_equal,current_parts=item['details']['target']['selected_model_parts'],stock_parts=stock_details['selected_model_parts'],
        native_consumed_neighbor_translation_and_TopN_scale_equal=arithmetic_inputs_equal,
        stock_C9_current_receiver_exact_F32_position_replay=output,preserved_actual_ground_Y=float(current_root[1,3]),
        stock_root_from_frame_vs_graph=root_replay,root_transport=proof,all_observed_world_matrix_comparisons=all_world,
        compared_live_body_indices=live,ignored_unbound_unused_proof=ignored,
        maximum_live_pose_matrix_error=pose_error,maximum_observed_world_matrix_error=max_world,
        solid_triangles=len(stock_tri),maximum_solid_vertex_transport_error=vertex_error,
        pure_F64_reassociation_budget=1e-9,not_a_pose_or_native_geometry_tolerance_relaxation=True,
        current_and_stock_nonTopN_pose_are_identical=True if not local_changes else False)
    return result


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    raw=Path(BASE.__file__).read_bytes();OWN.need(sha(raw)==BASE_SHA,'Frozen three-endpoint fit required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact transport/unbounded plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({Path(__file__):sha(Path(__file__).read_bytes()),PLAN:PLAN_SHA})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen actual reference/math changed')
    old_plan=json.loads(BASE.PLAN.read_bytes());OWN.need(next(iter(old_plan['cases']))=='DK','DK transport gate must execute before any candidate case')
    tree=ast.parse(raw);target=ast.parse('raw,position,tp,tg,tri,features,transport=target_at(item,0.,rotation,template)').body[0]
    addition=ast.parse("if case=='DK':\n report['stock_DK_transport_control']=_CONTROL(item,stock,template,rotation)\n OWN.need(report['stock_DK_transport_control']['passed'],'Stock/current DK transport convention control failed; inspect recorded matrix/geometry differences')").body[0]
    seed=ast.parse('[[0.,math.inf]]',mode='eval').body;unbounded=ast.parse('[[-math.inf,math.inf]]',mode='eval').body
    counts=dict(control=0,unbounded_seeds=0,schema=0)
    class Unbounded(ast.NodeTransformer):
        def visit_Assign(self,node):
            if ast.dump(node,include_attributes=False)==ast.dump(target,include_attributes=False):
                counts['control']+=1;return [addition,self.generic_visit(node)]
            return self.generic_visit(node)
        def visit_List(self,node):
            if ast.dump(node,include_attributes=False)==ast.dump(seed,include_attributes=False):counts['unbounded_seeds']+=1;return ast.copy_location(ast.parse('[[-math.inf,math.inf]]',mode='eval').body,node)
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value=='bomberman-actual-source59-one-shared-held-frame-host-fit-v1':counts['schema']+=1;return ast.copy_location(ast.Constant(SCHEMA),node)
            return node
    changed=ast.fix_missing_locations(Unbounded().visit(tree));OWN.need(counts==dict(control=1,unbounded_seeds=5,schema=1),'Exact control and five removed ahead-of-palm domain restrictions required')
    module=types.ModuleType('_bomberman_source59_transport_gated_unbounded_fit_v1');module.__dict__.update(BASE.__dict__)
    module.__name__='_bomberman_source59_transport_gated_unbounded_fit_v1';module.__file__=BASE.__file__;module._CONTROL=transport_control
    sys.modules[module.__name__]=module;preexisting=a.output.exists();failure=None
    try:exec(compile(changed,str(BASE.__file__),'exec'),module.__dict__);module.main()
    except BaseException:failure=traceback.format_exc();raise
    finally:
        sys.modules.pop(module.__name__,None);checks={};errors={}
        for f,h in watched.items():
            try:checks[str(f)]=sha(f.read_bytes())==h
            except BaseException:checks[str(f)]=False;errors[str(f)]=traceback.format_exc()
        path=a.output/'raised59-held-frame-study.json'
        if not preexisting and path.is_file():
            report=json.loads(path.read_bytes())
            if report.get('schema')==SCHEMA:
                control_ok=report.get('stock_DK_transport_control',{}).get('passed') is True
                report['unbounded_transport_adapter']=dict(base_SHA256=BASE_SHA,AST_changes=counts,checks=checks,errors=errors,exception=failure,
                    source_pose_and_basis_and_interval_math_unchanged=True,all_real_forward_offsets_allowed=True,
                    stock_transport_control_required_before_any_prototype=True)
                report['passed']=report['passed'] and failure is None and all(checks.values()) and control_ok
                report.setdefault('limits',[]).append('A negative graphics-root/frame offset is not rejected as an ahead-root invariant. Any prototype still requires native capture/throw/map review; no adoption or native pose is inferred.')
                path.write_bytes(OWN.encode(report))
        if failure is None:OWN.need(all(checks.values()),'Protected transport study readset changed')


if __name__=='__main__':main()
