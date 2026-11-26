"""Four source actor motions on the selected unchanged MK4 body/native rig."""
import bpy
from mathutils import Matrix,Vector
from scripts.scorpion.pose import apply_pose
from scripts.scorpion.author_attacks import scalar
from scripts.scorpion.grab_data import GRABS


def pose(posing,slot,tick):
    row=GRABS[slot];duration=row['duration'];rig=posing.rig
    if slot=='GRAB':
        weight=scalar(tick,[(0,0),(row['on'],1),(row['off'],1),(duration,0)]);hold=0.;hit=0.
    elif slot=='GRAB_PULL':weight=1.;hold=scalar(tick,[(0,0),(duration,1)]);hit=0.
    else:
        release=row['release'];weight=scalar(tick,[(0,1),(release+2,1),(duration,0)]);hold=1.
        hit=scalar(tick,[(0,0),(release-6,0),(release,1),(release+2,1),(duration,0)])
    if weight<1e-10:apply_pose(rig,posing.idle);return
    crouch=.035*weight;apply_pose(rig,posing.idle);pelvis=rig.pose.bones['pelvis']
    pelvis.matrix=Matrix.Translation((0,0,-crouch))@pelvis.matrix
    yaw=(-.07*weight)+(.42*hit if slot=='THROW_B'else -.12*hit)
    center=pelvis.head.copy();pelvis.matrix=Matrix.Translation(center)@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation(-center)@pelvis.matrix
    rig.pose.bones['spine'].rotation_euler.x+=.045*weight;bpy.context.view_layer.update()
    for side in 'LR':
        sign=1 if side=='L'else -1
        extended=Vector((posing.pelvis.x+sign*.18,posing.pelvis.y-(.63 if side=='R'else .31),posing.shoulder_z-.25-crouch))
        held=Vector((posing.pelvis.x+sign*.20,posing.pelvis.y-(.34 if side=='R'else .26),posing.shoulder_z-.28-crouch))
        target=posing.hands[side].lerp(extended.lerp(held,hold),weight)
        if slot=='THROW_F'and side=='R':target=target.lerp(Vector((posing.pelvis.x-.15,posing.pelvis.y-.61,posing.shoulder_z-.18)),hit)
        if slot=='THROW_B'and side=='R':target=target.lerp(Vector((posing.pelvis.x-.19,posing.pelvis.y+.46,posing.shoulder_z-.24)),hit)
        posing.limb(side,target)
    for side in 'LR':
        target=posing.feet[side].copy()
        if slot=='THROW_F'and side=='R':
            knee=scalar(tick,[(0,0),(5,0),(12,1),(18,1),(duration,0)])
            target+=Vector((.05,-.25,.39))*knee
        posing.limb(side,target,foot=True)
