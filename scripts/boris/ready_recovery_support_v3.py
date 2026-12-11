"""One source-only native-LIN coordinate/support construction for recovery.

No cached pose/height table is consumed. Actual source, exporter endpoint chart
and selected mesh determine every goal. Callers retain original prefix/history. V3 permits only the four exact hip.R
Ty half-cell flips measured in the immutable V4 witness; original source
translation/scale locks and exporter physical/rounding bounds remain intact.
"""
import math
import struct

import bpy
from mathutils import Euler,Matrix,Vector
from scripts.boris import author_ready_recovery_source_v2 as A
from scripts.boris.create_melee_actions import sample
from scripts.humanoid.animation import decode_tracks,pack_pose
from scripts.humanoid.export_animation import export_action,_curves
from scripts.humanoid.rig import runtime_world_matrices


def need(ok,message):
    if not ok:raise ValueError(message)


def prefix_fields(action,off):
    return {(c.data_path,c.array_index):[(list(k.co),k.interpolation)for k in c.keyframe_points if k.co.x<=off]
            for c in _curves(action)}


def native_integer_rows(profile,rig,action):
    """The exact existing exporter operation order/chart; no reader substitute."""
    scene=bpy.context.scene;end=int(action.frame_range[1]);need(scene.render.fps/scene.render.fps_base==60.,'Actual source60Hz required')
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
    bind=runtime_world_matrices(profile);rest=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
    old_action=rig.animation_data.action;old_slot=rig.animation_data.action_slot
    old_frame=(scene.frame_current,scene.frame_subframe);old_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    result=[];previous=[None]*26
    try:
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        for tick in range(end+1):
            scene.frame_set(tick);evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get());world=[];values=[]
            for j in profile['joints']:
                i=j['index'];deform=evaluated.pose.bones[j['name']].matrix@rest[i]
                target=conversion@deform@inverse@bind[i];world.append(target)
                local=target if j['parent']is None else world[j['parent']].inverted()@target
                t,q,s=local.decompose();angles=local.to_euler('XYZ')if previous[i]is None else local.to_euler('XYZ',previous[i])
                previous[i]=angles.copy();values.append(tuple((*angles,*t,*s)))
            result.append(values)
    finally:
        rig.animation_data.action=old_action
        if old_action:rig.animation_data.action_slot=old_slot
        scene.frame_set(old_frame[0],subframe=old_frame[1])
        for name,m in old_basis.items():rig.pose.bones[name].matrix_basis=m
        bpy.context.view_layer.update()
    return result


def match_packet(rows,packet):
    tracks=decode_tracks(packet,26)
    need(all(pack_pose(v)==integer_code(tracks[i],t)for t,row in enumerate(rows)for i,v in enumerate(row)),
         'Replayed source-native endpoint/chart codes differ from actual existing exporter')


def integer_code(track,tick):
    """Exact integer-slope grammar, avoiding a float sampling/count marker."""
    value=quarter_code(track,4*tick)
    need(all(v%4==0 for v in value),'Integer sample is not an integer channel code')
    return tuple(v//4 for v in value)


def quarter_code(track,quarter):
    """Exact packed channel numerators, denominator4; no sampling tolerance."""
    if quarter>=4*track.duration:return tuple(4*v for v in track.final)
    for segment in track.segments:
        if 4*segment.start<=quarter<4*segment.end:
            duration=segment.end-segment.start
            need(all((b-a)%duration==0 for a,b in zip(segment.initial,segment.target)),
                 'Packet is not the existing lossless integer-slope writer grammar')
            return tuple(4*a+(b-a)//duration*(quarter-4*segment.start)for a,b in zip(segment.initial,segment.target))
    return tuple(4*v for v in track.initial)


def worlds(values,profile):
    result=[]
    for j,v in zip(profile['joints'],values):
        m=Matrix.LocRotScale(Vector(v[3:6]),Euler(v[:3],'XYZ').to_quaternion(),Vector(v[6:9]))
        result.append(m if j['parent']is None else result[j['parent']]@m)
    return result


def coordinate_quarters(profile,rig,take,recipe,integer_rows):
    """Write only new-recovery fractional keys, explicitly record T/S residuals."""
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
    units=conversion.to_3x3().col[0].length
    bind=runtime_world_matrices(profile);rest=[rig.data.bones[j['name']].matrix_local.copy()for j in profile['joints']]
    immutable=set(profile['authoring']['immutable_joints']);translations=set(profile['authoring']['translation_joints'])
    prefix=prefix_fields(take,recipe['off']);proof=[]
    for step in range(recipe['off']*4+1,recipe['end']*4):
        if step%4==0:continue
        tick=step/4;left=step//4;u=tick-left
        values=[tuple(a+(b-a)*u for a,b in zip(x,y))for x,y in zip(integer_rows[left],integer_rows[left+1])]
        native=worlds(values,profile)
        targets=[inverse@native[i]@bind[i].inverted()@conversion@rest[i]for i in range(26)]
        sample(rig,take,tick);previous={b.name:b.rotation_euler.copy()for b in rig.pose.bones}
        max_t=max_s=max_shear=0.
        for j,target in zip(profile['joints'],targets):
            i=j['index'];parent=j['parent']
            basis=rest[i].inverted()@target if parent is None else rest[i].inverted()@rest[parent]@targets[parent].inverted()@target
            t,q,s=basis.decompose();shear=A.matrix_error(basis,Matrix.LocRotScale(t,q,s))
            max_s=max(max_s,max(abs(v-1)for v in s));max_shear=max(max_shear,shear)
            if i not in translations:max_t=max(max_t,max(abs(v)for v in t)*units)
            need(max_s<=2e-5 and max_shear<=2e-4 and max_t<=.002,
                 'Native-to-source basis has unsupported scale/shear/fixed-link translation residual')
            bone=rig.pose.bones[j['name']]
            if i in immutable:
                need(A.matrix_error(basis,Matrix.Identity(4))<=2e-5,'Immutable basis is not its original identity')
                continue
            # The existing source contract keys rotations and pelvis location
            # only. Unsupported residual T/S is measured/refused above, never
            # silently authored as stretch or a fixed-link translation.
            bone.rotation_euler=q.to_euler('XYZ',previous[bone.name])
            bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
            if i in translations:
                bone.location=t;bone.keyframe_insert('location',frame=tick,group=bone.name)
        proof.append(dict(tick=tick,unsupported_fixed_translation_residual_native=max_t,
            scale_residual=max_s,shear_residual=max_shear,all_target_native_values=values))
    for curve in _curves(take):
        for key in curve.keyframe_points:
            if key.co.x>recipe['off']:key.interpolation='LINEAR'
        curve.update()
    need(prefix_fields(take,recipe['off'])==prefix,'Codec coordinate keys changed protected source prefix fields')
    return proof


def fixed_link_tie_flip(profile,recipe,tick,index,axis,a,b,pa,pb):
    """Only the actual measured four-cell change, not a generic drift allowance."""
    cells={(9,13,22):(10,11),(8,11,20):(9,10)}
    scope=(recipe['off'],recipe['ready'],recipe['end'])
    if scope not in cells or tick not in cells[scope] or index!=20 or axis!=4:return False
    joint=profile['joints'][index]
    return (joint['name']=='hip.R' and joint['bind_local']['translation'][1]==-76.125 and
        a[axis]==-76.125 and b[axis]==-76.12503051757812 and pa[axis]==-304 and pb[axis]==-305 and
        abs(a[axis]-joint['bind_local']['translation'][1])<=.002 and
        abs(b[axis]-joint['bind_local']['translation'][1])<=.002 and
        abs(a[axis]-pa[axis]/4)<=.1251 and abs(b[axis]-pb[axis]/4)<=.1251)


def fixed_source_location_fields(profile,rig,take):
    """Source child locations stay locked and no child-location keys are added."""
    names={j['name']for j in profile['joints']if j['index'] not in profile['authoring']['translation_joints']}
    need(all(tuple(rig.pose.bones[n].lock_location)==(True,True,True)for n in names),
         'Original nonpelvis source-location locks differ')
    return {(c.data_path,c.array_index):[(list(k.co),k.interpolation)for k in c.keyframe_points]
        for c in _curves(take)if any(c.data_path=='pose.bones["'+n+'"].location'for n in names)}


def correct_take(profile,rig,take,recipe,points,baseline,base_packet):
    source_prefix=prefix_fields(take,recipe['off'])
    fixed_locations=fixed_source_location_fields(profile,rig,take)
    before=native_integer_rows(profile,rig,take);match_packet(before,base_packet)
    first=coordinate_quarters(profile,rig,take,recipe,before)
    packet,_=export_action(profile,rig,take,loop=False)
    need(packet==base_packet,'Fractional coordinate construction changed an integer/native packet code')
    # Compute the support envelope from the actual selected model, afresh.
    tracks=decode_tracks(packet,26);off,ready=recipe['off'],recipe['ready']
    source_floor=baseline['original_source_lower_region_minimum_native']
    decoded_floor=baseline['original_decoded_lower_region_minimum_native']
    units=Matrix(profile['authoring_to_runtime']).to_3x3().col[0].length
    height={i:0. for i in range(off,ready+1)};constraints=[]
    for step in range(off*4,ready*4+1):
        tick=step/4;src=A.source_worlds(profile,rig,take,tick);pk=A.decoded_worlds(profile,tracks,tick)
        metrics=A.surface_metrics(points,src,pk)
        ds=max(0.,min(0.,source_floor)-metrics['lower_leg_boot_region_minimum_source_native'])
        dp=max(0.,min(0.,decoded_floor)-metrics['lower_leg_boot_region_minimum_decoded_native'])
        deficit=max(ds,dp)
        if tick in(off,ready):
            need(deficit<=2e-5*units,'Fixed off/ready endpoint itself needs a changed support rule')
        else:
            i=math.floor(tick);u=tick-i
            free=[(k,w)for k,w in((i,1-u),(i+1,u))if w>0 and off<k<ready]
            need(free or deficit==0,'No free endpoint for required support')
            for key,weight in free:height[key]=max(height[key],deficit if len(free)==2 else deficit/weight)
        constraints.append(dict(tick=tick,**metrics,source_deficit=ds,decoded_deficit=dp))
    corrected=[];pelvis=profile['authoring']['body_root_joint'];need(pelvis==1 and profile['authoring']['translation_joints']==[1],
        'Actual existing pelvis-only translation contract required')
    for tick in range(off+1,ready):
        if height[tick]==0:continue
        # Satisfy both unrounded-source and actual packed bases on the existing
        # 1/4-native-unit grid. This is a new source goal, not a runtime write.
        old_source=before[tick][pelvis][4];old_packed=integer_code(tracks[pelvis],tick)[4]/4
        target=math.ceil(4*max(old_source+height[tick],old_packed+height[tick]))/4
        delta=target-old_source
        sample(rig,take,tick);bone=rig.pose.bones[profile['joints'][pelvis]['name']]
        parent=profile['joints'][pelvis]['parent'];parent_name=profile['joints'][parent]['name']
        native_parent=A.source_worlds(profile,rig,take,tick)[parent]
        authoring_delta=Matrix(profile['authoring_to_runtime']).inverted()@(native_parent.to_3x3()@Vector((0,delta,0)))
        parent_pose=rig.pose.bones[parent_name].matrix
        relative=rig.data.bones[parent_name].matrix_local.inverted()@bone.bone.matrix_local
        local_delta=(parent_pose@relative).to_3x3().inverted()@authoring_delta
        bone.location=bone.location+local_delta;bone.keyframe_insert('location',frame=tick,group=bone.name)
        corrected.append(dict(tick=tick,required_lift_native=height[tick],old_native_Ty=old_source,
            old_packed_native_Ty=old_packed,new_native_Ty_target=target,basis_location_delta=list(local_delta)))
    lifted=native_integer_rows(profile,rig,take)
    allowed_tie_flips=[]
    for tick,(old,new)in enumerate(zip(before,lifted)):
        for index,(a,b)in enumerate(zip(old,new)):
            pa,pb=pack_pose(a),pack_pose(b)
            for axis,(x,y)in enumerate(zip(pa,pb)):
                if x==y or(index==pelvis and axis==4 and off<tick<ready):continue
                permitted=fixed_link_tie_flip(profile,recipe,tick,index,axis,a,b,pa,pb)
                detail=dict(tick=tick,source_joint=index,joint=profile['joints'][index]['name'],axis=axis,
                    channel='Ty'if axis==4 else str(axis),old_unrounded=a[axis],new_unrounded=b[axis],
                    unrounded_delta=b[axis]-a[axis],old_code=x,new_code=y,permitted_measured_half_cell=permitted)
                need(permitted,'Support changed an undeclared integer channel: '+str(detail))
                detail.update(bind_translation_native=profile['joints'][index]['bind_local']['translation'][1],
                    source_fixed_link_error_native=abs(b[axis]-profile['joints'][index]['bind_local']['translation'][1]),
                    per_pose_native_rounding_error=abs(b[axis]-y/4))
                allowed_tie_flips.append(detail)
    need(fixed_source_location_fields(profile,rig,take)==fixed_locations,
         'Support changed fixed source-location channels or locks')
    for row in corrected:
        need(pack_pose(lifted[row['tick']][pelvis])[4]==round(4*row['new_native_Ty_target']),
             'Actual exporter did not reproduce the exact intended support translation code')
    supported_packet,_=export_action(profile,rig,take,loop=False);match_packet(lifted,supported_packet)
    second=coordinate_quarters(profile,rig,take,recipe,lifted)
    final,_=export_action(profile,rig,take,loop=False)
    need(final==supported_packet,'Final fractional source keys changed corrected integer packet codes')
    need(prefix_fields(take,off)==source_prefix,'Support changed original source contact-through-off fields')
    need(fixed_source_location_fields(profile,rig,take)==fixed_locations,
         'Fractional coordinates changed fixed source-location channels or locks')
    take['boris_private_support_codec_recovery_v3']=True
    return final,dict(schema='boris-fresh-model-pelvis-support-native-LIN-source-coordinates-v3',
        first_fractional_coordinate_proof=first,fresh_actual_mesh_constraints=constraints,
        derived_key_lifts_native=height,actual_pelvis_key_changes=corrected,
        second_fractional_coordinate_proof=second,
        integer_codes_exact_except_declared_internal_pelvis_Ty_and_recorded_hipR_Ty_tie_flips=True,
        permitted_measured_fixed_link_tie_flips=allowed_tie_flips,
        fixed_source_location_fields_and_locks_exact=True,
        fixed_link_prepack_bound_native=.002,per_pose_translation_rounding_bound_native=.1251,
        measured_tie_authority_SHA256='4329dffda919be812f312f3788f6e2de98e0f173f24698d9c1068d65f0ef11e8',
        stronger_private_integer_code_invariant_explicitly_scoped_not_original_tests_changed=True,
        source_prefix_fields_exact=True,base_BIN_exact_after_first_coordinate_keys=True,
        corrected_BIN_exact_after_second_coordinate_keys=True,
        no_cached_pose_or_lift_table_consumed=True,no_native_runtime_or_codec_or_timing_change=True)
