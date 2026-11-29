"""Own Achilles arm/leg reach and equipment-carry poses; source only."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.achilles.ground_study_scene_v2 import action_record,assets,actions,reset,bind,protected43,key,load_profile,export_action,plant_foot
from scripts.achilles.ground_study_data_v2 import require_mapping
from scripts.achilles import air_study_data_v1 as D


def leg_length(rig,side):
    return sum((rig.data.bones[b+'.'+side].head_local-rig.data.bones[a+'.'+side].head_local).length for a,b in(('thigh','shin'),('shin','foot')))


def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)


def feet(rig,length,lift=0.,forward=0.,reverse=False):
    for side,sign in(('L',1),('R',-1)):
        # Same own fixed-link reach solver, now reaching a declared air target.
        # No flight pose is tested against a grounded foot-plant requirement.
        offset=Vector((0,forward*length*(1 if side=='L'else-.4)*(-1 if reverse else 1),lift*length*(1 if side=='L'else.82)))
        target=rig.data.bones['foot.'+side].head_local+offset
        plant_foot(rig,side,target,(sign*.2,-1,.1))


def base(rig):
    reset(rig);length=min(leg_length(rig,s)for s in'LR')
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-.020*length))@pelvis.matrix;bpy.context.view_layer.update()
    feet(rig,length)
    for name,rotation in {'spine':(.065,0,-.025),'neck':(-.035,0,.01),
        'upper_arm.L':(-.12,0,-.05),'forearm.L':(-.08,0,0),
        'upper_arm.R':(-.035,0,.035),'forearm.R':(-.07,0,0)}.items():
        b=rig.pose.bones[name];b.rotation_mode='XYZ';b.rotation_euler=rotation
    bpy.context.view_layer.update()
    return length


def blend_base(rig,weight):
    length=base(rig);target={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    if weight==1:return length
    reset(rig)
    if weight==0:return length
    for bone in rig.pose.bones:
        loc,q,scale=target[bone.name].decompose()
        bone.matrix_basis=Matrix.LocRotScale(loc*weight,Matrix.Identity(4).to_quaternion().slerp(q,weight),(1,1,1))
    bpy.context.view_layer.update();return length


def pose(rig,slot,tick):
    row=D.MOTIONS[slot];duration=row['duration'];u=tick/duration
    if slot=='AIR_SQUAT':
        blend_base(rig,smooth(tick/3.));return
    if slot.startswith('AIR_LANDING_'):
        if tick==duration:reset(rig);return
        if tick==0:base(rig);return
        length=blend_base(rig,1-smooth(u));impact=math.sin(math.pi*u)**2
        if tick in(0,duration):impact=0.
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-(.035 if slot.endswith('HEAVY')else.020)*length*impact))@pelvis.matrix
        bpy.context.view_layer.update();feet(rig,length)
        rig.pose.bones['spine'].rotation_euler.x+=(.07 if slot.endswith('HEAVY')else.04)*impact
        rig.pose.bones['neck'].rotation_euler.x-=.02*impact
        bpy.context.view_layer.update();return
    length=base(rig)
    if slot in('AIR_FALL','AIR_FALL_AERIAL'):
        wave=math.sin(math.tau*u)if row['loop']else math.sin(math.pi*u)**2
        if tick in(0,duration):wave=0.
        rig.pose.bones['spine'].rotation_euler.x+=.004*wave
        bpy.context.view_layer.update();return
    if tick in(0,duration):return
    envelope=math.sin(math.pi*u)**2
    if tick in(0,duration):envelope=0.
    double='DOUBLE'in slot;back=slot.endswith('_B')
    feet(rig,length,(.21 if double else.16)*envelope,(.075 if double else.10)*envelope,back)
    rig.pose.bones['spine'].rotation_euler.x+=(-.035 if back else.045)*envelope
    rig.pose.bones['neck'].rotation_euler.x+=.02*envelope
    rig.pose.bones['upper_arm.L'].rotation_euler.z-=.025*envelope
    rig.pose.bones['upper_arm.R'].rotation_euler.x-=.035*envelope
    bpy.context.view_layer.update()
