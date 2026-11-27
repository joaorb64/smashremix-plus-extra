"""Actual classic cleaver/shoulder contacts; native TransN remains external."""
from collections import Counter
import math
import struct
import numpy as np
from scripts.drmundo.native_recovery import worlds,local,multiply,transform
from scripts.drmundo.dash_data import DASH,native_clip,split_body,executable_root_bytes


def geometry(profile,main,baseline,body,native,author,recovery_proof,evidence):
    reference=author['native_reference'];root=bytes.fromhex(author['original_root_script_hex'])
    if native_clip(body,root,reference)!=native:raise ValueError('Dash original root/body correspondence differs')
    split_body(native,body,reference)
    by_joint={int(i):faces for i,faces in recovery_proof['actual_packed_triangles'].items()}
    if sum(map(len,by_joint.values()))!=5295:raise ValueError('Exact classic5295face body required')
    clouds={i:np.asarray(sorted({p for triangle in faces for p,color in triangle}),float)for i,faces in by_joint.items()if faces}
    held=recovery_proof['source_weapon_triangles'];remaining=Counter(tuple(sorted(tuple(p)for p in triangle))for triangle in held);body_clouds={}
    for i,faces in by_joint.items():
        points=set()
        for triangle in faces:
            key=tuple(sorted(tuple(p)for p,color in triangle))
            if i==12 and remaining[key]:remaining[key]-=1;continue
            points.update(p for p,color in triangle)
        if points:body_clouds[i]=np.asarray(sorted(points),float)
    if any(remaining.values())or len(held)!=104 or recovery_proof['geometry']['original_source_weapon_faces']!=86:raise ValueError('Actual104held/86original thrown cleaver identity differs')
    weapon=np.asarray(held,float).reshape(-1,3);contact_clouds={'cleaver':weapon,'shoulder':clouds[10]}
    size=recovery_proof['geometry']['default_actor_size'];bounds={}
    for name,i,faces in (('cleaver',12,104),('shoulder',10,len(by_joint[10]))):
        points=contact_clouds[name];center=np.rint((points.min(0)+points.max(0))/2)
        radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=i,engine_joint=profile['joints'][i]['engine_id'],center_local_native=center.tolist(),radius_native=radius,
            actual_native_faces=faces,actual_native_points=len(points),same_native_hit_group=0,default_actor_size_baked_once=size)
    def posed(points,matrix):
        m=np.asarray(matrix);return points@m[:3,:3].T+m[:3,3]
    base=worlds(profile,baseline,0);base_floor=min(float(posed(p,base[i])[:,1].min())for i,p in clouds.items())
    soles={i:float(posed(clouds[i],base[i])[:,1].min())for i in (19,24)}
    groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)};boxes=[]
    for index in range(11):
        joint,placement,grab,*values=struct.unpack_from('>3i6f',main,profile['engine']['attribute_offset']+0x104+index*36)
        boxes.append((joint,np.asarray(values[:3]),np.asarray(values[3:])/2))
    floor=[];hurt=[];contacts=[];joins=[];intent=[]
    result=dict(default_actor_size=size,actual_native_faces=5295,held_uv_weapon_faces=104,original_thrown_weapon_faces=86,
        physical_bounds=bounds,saved_source_held_weapon_triangles_native=held,root_span_exact=True,root_span_bytes=len(root),executable_root_bytes=executable_root_bytes(root),
        native_flags=reference['owned_flags'],actual_native_tree=reference['joint_order'],root_is_native_world_carrier_not_rendered_body_parent=True)
    evidence.update(geometry=result,floor=floor,hurtbox_coverage=hurt,contacts=contacts,joins=joins,directional_intent=intent)
    for tick in range(DASH['duration']+1):
        matrices=worlds(profile,body,tick)
        floor.append(dict(frame=tick,maximum_support_sole_delta_native=max(abs(float(posed(clouds[i],matrices[i])[:,1].min())-v)*size for i,v in soles.items()),
            body_floor_delta_native=(min(float(posed(p,matrices[i])[:,1].min())for i,p in clouds.items())-base_floor)*size,
            body_pelvis_forward_change_native=abs(float(matrices[1][2][3]-base[1][2][3]))))
        for joint,center,half in boxes:
            inverse=np.linalg.inv(np.asarray(matrices[joint-4]));outside=-math.inf
            for child in groups[joint]:
                if child-4 in body_clouds:outside=max(outside,float((np.abs(posed(body_clouds[child-4],inverse@np.asarray(matrices[child-4]))-center)-half).max()))
            hurt.append(dict(frame=tick,engine_joint=joint,maximum_body_outside_native=outside))
        if tick in (0,DASH['duration']):joins.append(dict(frame=tick,
            rotation_error=max(float(np.abs(np.asarray(a)[:3,:3]-np.asarray(b)[:3,:3]).max())for a,b in zip(matrices,base)),
            translation_error=max(float(np.abs(np.asarray(a)[:3,3]-np.asarray(b)[:3,3]).max())for a,b in zip(matrices,base))))
        if DASH['on']<=tick<DASH['off']:
            intent.append(dict(frame=tick,cleaver_forward_surface_from_pelvis_native=float(posed(weapon,matrices[12])[:,2].max()-matrices[1][2][3])))
            for name,box in bounds.items():
                index=box['joint_index']
                for facing in (-1,1):
                    for factor in (.5,1.,2.):
                        matrix=multiply(local((0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor)),matrices[index]);center=np.asarray(transform(matrix,box['center_local_native']))
                        radius=math.trunc(2*box['radius_native']*factor)/2
                        contacts.append(dict(frame=tick,contact=name,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(contact_clouds[name],matrix)-center,axis=1)-radius).max())))
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),
        maximum_body_hurtbox_outside_native=max(r['maximum_body_outside_native']for r in hurt),
        maximum_support_sole_delta_native=max(r['maximum_support_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),
        maximum_body_pelvis_forward_change_native=max(r['body_pelvis_forward_change_native']for r in floor),
        maximum_rest_join_rotation=max(r['rotation_error']for r in joins),maximum_rest_join_translation=max(r['translation_error']for r in joins),
        minimum_cleaver_forward_reach_native=min(r['cleaver_forward_surface_from_pelvis_native']for r in intent))
    if result['maximum_contact_outside_native']>0 or result['maximum_body_hurtbox_outside_native']>0:raise ValueError('Actual dash contact/hurt coverage fails')
    if result['maximum_support_sole_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual dash support/floor fails unchanged2native')
    if result['maximum_body_pelvis_forward_change_native']>.25 or result['maximum_rest_join_rotation']>.004 or result['maximum_rest_join_translation']>.25:raise ValueError('Dash body baked carry or lost exact stance join')
    if result['minimum_cleaver_forward_reach_native']<120:raise ValueError('Actual cleaver must lead classic torso')
    return result


def source_parity(profile,rig,body,clip,recovery_proof,evidence):
    """Direct saved-source vs decoded native body, all visible source clouds."""
    import bpy
    from mathutils import Matrix
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();rest=runtime_world_matrices(profile);rows=[];scene=bpy.context.scene
    clouds={int(i):np.asarray(sorted({p for triangle in faces for p,color in triangle}),float)for i,faces in recovery_proof['actual_packed_triangles'].items()if faces}
    size=recovery_proof['geometry']['default_actor_size']
    for tick in range(DASH['duration']+1):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions['DRMUNDO_DASH_ATTACK'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        source_time=tick+clip['report']['source_start'];whole=math.floor(source_time);scene.frame_set(whole,subframe=source_time-whole);bpy.context.view_layer.update();native=worlds(profile,body,tick)
        for i,points in clouds.items():
            bone=rig.pose.bones[profile['joints'][i]['name']];matrix=conversion@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@conversion.inverted()@rest[i]
            a=np.asarray(matrix);b=np.asarray(native[i]);rows.append(dict(frame=tick,joint=i,maximum_actual_packed_vertex_delta_native=float(np.linalg.norm(points@a[:3,:3].T+a[:3,3]-(points@b[:3,:3].T+b[:3,3]),axis=1).max())*size))
    evidence['direct_source_native_parity']=rows;maximum=max(row['maximum_actual_packed_vertex_delta_native']for row in rows);evidence['geometry']['maximum_direct_source_native_vertex_delta_native']=maximum
    if maximum>2:raise ValueError('Saved classic dash FK differs from actual native body cloud')
    return maximum
