"""One chest-height Hero grip and a common forward-frame constraint audit.

Root alone executes geometry under the existing lease. This reads completed
native pairs and saved source observations; it does not author, encode or run a
fighter. A scalar interval is solved analytically, rather than sweeping poses,
angles or victim-specific offsets. Contact envelopes are necessary geometric
tests, not proof of texture-alpha contact or a natural grasp.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_stock_kirby_grab_reference_v1 as STOCK
from scripts.bomberman import study_owned_grab_step58_native_hold_frame_v2 as TRANSPORT

BASE, S, OWN, VIEW, ROUTE, D = STOCK.BASE, STOCK.S, STOCK.OWN, STOCK.VIEW, STOCK.ROUTE, STOCK.D
PLAN = Path(__file__).with_name('grab_step58_centred_hold_plan_v2.json')
PLAN_SHA = '9e25b052eb63e29500332bb70e8c3977c3b1c5875abc055b78d93959c305603c'
SOURCE = ROOT / 'artifacts/bomberman/owned-grab-step58-source-study-20261208-v3/source-step58-study.json'
SOURCE_SHA = '755ad66275099148ebe8e7790200d48abc1d71e560722bd3bd95a8f722e7dbdb'
STOCK_PREVIEW = ROOT / 'artifacts/bomberman/stock-Kirby-DK-native-paired-preview-20261209-v1/stock-native-pair-preview.json'
STOCK_PREVIEW_SHA = '3e674c55ef70f84ad341358ab9f8939195a66f792fd24b39f16c653219e1b97d'
REVIEW = ROOT / 'artifacts/bomberman/stock-Kirby-DK-independent-review-20261209-v1/review.json'
REVIEW_SHA = '00d8a4ba1509abe36d638e19046d13274625411c5fe157bcb8d43a2fb2fc1940'
TARGETS = {6: np.array([60., 122., 50.]), 12: np.array([-60., 122., 50.])}
MARGIN = 2.0


def sha(raw): return hashlib.sha256(raw).hexdigest()


def json_safe(value):
    if isinstance(value,float) and not math.isfinite(value):
        return '-infinity' if value<0 else 'infinity'
    if isinstance(value,dict): return {k:json_safe(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [json_safe(v) for v in value]
    return value


def merge(intervals, eps=1e-8):
    result = []
    for lo, hi in sorted((float(a), float(b)) for a, b in intervals if a <= b):
        if result and lo <= result[-1][1] + eps: result[-1][1] = max(result[-1][1], hi)
        else: result.append([lo, hi])
    return result


def intersect(a, b):
    return merge((max(x, u), min(y, v)) for x, y in a for u, v in b if max(x, u) <= min(y, v))


def subtract(a, b):
    for u, v in merge(b):
        next_a = []
        for x, y in a:
            if v <= x or u >= y: next_a.append([x, y]); continue
            if x < u: next_a.append([x, u])
            if v < y: next_a.append([v, y])
        a = next_a
    return a


def linear_clip(interval, value, slope, low, high):
    if abs(slope) < 1e-12: return interval if low <= value <= high else None
    lo, hi = sorted(((low-value)/slope, (high-value)/slope))
    lo, hi = max(interval[0], lo), min(interval[1], hi)
    return (lo, hi) if lo <= hi else None


def ball_interval(point, direction, radius):
    aa = float(direction@direction); bb = 2.*float(point@direction)
    cc = float(point@point)-radius*radius
    if aa < 1e-24: return (-math.inf, math.inf) if cc <= 0 else None
    disc = bb*bb-4.*aa*cc
    if disc < -1e-9: return None
    root = math.sqrt(max(0., disc))
    return ((-bb-root)/(2.*aa), (-bb+root)/(2.*aa))


def triangle_contact_intervals(hand, forward, triangle, radius):
    """Exact line intersection with triangle + radius ball (face/edges/vertices)."""
    velocity = -forward; result = []
    a, b, c = triangle; normal = np.cross(b-a, c-a); nn = float(normal@normal)
    if nn > 1e-20:
        normal /= math.sqrt(nn)
        face = linear_clip((-math.inf, math.inf), float((hand-a)@normal), float(velocity@normal), -radius, radius)
        if face:
            # Projection onto the triangle plane has the same in-plane edges.
            for start, end in ((a,b),(b,c),(c,a)):
                inward = np.cross(normal, end-start)
                face = linear_clip(face, float((hand-start)@inward), float(velocity@inward), 0., math.inf)
                if face is None: break
            if face: result.append(face)
    for start, end in ((a,b),(b,c),(c,a)):
        edge = end-start; ee = float(edge@edge)
        if ee > 1e-20:
            rel = hand-start; s0 = float(rel@edge)/ee; sd = float(velocity@edge)/ee
            perpendicular = rel-s0*edge; speed = velocity-sd*edge
            interval = ball_interval(perpendicular, speed, radius)
            if interval:
                interval = linear_clip(interval, s0, sd, 0., 1.)
                if interval: result.append(interval)
        interval = ball_interval(hand-start, velocity, radius)
        if interval: result.append(interval)
    return merge(result)


def collision_intervals(a, b, forward, margin):
    """Triangle SAT intervals for B+d*forward, with conservative world margin.

    All axes are valid separating axes, including in-plane axes for coplanar
    triangles. An allowed point is separated by >=margin on at least one axis
    for every pair. Exact selected-point surface metrics remain independent.
    """
    intervals = []
    for tri in a:
        aa = np.broadcast_to(tri, b.shape); ea = np.roll(aa,-1,axis=1)-aa
        eb = np.roll(b,-1,axis=1)-b
        na = np.cross(ea[:,0],ea[:,1]); nb = np.cross(eb[:,0],eb[:,1])
        axes = np.concatenate((na[:,None],nb[:,None],
            np.cross(ea[:,:,None],eb[:,None,:]).reshape(len(b),9,3),
            np.cross(na[:,None],ea),np.cross(na[:,None],eb),
            np.cross(nb[:,None],ea),np.cross(nb[:,None],eb)),axis=1)
        norms = np.linalg.norm(axes,axis=2); valid = norms > 1e-10
        axes = axes/np.where(valid,norms,1.)[:,:,None]
        pa = np.einsum('njc,nkc->nkj',aa,axes); pb = np.einsum('njc,nkc->nkj',b,axes)
        lower = pa.min(2)-pb.max(2)-margin; upper = pa.max(2)-pb.min(2)+margin
        speed = axes@forward; moving = valid & (abs(speed)>1e-12)
        safe_speed = np.where(moving,speed,1.)
        first, last = lower/safe_speed, upper/safe_speed
        low = np.where(moving,np.minimum(first,last),-math.inf)
        high = np.where(moving,np.maximum(first,last),math.inf)
        impossible = valid & ~moving & ((lower>0.) | (upper<0.))
        lo, hi = low.max(1), high.min(1)
        good = ~impossible.any(1) & (lo<=hi)
        intervals.extend(zip(lo[good],hi[good]))
    return merge(intervals)


def minimum_rotation(a, b):
    a, b = a/np.linalg.norm(a), b/np.linalg.norm(b)
    v = np.cross(a,b); c = float(a@b)
    OWN.need(c > -1.+1e-10, 'Antipodal arm rotation is outside the one-pose contract')
    k = np.array([[0.,-v[2],v[1]],[v[2],0.,-v[0]],[-v[1],v[0],0.]])
    return np.eye(3)+k+k@k/(1.+c)


def about(point, rotation):
    m = np.eye(4); m[:3,:3] = rotation; m[:3,3] = point-rotation@point
    return m


def chest_pose(pose, fighter, prefix, weight):
    """Bilateral fixed-link IK; unchanged torso/head/legs/scales, no source save."""
    world, scales = pose; changed = world.copy(); proofs = []
    if weight == 0.: return (changed,scales.copy()), proofs
    joints = fighter.details['hi']['joints']
    for shoulder, elbow, wrist in ((4,5,6),(10,11,12)):
        descendants = {shoulder}
        for j in joints:
            if j.parent in descendants: descendants.add(j.index)
        expected = {4,5,6} if shoulder==4 else {10,11,12,13}
        forearm = {5,6} if elbow==5 else {11,12,13}
        OWN.need(descendants == expected, 'Exact pinned source arm subtree differs')
        if shoulder==10:
            OWN.need(joints[13].parent==12 and joints[13].dl is None, 'Wrist child13 contract differs')
        p, e, q = (world[j,:3,3] for j in (shoulder,elbow,wrist))
        declared = (prefix@np.r_[TARGETS[wrist],1.])[:3]
        goal = q+weight*(declared-q)
        l1, l2 = np.linalg.norm(e-p), np.linalg.norm(q-e)
        axis = goal-p; distance = np.linalg.norm(axis); axis /= distance
        OWN.need(abs(l1-l2)+1e-6 < distance < l1+l2-1e-6, 'Declared wrist goal is outside fixed-link reach')
        pole = e-p-axis*float((e-p)@axis)
        OWN.need(np.linalg.norm(pole)>1e-8,'Current elbow does not define a stable pole')
        pole /= np.linalg.norm(pole)
        along = (l1*l1-l2*l2+distance*distance)/(2.*distance)
        new_e = p+along*axis+math.sqrt(max(0.,l1*l1-along*along))*pole
        da = about(p,minimum_rotation(e-p,new_e-p))
        for j in sorted(descendants): changed[j] = da@world[j]
        moved_q = changed[wrist,:3,3]
        db = about(new_e,minimum_rotation(moved_q-new_e,goal-new_e))
        for j in sorted(forearm): changed[j] = db@changed[j]
        error = max(abs(np.linalg.norm(changed[elbow,:3,3]-p)-l1),
                    abs(np.linalg.norm(changed[wrist,:3,3]-changed[elbow,:3,3])-l2))
        OWN.need(error<=2e-5 and np.linalg.norm(changed[wrist,:3,3]-goal)<=2e-5,'Fixed-link host IK failed')
        attachment_error = 0.
        if wrist==12:
            attachment_error=float(np.max(abs(np.linalg.inv(changed[12])@changed[13]-np.linalg.inv(world[12])@world[13])))
            OWN.need(attachment_error<=2e-9, 'Wrist child13 relative transform changed')
        proofs.append(dict(wrist=wrist,model_goal=TARGETS[wrist].tolist(),weight=weight,
            upper_subtree=sorted(descendants),forearm_subtree=sorted(forearm),
            child13_relative_transform_error=attachment_error,
            actual_goal=goal.tolist(),link_lengths=[float(l1),float(l2)],reach_reserve=float(l1+l2-distance),
            link_error=float(error),wrist_error=float(np.linalg.norm(changed[wrist,:3,3]-goal))))
    unchanged=[j for j in range(25) if j not in (4,5,6,10,11,12,13)]
    OWN.need(np.array_equal(world[unchanged],changed[unchanged]),'Non-arm source pose changed')
    return (changed,scales.copy()), proofs


def raw_frame(template, point):
    raw = bytearray(template)
    for i,value in enumerate(point):struct.pack_into('>f',raw,0x30+4*i,float(value))
    return bytes(raw)


def primitive_controls():
    tri=np.array([[0.,-2.,-2.],[0.,2.,-2.],[0.,0.,2.]])
    got=triangle_contact_intervals(np.zeros(3),np.array([1.,0.,0.]),tri,1.)
    OWN.need(np.allclose(got,[[-1.,1.]]),'Face capsule primitive differs')
    OWN.need(intersect([[0.,3.]],[[2.,4.]])==[[2.,3.]],'Interval intersection differs')
    OWN.need(subtract([[0.,5.]],[[2.,3.]])==[[0.,2.],[3.,5.]],'Interval subtraction differs')
    b=tri[None]+[5.,0.,0.]
    got=collision_intervals(tri[None],b,np.array([1.,0.,0.]),0.)
    OWN.need(np.allclose(got,[[-5.,-5.]]),'Coplanar crossing translation differs')
    q=minimum_rotation(np.array([1.,0.,0.]),np.array([0.,1.,0.]))
    OWN.need(np.allclose(q@[1.,0.,0.],[0.,1.,0.]) and np.allclose(q.T@q,np.eye(3)),'Minimum rotation differs')
    return dict(controls=5,passed=True,no_native_or_geometry_decode=True)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing lease required')
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own output required')
    plan_raw=PLAN.read_bytes();OWN.need(sha(plan_raw)==PLAN_SHA,'Exact one-pose constraint/readset plan required')
    plan=json.loads(plan_raw);watched={ROOT/n:h for n,h in plan['readset'].items()}
    watched.update({PLAN:PLAN_SHA,Path(__file__):sha(Path(__file__).read_bytes())})
    OWN.need(all(sha(f.read_bytes())==h for f,h in watched.items()),'Frozen evidence/helpers changed')
    for directory in (cap,ROOT/'extra_characters/Bomberman',*(f.parent for f in watched)):
        OWN.need(not(out==directory or out.is_relative_to(directory) or directory.is_relative_to(out)),'Output overlaps inputs')
    subject=S.BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    watched.update({subject.rom_path:plan['ROM_sha256'],subject.symbols_path:plan['symbols_sha256']})
    protected={}
    for name in ('inputs','parent-inputs','package','generated-src'):
        bound=12000 if name=='generated-src' else 2048
        protected[name]=dict(path=str(cap/name),bound=bound,sha256={k:sha(v) for k,v in OWN.SAFE.snapshot(cap/name,bound).items()})
    profile=json.loads((cap/'inputs/profile.json').read_bytes())
    OWN.need([j['parent'] for j in profile['joints']]==plan['whole_parent_map'], 'Pinned source25 topology differs')
    source=json.loads(SOURCE.read_bytes());source_rows={(r['slot'],r['tick']):r for r in source['quarter_rows']}
    stock=json.loads((STOCK.NATIVE/'lower-grab-control.json').read_bytes())
    stock_snaps=[x for x in stock['capture_alignment_snapshots'] if x['tick'] in (6,7,8)]
    OWN.need(len(stock_snaps)==3,'Actual stock held C9 frame domain differs')
    templates=[bytes.fromhex(x['matrix_after_actual_C9A38_RAW']) for x in stock_snaps]
    OWN.need(all(r[:0x30]==templates[0][:0x30] for r in templates),'Stock held orientation is not constant')
    template=templates[0];basis=D.affine(template)[:3,:3]
    OWN.need(np.max(abs(basis.T@basis-np.eye(3)))<2e-6 and np.linalg.det(basis)>0.,'Stock unit upright frame differs')
    stock_rows={r['tick']:r for r in stock['paired_pose_snapshots']}
    rotations=[stock_rows[t]['actors']['target']['dobjs'][str(stock_rows[t]['actors']['target']['TopN'])]['rotate'] for t in (6,7,8)]
    OWN.need(len(set(rotations))==1 and rotations[0]=='00000000bfc90fdb00000000','Actual stock native-implied upright output differs')
    baseline=json.loads((BASE.BASELINE/'grasp-pivot-design.json').read_bytes())
    out.mkdir();report=dict(schema='bomberman-owned58-one-centred-chest-grip-analytic-host-constraints-v2',passed=False,
        one_pose_no_angle_or_offset_sweep=True,source_or_actor_or_packet_saved=False,cases={},
        primitive_controls=primitive_controls(),stock_orientation_template_RAW=template.hex(),native_rotation_authority=rotations[0],
        required_wrist_model_goals={str(k):v.tolist() for k,v in TARGETS.items()},
        frame_rule='upright opposed stock-supported basis; centred side0; forward = one-hand-to-two-hand palm reference + one common scalar d; Y follows palm-reference height but native groundY stays actual')
    try:
        feasible=[[0.,math.inf]];contact_all=[[0.,math.inf]];forbidden_all=[];prepared=[];selection=[]
        for case,kind in plan['cases'].items():
            native=ROOT/f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control=json.loads((native/'lower-grab-control.json').read_bytes());actor=json.loads((native/'actor.json').read_bytes())
            OWN.need(control['passed'] is True and actor['passed'] is True and OWN.encode(control['subject'])==OWN.encode(dict(subject.report)),'Complete matched native pair required')
            models={role:STOCK.CACHE.meshes(BASE.BASELINE/case,subject,role,baseline['cases'][case]['model_metadata'][role]) for role in ('owner','target')}
            if kind==77:
                b,_s,f,m=models['target'];models['target']=(b,VIEW.R.AttachedSprites(BASE.BASELINE/case/'target-native-pair',f),f,m)
            counts,domain=S.domain(models,control['paired_pose_snapshots']);graph,graph_info=ROUTE.observed_graph();graph._owned_descriptor_counts=counts
            body,sprites,fighter,_m=models['owner']
            joints=fighter.details['hi']['joints']
            OWN.need([j.parent for j in joints]==plan['whole_parent_map'], 'Actual compiled25 topology differs from source')
            OWN.need(joints[13].parent==12 and joints[13].dl is None
                and not any(p.draw_joint==13 and len(p.triangles) for p in body.primitives)
                and not any(13 in p.owners for p in body.primitives)
                and {j for j,_c,_p in sprites.parts}=={6,8,12}, 'Exact nonvisual child13/attachment ownership differs')
            centres={j:np.r_[c,1.] for j,c,_ in sprites.parts}
            radii={j:float(max(np.linalg.norm(piece[0],axis=1).max() for piece in pieces)) for j,_c,pieces in sprites.parts if j in (6,12)}
            events={e['id']:e for e in actor['events']};rows=[];report['cases'][case]=dict(domain=domain,graph=graph_info,rows=rows)
            for row in control['paired_pose_snapshots']:
                if row['tick'] not in S.TICKS:continue
                states=row['actors'];poses={};worlds={};details={}
                for role,(_b,_s,f,_m) in models.items():
                    poses[role],worlds[role],details[role]=ROUTE.observed_pose(graph,states[role],f)
                snapshot=BASE.SELECT.select_direct(control['capture_alignment_snapshots'],row['tick'],events,selection)[0]
                proof=D.validate_frame(snapshot);OWN.need(not proof['signed_zero_differences'],'Baseline C9 reconstruction differs')
                slot,clock=S.BASE.source_role(states['owner']);sr=source_rows[slot,clock]
                prefix=poses['owner'][0][0]@np.linalg.inv(np.array(sr['world'])[0])
                u=min(1.,max(0.,clock/12.));w=u*u*(3.-2.*u)
                report['last_context']=dict(case=case,tick=row['tick'],source_clock=clock,weight=w)
                candidate,ik=chest_pose(poses['owner'],fighter,prefix,w)
                owner=states['owner'];target=states['target'];root=worlds['owner'][owner['TopN']][:3,3]
                forward=worlds['owner'][owner['TopN']][:3,:3]@np.array([0.,0.,1.]);forward/=np.linalg.norm(forward)
                OWN.need(np.allclose(forward,[1.,0.,0.],atol=2e-6),'Only actual LR+1 reference is qualified')
                right,left=((candidate[0][j]@centres[j])[:3] for j in (12,6))
                palm_ref=right+w*.5*(left-right)
                point=root+float((palm_ref-root)@forward)*forward;point[1]=palm_ref[1]
                raw=raw_frame(template,point)
                output=S.alignment_from_actual_matrix(raw,bytes.fromhex(snapshot['victim_neighbor_RAW']),bytes.fromhex(snapshot['victim_TopN_RAW']))
                oldroot=worlds['target'][target['TopN']];newpos=np.array(output['transformed_point']);newpos[1]=oldroot[1,3]
                scale=D.vec(bytes.fromhex(target['dobjs'][str(target['TopN'])]['scale']))
                derived_root=D.local(newpos,D.vec(bytes.fromhex(rotations[0])),scale)
                changed_target,transport=TRANSPORT.transport_pose(poses['target'],oldroot,derived_root)
                target_geo,target_tri,target_meta=S.solid(models['target'][0],changed_target,details['target']['selected_model_parts'])
                helmet=S.BASE.triangle_owner(body,candidate,8);OWN.need(helmet.shape==(88,3,3),'All88 Hero helmet triangles required')
                owner_geo,owner_tri,owner_meta=S.solid(body,candidate,details['owner']['selected_model_parts'])
                grip_mask=np.array([m['draw_joint'] in plan['anatomical_grip_draw_joints'][case] for m in target_meta])
                OWN.need(grip_mask.any(),'Anatomical grip domain is empty')
                helmet_forbidden=collision_intervals(helmet,target_tri,forward,MARGIN)
                torso=S.BASE.triangle_owner(body,candidate,2)
                body_mask=np.array([m['draw_joint'] in plan['distinct_body_draw_joints'][case] for m in target_meta])
                OWN.need(len(torso)>0 and body_mask.any(),'Declared distinct body geometry is absent')
                body_forbidden=collision_intervals(torso,target_tri[body_mask],forward,MARGIN)
                forbidden=merge(helmet_forbidden+body_forbidden)
                hand_constraints={};contact=[[0.,math.inf]]
                engaged=(12,6) if w>=.5 else (12,)
                for j,hand in ((12,right),(6,left)):
                    radius=radii[j]*float(candidate[1][j]);intervals=[]
                    for tri in target_tri[grip_mask]:intervals.extend(triangle_contact_intervals(hand,forward,tri,radius))
                    intervals=intersect([[0.,math.inf]],merge(intervals))
                    hand_constraints['right' if j==12 else 'left']=dict(visible_quad_circumradius_outer_envelope=radius,intervals=intervals,engaged=j in engaged)
                    if j in engaged:contact=intersect(contact,intervals)
                available=subtract(contact,forbidden)
                contact_all=intersect(contact_all,contact);forbidden_all.extend(forbidden);feasible=intersect(feasible,available)
                glyphs={v:sprites.geometry(candidate,yaw) for v,yaw in S.BASE.VIEWS.items()}
                own_glove_helmet={}
                for view,geometry in glyphs.items():
                    at=0;dist={}
                    for j,_c,pieces in sprites.parts:
                        chosen=geometry[at:at+len(pieces)];at+=len(pieces)
                        if j in (6,12):dist[str(j)]=S.SURFACE.surfaces(helmet,np.array([g[0] for g in chosen]))
                    own_glove_helmet[view]=dist
                rows.append(dict(tick=row['tick'],source_action=slot,source_clock=clock,weight=w,IK=ik,
                    actual_source_to_native_root_association=prefix.tolist(),all_nonarm_worlds_and_scales_exact=True,
                    palm_centres=dict(right=right.tolist(),left=left.tolist()),zero_offset_frame_RAW=raw.hex(),
                    baseline_full_C9_proof=proof,native_root_transport=transport,
                    anatomy_draw_joints=plan['anatomical_grip_draw_joints'][case],contact_constraints=hand_constraints,
                    common_contact_outer_intervals=contact,helmet_forbidden_intervals_margin2=helmet_forbidden,
                    torso_body_forbidden_intervals_margin2=body_forbidden,
                    available_forward_offset_intervals=available,own_glove_quad_vs_helmet=own_glove_helmet))
                prepared.append((case,row,models,poses,candidate,details,raw,snapshot,forward,oldroot,scale,right,left))
        OWN.need(len(prepared)==15,'All three-size/five actual carrier constraints required')
        report.update(passed=True,common_outer_contact_intervals=contact_all,common_helmet_and_torso_forbidden_intervals=merge(forbidden_all),
            common_forward_offset_intervals=feasible,outer_envelope_constraint_feasible=bool(feasible),
            this_is_not_contact_or_natural_pose_acceptance=True,source_materialization_approved=False,
            limits=['Visible glove quad circumradius is only a necessary contact envelope, not an opaque palm or native catch sphere. A feasible interval needs actual alpha/readability review.',
                'The native-implied rotation is supported by the exact original stock C9 basis and actual native output. This host study does not execute a new actor or rewrite any target yaw.',
                'Every target retains actual Y, physical scale and non-TopN local pose. The package mirror posttransition A5 hook would need matched source/native requalification; no manual rotation is inserted.',
                'No alternative angle, per-victim offset, source Action, packet or runtime patch is generated. Smooth Pull reach is a candidate with original Catch unchanged; throw/abort handoffs remain pending.',
                'The interval uses F64 unit translation; any selected frame must replay exact F32 position math and all surfaces before a rendered prototype. No image is generated by this constraint audit.'])
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        primary_failure=sys.exc_info()[0] is not None
        checks={};errors={}
        for path,expected in watched.items():
            try: checks[str(path)]=sha(path.read_bytes())==expected
            except BaseException:
                checks[str(path)]=False;errors[str(path)]=traceback.format_exc()
        for name,group in protected.items():
            try:
                checks[group['path']]={k:sha(v) for k,v in OWN.SAFE.snapshot(Path(group['path']),group['bound']).items()}==group['sha256']
            except BaseException:
                checks[group['path']]=False;errors[group['path']]=traceback.format_exc()
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values()),
            group_bounds={name:group['bound'] for name,group in protected.items()},primary_exception_preserved=primary_failure)
        report['passed']=report['passed'] and all(checks.values())
        (out/'centred-hold-constraints.json').write_bytes(OWN.encode(json_safe(report)))
        if not primary_failure:OWN.need(all(checks.values()),'Frozen source/native/helper readset changed')
    print(json.dumps(json_safe(dict(passed=report['passed'],outer_envelope_constraint_feasible=report.get('outer_envelope_constraint_feasible'),common_forward_offset_intervals=report.get('common_forward_offset_intervals'),source_approved=False))))


if __name__=='__main__':main()
