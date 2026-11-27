"""In-place ground gait, restrained guarded arms; native world travel is external."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.scorpion.pose import apply_pose
from scripts.scorpion.motion_data import MOTIONS


def pose(posing,slot,tick):
    row=MOTIONS[slot];end=row['duration'];rig=posing.rig;apply_pose(rig,posing.idle)
    targets={s:posing.feet[s].copy()for s in 'LR'}
    if tick in (0,end):return targets,list('LR')
    phase=math.tau*tick/end;sine=math.sin(phase);pulse=sine*sine
    if slot in ('RUN_BRAKE','TURN'):
        pulse=math.sin(math.pi*tick/end)**2
    elif slot=='DASH':
        pulse=math.sin(math.pi*tick/end)**2
    support_crouch=max(.5*pulse,(1-math.cos(phase))/2)if row['stride']else pulse
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-row['crouch']*support_crouch))@pelvis.matrix
    rig.pose.bones['spine'].rotation_euler.x+=row['lean']*pulse
    # Turn's actual direction reversal remains native. This is only a small
    # preparatory torso/boot pivot, not another180-degree facing transform.
    yaw=.10*pulse if slot=='TURN'else .025*sine if row['stride']else 0.
    rig.pose.bones['spine'].rotation_euler.z+=yaw;bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        target=posing.hands[side]+Vector((0,-sign*row['pump']*sine,-.008*sign*sine*bool(row['stride'])))
        posing.limb(side,target)
    support=[]
    for side,sign in (('L',1),('R',-1)):
        # The approved neutral already has L forward/R rear. Swap that
        # stagger: R swings forward first while L plants backward. Each
        # planted half-cycle moves the foot backward relative to the
        # actor, then the opposite foot swings forward. Both contacts meet
        # the approved neutral at the full-period boundary.
        swing=max(0.,-sign*sine)**2
        targets[side].y-=sign*row['stride']*(math.cos(phase)-1)
        targets[side].z+=row['lift']*swing
        posing.limb(side,targets[side],foot=True,yaw=(.06*pulse if side=='L'else -.06*pulse)if slot=='TURN'else 0.)
        if swing<1e-10 or not row['stride']:support.append(side)
    bpy.context.view_layer.update();return targets,support
