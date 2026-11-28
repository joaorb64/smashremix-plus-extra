"""Original five-tilt construction from independently measured Zangief arms.

No pole fallback. Each actual fixed local-X forearm hinge is flexed first,
then the complete chain is aimed by a minimal swing of the reference upper
orientation. The resulting upper shaft roll is measured explicitly. This is
authored wrestling acting, not an extracted motion or native contact claim.
"""
import math
import bpy
from mathutils import Matrix,Vector,Quaternion
from scripts.zangief.tilt_data import TILTS
from scripts.blitz_humanoid.rig import runtime_world_matrices
CHANGED={'spine','head','upper_arm.L','forearm.L','upper_arm.R','forearm.R'}
# Own shoulder-to-wrist deltas, source metres; actual distances are checked.
DELTAS={
 'TILT_F_HIGH':{'R':(.08,-.48,.56)},
 'TILT_F':{'R':(.08,-.50,.39)},
 'TILT_F_LOW':{'R':(.10,-.43,.25)},
 'TILT_U':{'L':(-.08,-.42,.78),'R':(.08,-.42,.78)},
 'TILT_D':{'R':(.08,-.30,.10)},
}

def smooth(x):
    x=max(0.,min(1.,x));return x*x*x*(x*(x*6-15)+10)

def apply(rig,bases):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=bases[b.name]
    bpy.context.view_layer.update()

def guide_from_reference(rig,bases,profile):
    apply(rig,bases);bind=runtime_world_matrices(profile);C=Matrix(profile['authoring_to_runtime']).to_4x4();out=dict(spine_q=rig.pose.bones['spine'].matrix.to_quaternion(),arms={})
    for side in('L','R'):
        upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];a,b,c=upper.head.copy(),lower.head.copy(),hand.head.copy();axis=(c-a).normalized();pole=b-a-axis*(b-a).dot(axis);j=next(j for j in profile['joints']if j['name']==lower.name);native=bind[j['index']].inverted()@C@lower.bone.matrix_local;native_axis=(native.to_3x3()@Vector((1,0,0))).normalized()
        principal=max(range(3),key=lambda i:abs(native_axis[i]));unit=Vector((0,0,0));unit[principal]=1 if native_axis[principal]>=0 else -1
        if (native_axis-unit).length>2e-5 or max(abs(bases[lower.name][r][c]-(1 if r==c else 0))for r in range(4)for c in range(4))>2e-5:raise ValueError('Measure own non-principal hinge/non-neutral forearm before this fixed-axis source construction')
        out['arms'][side]=dict(shoulder=a,elbow=b,wrist=c,offset=c-a,upper_length_m=(b-a).length,lower_length_m=(c-b).length,actual_reference_pole_magnitude_m=pole.length,pole_degenerate=pole.length<1e-5,authored_fallback_pole_used=False,upper_q=upper.matrix.to_quaternion(),lower_q=lower.matrix.to_quaternion(),hand_q=hand.matrix.to_quaternion(),upper_direction=(b-a).normalized(),reference_upper_world=upper.matrix.copy(),reference_lower_world=lower.matrix.copy(),reference_hand_world=hand.matrix.copy(),actual_upper_rest=upper.bone.matrix_local.copy(),actual_lower_rest=lower.bone.matrix_local.copy(),actual_hand_rest=hand.bone.matrix_local.copy(),actual_source_hinge_axis=[1.,0.,0.],actual_native_hinge_axis=list(native_axis),actual_native_hinge_axis_error_from_principal=(native_axis-unit).length,authored_source_flex_branch=-1 if side=='L'else 1)
    return out

def solve_hinge_chain(rig,side,g,reference_basis,carry,target):
    upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];reference_q=carry@g['upper_q'];upper.matrix=Matrix.LocRotScale(upper.head,reference_q,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1);lower.matrix_basis=reference_basis[lower.name];hand.matrix_basis=reference_basis[hand.name];bpy.context.view_layer.update();start=upper.head.copy();u=lower.head-start;v=hand.head-lower.head;axis=lower.matrix.to_quaternion()@Vector((1,0,0));axis.normalize();distance=(target-start).length;a,b=g['upper_length_m'],g['lower_length_m']
    if not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Own original tilt target exceeds actual fixed-link arm reach')
    parallel=axis*v.dot(axis);perpendicular=v-parallel;A=2*u.dot(perpendicular);B=2*u.dot(axis.cross(v));constant=u.length_squared+v.length_squared+2*u.dot(parallel);radius=math.hypot(A,B)
    if radius<1e-9:raise ValueError('Actual source hinge cannot vary this fixed-link chain distance')
    ratio=(distance*distance-constant)/radius
    if not -1-2e-5<=ratio<=1+2e-5:raise ValueError('Actual requested distance is outside the measured hinge range')
    beta=math.atan2(B,A)+g['authored_source_flex_branch']*math.acos(max(-1.,min(1.,ratio)));beta=(beta+math.pi)%(2*math.pi)-math.pi
    if abs(beta)>math.radians(140):raise ValueError('Original tilt exceeds bounded140degree actual elbow flex')
    lower.matrix_basis=reference_basis[lower.name]@Matrix.Rotation(beta,4,'X');bpy.context.view_layer.update();chain=hand.head-upper.head
    if chain.length<1e-6:raise ValueError('Actual flexed complete arm chain is degenerate')
    swing=chain.normalized().rotation_difference((target-upper.head).normalized());rotation=swing@reference_q;upper.matrix=Matrix.LocRotScale(upper.head,rotation,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1);bpy.context.view_layer.update();error=(hand.head-target).length;links=[abs((lower.head-upper.head).length-a),abs((hand.head-lower.head).length-b)]
    if error>5e-5 or max(links)>2e-5:raise ValueError('Actual complete-chain aim misses measured hand/fixed links: '+str((side,error,links)))
    shaft=(lower.head-upper.head).normalized();minimum=(carry@g['upper_direction']).rotation_difference(shaft)@reference_q;adjustment=rotation@minimum.inverted();qv=Vector((adjustment.x,adjustment.y,adjustment.z));twist=2*math.atan2(qv.dot(shaft),adjustment.w);twist=(twist+math.pi)%(2*math.pi)-math.pi;off_axis=(qv-shaft*qv.dot(shaft)).length
    if off_axis>5e-5:raise ValueError('Actual upper adjustment differs from recorded shaft roll')
    return dict(side=side,target_m=list(target),actual_hand_m=list(hand.head),hand_target_residual_m=error,fixed_link_errors_m=links,source_hinge_angle_radians=beta,actual_native_hinge_axis=g['actual_native_hinge_axis'],actual_source_hinge_axis=g['actual_source_hinge_axis'],actual_reference_pole_magnitude_m=g['actual_reference_pole_magnitude_m'],pole_used=False,authored_fallback_pole_used=False,upper_roll_relative_to_independent_minimum_swing_radians=twist,upper_roll_off_axis_residual=off_axis,complete_chain_aim_radians=swing.angle,hinge_coefficients=dict(A=A,B=B,constant=constant,cosine_ratio=ratio),authored_flex_branch=g['authored_source_flex_branch'])

def pose(rig,bases,guide,slot,tick):
    row=TILTS[slot];duration=row['duration'];on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF'];weight=smooth(tick/on)if tick<on else 1. if tick<=off else 1-smooth((tick-off)/(duration-off));apply(rig,bases)
    if tick in(0,duration):return dict(weight=0.,exact_reference=True,arms=[],reference=row['reference'])
    rig.pose.bones['spine'].rotation_euler.x+=(.04 if slot=='TILT_U'else.035)*weight;rig.pose.bones['head'].rotation_euler.x-=.018*weight;bpy.context.view_layer.update();carry=rig.pose.bones['spine'].matrix.to_quaternion()@guide['spine_q'].inverted();arms=[]
    for side,delta in DELTAS[slot].items():
        upper=rig.pose.bones['upper_arm.'+side];g=guide['arms'][side];target=upper.head+carry@(g['offset']+Vector(delta)*weight);arms.append(solve_hinge_chain(rig,side,g,bases,carry,target))
    for b in rig.pose.bones:
        allowed=CHANGED if slot=='TILT_U'else CHANGED-{'upper_arm.L','forearm.L'}
        if b.name not in allowed and max(abs(b.matrix_basis[r][c]-bases[b.name][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('Original tilt changed an unapproved hand/lower/root/source basis')
    return dict(weight=weight,exact_reference=False,reference=row['reference'],arms=arms,lower_body_and_hand_bases_preserved=True,source_model_carry_m=0.,source_physics_or_native_contact_accepted=False)
