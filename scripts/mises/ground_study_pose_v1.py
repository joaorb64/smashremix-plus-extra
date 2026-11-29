"""Actual Mises measured-link IK; in-place sole targets, original root/physics."""
import math
import bpy
from mathutils import Matrix,Quaternion,Vector
from scripts.mises.pose import apply_pose,copy_pose
from scripts.mises.crouch_pose import solve_actual_leg
from scripts.mises.ground_study_data_v1 import STUDY,need

def trajectory(guide,slot,tick):
    spec=STUDY[slot];duration=spec['duration'];end=duration if spec['loop']else spec['move_end']
    neutral=tick==0 or tick==duration or(not spec['loop']and tick>=end)
    phase=0. if neutral else 2*math.pi*tick/end
    cycle=math.sin(phase);envelope=1. if spec['loop']else math.sin(math.pi*tick/end)**2 if not neutral else 0.
    stride=spec['stride']*guide['shorter_leg']*cycle*envelope
    lower=.035*guide['shorter_leg']*cycle*cycle*envelope
    if slot=='TURN':lower+=.01*guide['shorter_leg']*envelope
    feet={};support={}
    for side,sign in(('L',1),('R',-1)):
        swing=max(0.,sign*cycle);lift=spec['lift']*guide['shorter_leg']*swing*swing*envelope
        feet[side]=Vector(guide['feet'][side])+Vector(guide['forward'])*(sign*stride)+Vector(guide['up'])*lift
        support[side]=lift<=1e-12
    return dict(neutral=neutral,feet=feet,support=support,lower=lower,
        lean=0. if neutral else spec['lean']*(1-math.cos(phase))*.5*envelope,
        arm=0. if neutral else -.015*cycle*envelope,
        yaw=0. if neutral or slot!='TURN'else .06*envelope)

def measured_guide(subject,idle):
    apply_pose(subject.rig,idle);rig=subject.rig
    up=(subject.ai.to_3x3()@Vector((0,1,0))).normalized();forward=(subject.ai.to_3x3()@Vector((0,0,1))).normalized()
    right=(rig.pose.bones['upper_arm.R'].head-rig.pose.bones['upper_arm.L'].head).normalized()
    feet={s:list(rig.pose.bones['foot.'+s].head)for s in'LR'}
    length={s:sum((rig.pose.bones[b+'.'+s].head-rig.pose.bones[a+'.'+s].head).length
        for a,b in(('thigh','shin'),('shin','foot')))for s in'LR'}
    need(min(length.values())>0,'Actual measured own leg head vectors, including existing off-axis ankle')
    return dict(up=list(up),forward=list(forward),right=list(right),feet=feet,leg_lengths=length,shorter_leg=min(length.values()),
        foot_rotations={s:list(rig.pose.bones['foot.'+s].matrix.to_quaternion())for s in'LR'},
        root_and_native_TransN_unchanged=True,root_physics_and_ground_attributes_unedited=True,
        source_body_pelvis_index=1,body_pelvis_is_not_native_TransN=True,
        sourceBook_object=subject.book['source_object'],sourceBook_owner=subject.book['joint_index'],sourceBook_game=subject.book['engine_joint'],
        trajectory_is_in_place_visual_reference_not_native_velocity_synchronization=True)

def pose(subject,idle,guide,slot,tick):
    rig=subject.rig;apply_pose(rig,idle);t=trajectory(guide,slot,tick)
    if t['neutral']:return copy_pose(rig),t
    pelvis=rig.pose.bones['pelvis'];matrix=pelvis.matrix.copy();matrix.translation-=Vector(guide['up'])*t['lower']
    if t['yaw']:
        matrix=Matrix.LocRotScale(matrix.translation,Quaternion(Vector(guide['up']),t['yaw'])@matrix.to_quaternion(),(1,1,1))
    pelvis.matrix=matrix;bpy.context.view_layer.update()
    for name,angle in(('spine',t['lean']),('upper_arm.R',t['arm'])):
        bone=rig.pose.bones[name];q=Quaternion(Vector(guide['right']),angle)@bone.matrix.to_quaternion()
        bone.matrix=Matrix.LocRotScale(bone.head,q,(1,1,1));bone.location=idle[name].translation
        bpy.context.view_layer.update()
    for side in'LR':
        solve_actual_leg(rig,side,t['feet'][side])
        foot=rig.pose.bones['foot.'+side]
        foot.matrix=Matrix.LocRotScale(foot.head,Quaternion(guide['foot_rotations'][side]),(1,1,1));foot.location=(0,0,0)
        bpy.context.view_layer.update()
        need((foot.head-t['feet'][side]).length<=2e-5,'Actual source foot trajectory target exceeds unchanged2e-5')
        need(max(abs(foot.matrix.to_3x3()[r][c]-Quaternion(guide['foot_rotations'][side]).to_matrix()[r][c])for r in range(3)for c in range(3))<=2e-5,
             'Actual source foot orientation differs from measured own Idle')
    return copy_pose(rig),t
