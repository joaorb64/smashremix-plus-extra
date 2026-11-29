"""Existing Achilles serializers, exact protected export recipe and FK legs."""
import sys
from pathlib import Path
import math
import bpy
from mathutils import Matrix,Vector

sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_study_data_v1 as D
from scripts.achilles.author_signatures import snapshot,plant_foot
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.profile import load_profile


def action_record(action):
    return dict(name=action.name, use_fake_user=action.use_fake_user,
        slots=[slot.identifier for slot in action.slots],
        frame_range=list(action.frame_range), markers=[(m.name, m.frame) for m in action.pose_markers],
        curves=[dict(path=c.data_path, index=c.array_index, extrapolation=c.extrapolation,
            keys=[dict(co=list(k.co), left=list(k.handle_left), right=list(k.handle_right),
                interpolation=k.interpolation, left_type=k.handle_left_type,
                right_type=k.handle_right_type, easing=k.easing) for k in c.keyframe_points])
            for c in _curves(action)])


def assets(rig):
    return dict(existing_Achilles_snapshot=snapshot(rig),
        pose_rotation_modes=[(b.name,b.rotation_mode)for b in rig.pose.bones],
        object_rest=[(o.name,o.type,o.parent.name if o.parent else None,list(v for r in o.matrix_world for v in r))
                     for o in bpy.context.scene.objects if o.type in('MESH','ARMATURE')])
def actions():return{a.name:D.digest(action_record(a))for a in bpy.data.actions}
def reset(rig):
    rig.animation_data_create();rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
def bind(rig,action,tick):
    reset(rig);rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
def protected43(profile,rig,manifest,output=None):
    """Same exact export_action/default sampling and manifest loop as identity export."""
    result={}
    for slot,row in manifest['animations'].items():
        data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['report']['loop'])
        D.need(data==(D.PACKAGE/'animations'/(slot+'.bin')).read_bytes(),'Protected exact serializer packet changed: '+slot)
        result[slot]=dict(sha256=D.sha(D.PACKAGE/'animations'/(slot+'.bin')),report=report)
        if output is not None:(output/(slot+'.bin')).write_bytes(data)
    return result
def pose(rig,slot,tick):
    reset(rig);row=D.MOTIONS[slot]
    if tick==0 or tick==row['duration']:return
    phase=tick/row['duration'];env=1. if row['loop']else math.sin(math.pi*phase)**2
    wave=math.sin(math.tau*phase)*env
    for side,sign in(('L',1),('R',-1)):
        guide=D.swing(slot,tick,side);rest=rig.data.bones['foot.'+side].head_local
        target=rest+Vector((0,guide['forward'],guide['lift']))
        plant_foot(rig,side,target,(sign*.2,-1,.1))
    rig.pose.bones['spine'].rotation_mode='XYZ';rig.pose.bones['neck'].rotation_mode='XYZ'
    rig.pose.bones['spine'].rotation_euler=(.025*abs(wave),0,.010*wave)
    rig.pose.bones['neck'].rotation_euler=(-.008*abs(wave),0,-.006*wave)
    if slot=='GROUND_TURN':
        rig.pose.bones['spine'].rotation_euler.z=.10*math.sin(math.pi*phase)**2
        rig.pose.bones['neck'].rotation_euler.z=-.05*math.sin(math.pi*phase)**2
    for side,sign in(('L',1),('R',-1)):
        b=rig.pose.bones['upper_arm.'+side];b.rotation_mode='XYZ';b.rotation_euler.x=sign*.012*wave
    bpy.context.view_layer.update()
def key(rig,name,frames,profile):
    D.need(name not in bpy.data.actions,'Never replace an owned Action')
    action=bpy.data.actions.new(name);action.use_fake_user=True;rig.animation_data.action=action;previous={}
    for tick,matrices in enumerate(frames):
        bpy.context.scene.frame_set(tick)
        for bone in rig.pose.bones:bone.matrix_basis=matrices[bone.name]
        for joint in profile['joints']:
            if joint['index']in profile['authoring']['immutable_joints']:continue
            b=rig.pose.bones[joint['name']];b.rotation_mode='XYZ'
            b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name])if b.name in previous else b.matrix_basis.to_euler('XYZ')
            previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
            if joint['index']in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
    for c in _curves(action):
        for p in c.keyframe_points:p.interpolation='LINEAR'
    return action
