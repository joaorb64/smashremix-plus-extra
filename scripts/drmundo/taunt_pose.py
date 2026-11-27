"""Continuous rest-relative upper acting; all lower/hand channels stay exact."""
import math
import bpy
from mathutils import Matrix,Euler
from scripts.drmundo.taunt_data import DURATION,CHANGED


def smooth(x):x=max(0.,min(1.,x));return x*x*(3-2*x)


def channels(rig):
    return{b.name:dict(location=list(b.location),rotation=list(b.rotation_euler),scale=list(b.scale),mode=b.rotation_mode)for b in rig.pose.bones}


def restore(rig,base):
    rig.animation_data.action=None
    for bone in rig.pose.bones:
        row=base[bone.name]
        if row['mode']!='XYZ':raise ValueError('Actual source requires measured XYZ channels, not a mode rewrite: '+bone.name)
        bone.location=row['location'];bone.rotation_euler=row['rotation'];bone.scale=row['scale']
    bpy.context.view_layer.update()


def pose(rig,base,tick,previous=None):
    restore(rig,base);weight=smooth(tick/12)*(1-smooth((tick-42)/18));ack=smooth((tick-18)/10)*(1-smooth((tick-34)/10))
    def global_rotation(name,angle,axis):
        if not angle:return
        b=rig.pose.bones[name];p=b.head.copy();b.matrix=Matrix.Translation(p)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-p)@b.matrix
        # Explicit original local endpoints/scale preserve every link. Only
        # the permitted upper rotation is obtained from this world gesture.
        b.location=base[name]['location'];b.scale=base[name]['scale'];b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[name])if previous and name in previous else b.matrix_basis.to_euler('XYZ');bpy.context.view_layer.update()
    if weight:
        for name,delta in(('spine',(.035*weight,0,0)),('head',(-.10*weight,0,.10*ack))):
            b=rig.pose.bones[name];q=Euler(base[name]['rotation'],'XYZ').to_quaternion()@Euler(delta,'XYZ').to_quaternion();b.rotation_euler=q.to_euler('XYZ',previous[name])if previous and name in previous else q.to_euler('XYZ')
        bpy.context.view_layer.update();global_rotation('upper_arm.L',-.38*weight,'Y');global_rotation('forearm.L',-.95*weight,'Y');global_rotation('upper_arm.R',.035*ack,'Z')
    actual=channels(rig)
    for name,row in base.items():
        if name not in CHANGED and actual[name]!=row:raise ValueError('A lower/hand/unchanged source channel moved: '+name)
        if actual[name]['location']!=row['location']or actual[name]['scale']!=row['scale']:raise ValueError('Taunt changed original local link/scale: '+name)
    return dict(tick=tick,boast_weight=weight,head_acknowledgment_weight=ack,feet_and_pelvis_and_wrist_channels_exact=True,world_carry_baked=False)
