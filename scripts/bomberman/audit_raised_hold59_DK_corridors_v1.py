"""Closest DK anatomy to source59 hand corridors; no new pose/frame choice.

One passive diagnostic call is inserted in the frozen three-endpoint audit.
All its native-frame, source, cache, interval and protection logic is unchanged.
No side-on rotation, angle grid, author, native call or proposed image occurs.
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
PLAN=Path(__file__).with_name('raised_hold59_DK_corridors_plan_v1.json')
PLAN_SHA='953d43587564cf4a0cedc5f7899e579207239844a4789e96eeba748792ec26c9'
OWN,S,D=BASE.OWN,BASE.S,BASE.D
SCHEMA='bomberman-source59-DK-closest-longitudinal-hand-corridor-diagnostic-v1'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def candidates(point,triangle):
    """Closest triangle candidates with barycentric weights, incl degeneracy."""
    a,b,c=triangle;v0=b-a;v1=c-a;normal=np.cross(v0,v1);nn=float(normal@normal);result=[]
    if nn>1e-22:
        q=point-normal*float((point-a)@normal)/nn;v=q-a
        aa,bb,cc=float(v0@v0),float(v0@v1),float(v1@v1);den=aa*cc-bb*bb
        if den>1e-22:
            u=(cc*float(v@v0)-bb*float(v@v1))/den;w=(aa*float(v@v1)-bb*float(v@v0))/den
            if u>=-1e-9 and w>=-1e-9 and u+w<=1.+1e-9:
                weights=np.array([1.-u-w,u,w]);result.append((float((q-point)@(q-point)),weights))
    for i,j in ((0,1),(1,2),(2,0)):
        edge=triangle[j]-triangle[i];ee=float(edge@edge)
        t=0. if ee<1e-24 else float(np.clip(((point-triangle[i])@edge)/ee,0.,1.))
        weights=np.zeros(3);weights[i]=1.-t;weights[j]=t;q=weights@triangle
        result.append((float((q-point)@(q-point)),weights))
    return result


def triangle_corridor(hand,forward,triangle,min_offset=None):
    projected=triangle-hand;projected=projected-np.outer(projected@forward,forward)
    values=candidates(np.zeros(3),projected);minimum=min(v[0] for v in values)
    tied=[weights for dist,weights in values if dist<=minimum+1e-8]
    options=[]
    for weights in tied:
        point=weights@triangle;offset=float((hand-point)@forward)
        if min_offset is None or offset>=min_offset-1e-9:
            moved=point+offset*forward;options.append((float(np.linalg.norm(moved-hand)),offset,point,moved,weights))
    if not options:
        # Convex constrained minimum is at the scalar boundary when no free
        # minimum is admissible. Tied projected edge solutions handle a line-
        # degenerate projection whose nearest set has nonunique forward X.
        query=hand-min_offset*forward
        dist,weights=min(candidates(query,triangle),key=lambda x:x[0])
        point=weights@triangle;moved=point+min_offset*forward
        options.append((math.sqrt(max(0.,dist)),float(min_offset),point,moved,weights))
    return min(options,key=lambda x:(x[0],abs(x[1])))


def clip_band(triangle,low,high):
    polygon=list(triangle)
    for height,sign in ((low,1.),(high,-1.)):
        result=[]
        if not polygon:break
        for a,b in zip(polygon,polygon[1:]+polygon[:1]):
            da,db=sign*(a[1]-height),sign*(b[1]-height)
            if da>=0.:result.append(a)
            if da*db<0.:result.append(a+(b-a)*da/(da-db))
        polygon=result
    return polygon


def summarize_band(triangles,features,low,high):
    groups={}
    for tri,feature in zip(triangles,features):
        points=clip_band(tri,low,high)
        if points:groups.setdefault(str(feature['draw_joint']),[]).extend(points)
    return {key:dict(points=len(points),min=np.min(points,0).tolist(),max=np.max(points,0).tolist(),
        longitudinal_depth=float(np.ptp(np.array(points)[:,0])),lateral_span=float(np.ptp(np.array(points)[:,2])))
        for key,points in groups.items()}


def primitive_controls():
    forward=np.array([1.,0.,0.]);hand=np.zeros(3)
    tri=np.array([[5.,-1.,-1.],[5.,1.,-1.],[5.,0.,1.]])
    free=triangle_corridor(hand,forward,tri);bounded=triangle_corridor(hand,forward,tri,0.)
    OWN.need(free[0]<1e-10 and abs(free[1]+5.)<1e-10 and abs(bounded[0]-5.)<1e-10,'Free/constrained corridor primitive differs')
    degenerate=np.array([[-2.,5.,-1.],[2.,5.,1.],[3.,5.,0.]])
    OWN.need(abs(triangle_corridor(hand,forward,degenerate,0.)[0]-5.)<1e-9,'Degenerate projected corridor primitive differs')
    OWN.need(len(clip_band(np.array([[0.,-1.,0.],[1.,1.,0.],[0.,1.,1.]]),0.,.5))>=3,'Exact height-band clipping differs')
    residual=np.array([0.,6.,8.]);correction=residual*(1.-2./np.linalg.norm(residual))
    OWN.need(abs(np.linalg.norm(residual-correction)-2.)<1e-12,'Outer-touch correction primitive differs')
    return dict(passed=True,controls=4,no_asset_decode_or_CPU=True)


def diagnostic(item,triangles,features,zero_position,template,source_row):
    OWN.need(item['case']=='DK' and len(triangles)==len(features),'Exact selected DK surface ordering required')
    forward=item['forward'];root=item['worlds']['owner'][item['states']['owner']['TopN']][:3,3]
    plane=float((item['point0']-root)@forward);min_offset=-plane
    preferred=np.array([f['draw_joint'] in (1,2,4,5,6,10,11,12,16,17,21,22) for f in features])
    actual=np.array([g[0] for g in item['actual_geometry']['target']])
    OWN.need(actual.shape==triangles.shape,'Actual/reference selected DK topology differs')
    result=dict(primitive_controls=primitive_controls(),case='DK',actual_tick=20,actual_source_clock=12,
        source59_owner_pose_unchanged=True,pose_or_frame_or_native_result_selected=False,
        reference_basis='same opposed/upright stock-supported reference as the failed endpoint fit',
        forward_frame_minimum_offset=min_offset,current_forward_palm_plane=plane,references={})
    for domain,surface in (('actual_DK_carrier',actual),('opposed_reference_zero_offset',triangles)):
        actual_frame=D.affine(bytes.fromhex(item['snapshot']['matrix_after_actual_C9A38_RAW']))
        domain_minimum=-float(((actual_frame[:3,3] if domain=='actual_DK_carrier' else item['point0'])-root)@forward)
        hands={}
        for name,hand in item['hands'].items():
            radius=item['radii'][name];groups={}
            for group,indices in (('full_solid',range(len(surface))),('preferred_anatomy',np.flatnonzero(preferred)),
                    *((f'draw_joint_{joint}',[i for i,f in enumerate(features) if f['draw_joint']==joint]) for joint in sorted({f['draw_joint'] for f in features}))):
                witnesses={}
                for label,lower in (('free_longitudinal',None),('forward_frame_only',domain_minimum)):
                    choices=[]
                    for i in indices:
                        value=triangle_corridor(hand,forward,surface[i],lower);choices.append((value[0],int(i),value))
                    distance,index,value=min(choices,key=lambda x:x[0]);_dist,offset,point,moved,weights=value
                    residual=moved-hand;delta=np.zeros(3) if distance<=radius else residual*(1.-radius/distance)
                    wrist=12 if name=='right' else 6;shoulder,elbow=(10,11) if wrist==12 else (4,5)
                    world=item['candidate'][0];hp,ep,wp=(world[j,:3,3] for j in (shoulder,elbow,wrist))
                    l1,l2=np.linalg.norm(ep-hp),np.linalg.norm(wp-ep);glove_offset=np.linalg.norm(hand-wp)
                    new_hand=hand+delta;fixed_wrist=wp+delta
                    old_head_distance=float(np.sqrt(max(0.,S.SURFACE.point_triangles(hand,item['source_head']).min())))
                    new_head_distance=float(np.sqrt(max(0.,S.SURFACE.point_triangles(new_hand,item['source_head']).min())))
                    witnesses[label]=dict(distance=distance,visible_quad_outer_radius=radius,
                        excess_beyond_outer_contact=max(0.,distance-radius),triangle=index,feature=features[index],
                        barycentric=weights.tolist(),surface_point_before_longitudinal_shift=point.tolist(),
                        longitudinal_offset=offset,surface_point_after_shift=moved.tolist(),
                        hand_to_surface_residual=residual.tolist(),height_residual=float(residual[1]),lateral_residual=float(residual[2]),
                        minimum_hand_point_motion_for_outer_touch=delta.tolist(),
                        workspace=dict(shoulder=hp.tolist(),elbow=ep.tolist(),wrist=wp.tolist(),link_lengths=[float(l1),float(l2)],
                            current_wrist_distance=float(np.linalg.norm(wp-hp)),current_glove_distance=float(np.linalg.norm(hand-hp)),
                            fixed_orientation_shifted_wrist_distance=float(np.linalg.norm(fixed_wrist-hp)),
                            fixed_link_wrist_maximum=float(l1+l2),maximum_glove_distance_with_free_wrist=float(l1+l2+glove_offset),
                            necessary_shifted_glove_distance=float(np.linalg.norm(new_hand-hp)),
                            necessary_free_wrist_glove_workspace_pass=bool(np.linalg.norm(new_hand-hp)<=l1+l2+glove_offset)),
                        own_helmet_point_distances=dict(current=old_head_distance,after_mathematical_point_shift=new_head_distance,
                            not_rigid_glove_alpha_clearance_or_authored_IK=True),
                        mathematical_correction_only_no_source_pose_or_target_motion_applied=True)
                groups[group]=witnesses
            hands[name]=dict(centre=hand.tolist(),groups=groups)
        low=min(p[1]-item['radii'][n] for n,p in item['hands'].items())
        high=max(p[1]+item['radii'][n] for n,p in item['hands'].items())
        result['references'][domain]=dict(hands=hands,forward_frame_minimum_offset=domain_minimum,grip_height_band=[low,high],
            clipped_surface_depth_vs_lateral_span_by_draw_joint=summarize_band(surface,features,low,high),
            full_solid_bounds=dict(min=surface.min((0,1)).tolist(),max=surface.max((0,1)).tolist()))
    result['limits']=['A longitudinal corridor is an analytic translated surface constraint, not native capture/contact or a pose that was applied.',
        'Feature identities retain actual selected DK draw/game joints, including the decorative tie as a separate full-solid possibility; preferred anatomy never silently includes it.',
        'Reported height/lateral residuals and shoulder spheres are necessary workspace facts, not a feasible authored arm solution. Own helmet point distances do not represent glove alpha clearance.',
        'Depth versus lateral span is measured without turning DK. A possible side-on full frame needs shared three-size constraints, real native-implied Euler and status/reset ordering; no yaw is selected here.']
    return result


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    raw=Path(BASE.__file__).read_bytes();OWN.need(sha(raw)==BASE_SHA,'Frozen endpoint fit helper required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact corridor diagnostic plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({Path(__file__):sha(Path(__file__).read_bytes()),PLAN:PLAN_SHA})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen diagnostic evidence/math changed')
    tree=ast.parse(raw);target=ast.parse('raw,position,tp,tg,tri,features,transport=target_at(item,0.,rotation,template)').body[0]
    addition=ast.parse("if case=='DK': report['DK_hand_corridor_diagnostic']=_CORRIDOR(item,tri,features,position,template,raised)").body[0]
    counts=dict(callsite=0,schema=0)
    class Passive(ast.NodeTransformer):
        def visit_Assign(self,node):
            if ast.dump(node,include_attributes=False)==ast.dump(target,include_attributes=False):counts['callsite']+=1;return [node,addition]
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value=='bomberman-actual-source59-one-shared-held-frame-host-fit-v1':counts['schema']+=1;return ast.copy_location(ast.Constant(SCHEMA),node)
            return node
    changed=ast.fix_missing_locations(Passive().visit(tree));OWN.need(counts==dict(callsite=1,schema=1),'Exactly one passive diagnostic call and schema binding required')
    module=types.ModuleType('_bomberman_source59_DK_corridor_diagnostic_v1');module.__dict__.update(BASE.__dict__)
    module.__name__='_bomberman_source59_DK_corridor_diagnostic_v1';module.__file__=BASE.__file__;module._CORRIDOR=diagnostic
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
                complete=('DK_hand_corridor_diagnostic' in report and report['constraint_outer_envelope_feasible'] is False
                    and report['prototype_plates']==0)
                report['passive_corridor_adapter']=dict(base_SHA256=BASE_SHA,AST_changes=counts,
                    all_original_source_interval_and_protection_logic_retained=True,checks=checks,errors=errors,exception=failure,
                    complete_diagnostic_and_original_negative_retained=complete)
                report['passed']=report['passed'] and failure is None and all(checks.values()) and complete
                path.write_bytes(OWN.encode(report))
                if failure is None:
                    OWN.need(complete,'Diagnostic must retain the known negative and produce no prototype')
        if failure is None:OWN.need(all(checks.values()),'Diagnostic readset changed')


if __name__=='__main__':main()
