"""Three held20 endpoints: explicit DK pelvis transfer, same source59 control.

This changes the declared anatomical study target, not the successful catch.
DK hip1/game5 is justified by its actual eligible query and native topology.
Kirby/mirror retain main-body2. No runtime per-kind offset table is proposed.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import traceback
import types

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import audit_grab_same_bone_regrasp_v1 as BASE

BASE_SHA='31e47e9220854a655148240631bcb3fc8d20075273102082d1927e7d2ed2dce2'
PLAN=Path(__file__).with_name('grab_hip_transfer_endpoints_plan_v1.json')
PLAN_SHA='1c915bfcd3be876211f3edb539f9859b649511c2b21a975e24e28b1f78cb1d61'
SCHEMA='bomberman-source59-explicit-DK-hip-transfer-three-held-endpoints-v1'
OWN,D,S=BASE.OWN,BASE.D,BASE.S


def sha(raw):return hashlib.sha256(raw).hexdigest()


def anatomical_reference(case,kind,prior,actor,control,models,graph):
    original=prior['native_collision']['hurt_DObj'];original_draw=prior['caught_draw_index']
    rows=[r for r in control['paired_pose_snapshots'] if r['tick']==20]
    OWN.need(len(rows)==1,'Unique actual stable held20 required')
    target=rows[0]['actors']['target'];model,_sprites,fighter,_meta=models['target']
    semantic=dict(original_accepted_catch_DObj=original,original_accepted_draw_index=original_draw,
        original_successful_catch_not_reinterpreted=True,per_kind_translation_or_scale_parameter=False)
    if case=='DK':
        OWN.need(kind==target['kind']==2 and original_draw==2,'Exact DK caught-upper-body reference required')
        queries=[e for e in actor['events'] if e['kind']=='geometry' and e.get('result')==0
                 and int.from_bytes(bytes.fromhex(e['hurt_bytes'])[4:8],'big')==5]
        OWN.need(len(queries)==1 and queries[0]['returned'] is True
                 and queries[0]['id']<prior['native_collision']['geometry_event'],
                 'Exact first eligible native DK hip query required; it remains a catch miss')
        query=queries[0];pointer=int.from_bytes(bytes.fromhex(query['hurt_bytes'])[8:12],'big');draw=1
        joints=fighter.details['hi']['joints']
        children=[j.index for j in joints if j.parent==1]
        OWN.need(joints[1].parent==0 and children==[2,15,20],
                 'Actual pelvis branch to spine and both leg roots required')
        OWN.need(all(r['actors']['target']['joint_slots32'][5]==pointer for r in control['paired_pose_snapshots']),
                 'Actual hip5 DObj must remain live through all seven native snapshots')
        semantic.update(role='DK pelvis/hip transfer candidate; belt/leg/groin placement requires neutral visible-grip review',
            anatomical_authority=dict(actual_eligible_query_event=query['id'],actual_query_result=0,
                actual_hurt_header_RAW=query['hurt_bytes'],actual_native_slot=5,model_descriptor=1,
                parent_descriptor=0,children_descriptors=children),
            source_or_runtime_grip_transfer_implemented=False)
    else:
        OWN.need(case in ('Kirby','mirror') and original_draw==2,'Exact declared main-body2 comparison required')
        pointer,draw=original,original_draw
        semantic.update(role='Existing caught main-body2 retained as declared comparison',
            anatomical_authority=dict(actual_native_slot=draw+4,actual_accepted_hurt_header_RAW=prior['native_collision']['hurt_header_RAW']))
    OWN.need(target['joint_slots32'][draw+4]==pointer,'Chosen anatomical DObj/slot identity differs')
    _pose,_world,detail=BASE.ROUTE.observed_pose(graph,target,fighter)
    parts=detail['selected_model_parts'];triangles=[];provenance=[];full=0
    for pi,primitive in enumerate(model.primitives):
        chosen=parts.get(primitive.draw_joint)
        if ((primitive.variant is None and chosen is not None)
                or (primitive.variant is not None and chosen!=primitive.variant)):continue
        for fi,face in enumerate(primitive.triangles):
            owners=primitive.owners[face].astype(int)
            if primitive.draw_joint==draw and np.all(owners==draw):
                corners=primitive.points[face].copy();triangles.append(corners)
                provenance.append(dict(full_solid_triangle_index=full,primitive_index=pi,object=primitive.name,
                    primitive_face_index=fi,corner_vertex_indices=list(map(int,face)),corner_owner_indices=owners.tolist(),
                    canonical_owner_local_corners=corners.tolist(),canonical_owner_local_corners_F64_BE_RAW=corners.astype('>f8').tobytes().hex()))
            full+=1
    canonical=np.array(triangles)
    if case=='DK':
        OWN.need(len(canonical)==10 and {p['object'] for p in provenance}=={'hi_j01'},
                 'Exact ten genuinely hip-owned native triangles required; no other bone fallback')
    else:
        OWN.need(sha(canonical.astype('>f8').tobytes())==prior['canonical_caught_rigid_coordinates']['canonical_F64_BE_SHA256'],
                 'Retained Kirby/mirror canonical main-body surface changed')
    semantic.update(hold_target_DObj=pointer,hold_target_descriptor=draw,canonical_rigid_triangles=len(canonical),
        canonical_decoded_bind_local_F64_BE_SHA256=sha(canonical.astype('>f8').tobytes()),
        full_geometry_overlap_domain_unchanged=True)
    return pointer,draw,canonical,provenance,semantic


def expected_reference(case,prior,control):
    result={r['tick']:dict(r) for r in prior['rows']}
    for tick,row in result.items():
        if case!='DK':
            row['expected_semantic_joint_world']=row['caught_joint_world'];continue
        native=next(r for r in control['paired_pose_snapshots'] if r['tick']==tick)['actors']['target']
        hip,spine=native['joint_slots32'][5],native['joint_slots32'][6]
        child=native['dobjs'][str(spine)]
        OWN.need(child['parent14']==hip,'Actual spine2 must parent directly to selected pelvis1')
        local=D.local(*(D.vec(bytes.fromhex(child[n])) for n in ('translate','rotate','scale')))
        # This is a NEW derived expected matrix, not a rewrite/flattening of the
        # earlier caught-body proof. Native local TRS supplies the exact link.
        row['expected_semantic_joint_world']=(np.array(row['caught_joint_world'])@np.linalg.inv(local)).tolist()
    return result


def adapted_tree(raw):
    tree=ast.parse(raw);dump=lambda n:ast.dump(n,include_attributes=False)
    names=('pointer','draw','provenance','canonical')
    main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    case_loop=next(n for n in ast.walk(main) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple)
                   and [x.id for x in n.target.elts if isinstance(x,ast.Name)]==['case','kind'])
    begin=next(i for i,n in enumerate(case_loop.body) if isinstance(n,ast.Assign) and
               any(isinstance(t,ast.Name) and t.id=='pointer' for t in n.targets))
    end=next(i for i,n in enumerate(case_loop.body[begin:],begin) if isinstance(n,ast.Expr) and
             isinstance(n.value,ast.Call) and any(isinstance(a,ast.Constant) and a.value=='Exact retained canonical same-bone surface required' for a in n.value.args))
    removed=case_loop.body[begin:end+1]
    OWN.need(len(removed)==5 and [n.targets[0].id for n in removed[:4]]==list(names),'Exact original caught-surface setup required')
    del case_loop.body[begin:end+1]
    graph_target=ast.parse('graph._owned_descriptor_counts=counts').body[0]
    counts=dict(surface_setup=1,reference=0,prior_reference=0,ticks=0,schema=0,plan_name=0,plan_sha=0,
        anatomical_note=0,observations=0,supported_gate=0,expected_matrix_key=0,rule=0,limit=0)
    class Endpoint(ast.NodeTransformer):
        def visit_Assign(self,node):
            if any(isinstance(t,ast.Name) and t.id=='TICKS' for t in node.targets):
                counts['ticks']+=1;return ast.copy_location(ast.parse('TICKS=(20,)').body[0],node)
            if dump(node)==dump(graph_target):
                counts['reference']+=1
                return [node,*ast.parse('pointer,draw,canonical,provenance,semantic=_REFERENCE(case,kind,prior,actor,control,models,graph)').body]
            if any(isinstance(t,ast.Name) and t.id=='prior_rows' for t in node.targets):
                counts['prior_reference']+=1
                node.value=ast.parse('_EXPECTED(case,prior,control)',mode='eval').body
            return self.generic_visit(node)
        def visit_keyword(self,node):
            node=self.generic_visit(node)
            if node.arg=='no_new_bone_or_per_kind_shift':
                counts['anatomical_note']+=1;node.arg='no_runtime_per_kind_shift'
                return [node,ast.keyword(arg='anatomical_hold_target',value=ast.Name(id='semantic',ctx=ast.Load()))]
            if node.arg=='observations':counts['observations']+=1;node.value=ast.Constant(3)
            if node.arg=='all15_fixed_hand_height_constraints_supported':
                counts['supported_gate']+=1;node.arg='all3_held_endpoint_constraints_supported'
                node.value=ast.parse('supported==3 and unresolved==0',mode='eval').body
            return node
        def visit_Constant(self,node):
            replacements={
                'grab_same_bone_regrasp_plan_v1.json':('plan_name',PLAN.name),BASE.PLAN_SHA:('plan_sha',PLAN_SHA),
                'bomberman-source59-same-caught-bone-surface-regrasp-feasibility-v1':('schema',SCHEMA),
                'caught_joint_world':('expected_matrix_key','expected_semantic_joint_world'),
                'At the actual dominant visible-control height, use real same-bone surface cross-sections. Remove full source/presentation helmet and torso conflicts, then select one minimum-XZ-shift interval-centre candidate.':
                    ('rule','At held20 only, explicitly transfer the DK hold feature to measured native pelvis/hip1; retain Kirby/mirror main-body2. Same source59 dominant-control height and full clearance analytic segment rule; no runtime per-kind offsets.'),
                'One existing source59 pose sequence, same caught bone, actual Y/Euler/local target poses and physical scales. No new authoring/runtime storage/CPU/raster occurs.':
                    ('limit','Three stable held20 endpoints only. DK pelvis transfer is explicit and does not reinterpret its accepted caught-body2 query. Kirby/mirror main-body2 stay declared. Actual Y/Euler/local poses/scales, source59 acting and all geometry remain unchanged; no runtime rule or source/native adoption is earned.')}
            if isinstance(node.value,str) and node.value in replacements:
                key,value=replacements[node.value];counts[key]+=1
                return ast.copy_location(ast.Constant(value),node)
            return node
    changed=ast.fix_missing_locations(Endpoint().visit(tree))
    expected={k:1 for k in counts};expected['observations']=2
    OWN.need(counts==expected,'Exact anatomical-target/three-endpoint adapter shape differs')
    return changed,counts


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    raw=Path(BASE.__file__).read_bytes();OWN.need(sha(raw)==BASE_SHA,'Frozen full same-bone study required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact explicit hip-transfer plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen semantic/native/surface readset changed')
    tree,counts=adapted_tree(raw)
    module=types.ModuleType('_bomberman_explicit_hip_transfer_endpoints_v1');module.__dict__.update(BASE.__dict__)
    module.__name__='_bomberman_explicit_hip_transfer_endpoints_v1';module.__file__=BASE.__file__
    module._REFERENCE,module._EXPECTED=anatomical_reference,expected_reference
    sys.modules[module.__name__]=module;preexisting,failure=a.output.exists(),None
    try:exec(compile(tree,str(BASE.__file__),'exec'),module.__dict__);module.main()
    except BaseException:failure=traceback.format_exc();raise
    finally:
        sys.modules.pop(module.__name__,None);checks,errors={},{}
        for f,h in watched.items():
            try:checks[str(f)]=sha(f.read_bytes())==h
            except BaseException:checks[str(f)]=False;errors[str(f)]=traceback.format_exc()
        path=a.output/'same-bone-regrasp.json'
        if not preexisting and path.is_file():
            report=json.loads(path.read_bytes())
            if report.get('schema')==SCHEMA:
                report['explicit_anatomical_endpoint_adapter']=dict(base_SHA256=BASE_SHA,AST_changes=counts,
                    checks=checks,errors=errors,exception=failure,actual_catch_history_preserved=True,
                    DK_target_is_hip1_not_caught_body2=True,all_math_geometry_and_source59_pose_functions_unchanged=True,
                    three_held20_endpoints_only=True)
                report['passed']=report['passed'] and failure is None and all(checks.values()) and not errors
                path.write_bytes(OWN.encode(report))
        if failure is None:OWN.need(all(checks.values()) and not errors,'Hip-transfer readset changed')


if __name__=='__main__':main()
