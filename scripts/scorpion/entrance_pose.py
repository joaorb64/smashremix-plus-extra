"""Grounded original guard arrival; no source-game motion or teleportFX claim."""
from scripts.scorpion.pose import apply_pose,blend
UPPER=('spine','head','upper_arm.L','upper_arm.R','forearm.L','forearm.R')


def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)


def pose(rig,idle,guard,slot,tick):
    if slot=='ENTRY_START':
        weight=smooth(tick/20);ack=smooth(tick/30)*(1-smooth((tick-30)/30))
    elif slot=='ENTRY_END':weight=1-smooth(tick/30);ack=0.
    else:raise ValueError('Unknown original entry source role')
    value=dict(idle)
    if weight:
        value.update({n:guard[n]for n in UPPER}if weight==1 else blend({n:idle[n]for n in UPPER},{n:guard[n]for n in UPPER},weight))
    apply_pose(rig,value)
    # The accepted compact guard supplies continuous posed arm roll. The
    # original entry timing adds one restrained bow/forearm acknowledgment.
    rig.pose.bones['spine'].rotation_euler.x+=.045*ack
    rig.pose.bones['head'].rotation_euler.x+=.10*ack
    rig.pose.bones['forearm.R'].rotation_euler.z+=.045*ack
    import bpy
    bpy.context.view_layer.update()
    return dict(guard_weight=weight,acknowledgment_weight=ack,root_horizontal_carry_m=0.,feet_fixed=True,actor_only=True)
