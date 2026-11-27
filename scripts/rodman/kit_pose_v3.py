"""Left anatomical hinge construction; unchanged hand targets and other poses.

The measured fractional defect is confined to compound left-forearm Euler
interpolation. Native-Y equals this verified source forearm's negative local-X
axis. Solve its flex, then aim the complete fixed-link chain with an explicit
upper rotation; measure the resulting roll and hand residual rather than
assuming independent upper swing and the hinge are automatically compatible.
"""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.rodman.kit_pose import apply,guide_from_idle as old_guide,pose as old_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices


def guide_from_idle(rig,idle,profile):
    guide=old_guide(rig,idle);left=guide['arms']['L'];lower=rig.pose.bones['forearm.L'];j=next(j for j in profile['joints'] if j['name']=='forearm.L')
    native=runtime_world_matrices(profile)[j['index']].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()@lower.bone.matrix_local
    native_axis=(native.to_3x3()@Vector((1,0,0))).normalized()
    if (native_axis-Vector((0,-1,0))).length>2e-5:raise ValueError('Actual Rodman source-X/native-negative-Y hinge contract differs')
    if max(abs(idle['forearm.L'][r][c]-(1 if r==c else 0)) for r in range(4) for c in range(4))>2e-5:raise ValueError('Measure non-neutral actual Idle forearm before selecting a hinge')
    left['prior_outward_pole']=left['pole'].copy();left['prior_fallback_pole_used']=left['authored_fallback_pole_used'];left['authored_fallback_pole_used']=False
    # Reference plane comes from the actual posed Idle upper basis, never a
    # guessed other-character pole. Dynamic aiming below determines its roll.
    left['pole']=left['upper_q']@Vector((0,0,1));left['native_hinge_axis']=list(native_axis);left['source_hinge_axis']=[1.,0.,0.]
    return guide


def pose(rig,idle,guide,slot,tick):
    row=old_pose(rig,idle,guide,slot,tick)
    left_row=next((v for v in row['arms'] if v['side']=='L'),None)
    if left_row is None:return row
    target=Vector(left_row['target_m']);upper,lower,hand=[rig.pose.bones[n+'.L'] for n in ('upper_arm','forearm','hand')];g=guide['arms']['L'];start=upper.head.copy()
    carry=rig.pose.bones['spine'].matrix.to_quaternion()@guide['spine'].inverted();reference_upper=carry@g['upper_q'];a=(lower.bone.head_local-upper.bone.head_local).length;b=(hand.bone.head_local-lower.bone.head_local).length;distance=(target-start).length
    if not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Measured left target cannot use unchanged fixed links')
    beta=-math.acos(max(-1.,min(1.,(distance*distance-a*a-b*b)/(2*a*b))))
    if abs(beta)>math.radians(140):raise ValueError('Original left target exceeds bounded140degree anatomical elbow flex')
    upper.matrix=Matrix.LocRotScale(start,reference_upper,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1)
    lower.matrix_basis=idle['forearm.L']@Matrix.Rotation(beta,4,'X');bpy.context.view_layer.update()
    chain=hand.head-upper.head
    if chain.length<1e-6:raise ValueError('Degenerate measured hinge chain')
    # Aim the ENTIRE already-flexed chain. This explicitly adjusts upper
    # orientation as needed; it does not combine two incompatible IK promises.
    swing=chain.normalized().rotation_difference((target-upper.head).normalized());rotation=swing@reference_upper
    upper.matrix=Matrix.LocRotScale(upper.head,rotation,(1,1,1));upper.location=(0,0,0);upper.scale=(1,1,1);bpy.context.view_layer.update()
    hand_error=(hand.head-target).length;link_errors=[abs((lower.head-upper.head).length-a),abs((hand.head-lower.head).length-b)]
    if hand_error>5e-5 or max(link_errors)>2e-5:raise ValueError('Fixed hinge/whole-chain aim misses actual hand or link constraint: '+str((slot,tick,hand_error,link_errors)))
    shaft=(lower.head-upper.head).normalized();minimum=(carry@g['upper_direction']).rotation_difference(shaft)@reference_upper;adjustment=rotation@minimum.inverted();v=Vector((adjustment.x,adjustment.y,adjustment.z));twist=2*math.atan2(v.dot(shaft),adjustment.w);twist=(twist+math.pi)%(2*math.pi)-math.pi;off_axis=(v-shaft*v.dot(shaft)).length
    if off_axis>5e-5:raise ValueError('Upper adjustment is not the measured shaft-roll residual: '+str((slot,tick,off_axis)))
    left_row.update(target_error_m=hand_error,source_forearm_hinge_axis=[1.,0.,0.],actual_native_hinge_axis=g['native_hinge_axis'],source_hinge_angle_radians=beta,source_hinge_angle_degrees=math.degrees(beta),fixed_link_errors_m=link_errors,upper_roll_relative_to_independent_minimum_swing_radians=twist,upper_roll_off_axis_residual=off_axis,whole_chain_aim_angle_radians=swing.angle,
                    construction='Actual Idle fixed-axis forearm flex, explicit complete-chain upper aim; prior outward fallback not used')
    return row
