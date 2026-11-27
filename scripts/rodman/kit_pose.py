"""Owned upper-body box-out/check/shove poses on the actual Rodman Idle.

Fixed lower body, no model-root carry. Arm targets use measured source links;
minimum-swing transport retains actual Idle roll as weight approaches zero.
"""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.rodman.kit_data import KIT,CHANGED_BONES


def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)


def apply(rig,bases):
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=bases[bone.name]
    bpy.context.view_layer.update()


def guide_from_idle(rig,idle):
    apply(rig,idle);result=dict(spine=rig.pose.bones['spine'].matrix.to_quaternion(),arms={})
    for side in 'LR':
        upper,lower,hand=[rig.pose.bones[n+'.'+side] for n in ('upper_arm','forearm','hand')]
        span=hand.head-upper.head;direction=span.normalized();pole=lower.head-upper.head;pole-=direction*pole.dot(direction)
        actual_pole_magnitude=pole.length;fallback=actual_pole_magnitude<1e-5
        if fallback:pole=Vector((1 if side=='L' else -1,.25,-.35));pole-=direction*pole.dot(direction)
        result['arms'][side]=dict(offset=span.copy(),pole=pole.normalized(),upper_q=upper.matrix.to_quaternion(),lower_q=lower.matrix.to_quaternion(),upper_direction=(lower.head-upper.head).normalized(),lower_direction=(hand.head-lower.head).normalized(),actual_Idle_pole_magnitude_m=actual_pole_magnitude,authored_fallback_pole_used=fallback)
    return result


def solve(rig,side,target,carry,guide):
    upper,lower,hand=[rig.pose.bones[n+'.'+side] for n in ('upper_arm','forearm','hand')]
    a=(lower.bone.head_local-upper.bone.head_local).length;b=(hand.bone.head_local-lower.bone.head_local).length
    start=upper.head.copy();delta=target-start;distance=delta.length
    if not abs(a-b)+1e-6<distance<=a+b+5e-6:raise ValueError('Actual Rodman arm target exceeds fixed-link reach: '+str((side,distance,a,b)))
    direction=delta.normalized();distance=min(a+b,distance);along=(a*a-b*b+distance*distance)/(2*distance);height=math.sqrt(max(0.,a*a-along*along))
    pole=carry@guide['pole'];pole-=direction*pole.dot(direction)
    if pole.length<1e-6:raise ValueError('Degenerate original box-out elbow plane')
    elbow=start+direction*along+pole.normalized()*height
    for bone,tip,key in ((upper,elbow,'upper'),(lower,target,'lower')):
        bpy.context.view_layer.update();old_direction=carry@guide[key+'_direction'];rotation=old_direction.rotation_difference((tip-bone.head).normalized())@carry@guide[key+'_q']
        bone.matrix=Matrix.LocRotScale(bone.head,rotation,(1,1,1));bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
    error=(hand.head-target).length
    if error>5e-5:raise ValueError('Actual fixed-link hand misses50um target: '+str((side,error)))
    return dict(side=side,target_m=list(target),target_error_m=error,reach_reserve_m=a+b-distance)


def pose(rig,idle,guide,slot,tick):
    row=KIT[slot];duration=row['duration'];peak={'JAB_1':6,'JAB_2':7,'JAB_3':10}.get(slot,11)
    weight=smooth(tick/peak) if tick<=peak else 1-smooth((tick-peak)/(duration-peak))
    apply(rig,idle)
    if weight==0:return dict(weight=0.,arms=[],lower_body_exact=True,model_root_carry_m=0.)
    sign=-1 if slot=='JAB_1' else 1
    rig.pose.bones['spine'].rotation_euler.x+=.075*weight
    rig.pose.bones['spine'].rotation_euler.z+=(.13 if slot.startswith('BOXOUT') else .10*sign)*weight
    rig.pose.bones['head'].rotation_euler.x-=.035*weight
    bpy.context.view_layer.update();carry=rig.pose.bones['spine'].matrix.to_quaternion()@guide['spine'].inverted()
    # Deltas from each actual Idle upper-arm -> hand vector, in author metres.
    # These shorten the long rest arms while driving the physical contact hand
    # forward; nothing is borrowed from another character's hand orientation.
    if slot.startswith('BOXOUT'):deltas={'R':Vector((-.14,-.11,.25)),'L':Vector((-.06,-.32,.34))}
    elif slot=='JAB_1':deltas={'L':Vector((-.04,-.46,.33)),'R':Vector((.04,-.12,.24))}
    elif slot=='JAB_2':deltas={'R':Vector((.06,-.46,.36)),'L':Vector((-.04,-.15,.27))}
    else:deltas={'R':Vector((.10,-.44,.34)),'L':Vector((-.10,-.44,.34))}
    arms=[]
    for side,delta in deltas.items():
        upper=rig.pose.bones['upper_arm.'+side];target=upper.head+carry@(guide['arms'][side]['offset']+delta*weight)
        arms.append(solve(rig,side,target,carry,guide['arms'][side]))
    for bone in rig.pose.bones:
        if bone.name not in CHANGED_BONES and max(abs(bone.matrix_basis[r][c]-idle[bone.name][r][c]) for r in range(4) for c in range(4))>2e-5:raise ValueError('A fixed lower/hand/root source basis changed: '+bone.name)
    return dict(weight=weight,arms=arms,lower_body_exact=True,model_root_carry_m=0.)
