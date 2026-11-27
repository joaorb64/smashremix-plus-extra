"""Opt-in Run-family acting; the executed V3 pose generator stays unchanged."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.drmundo.author_recovery import two_link
from scripts.drmundo.motion_pose import pose as baseline_pose

FAMILY=('DASH','RUN','RUN_BRAKE')
TUNING=dict(forward_lean_radians=.14,alternating_yaw_radians=.055,alternating_roll_radians=.035,
    head_counterbalance_radians=.03,right_carry_fore_aft_m=.04,right_carry_vertical_m=.02,
    left_balance_fore_aft_m=.06,requested_airborne_lift_m=.07,airborne_toe_up_radians=.30,
    lower_link_down_limit_degrees=85.)


def pose(rig,slot,tick,row,wrist_fit,boot_fit):
    if slot not in FAMILY:raise ValueError('Only the explicitly refined Run family may change')
    guide=baseline_pose(rig,slot,tick,row,wrist_fit);weight=guide['weight']
    if weight<1e-10:return guide
    phase_tick=tick
    if slot=='DASH':
        boundary=row['run_transition_tick'];phase_tick=tick-boundary if tick<boundary else max(0.,tick-boundary-1.)
    phase=math.tau*(phase_tick-row['plant_phase'])/row['period'];sway=guide['pelvis_periodic_sway_m']
    spine=rig.pose.bones['spine']
    rotation=(Matrix.Rotation(TUNING['forward_lean_radians']*weight,4,'X')@
        Matrix.Rotation(TUNING['alternating_roll_radians']*math.sin(phase)*weight,4,'Y')@
        Matrix.Rotation(-TUNING['alternating_yaw_radians']*math.sin(phase)*weight,4,'Z'))
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0)
    bpy.context.view_layer.update();head=rig.pose.bones['head'];head.rotation_mode='XYZ';head.rotation_euler.x=-TUNING['head_counterbalance_radians']*weight
    bpy.context.view_layer.update();rest={bone.name:bone.head_local.copy()for bone in rig.data.bones}
    for side,sign in(('L',1),('R',-1)):
        guard=Vector((.70,-.07,1.23))if side=='L'else Vector((-.76,-.04,1.31))
        amplitude=TUNING['left_balance_fore_aft_m']if side=='L'else TUNING['right_carry_fore_aft_m']
        guard.y-=sign*amplitude*math.sin(phase)*weight
        guard.y+=sway
        guard.z+=(TUNING['right_carry_vertical_m']if side=='R'else .012)*math.cos(phase)*weight
        target=rest['hand.'+side].lerp(guard,weight)
        two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.18,-.30))
        if side=='L':wrist_fit(slot,tick)
        else:
            hand=rig.pose.bones['hand.R'];basis=hand.matrix_basis
            hand.matrix_basis=Matrix.LocRotScale(basis.translation,Matrix.Identity(3).to_quaternion(),basis.to_scale());bpy.context.view_layer.update()
    pitches={};clearance=[]
    for side,path in guide['path'].items():
        # The saved plant trajectory and the entire planted boot orientation
        # remain untouched. The smooth original flight envelope vanishes at
        # both plant boundaries; it rotates actual source boot geometry only.
        envelope=0. if path['planted']else path['lift']/row['lift']
        angle=-TUNING['airborne_toe_up_radians']*envelope*weight
        target,fitted=boot_fit(side,angle,guide['targets'][side],planted=path['planted']);guide['targets'][side]=target
        guide['lift_coordination'][side]['before_joint_box_fit']=guide['lift_coordination'][side]['actual'];guide['lift_coordination'][side]['actual']=fitted['actual_lift_m']
        pitches[side]=fitted['applied_radians'];clearance.append(dict(side=side,**fitted))
    guide['airborne_boot_pitch_radians']=pitches
    guide['airborne_boot_clearance']=clearance
    return guide
