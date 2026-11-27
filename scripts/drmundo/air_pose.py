"""Original heavy air gather/tuck/settle; native roots stay external."""
import math
import bpy
from mathutils import Matrix,Vector
from scripts.drmundo.author_recovery import scalar,two_link
from scripts.drmundo.motion_stride import reach_limited_lift


def restore(rig,bases):
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=bases[bone.name].copy()
    bpy.context.view_layer.update()


def bounded_hip_shift(rig,rest,upward,compression,tuck):
    """Reduce only compression inside both actual fixed-target lower shells.

    The unchanged65-degree/1mm shell constrains this construction. An extra
    half-millimeter source margin protects float evaluation. Positive airborne
    upward acting is retained; its later lifted targets use the real lift
    solver, rather than an incorrect unlifted-foot upper clamp.
    """
    legs=[]
    for side in('L','R'):
        upper,lower,foot=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'));a=(lower.bone.head_local-upper.bone.head_local).length;b=(foot.bone.head_local-lower.bone.head_local).length;theta=math.radians(65.);minimum=b*math.cos(theta)+math.sqrt(a*a-b*b*math.sin(theta)**2)
        target=rest['foot.'+side]+Vector((0,-.015*tuck,0));hip=rest['thigh.'+side];horizontal=(hip.x-target.x)**2+(hip.y-target.y)**2;minimum_shift=target.z+math.sqrt(max(0.,(minimum+.001)**2-horizontal))-hip.z
        legs.append(dict(side=side,minimum_hip_shift=minimum_shift,hip=list(hip),unlifted_target=list(target),minimum_distance=minimum))
    lower=max(r['minimum_hip_shift']for r in legs);margin=.0005;limit=upward-lower-margin
    if limit<=0:raise ValueError('No positive compression construction inside unchanged leg shells: '+str(dict(upward=upward,lower=lower,margin=margin,legs=legs)))
    # Smooth saturation stays strictly below the measured limit. At small
    # weights it preserves the requested acting, with no clamp discontinuity.
    actual=compression/(1+(compression/limit)**8)**.125 if compression else 0.
    return upward-actual,dict(upward_shift=upward,requested_compression=compression,actual_compression=actual,maximum_compression=limit,construction_margin=margin,shared_lower_hip_shift=lower,legs=legs,positive_airborne_upward_shift_unchanged=True)


def pose(rig,slot,tick,row,neutral,run_pose,wrist_fit,root_row):
    duration=row['duration_ticks']
    if slot=='RUN_TURN':
        restore(rig,run_pose)
        yaw=math.pi*scalar(tick,[(0,0),(19,.78),(duration,1)])
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Rotation(yaw,4,'Z')@pelvis.matrix;bpy.context.view_layer.update()
        return dict(support=[],targets={},run_body_cycle_phase=tick/duration,body_yaw_radians=yaw,native_TransN_not_baked=True)
    restore(rig,neutral)
    if slot in('FALL','FALL_AERIAL'):return dict(support=[],targets={},placeholder_neutral_hold=True)
    gather=tuck=settle=0.
    if slot=='JUMP_SQUAT':gather=scalar(tick,[(0,0),(3,1),(4,1),(duration,0)])
    elif slot.startswith('LANDING_'):settle=scalar(tick,[(0,0),(3,1),(duration,0)])
    else:
        if slot in('JUMP_F','JUMP_B'):gather=scalar(tick,[(0,1),(5,0),(duration,0)])
        tuck=scalar(tick,[(0,0),(max(6,duration*.28),1),(duration*.65,1),(duration,0)])
    weight=max(gather,tuck,settle)
    if weight<=1e-10:
        guide=dict(support=['L','R']if slot=='JUMP_SQUAT'or slot.startswith('LANDING_')else[],targets={},gather=gather,tuck=tuck,settle=settle)
    else:
        rest={b.name:b.head.copy()for b in rig.pose.bones};hip,hip_bound=bounded_hip_shift(rig,rest,.020*tuck,.018*gather+(.028 if slot=='LANDING_HEAVY'else .018)*settle,tuck)
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,hip))@pelvis.matrix;bpy.context.view_layer.update()
        spine=rig.pose.bones['spine'];center=spine.head.copy();lean=.11*gather+.06*tuck+(.13 if slot=='LANDING_HEAVY'else .08)*settle
        spine.matrix=Matrix.Translation(center)@Matrix.Rotation(lean,4,'X')@Matrix.Translation(-center)@spine.matrix;spine.location=(0,0,0);bpy.context.view_layer.update()
        head=rig.pose.bones['head'];head.rotation_mode='XYZ';head.rotation_euler.x-=.055*weight;bpy.context.view_layer.update()
        for side,sign in(('L',1),('R',-1)):
            shoulder=rig.pose.bones['upper_arm.'+side].head.copy();hand=rig.pose.bones['hand.'+side].head.copy();inward=(shoulder-hand).normalized()*.025*weight
            target=hand+inward+Vector((0,-.025*weight,(.035 if side=='L'else .025)*weight))
            two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.18,-.30))
            # The older combat fitter deliberately skips its own landings.
            # This new group independently fits every changed arm pose.
            if side=='L':wrist_fit('AIR_MOTION_'+slot,tick)
            else:
                wrist=rig.pose.bones['hand.R'];basis=wrist.matrix_basis;wrist.matrix_basis=Matrix.LocRotScale(basis.translation,neutral['hand.R'].to_quaternion(),basis.to_scale());bpy.context.view_layer.update()
        targets={};support=[];lifts={}
        for side,sign in(('L',1),('R',-1)):
            target=rest['foot.'+side].copy();target.y-=.015*tuck;requested=(.050 if side=='R'else .035)*tuck
            upper,lower,foot=(rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot'));a=(lower.bone.head_local-upper.bone.head_local).length;b=(foot.bone.head_local-lower.bone.head_local).length;theta=math.radians(65.);minimum=b*math.cos(theta)+math.sqrt(a*a-b*b*math.sin(theta)**2)
            try:lift=reach_limited_lift(hip=upper.head,foot=target,requested_lift=requested,minimum_distance=minimum)
            except ValueError as exc:
                horizontal=(upper.head.x-target.x)**2+(upper.head.y-target.y)**2;available=upper.head.z-target.z-math.sqrt(max(0.,(minimum+.001)**2-horizontal))
                raise ValueError('Air calibrated leg target: '+str(dict(slot=slot,tick=tick,side=side,hip=list(upper.head),foot_before_lift=list(target),upper_length=a,lower_length=b,requested_lift=requested,minimum_distance=minimum,reserve=.001,available_lift=available,pelvis_shift=hip,gather=gather,tuck=tuck,settle=settle)))from exc
            target.z+=lift;targets[side]=target;lifts[side]=dict(requested=requested,actual=lift)
            two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1))
            if tuck:
                foot=rig.pose.bones['foot.'+side];basis=foot.matrix_basis;rotation=basis.to_quaternion().slerp(neutral['foot.'+side].to_quaternion(),math.sin(math.pi*tuck/2));foot.matrix_basis=Matrix.LocRotScale(basis.translation,rotation,basis.to_scale());bpy.context.view_layer.update()
            if slot=='JUMP_SQUAT'or slot.startswith('LANDING_'):support.append(side)
        guide=dict(support=support,targets=targets,gather=gather,tuck=tuck,settle=settle,source_hip_acting_m=hip,compression_construction=hip_bound,actual_lifts=lifts)
    if root_row is not None:
        compensation=root_row['prospective_pelvis_translation_native'];scale=1000/3
        source=Vector((compensation[0],-compensation[2],compensation[1]))/scale
        pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation(source)@pelvis.matrix;bpy.context.view_layer.update();guide['root_pelvis_translation_native']=compensation;guide['root_rotation_not_cancelled']=True
    return guide
