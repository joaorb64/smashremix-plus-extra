"""Measured fixed-link crouch; feet keep their actual selected Idle targets.

No native root/spine translation import, source carry, mesh/profile edits or
98.5%-reach clamp. Knee-plane change is an explicit smooth acting choice from
the actual Idle pole toward a modest forward/outward wrestler squat.
"""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.zangief.crouch_data import CROUCH,CHANGED_BONES,PELVIS_DIP_M,TORSO_LEAN_RADIANS,HEAD_COUNTER_RADIANS,WAIT_HEAD_BREATH_RADIANS

def smooth(t):
    t=max(0.,min(1.,t));return t*t*t*(t*(t*6-15)+10)
def apply(rig,values):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=values[b.name]
    bpy.context.view_layer.update()
def guide_from_idle(rig,idle):
    apply(rig,idle);out={}
    for side,sign in(('L',1),('R',-1)):
        upper,lower,foot=[rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot')]
        a,b,c=upper.head.copy(),lower.head.copy(),foot.head.copy();axis=(c-a).normalized();pole=b-a-axis*(b-a).dot(axis);fallback=pole.length<1e-5
        # An explicit guide only if the measured source knee is degenerate;
        # report it, and retain exact Idle matrices at zero acting weight.
        if fallback:pole=upper.matrix.to_3x3()@Vector((0,0,1));pole-=axis*pole.dot(axis)
        if pole.length<1e-6:raise ValueError('Actual source knee/basis cannot define a finite plane')
        out[side]=dict(upper_length_m=(b-a).length,lower_length_m=(c-b).length,upper_direction=(b-a).normalized(),lower_direction=(c-b).normalized(),upper_q=upper.matrix.to_quaternion(),lower_q=lower.matrix.to_quaternion(),axis=axis,pole=pole.normalized(),measured_Idle_pole_magnitude_m=(b-a-axis*(b-a).dot(axis)).length,authored_basis_guide_used=fallback,foot_target=c,foot_q=foot.matrix.to_quaternion(),goal_pole=Vector((sign*.25,-1,0)))
    return out
def solve_leg(rig,side,g,weight):
    upper,lower,foot=[rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot')]
    start=upper.head.copy();target=g['foot_target'];delta=target-start;distance=delta.length;a,b=g['upper_length_m'],g['lower_length_m']
    if not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Owned squat exceeds measured source reach')
    distance=min(a+b,distance);axis=delta.normalized();along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0.,a*a-along*along))
    transported=g['axis'].rotation_difference(axis)@g['pole'];transported-=axis*transported.dot(axis)
    goal=g['goal_pole']-axis*g['goal_pole'].dot(axis)
    if min(transported.length,goal.length)<1e-6:raise ValueError('Owned squat has no finite explicit knee plane')
    transported.normalize();goal.normalize();angle=math.atan2(axis.dot(transported.cross(goal)),transported.dot(goal));pole=Quaternion(axis,angle*weight)@transported;knee=start+axis*along+pole*height
    flex=math.pi-math.acos(max(-1.,min(1.,(a*a+b*b-distance*distance)/(2*a*b))))
    if flex>math.radians(100):raise ValueError('Owned squat exceeds bounded source knee flex')
    for bone,tip,key in((upper,knee,'upper'),(lower,target,'lower')):
        rotation=g[key+'_direction'].rotation_difference((tip-bone.head).normalized())@g[key+'_q'];bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
    foot.matrix=Matrix.LocRotScale(foot.head,g['foot_q'],(1,1,1));foot.location=(0,0,0);foot.scale=(1,1,1);bpy.context.view_layer.update()
    residual=(foot.head-target).length;links=[abs((lower.head-upper.head).length-a),abs((foot.head-lower.head).length-b)];actual_rotation=foot.matrix.to_quaternion().to_matrix();expected_rotation=g['foot_q'].to_matrix();rotation_error=max(abs(actual_rotation[r][c]-expected_rotation[r][c])for r in range(3)for c in range(3))
    if residual>5e-5 or max(links)>2e-5 or rotation_error>2e-5:raise ValueError('Actual owned whole-foot/fixed-link source construction failed')
    return dict(side=side,foot_head_error_m=residual,whole_foot_rotation_matrix_error=rotation_error,link_errors_m=links,knee_flex_radians=flex,explicit_knee_plane_rotation_radians=angle*weight,upper_length_m=a,lower_length_m=b,actual_Idle_knee_pole_magnitude_m=g['measured_Idle_pole_magnitude_m'],authored_basis_guide_used=g['authored_basis_guide_used'])
def pose(rig,idle,guide,slot,tick):
    row=CROUCH[slot];duration=row['duration'];weight=smooth(tick/duration) if slot=='CROUCH_DOWN' else 1-smooth(tick/duration) if slot=='CROUCH_UP' else 1.
    apply(rig,idle)
    if weight==0:return dict(weight=0.,exact_Idle=True,legs=[],source_pelvis_dip_m=0.)
    pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation.z-=PELVIS_DIP_M*weight;pelvis.matrix=matrix;bpy.context.view_layer.update()
    rig.pose.bones['spine'].rotation_euler.x+=TORSO_LEAN_RADIANS*weight
    rig.pose.bones['head'].rotation_euler.x+=HEAD_COUNTER_RADIANS*weight
    if slot=='CROUCH_WAIT':rig.pose.bones['head'].rotation_euler.x+=WAIT_HEAD_BREATH_RADIANS*math.sin(2*math.pi*tick/duration)**2
    bpy.context.view_layer.update();legs=[solve_leg(rig,side,guide[side],weight)for side in('L','R')]
    for bone in rig.pose.bones:
        if bone.name not in CHANGED_BONES and max(abs(bone.matrix_basis[r][c]-idle[bone.name][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('Owned crouch moved an unchanged source/root/compatibility basis: '+bone.name)
    return dict(weight=weight,exact_Idle=False,legs=legs,source_pelvis_dip_m=PELVIS_DIP_M*weight,no_native_root_or_spine_translation_import=True)
