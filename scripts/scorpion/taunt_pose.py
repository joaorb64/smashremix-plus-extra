"""Whole-arm gesture on the actual closed-fist model; planted lower body."""
import math
import bpy
from mathutils import Vector
from scripts.scorpion.pose import apply_pose
from scripts.scorpion.attack_pose import solve_chain
from scripts.scorpion.taunt_data import DURATION,RETURN


def scalar(tick,keys):
    lo=max(t for t,v in keys if t<=tick);hi=min(t for t,v in keys if t>=tick)
    a=next(v for t,v in keys if t==lo);b=next(v for t,v in keys if t==hi)
    t=0 if lo==hi else(tick-lo)/(hi-lo);t=t*t*(3-2*t)
    return a+(b-a)*t


def pose(rig,idle,tick,guide):
    apply_pose(rig,idle)
    if tick==0 or tick>=RETURN:return dict(target_error_m=0.,reach_reserve_m=None)
    weight=math.sin(math.pi*tick/RETURN)**2
    rig.pose.bones['spine'].rotation_euler.x+=.015*weight
    rig.pose.bones['spine'].rotation_euler.z-=.045*weight
    rig.pose.bones['head'].rotation_euler.z-=.055*weight
    bpy.context.view_layer.update()
    # Carry the requested arm path with the actual moving shoulder frame.
    # The original hand local basis stays exact: there are no finger bones,
    # palm replacements, fist enlargement or local wrist rolls.
    spine=rig.pose.bones['spine'].matrix.to_quaternion()
    carry=spine@guide['spine_rotation'].inverted()
    upper=rig.pose.bones['upper_arm.R'];lower=rig.pose.bones['forearm.R'];hand=rig.pose.bones['hand.R']
    extension=scalar(tick,[(0,0),(12,.6),(18,1),(28,.12),(34,.85),(42,.08),(RETURN,0),(DURATION,0)])
    # Idle's low diagonal arm is already31mm from full extension. Bring the
    # challenge fist toward chest level and inward before extending forward;
    # merely adding140mm forward would exhaust the real fixed link length.
    lift=scalar(tick,[(0,0),(12,.12),(18,.22),(28,.27),(34,.22),(42,.27),(RETURN,0),(DURATION,0)])
    requested=upper.head+carry@(guide['hand_offset']+Vector((.10*weight,-.10*extension,lift)))
    links=[lower.bone.head_local-upper.bone.head_local,hand.bone.head_local-lower.bone.head_local]
    distance=(requested-upper.head).length;reserve=sum(v.length for v in links)-distance
    if reserve<.020 or distance<abs(links[0].length-links[1].length)+.020:raise ValueError('Unreachable taunt shoulder-relative target: '+str(dict(tick=tick,requested=tuple(requested),distance=distance,reserve=reserve)))
    solve_chain(rig,'upper_arm.R','forearm.R','hand.R',requested,carry@guide['pole'])
    error=(rig.pose.bones['hand.R'].head-requested).length
    if error>5e-5:raise ValueError('Actual fixed-link taunt target solve differs: '+str((tick,error)))
    return dict(target_error_m=error,reach_reserve_m=reserve)
