"""Short-legged heavy gait using actual classic source joints and external motion."""
import math
import bpy
from mathutils import Matrix,Vector,Quaternion
from scripts.drmundo.author_recovery import two_link,scalar
from scripts.drmundo.motion_stride import foot_path,reach_limited_lift,smooth,hip_sway


def pose(rig,slot,tick,row,wrist_fit):
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    rest={b.name:b.head_local.copy()for b in rig.data.bones}
    end=row['duration_ticks'];phase_tick=tick;weight=1.
    if slot=='DASH':
        # Native Dash loads Run at0 in its exact threshold window. The
        # complete source pose here equals Run0, not a guessed tween target.
        boundary=row['run_transition_tick'];phase_tick=tick-boundary if tick<boundary else max(0.,tick-boundary-1.)
        weight=scalar(tick,[(0,0),(4,1),(boundary+1,1),(end,0)])
    elif slot=='RUN_BRAKE':
        weight=scalar(tick,[(0,1),(10,1),(end,0)])
    elif slot=='TURN':weight=math.sin(math.pi*tick/end)**2
    if weight < 1e-10:return dict(targets={},support=[],path={},weight=0.)
    paths={};sway=0.
    if slot!='TURN':
        rate=row['backstroke_per_tick']
        if slot in ('DASH','RUN_BRAKE'):
            trace=row['measured_speed_trace'];at=max(0.,tick-1.)
            index=min(int(at),len(trace)-2);fraction=at-index
            speed=max(0.,trace[index]['ground_speed']+(trace[index+1]['ground_speed']-trace[index]['ground_speed'])*fraction)
            if slot=='RUN_BRAKE'and tick==0:speed=row['backstroke_per_tick']*row['source_to_native_scale']*row['default_actor_size']
            measured=speed/(row['source_to_native_scale']*row['default_actor_size'])
            blend=scalar(tick,[(0,0),(row.get('run_transition_tick',16)-2,0),(row.get('run_transition_tick',16),1)])if slot=='DASH'else 0.
            rate=measured*(1-blend)+rate*blend
        for side,offset in (('L',row['plant_phase']),('R',row['plant_phase']+row['period']/2)):
            paths[side]=foot_path(phase_tick,period=row['period'],stance=row['stance'],
                backstroke_per_tick=rate,offset=offset,lift=row['lift'],tangent_ticks=row['source_tangent_ticks'])
        sway=hip_sway(paths,period=row['period'],stance=row['stance'],gain=row['source_hip_sway_gain'],
            center_offset=row['source_hip_center_offset_m'],bound=row['source_hip_sway_bound_m'],weight=weight)
        if abs(sway)>row['source_hip_sway_bound_m']:raise ValueError('Periodic source hip sway exceeds its declared bound')
        # Derive the dip from true target excursion. A fixed deep dip at a
        # centered plant reverses the tiny calf/cuff above the boot, violating
        # its unchanged native box. Stay shallow there; deepen only enough to
        # reach the fore/aft path with the exact existing segment lengths.
        phase=math.tau*(phase_tick-row['plant_phase'])/row['period']
        needed=0.
        for side in 'LR':
            upper=rig.data.bones['thigh.'+side];lower=rig.data.bones['shin.'+side];foot=rig.data.bones['foot.'+side]
            maximum=((lower.head_local-upper.head_local).length+(foot.head_local-lower.head_local).length)*.9998
            target=foot.head_local.copy();target.y+=paths[side]['backstroke']*weight
            horizontal=(target.x-upper.head_local.x)**2+(target.y-upper.head_local.y-sway)**2
            if horizontal>=maximum*maximum:raise ValueError('Source foot path exceeds actual horizontal leg reach')
            needed=max(needed,upper.head_local.z-target.z-math.sqrt(maximum*maximum-horizontal))
        dip=max(.010*weight,needed)+.001*weight
        if dip>.055:raise ValueError('Reach-derived dip exceeds this bounded source acting study')
    else:
        phase=math.tau*tick/end;dip=.012*weight
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,sway,-dip))@pelvis.matrix
    bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];rotation=Matrix.Rotation((.055 if slot!='TURN'else .02)*weight,4,'X')@Matrix.Rotation((.025*math.sin(phase)if slot!='TURN'else .06*weight),4,'Z')
    spine.matrix=Matrix.Translation(spine.head)@rotation@spine.bone.matrix_local.to_quaternion().to_matrix().to_4x4();spine.location=(0,0,0)
    bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        guard=Vector((.70,-.07,1.23))if side=='L'else Vector((-.76,-.04,1.31))
        balance=(.034 if side=='L'else .014)*math.sin(phase)*weight
        guard.y+=sign*balance+sway;guard.z+=.008*math.cos(2*phase)*weight
        target=rest['hand.'+side].lerp(guard,weight)
        two_link(rig,'upper_arm.'+side,'forearm.'+side,'hand.'+side,target,(sign,.18,-.30))
        if side=='L':wrist_fit(slot,tick)
        else:
            hand=rig.pose.bones['hand.R'];basis=hand.matrix_basis
            hand.matrix_basis=Matrix.LocRotScale(basis.translation,Quaternion((1,0,0,0)),basis.to_scale());bpy.context.view_layer.update()
    targets={};support=[];lifts={}
    for side,sign in (('L',1),('R',-1)):
        target=rest['foot.'+side].copy()
        if paths:
            path=paths[side];target.y+=path['backstroke']*weight
            upper,lower,foot=(rig.pose.bones[n+'.'+side]for n in ('thigh','shin','foot'))
            a=(lower.bone.head_local-upper.bone.head_local).length;b=(foot.bone.head_local-lower.bone.head_local).length
            requested=path['lift']*weight
            theta=math.radians(row['source_maximum_shin_angle_degrees'])
            down_bound=b*math.cos(theta)+math.sqrt(a*a-b*b*math.sin(theta)**2)
            lift=reach_limited_lift(hip=upper.head,foot=target,requested_lift=requested,minimum_distance=down_bound)
            target.z+=lift;lifts[side]=dict(requested=requested,actual=lift)
            if path['planted']and weight>1-1e-8:support.append(side)
        else:support.append(side)
        targets[side]=target
        two_link(rig,'thigh.'+side,'shin.'+side,'foot.'+side,target,(sign*.2,-1,.1))
    bpy.context.view_layer.update()
    return dict(targets=targets,support=support,path=paths,lift_coordination=lifts,weight=weight,pelvis_dip_m=dip,pelvis_periodic_sway_m=sway)
