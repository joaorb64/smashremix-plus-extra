"""Own source drive/bracing defaults; exact old source35 remains separate."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.zangief import ground_drive38_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S


def rotate_world(bone,angle,axis='X'):
    pivot=bone.head.copy()
    bone.matrix=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-pivot)@bone.matrix
    bpy.context.view_layer.update()


def pose(rig,idle,guides,slot,tick):
    row=D.MOTIONS[slot];acting=D.ACTING[slot];S.apply(rig,idle)
    if tick in (0,row['duration']):
        return dict(slot=slot,tick=tick,exact_Idle=True,legs=[],foot_targets={},reach=None)
    phase=tick/row['duration'];wave=math.sin(math.tau*phase);env=D.envelope(slot,tick)
    length=min(g['leg_length_m']for g in guides.values())
    # Pelvis is source body1/game5. Root0/game4 and gameplay TopN/TransN stay fixed.
    pelvis=rig.pose.bones['pelvis']
    # A looping two-leg stride has two extrema per cycle. Keep the same
    # .12 maximum drop but phase it with those extrema, preserving Idle joins.
    dip=wave*wave if row['loop']else env
    offset=Vector((.010*length*wave*env,-acting['pelvis_forward']*length*env,-acting['drop']*length*dip))
    pelvis.matrix=Matrix.Translation(offset)@pelvis.matrix
    bpy.context.view_layer.update()
    targets={};steps={}
    for side in 'LR':
        step=D.step(slot,tick,side);g=dict(guides[side])
        g['foot_target']=g['foot_target']+Vector((0,length*step['forward'],length*step['lift']))
        targets[side]=g;steps[side]=step
    # The same original two-leg solver and reach epsilons are retained. New
    # authored dip is an explicit acting choice; the old extra correction cap
    # remains .02 own-leg and rejects if this new target family exceeds it.
    reach=S.lower_for_reach(rig,targets,slot,tick,length)
    legs=[]
    for side in 'LR':
        legs.append(dict(**S.solve_leg(rig,side,targets[side],0.),**steps[side],
                         target_source_m=list(targets[side]['foot_target'])))
    rotate_world(rig.pose.bones['spine'],acting['chest_pitch']*env)
    rotate_world(rig.pose.bones['head'],-.35*acting['chest_pitch']*env)
    for side,sign in (('L',1),('R',-1)):
        rotate_world(rig.pose.bones['upper_arm.'+side],(-acting['arm_carry']-sign*acting['arm_swing']*wave)*env)
        rotate_world(rig.pose.bones['forearm.'+side],-acting['elbow_flex']*env)
    for bone in rig.pose.bones:
        if bone.name not in S.D.CHANGED:
            D.need(max(abs(bone.matrix_basis[r][c]-idle[bone.name][r][c])for r in range(4)for c in range(4))<=2e-5,
                   'New acting changed an undeclared local root/hand/compat basis: '+bone.name)
    return dict(slot=slot,tick=tick,exact_Idle=False,source_body_pelvis_offset_m=list(offset),
        own_leg_length_m=length,legs=legs,reach=reach,body_drop_envelope=dip,
        foot_targets={side:dict(position=list(targets[side]['foot_target']),orientation=list(targets[side]['foot_q']))for side in 'LR'},
        new_foot_trajectory_is_a_distinct_subject=True,old_source35_foot_equality_not_claimed=True)
