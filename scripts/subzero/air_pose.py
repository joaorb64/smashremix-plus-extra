"""Original fixed-link blue ninja gather/tuck/turn/lag; hidden roots stay external."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.subzero.author_specials import scalar
from scripts.subzero.author_attacks import solve


def restore(rig,bases):
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=bases[bone.name].copy()
    bpy.context.view_layer.update()


def checked_solve(rig,side,target,kind,slot,tick,weight):
    names=('thigh','shin','foot')if kind=='leg'else('upper_arm','forearm','hand')
    upper,lower,end=(rig.pose.bones[n+'.'+side]for n in names)
    a=(lower.bone.head_local-upper.bone.head_local).length
    b=(end.bone.head_local-lower.bone.head_local).length
    distance=(target-upper.head).length
    reserve=.002*weight
    if not abs(a-b)+reserve<distance<a+b-reserve:
        raise ValueError('Actual Sub-Zero target exceeds unchanged native links: '+str(dict(slot=slot,tick=tick,side=side,kind=kind,hip_or_shoulder=list(upper.head),target=list(target),upper=a,lower=b,distance=distance,construction_reserve=reserve)))
    solve(rig,side,target,kind)
    error=(end.head-target).length
    if error>5e-5:raise ValueError('Actual source limb solve misses requested target: '+str((slot,tick,side,kind,error)))
    return dict(upper_length_m=a,lower_length_m=b,requested_distance_m=distance,
                reach_reserve_m=min(distance-abs(a-b),a+b-distance),target_error_m=error)


def pose(rig,slot,tick,row,neutral,run_pose,root_row,inverse_conversion):
    end=row['duration_ticks']
    if slot=='RUN_TURN':
        restore(rig,run_pose)
        flip=row['measured_native_face_flag_tick']
        yaw=math.pi*scalar(tick,[(0,0),(flip,.78),(end,1)])
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Rotation(yaw,4,'Z')@pelvis.matrix
        bpy.context.view_layer.update()
        return dict(targets={},support=[],run_body_cycle_phase=tick/end,
                    body_yaw_radians=yaw,native_TransN_not_baked=True)
    restore(rig,neutral)
    gather=tuck=settle=lag=0.
    if slot=='JUMP_SQUAT':gather=scalar(tick,[(0,0),(3,1),(4,1),(end,0)])
    elif slot.startswith('LANDING_'):settle=scalar(tick,[(0,0),(3,1),(end,0)])
    elif slot.startswith('FALL'):lag=math.sin(math.pi*tick/end)**2
    else:
        if slot in('JUMP_F','JUMP_B'):gather=scalar(tick,[(0,1),(5,0),(end,0)])
        tuck=scalar(tick,[(0,0),(max(6,end*.3),1),(end*.62,1),(end,0)])
    weight=max(gather,tuck,settle,lag)
    guide=dict(targets={},support=[],gather=gather,tuck=tuck,settle=settle,lag=lag,
               placeholder_neutral_hold=False,reach=[])
    if weight>1e-10:
        rest={b.name:b.head.copy()for b in rig.pose.bones}
        shift=.025*tuck-.10*gather-(.15 if slot=='LANDING_HEAVY'else .08)*settle
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,shift))@pelvis.matrix
        bpy.context.view_layer.update()
        spine=rig.pose.bones['spine'];center=spine.head.copy()
        lean=.10*gather+.045*tuck+(.12 if slot=='LANDING_HEAVY'else .07)*settle
        lean+=(.025 if slot=='FALL'else .012)*lag
        yaw=.006*lag if slot=='FALL_AERIAL'else 0.
        spine.matrix=Matrix.Translation(center)@Matrix.Rotation(lean,4,'X')@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation(-center)@spine.matrix
        spine.location=(0,0,0);bpy.context.view_layer.update()
        head=rig.pose.bones['head'];head.rotation_mode='XYZ';head.rotation_euler.x-=.045*max(gather,tuck,settle)+.008*lag
        head.rotation_euler.z-=.5*yaw;bpy.context.view_layer.update()
        for side in('L','R'):
            shoulder=rig.pose.bones['upper_arm.'+side].head.copy()
            hand=rig.pose.bones['hand.'+side].head.copy()
            acting=max(gather,tuck,settle)
            target=hand+(shoulder-hand).normalized()*(.09*acting+.008*lag)+Vector((0,-.10*acting-.006*lag,.18*acting+.006*lag))
            guide['reach'].append(dict(side=side,kind='arm',**checked_solve(rig,side,target,'arm',slot,tick,weight)))
            # Retain the actual neutral local wrist: its orientation follows
            # the authored forearm rather than counter-rotating independently.
            wrist=rig.pose.bones['hand.'+side];basis=wrist.matrix_basis
            wrist.matrix_basis=Matrix.LocRotScale(basis.translation,neutral[wrist.name].to_quaternion(),basis.to_scale())
            bpy.context.view_layer.update()
        if not slot.startswith('FALL'):
            for side in('L','R'):
                target=rest['foot.'+side].copy();target.y-=(.08 if side=='L'else .045)*tuck
                target.z+=(.22 if side=='L'else .29)*tuck+.004*max(gather,settle)
                guide['reach'].append(dict(side=side,kind='leg',**checked_solve(rig,side,target,'leg',slot,tick,weight)))
                if tuck:
                    foot=rig.pose.bones['foot.'+side];basis=foot.matrix_basis
                    rotation=basis.to_quaternion().slerp(neutral[foot.name].to_quaternion(),tuck)
                    foot.matrix_basis=Matrix.LocRotScale(basis.translation,rotation,basis.to_scale())
                    bpy.context.view_layer.update()
                guide['targets'][side]=target
                if slot=='JUMP_SQUAT'or slot.startswith('LANDING_'):guide['support'].append(side)
        guide.update(source_pelvis_vertical_acting_m=shift,source_spine_lean_radians=lean,
                     source_knee_lift_m={'L':.22*tuck,'R':.29*tuck})
    elif slot=='JUMP_SQUAT'or slot.startswith('LANDING_'):guide['support']=['L','R']
    if root_row is not None:
        compensation=Vector(root_row['prospective_pelvis_translation_native'])
        source=inverse_conversion@compensation
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation(source)@pelvis.matrix
        bpy.context.view_layer.update();guide.update(root_pelvis_translation_native=list(compensation),
            root_rotation_not_cancelled=True,source_root_translation_compensation_m=list(source))
    return guide
