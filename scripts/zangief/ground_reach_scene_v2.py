"""Bounded own-leg vertical pelvis correction before both original solves."""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief.ground_motion_scene_v1 import (
    I,actions,protected23,guide,key,load_profile,export_action,apply,solve_leg,
)


def lower_for_reach(rig,targets,slot,tick,length):
    rows={};required=0.
    for side,g in targets.items():
        head=rig.pose.bones['thigh.'+side].head.copy();target=g['foot_target']
        reach=g['upper_length_m']+g['lower_length_m'];horizontal=(head.x-target.x)**2+(head.y-target.y)**2
        D.need(horizontal<reach*reach,'No own vertical pelvis solution for actual horizontal target')
        vertical=math.sqrt(reach*reach-horizontal)
        D.need(head.z-target.z>=-vertical,'Lowering cannot resolve a target above the own reach sphere')
        need=max(0.,head.z-target.z-vertical);required=max(required,need)
        rows[side]=dict(thigh_head_before=list(head),target_source=list(target),upper_length_m=g['upper_length_m'],
            lower_length_m=g['lower_length_m'],distance_before_m=(target-head).length,reach_m=reach,
            excess_before_m=(target-head).length-reach,required_vertical_lowering_m=need)
    reserve=min(required,D.RESERVE_FRACTION*length*D.envelope(slot,tick));correction=required+reserve
    D.need(correction<=D.MAX_LOWERING_FRACTION*length,'Declared own visual pelvis lowering bound exceeded')
    pelvis=rig.pose.bones['pelvis'];rotation=pelvis.rotation_euler.copy();scale=pelvis.scale.copy()
    if correction:
        pelvis.matrix=Matrix.Translation((0,0,-correction))@pelvis.matrix
        pelvis.rotation_euler=rotation;pelvis.scale=scale;bpy.context.view_layer.update()
    D.need(tuple(pelvis.rotation_euler)==tuple(rotation)and tuple(pelvis.scale)==tuple(scale),
           'Reach correction changed original pelvis rotation or actor scale')
    for side,g in targets.items():
        head=rig.pose.bones['thigh.'+side].head.copy();distance=(g['foot_target']-head).length
        rows[side].update(thigh_head_after=list(head),distance_after_m=distance,
            actual_remaining_reach_margin_m=g['upper_length_m']+g['lower_length_m']-distance)
        # The unchanged original solve_leg immediately checks its original
        # upper5e-6/lower1e-6/flex/whole-foot/fixed-link guards too.
    return dict(required_lowering_source_m=required,reserve_source_m=reserve,lowering_source_m=correction,
        declared_maximum_lowering_source_m=D.MAX_LOWERING_FRACTION*length,
        original_pelvis_rotation_scale_exact=True,reach_geometry=rows)


def pose(rig,idle,guides,slot,tick):
    r=D.MOTIONS[slot];apply(rig,idle)
    if tick in(0,r['duration']):return dict(exact_Idle=True,legs=[],pelvis_pose_offset_m=[0.,0.,0.],
        lowering_source_m=0.,reserve_source_m=0.,required_lowering_source_m=0.,reach_geometry={})
    phase=tick/r['duration'];wave=math.sin(math.tau*phase);env=D.envelope(slot,tick)
    length=min(g['leg_length_m']for g in guides.values())
    dip=wave*wave if r['loop']else env
    offset=Vector((.006*length*wave*env,(.012*length*env if slot=='GROUND_BRAKE'else 0.),-r['drop']*length*dip))
    pelvis=rig.pose.bones['pelvis'];head=pelvis.head.copy()
    rotation=Matrix.Rotation(.012*wave*env,4,'Y')
    if slot=='GROUND_TURN':rotation=Matrix.Rotation(.10*env,4,'Z')@rotation
    pelvis.matrix=Matrix.Translation(offset)@Matrix.Translation(head)@rotation@Matrix.Translation(-head)@pelvis.matrix
    bpy.context.view_layer.update();details=[];targets={};steps={}
    # Both original independent target/orientation records are prepared before
    # either solve, so the correction responds to both measured legs.
    for side in 'LR':
        target=D.step(slot,tick,side);g=dict(guides[side])
        g['foot_target']=g['foot_target']+Vector((0,length*target['forward'],length*target['lift']))
        g['foot_q']=Quaternion(Vector((0,0,1)),target['yaw'])@g['foot_q']
        targets[side]=g;steps[side]=target
    reach=lower_for_reach(rig,targets,slot,tick,length)
    for side in 'LR':
        detail=solve_leg(rig,side,targets[side],0.)
        details.append(dict(**detail,target_source_m=list(targets[side]['foot_target']),**steps[side]))
    rig.pose.bones['spine'].rotation_euler.x+=r['lean']*env
    rig.pose.bones['spine'].rotation_euler.y+=.018*wave*env
    rig.pose.bones['head'].rotation_euler.x-=.35*r['lean']*env
    for side,sign in(('L',1),('R',-1)):
        rig.pose.bones['upper_arm.'+side].rotation_euler.x+=sign*r['arm']*wave*env
        rig.pose.bones['forearm.'+side].rotation_euler.x+=sign*.045*env
    bpy.context.view_layer.update()
    for bone in rig.pose.bones:
        if bone.name not in D.CHANGED:
            D.need(max(abs(bone.matrix_basis[i][j]-idle[bone.name][i][j])for i in range(4)for j in range(4))<=2e-5,
                'Ground acting changed an undeclared root/compatibility/hand basis: '+bone.name)
    adjusted=offset.copy();adjusted.z-=reach['lowering_source_m']
    return dict(exact_Idle=False,legs=details,pelvis_pose_offset_m=list(adjusted),original_pelvis_pose_offset_m=list(offset),
        measured_leg_length_m=length,body_pelvis_descriptor=1,body_pelvis_game_joint=5,
        native_TransN_game1_not_used=True,**reach)
