"""Saved-operand R30 point projection and one source step proposal; no native run."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import audit_owned_grab46_rejections_v1 as AUDIT
from scripts.bomberman.analyze_lower_grab_reach_v1 import overlap
from model_files import rot_zyx

ACTOR_SHA='aed44f04015142f15c0e1449bfa2d681ce71d89dec6d5b6f92422c9c66a364f1'
COMPACT_SHA='b946464be70b14b4e1fde909fc8bfbfdb6fbd852c069e8b319a8a9a046d92b7a'
ASSETS_SHA='8e05db855ef31adef154a42c5c4f96126945244cd21705ac703afd238cac7447'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def matrices(clip,profile,t):
    world=[]
    for joint in profile['joints']:
        i,parent=joint['index'],joint['parent']
        v={k:values[t] for k,values in clip['values'][f'joint_{i:02d}'].items()}
        OWN.need(len(v)==9,'Complete actual source TRS required')
        m=np.eye(4);m[:3,:3]=rot_zyx(v['rx'],v['ry'],v['rz'])*[v['sx'],v['sy'],v['sz']]
        m[:3,3]=[v['tx'],v['ty'],v['tz']]
        world.append(m if parent is None else world[parent]@m)
    return world


def closest_box_point(p,A,c,b):
    """Exact finite active-set solution of min ||dp|| with -b<=A(p+dp)+c<=b."""
    q=A@p+c;B=np.linalg.inv(A);Q=B.T@B;best=None
    for status in itertools.product((-1,0,1),repeat=3):
        active=[i for i,s in enumerate(status)if s];free=[i for i,s in enumerate(status)if not s]
        z=q.copy();z[active]=b[active]*np.array(status)[active]
        if free:
            z[free]=q[free]-np.linalg.solve(Q[np.ix_(free,free)],Q[np.ix_(free,active)]@(z[active]-q[active]))
        if np.any(abs(z)>b+1e-8):continue
        delta=B@(z-q);cost=float(np.linalg.norm(delta))
        if best is None or cost<best[0]:best=cost,z,delta,status
    OWN.need(best is not None,'No bounded affine projection')
    norm,z,delta,status=best;gradient=Q@(z-q)
    residual=max(abs(gradient[i])if s==0 else max(0.,gradient[i]*s)for i,s in enumerate(status))
    OWN.need(residual<1e-8,'Projection KKT certificate differs')
    return dict(world_distance=norm,world_delta=delta.tolist(),world_point=(p+delta).tolist(),
        transformed_point=z.tolist(),active_box_faces=list(status),KKT_residual=float(residual),
        continuous_frozen_affine_solution_not_executed_native=True)


def line_interval(p,direction,A,c,b):
    q=A@p+c;v=A@direction;lo,hi=-math.inf,math.inf
    for x,y,extent in zip(q,v,b):
        if abs(y)<1e-12:
            if abs(x)>extent:return None
        else:
            a,z=sorted(((-extent-x)/y,(extent-x)/y));lo,hi=max(lo,a),min(hi,z)
    return [lo,hi]if lo<=hi else None


def source_mesh_locals(assets,compact):
    idle=next(p for p in compact['poses']if p['slot']=='IDLE'and p['source_tick']==0)
    old=next(p for p in compact['poses']if p['slot']=='GRAB_NATIVE_V1'and p['source_tick']==8)
    arm=np.array(compact['armature_world']);ai=np.linalg.inv(np.array(compact['conversion_A']))
    rest={b['name']:np.array(b['matrix_local'])for b in compact['bones']}
    worlds={int(k):np.array(v)for k,v in idle['body_world_without_common_prefix'].items()}
    oldworld={int(k):np.array(v)for k,v in old['body_world_without_common_prefix'].items()}
    objects={o['name']:o for o in assets['objects']};result={};controls=[]
    for name,owner in (('hi_j08_piece001',8),('hi_j08_piece002',8),('hi_j12_piece006',12)):
        obj=objects[name];mesh=obj['mesh'];bone=f'joint_{owner:02d}'
        OWN.need(all(len(v)==1 and v[0]==[bone,1.]for v in mesh['weights']), 'Exact rigid selected source weights required')
        vertices=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))].T
        game=(ai@arm@np.array(idle['bones'][bone]['pose_armature_matrix'])@np.linalg.inv(rest[bone])
              @np.linalg.inv(arm)@np.array(obj['matrix'])@vertices)
        local=np.linalg.inv(worlds[owner])@game
        points=(oldworld[owner]@local)[:3]
        expected=next(m for m in old['meshes']if m['name']==name)['game_model_bounds']
        error=float(max(np.max(abs(points.min(1)-expected['min'])),np.max(abs(points.max(1)-expected['max']))))
        OWN.need(error<.001,'Selected original source reconstruction differs')
        controls.append(dict(mesh=name,actual_prior_Blender_bounds_error=error))
        result[name]=(owner,local,[face['vertices']for face in mesh['faces']])
    return result,controls


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--actor',type=Path,default=ROOT/'artifacts/bomberman/owned-grab46-native-DK-20261208-v1/actor.json')
    p.add_argument('--source-package',type=Path,default=ROOT/'artifacts/bomberman/owned-captured-source56-20261208-v1/Bomberman')
    p.add_argument('--actions',type=Path,default=ROOT/'artifacts/bomberman/owned-captured-source56-export-20261208-v2/fresh-base/work/owned-actions.json')
    p.add_argument('--compact',type=Path,default=ROOT/'artifacts/bomberman/grab-source-reach-compact-20261208-v1/compact.json')
    p.add_argument('--assets',type=Path,default=ROOT/'artifacts/bomberman/grab-lunge-assets-witness-20261208-v1/original53-matched_Idle0.json')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    inputs=dict(actor=a.actor,actions=a.actions,profile=a.source_package/'profile.json',compact=a.compact,assets=a.assets)
    raw={k:v.read_bytes()for k,v in inputs.items()};data={k:json.loads(v)for k,v in raw.items()}
    OWN.need(sha(raw['actor'])==ACTOR_SHA and sha(raw['compact'])==COMPACT_SHA and sha(raw['assets'])==ASSETS_SHA,
        'Exact saved actual native/source controls required')
    actor,profile=data['actor'],data['profile'];clip=data['actions']['GRAB_LOWER_REACH_STUDY_V1']
    OWN.need(clip['action']=='BOMBERMAN_GRAB_LOWER_REACH_STUDY_V1'and len(profile['joints'])==25,'Actual lower source role differs')
    events={e['id']:e for e in actor['events']};rows=[]
    for event in actor['events']:
        if event['kind']!='rectangle':continue
        geometry=next(events[i]for i in reversed(event['ancestry'])if events[i]['kind']=='geometry')
        t=int(struct.unpack('>f',bytes.fromhex(event['owner_before']['clock'][2:]))[0]);world=matrices(clip,profile,t)
        m=np.array(struct.unpack('>16f',bytes.fromhex(event['matrix']))).reshape(4,4)
        A=m[:3,:3].T;c=m[3,:3]-AUDIT.vector(event['offset']).astype(float)
        b=AUDIT.vector(event['extent']).astype(float)+30/AUDIT.vector(event['scale']).astype(float)
        point=AUDIT.vector(event['current_position']).astype(float)
        native_cache=np.array(struct.unpack('>16f',bytes.fromhex(geometry['actual_hand16']['parts_transform'])[0x50:0x90])).reshape(4,4).T
        # Native affine storage has an unused zero homogeneous corner; preserve RAW above, then embed its actual 3x4 affine.
        hand=np.eye(4);hand[:3]=native_cache[:3];prefix=hand@np.linalg.inv(world[12])
        cache_error=float(max(abs((hand@np.array([3.,2.,1.,1.]))[:3]-point)))
        OWN.need(cache_error<.001,'Actual saved hand affine does not reproduce this catch point')
        projection=closest_box_point(point,A,c,b)
        projection['source_model_delta']=np.linalg.solve(prefix[:3,:3],np.array(projection['world_delta'])).tolist()
        projection['source_model_point']=((world[12]@np.array([3.,2.,1.,1.]))[:3]+projection['source_model_delta']).tolist()
        rows.append(dict(event_id=event['id'],geometry_event_id=geometry['id'],clock=t,tick=event['tick'],
            hurt_joint=int.from_bytes(bytes.fromhex(geometry['hurt_bytes'])[4:8]),R30_closest=projection,
            world_forward_only_interval=line_interval(point,np.array([1.,0.,0.]),A,c,b),
            source_to_native_affine_one_pose=prefix.tolist(),saved_hand_cache_point_error=cache_error,
            source_hand_world=world[12].tolist()))
    OWN.need(len(rows)==15,'All15 actual queries required')
    chosen=next(row for row in rows if row['clock']==8 and row['hurt_joint']==6)
    event=events[chosen['event_id']];world=matrices(clip,profile,8);prefix=np.array(chosen['source_to_native_affine_one_pose'])
    m=np.array(struct.unpack('>16f',bytes.fromhex(event['matrix']))).reshape(4,4);A=m[:3,:3].T
    c=m[3,:3]-AUDIT.vector(event['offset']).astype(float)
    b=AUDIT.vector(event['extent']).astype(float)+30/AUDIT.vector(event['scale']).astype(float)
    # One explicit peak proposal, not an amplitude/radius search. Body+40, raised visible hand; lead foot steps then plants.
    source_point=(world[12]@np.array([3.,2.,1.,1.]))[:3]
    line_start=source_point.copy();line_start[1]=140.
    native_start=(prefix@np.r_[line_start,1.])[:3]
    interval=line_interval(native_start,prefix[:3,2],A,c,b)
    OWN.need(interval is not None,'Declared height has no finite R30 interval')
    goal=line_start+np.array([0.,0.,interval[0]+1.])
    shift=np.array([0.,0.,40.]);shoulder=world[10][:3,3]+shift
    upper=float(np.linalg.norm(np.linalg.solve(world[10][:3,:3],world[11][:3,3]-world[10][:3,3])))
    forearm=float(np.linalg.norm(np.linalg.solve(world[11][:3,:3],source_point-world[11][:3,3])))
    arm_distance=float(np.linalg.norm(goal-shoulder))
    legs=[]
    for hip,knee,foot,foot_delta in ((20,21,23,np.array([0.,0.,40.])),(15,16,18,np.array([0.,11.,25.]))):
        l1=float(np.linalg.norm(world[knee][:3,3]-world[hip][:3,3]))
        l2=float(np.linalg.norm(world[foot][:3,3]-world[knee][:3,3]))
        h=world[hip][:3,3]+shift;f=world[foot][:3,3]+foot_delta;distance=float(np.linalg.norm(f-h))
        legs.append(dict(chain=[hip,knee,foot],hip_target=h.tolist(),foot_target=f.tolist(),foot_delta=foot_delta.tolist(),
            actual_segment_lengths=[l1,l2],head_distance=distance,radial_reserve=l1+l2-distance,
            analytic_reachable=abs(l1-l2)<distance<l1+l2,
            role='leading foot23 advances during startup, then whole-foot matrix plants at8..11'if foot==23 else
                 'free trailing foot18 lifts11/advances25; no claimed sole/floor/toe clearance'))
    local,controls=source_mesh_locals(data['assets'],data['compact']);triangles=[]
    for name in ('hi_j08_piece001','hi_j08_piece002'):
        owner,vertices,faces=local[name];points=(world[owner]@vertices)[:3].T+shift
        triangles.extend(points[face]for face in faces)
    owner,vertices,_=local['hi_j12_piece006'];visual=(world[owner]@vertices)[:3].mean(1)
    new_visual=goal+(visual-source_point) # Explicitly requires retaining actual hand end orientation.
    native_goal=(prefix@np.r_[goal,1.])[:3];q=A@native_goal+c
    report=dict(schema='bomberman-current-R30-affine-point-and-one-step-feasibility-v1',passed=True,
        input_hashes={k:dict(path=str(inputs[k]),sha256=sha(v))for k,v in raw.items()},
        all15_R30_point_projections=rows,
        closest_observed_query=min(rows,key=lambda x:x['R30_closest']['world_distance']),
        one_peak_proposal=dict(body_pelvis1_additional_forward=40.,source_catch_point_target=goal.tolist(),
            source_visual_glove_centroid_target=new_visual.tolist(),fixed_source_catch_radius=30.,push_halfwidth=72.,
            current_shoulder=world[10][:3,3].tolist(),new_shoulder=shoulder.tolist(),
            actual_upper_and_elbow_to_catch_lengths=[upper,forearm],shoulder_to_goal=arm_distance,
            arm_radial_reserve=upper+forearm-arm_distance,analytic_arm_reachable=abs(upper-forearm)<arm_distance<upper+forearm,
            legs=legs,frozen_rectangle_R30_margins=(b-abs(q)).tolist(),
            proposed_front_projected_overlap=overlap(triangles,new_visual,(0,1),np.array([22.,21.])),
            proposed_side_projected_overlap=overlap(triangles,new_visual,(2,1),np.array([22.,21.])),
            whole_root_common_channels_unchanged=True,physical_link_T_and_all_scale_words_unchanged=True,
            heavy24_must_be_reanchored_from_actual_new_glove_per_pose=True,
            old_56_Actions_assets_captured_tuck_Jet_Hero_unchanged_required=True,
            active_plateau8_through11_and_Grab0_28_Pull0_12_joins_required=True,
            source_pose_authored=False,actual_IK_floor_visual_or_native_acceptance=False),
        selected_source_rigid_reconstruction_controls=controls,
        limitations=['All projections freeze the actual current DK matrix/pose; they are not native counterfactual executions.',
            'The saved hand affine is associated with exactly one source pose per actual query; no universal prefix is assumed.',
            'Foot reach spheres prove only existence of a two-link knee circle, not a continuous source solve or natural step.',
            'One proposed source goal is a planning value; front/side overlap and natural acting still require source visual review.',
            'No source, radius, native state or accepted packet changed; no GPU/controller/input-route claim.'],
        helper_sha256=sha(Path(__file__).read_bytes()))
    OWN.need(all(inputs[k].read_bytes()==v for k,v in raw.items()),'Saved planning inputs changed')
    OWN.need(not a.output.exists(),'Fresh report required');a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb')as f:f.write(OWN.encode(report))
    print(json.dumps(dict(passed=True,nearest=report['closest_observed_query']['R30_closest'],proposal=report['one_peak_proposal']),indent=2))


if __name__=='__main__':main()
