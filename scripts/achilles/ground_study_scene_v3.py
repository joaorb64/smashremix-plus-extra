"""Own measured legs and declared body-pose translation; no gameplay trajectory."""
import math
import bpy
from mathutils import Matrix, Vector
from scripts.achilles.ground_study_scene_v2 import action_record,assets,actions,reset,bind,protected43,key,load_profile,export_action,plant_foot
from scripts.achilles import ground_study_data_v2 as D


def leg_length(rig,side):
    return sum((rig.data.bones[b+'.'+side].head_local-rig.data.bones[a+'.'+side].head_local).length
               for a,b in(('thigh','shin'),('shin','foot')))


def pose(rig,slot,tick):
    reset(rig);r=D.MOTIONS[slot]
    if tick==0 or tick==r['duration']:return
    phase=tick/r['duration'];env=D.envelope(slot,tick);wave=math.sin(math.tau*phase)
    length=min(leg_length(rig,s)for s in 'LR')
    dip=(math.sin(math.pi*phase)**2 if slot in('GROUND_BRAKE','GROUND_TURN')else wave*wave)
    if not r['loop']:dip*=env
    # Pelvis5 is an authored visual body node, not immutable root4/TopN/TransN.
    # The vertical drop permits a bent, supported leg at real stride separation.
    offset=Vector((.008*length*wave*env,
                   (.025 if slot=='GROUND_BRAKE'else-.018)*length*env,
                   -r['drop']*length*dip))
    pelvis=rig.pose.bones['pelvis'];head=pelvis.head.copy()
    rot=Matrix.Rotation(.035*env if slot!='GROUND_BRAKE'else-.025*env,4,'X')
    rot=Matrix.Rotation((.14 if slot=='GROUND_TURN'else.025*wave)*env,4,'Z')@rot
    pelvis.matrix=Matrix.Translation(offset)@Matrix.Translation(head)@rot@Matrix.Translation(-head)@pelvis.matrix
    bpy.context.view_layer.update()
    for side,sign in(('L',1),('R',-1)):
        guide=D.swing(slot,tick,side);rest=rig.data.bones['foot.'+side].head_local
        target=rest+Vector((0,length*guide['forward'],length*guide['lift']))
        plant_foot(rig,side,target,(sign*.2,-1,.1))
        foot=rig.pose.bones['foot.'+side];head=foot.head.copy()
        rotation=Matrix.Rotation(guide['yaw'],4,'Z')@Matrix.Rotation(guide['ankle'],4,'X')
        foot.matrix=Matrix.Translation(head)@rotation@Matrix.Translation(-head)@foot.matrix
        foot.location=(0,0,0);foot.scale=(1,1,1)
    spine=rig.pose.bones['spine'];neck=rig.pose.bones['neck']
    spine.rotation_mode=neck.rotation_mode='XYZ'
    spine.rotation_euler=(r['lean']*env,0,(.20*env if slot=='GROUND_TURN'else-.035*wave*env))
    neck.rotation_euler=(-.35*r['lean']*env,0,(-.10*env if slot=='GROUND_TURN'else.015*wave*env))
    for side,sign in(('L',1),('R',-1)):
        upper=rig.pose.bones['upper_arm.'+side];upper.rotation_mode='XYZ'
        amplitude=r['arm']*(.72 if side=='L'else 1.)
        upper.rotation_euler=(sign*amplitude*wave*env,0,sign*.018*env)
    bpy.context.view_layer.update()
