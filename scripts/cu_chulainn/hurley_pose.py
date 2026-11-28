"""Own measured right-arm original weapon acting, exact rest-relative roll.

The degenerate left Idle pole is never solved or replaced. Lower body/root and
all unlisted basis matrices remain exact Idle. Targets/links are not clamped.
"""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.cu_chulainn.hurley_data import STUDY,ALLOWED_POSE_BONES
def smooth(t):
    t=max(0.,min(1.,t));return t*t*t*(t*(t*6-15)+10)
def spline(t,knots):
    if t<=knots[0][0]:return knots[0][1]
    for(a,x),(b,y)in zip(knots,knots[1:]):
        if t<=b:return x+(y-x)*smooth((t-a)/(b-a))
    return knots[-1][1]
def apply(rig,idle):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=idle[b.name]
    bpy.context.view_layer.update()
def guide_from_idle(rig,idle):
    apply(rig,idle);u,l,h=[rig.pose.bones[n+'.R']for n in('upper_arm','forearm','hand')];a,b,c=u.head.copy(),l.head.copy(),h.head.copy();axis=(c-a).normalized();pole=b-a-axis*(b-a).dot(axis)
    if pole.length<1e-5:raise ValueError('Measured own right-arm source plane is degenerate; do not invent a fallback')
    return dict(shoulder=a,wrist=c,upper_length_m=(b-a).length,lower_length_m=(c-b).length,axis=axis,pole=pole.normalized(),actual_Idle_pole_magnitude_m=pole.length,authored_fallback_used=False,upper_direction=(b-a).normalized(),lower_direction=(c-b).normalized(),upper_q=u.matrix.to_quaternion(),lower_q=l.matrix.to_quaternion(),hand_q=h.matrix.to_quaternion(),hand_world=h.matrix.copy())
def solve_right(rig,g,target,hand_q):
    u,l,h=[rig.pose.bones[n+'.R']for n in('upper_arm','forearm','hand')];start=u.head.copy();d=target-start;distance=d.length;a,b=g['upper_length_m'],g['lower_length_m']
    if not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Original weapon target exceeds measured actual right-arm reach')
    distance=min(distance,a+b);axis=d.normalized();along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0.,a*a-along*along));pole=g['axis'].rotation_difference(axis)@g['pole'];pole-=axis*pole.dot(axis)
    if pole.length<1e-6:raise ValueError('Measured right-arm plane cannot be transported finitely')
    pole.normalize();elbow=start+axis*along+pole*height
    for bone,tip,key in((u,elbow,'upper'),(l,target,'lower')):
        q=g[key+'_direction'].rotation_difference((tip-bone.head).normalized())@g[key+'_q'];bone.matrix=Matrix.LocRotScale(bone.head,q,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
    h.matrix=Matrix.LocRotScale(h.head,hand_q,(1,1,1));h.location=(0,0,0);h.scale=(1,1,1);bpy.context.view_layer.update();residual=(h.head-target).length;links=[abs((l.head-u.head).length-a),abs((h.head-l.head).length-b)];rotation=max(abs(h.matrix.to_3x3()[r][c]-hand_q.to_matrix()[r][c])for r in range(3)for c in range(3))
    if residual>5e-5 or max(links)>2e-5 or rotation>2e-5:raise ValueError('Actual right hand target/link/world-basis construction differs')
    return dict(actual_hand_target_m=list(target),hand_target_error_m=residual,fixed_link_errors_m=links,hand_world_rotation_matrix_error=rotation,retained_Right_Idle_pole_magnitude_m=g['actual_Idle_pole_magnitude_m'],left_arm_solved=False,authored_fallback_used=False)
def pose(rig,idle,g,slot,tick):
    row=STUDY[slot];duration=row['duration'];apply(rig,idle)
    if tick in(0,duration):return dict(exact_Idle=True,weight=0.,right_arm=None,left_arm_solved=False)
    if slot.startswith('HURLEY'):
        weight=spline(tick,[(0,0.),(5,.7),(9,1.),(14,1.),(24,.35),(30,0.)]);wind=g['wrist']+Vector((-.10,.12,.22));strike=g['shoulder']+Vector(row['wrist_strike_from_shoulder']);follow=strike+Vector((.02,.04,-.04));recover=g['wrist']+Vector((.02,-.02,.15));target=Vector(tuple(spline(tick,[(0,g['wrist'][i]),(5,wind[i]),(9,strike[i]),(14,follow[i]),(24,recover[i]),(30,g['wrist'][i])])for i in range(3)));pitch=spline(tick,[(0,0.),(5,-.20),(9,math.pi/2),(14,math.pi/2+.12),(24,.25),(30,0.)]);yaw=.05*weight
    else:
        weight=spline(tick,[(0,0.),(7,.5),(12,1.),(18,1.),(28,.4),(40,0.)]);lift=g['shoulder']+Vector(row['wrist_strike_from_shoulder']);guard=g['shoulder']+Vector((-.08,-.36,-.22));recover=g['shoulder']+Vector((-.12,-.30,-.20));target=Vector(tuple(spline(tick,[(0,g['wrist'][i]),(7,guard[i]),(12,lift[i]),(18,lift[i]),(28,recover[i]),(40,g['wrist'][i])])for i in range(3)));pitch=-.05*weight;yaw=-.035*weight
    rig.pose.bones['spine'].rotation_euler.y+=yaw;rig.pose.bones['head'].rotation_euler.y-=yaw*.5;bpy.context.view_layer.update();right=solve_right(rig,g,target,Quaternion(Vector((1,0,0)),pitch)@g['hand_q'])
    for b in rig.pose.bones:
        if b.name not in ALLOWED_POSE_BONES and max(abs(b.matrix_basis[r][c]-idle[b.name][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('Original weapon acting moved an unapproved lower/left/root source basis')
    return dict(exact_Idle=False,weight=weight,right_arm=right,left_arm_solved=False,spine_yaw_radians=yaw,no_root_pelvis_leg_or_foot_channels_changed=True)
