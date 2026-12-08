"""Single right low-ready endpoint from own links, with smooth local rotation."""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.subzero.entrance_low_ready_contract_v1 import ENTRY
from scripts.subzero.menu_pose import restore,rotate,scalar

CHANGED = {'head','upper_arm.L','forearm.L','upper_arm.R','forearm.R'}
GOAL_MODEL_NATIVE = dict(up=60.,forward=45.,inward=8.)


def guide(rig,idle,profile):
    restore(rig,idle)
    conversion = Matrix(profile['authoring_to_runtime'])
    inverse = conversion.inverted()
    up,forward = (inverse@Vector(v) for v in ((0,1,0),(0,0,1)))
    scale = (conversion@up.normalized()).length
    up.normalize();forward.normalize()
    if not all(math.isfinite(v) for row in conversion for v in row) or abs(up.dot(forward)) > 1e-6 or not math.isfinite(scale) or scale <= 0:
        raise ValueError('Actual author/native axes are not finite orthogonal directions')
    upper,lower,hand = [rig.pose.bones[n] for n in ('upper_arm.R','forearm.R','hand.R')]
    shoulder,elbow,wrist = upper.head.copy(),lower.head.copy(),hand.head.copy()
    outward = shoulder-rig.pose.bones['upper_arm.L'].head
    outward -= up*outward.dot(up)+forward*outward.dot(forward)
    if outward.length < .1:
        raise ValueError('Own source shoulders do not define a right side')
    outward.normalize()
    a,b = (elbow-shoulder).length,(wrist-elbow).length
    goal = wrist+(GOAL_MODEL_NATIVE['up']*up+GOAL_MODEL_NATIVE['forward']*forward-GOAL_MODEL_NATIVE['inward']*outward)/scale
    delta = goal-shoulder;distance = delta.length
    if not all(math.isfinite(v) for v in (*goal,a,b,distance)) or not abs(a-b)+1e-6 < distance < a+b-1e-6:
        raise ValueError('Measured low-ready endpoint is unreachable;no clamp')
    direction = delta/distance
    pole = -forward-direction*(-forward).dot(direction)
    ratio = pole.length
    if ratio <= 1e-4:
        raise ValueError('Source forward does not define the endpoint flex plane')
    pole.normalize()
    along = (a*a-b*b+distance*distance)/(2*distance)
    height2 = a*a-along*along
    if height2 <= 0:
        raise ValueError('Endpoint has no positive fixed-link elbow circle')
    desired_elbow = shoulder+direction*along+pole*math.sqrt(height2)
    first = (elbow-shoulder).normalized().rotation_difference((desired_elbow-shoulder).normalized())
    rotate(rig,'upper_arm.R',first,idle)
    current = hand.head-lower.head
    desired = goal-lower.head
    if min(current.length,desired.length) <= 1e-6:
        raise ValueError('Actual forearm direction is degenerate')
    second = current.normalized().rotation_difference(desired.normalized())
    rotate(rig,'forearm.R',second,idle)
    actual_elbow,actual_wrist = lower.head.copy(),hand.head.copy()
    endpoint_error = max((actual_elbow-desired_elbow).length,(actual_wrist-goal).length)
    if (endpoint_error > 5e-5 or (actual_wrist-actual_elbow).dot(forward) <= 0
            or max(abs((lower.head-upper.head).length-a),abs((hand.head-lower.head).length-b)) > 5e-5):
        raise ValueError('Actual fixed-link low-ready endpoint differs from its construction')
    targets = {}
    for name in ('upper_arm.R','forearm.R'):
        q = rig.pose.bones[name].matrix_basis.to_quaternion().normalized()
        if idle[name].to_quaternion().dot(q) < 0:q.negate()
        targets[name] = list(q)
    result = dict(source_up=list(up),source_forward=list(forward),source_right=list(outward),
        model_units_per_source_m=scale,goal_model_native=GOAL_MODEL_NATIVE,
        shoulder_source_m=list(shoulder),Idle_elbow_source_m=list(elbow),Idle_wrist_source_m=list(wrist),
        full_elbow_source_m=list(desired_elbow),full_wrist_goal_source_m=list(goal),
        a=a,b=b,endpoint_reach_reserve_m=min(a+b-distance,distance-abs(a-b)),
        endpoint_plane_ratio=ratio,actual_endpoint_error_m=endpoint_error,target_local_quaternions=targets,
        path='full endpoint solvedonce;localquaternioninterpolation;no linear-wrist-path or per-frame pole claim')
    restore(rig,idle)
    return result


def pose(rig,idle,slot,tick,construction):
    spec = ENTRY[slot]
    if not 0 <= tick <= spec['duration']:
        raise ValueError('Exact proposed90/30 source clock required')
    restore(rig,idle)
    weight = scalar(tick,[(0,0),(12,0),(42,1),(84,1),(90,1)]) if slot=='ENTRY_START' else scalar(tick,[(0,1),(6,1),(18,.35),(24,0),(30,0)])
    if weight:
        up,right = Vector(construction['source_up']),Vector(construction['source_right'])
        # Retain the previous small head/left-arm look;only the right gesture changes.
        for name,axis,angle in (('head',up,-.07),('upper_arm.L',right,.04),('forearm.L',up,.06)):
            rotate(rig,name,Quaternion(axis,angle*weight),idle)
        for name in ('upper_arm.R','forearm.R'):
            base = idle[name]
            q = base.to_quaternion().slerp(Quaternion(construction['target_local_quaternions'][name]),weight)
            rig.pose.bones[name].matrix_basis = Matrix.LocRotScale(base.translation,q,base.to_scale())
    bpy.context.view_layer.update()
    for name,value in idle.items():
        if name not in CHANGED and max(abs(rig.pose.bones[name].matrix_basis[r][c]-value[r][c]) for r in range(4) for c in range(4)) > 2e-5:
            raise ValueError('Closed grip/root/feet/unrelated source channel changed')
    upper,lower,hand = [rig.pose.bones[n] for n in ('upper_arm.R','forearm.R','hand.R')]
    return dict(slot=slot,tick=tick,weight=weight,unbound_source_only=True,
        actual_right_wrist_source_m=list(hand.head),actual_right_elbow_source_m=list(lower.head),
        actual_right_link_lengths_m=[(lower.head-upper.head).length,(hand.head-lower.head).length],
        native_carrier_events_and_entry_lifecycle_not_claimed=True)
