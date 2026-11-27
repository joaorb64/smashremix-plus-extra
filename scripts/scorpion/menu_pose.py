"""Upper-body-only original presentation on the selected closed-fist MK4 actor."""
import math
import bpy
from mathutils import Vector
from scripts.scorpion.pose import apply_pose
from scripts.scorpion.attack_pose import solve_chain


def smooth(value):
    value=max(0.,min(1.,value));return value*value*(3-2*value)


def pulse(tick,end,peak):
    if tick<=peak:return smooth(tick/peak)
    return 1-smooth((tick-peak)/(end-peak))


def pose(rig,idle,slot,tick,guide):
    apply_pose(rig,idle)
    if slot=='MENU_VICTORY_1':
        weight=pulse(tick,100,32) if tick<100 else 0.
        rig.pose.bones['spine'].rotation_euler.x+=.025*weight
        rig.pose.bones['head'].rotation_euler.x+=.12*weight
        rig.pose.bones['head'].rotation_euler.z+=.025*weight
        targets={}
    elif slot=='MENU_VICTORY_2':
        weight=pulse(tick,108,38) if tick<108 else 0.
        rig.pose.bones['spine'].rotation_euler.z-=.035*weight
        rig.pose.bones['head'].rotation_euler.z-=.04*weight
        targets={'R':Vector((.08*weight,-.045*weight,.25*weight))} if weight else {}
    elif slot=='MENU_SELECTED':
        weight=smooth(tick/64)
        rig.pose.bones['spine'].rotation_euler.x+=.02*weight
        rig.pose.bones['head'].rotation_euler.z-=.025*weight
        targets={'R':Vector((.06*weight,-.045*weight,.20*weight)),
                 'L':Vector((-.05*weight,-.035*weight,.15*weight))} if weight else {}
    elif slot=='MENU_LOSE':
        tick=0 if tick==36 else tick
        breath=(1-math.cos(math.tau*tick/36))/2
        rig.pose.bones['spine'].rotation_euler.x+=.012+.004*breath
        rig.pose.bones['head'].rotation_euler.x+=.10+.012*breath
        weight=breath;targets={}
    else:raise ValueError('Unknown owned menu pose')
    bpy.context.view_layer.update()
    carry=rig.pose.bones['spine'].matrix.to_quaternion()@guide['spine_rotation'].inverted()
    arms=[]
    for side,delta in targets.items():
        upper,lower,hand=[rig.pose.bones[n+'.'+side] for n in('upper_arm','forearm','hand')]
        target=upper.head+carry@(guide['arms'][side]['offset']+delta)
        a=(lower.bone.head_local-upper.bone.head_local).length;b=(hand.bone.head_local-lower.bone.head_local).length
        distance=(target-upper.head).length;reserve=a+b-distance
        if reserve<.020 or distance<abs(a-b)+.020:
            raise ValueError('Measured menu hand target exceeds fixed-link reach: '+str((slot,tick,side,reserve)))
        solve_chain(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,carry@guide['arms'][side]['pole'])
        error=(rig.pose.bones['hand.'+side].head-target).length
        if error>5e-5:raise ValueError('Actual menu hand misses unchanged50um target guard')
        arms.append(dict(side=side,target_m=list(target),target_error_m=error,reach_reserve_m=reserve))
    return dict(weight=weight,arms=arms,lower_body_source_pose_unchanged=True,closed_hand_local_basis_unchanged=True)
