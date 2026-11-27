"""Actual free-left palm search, right-cleaver preservation and unchanged classic hurt/floor proof."""
from collections import Counter
import math
import numpy as np
from scripts.drmundo.native_recovery import worlds,local,multiply,transform
from scripts.drmundo.grab_data import GRABS as ATTACKS,PALM_LOCAL_NATIVE


def geometry(profile,main,animations,recovery_proof,evidence):
    triangles={int(i):ts for i,ts in recovery_proof['actual_packed_triangles'].items()}
    if sum(len(ts)for ts in triangles.values())!=5295:raise ValueError('Actual classic A geometry inventory differs')
    clouds={i:np.asarray([p for tri in ts for p,c in tri],dtype=float)for i,ts in triangles.items()if ts}
    expected=Counter(tuple(sorted(tuple(p)for p in t))for t in recovery_proof['source_weapon_triangles']);body={}
    for i,ts in triangles.items():
        points=set()
        for tri in ts:
            key=tuple(sorted(tuple(p)for p,c in tri))
            if i==12 and expected[key]:expected[key]-=1;continue
            points.update(p for p,c in tri)
        body[i]=np.asarray(sorted(points),dtype=float).reshape(-1,3)
    if any(expected.values())or len(recovery_proof['source_weapon_triangles'])!=104 or recovery_proof['geometry']['original_source_weapon_faces']!=86:raise ValueError('A body hurt coverage must exclude exact104 held/86original weapon identity')
    size=recovery_proof['geometry']['default_actor_size'];result=dict(default_actor_size=size,actual_native_faces=5295,held_uv_weapon_faces=104,original_thrown_weapon_faces=86)
    for name,i in [('fist_left',6),('cleaver',12)]:
        points=clouds[i];center=tuple(round((points[:,axis].min()+points[:,axis].max())/2)for axis in range(3));radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max()))+3
        result[name]=dict(center=center,radius=math.ceil(radius*size),unscaled_radius=radius,engine_joint=profile['joints'][i]['engine_id'],actual_native_faces=len(triangles[i]))
    contacts=[];floor=[];hurt=[];intent=[];evidence.update(geometry=result,contacts=contacts,floor=floor,hurtbox_coverage=hurt,intent=intent)
    def posed(p,m):m=np.asarray(m);return p@m[:3,:3].T+m[:3,3]
    baseline=worlds(profile,animations['IDLE'],0);base_floor=min(posed(p,baseline[i])[:,1].min()for i,p in clouds.items());soles={i:posed(clouds[i],baseline[i])[:,1].min()for i in (19,24)}
    # Same exact measured eleven-box calibration used by the recovery audit.
    import struct
    attrs=profile['engine']['attribute_offset'];groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)}
    boxes=[]
    for index in range(11):
        j,placement,grab,*v=struct.unpack_from('>3i6f',main,attrs+0x104+index*36);boxes.append((j,np.array(v[:3]),np.array(v[3:])/2))
    for slot,row in ATTACKS.items():
        joint=6;box=result['fist_left']
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick)
            floor.append(dict(slot=slot,tick=tick,body_floor_delta_native=(min(posed(p,matrices[i])[:,1].min()for i,p in clouds.items())-base_floor)*size,
                maximum_sole_delta_native=max(abs(posed(clouds[i],matrices[i])[:,1].min()-v)*size for i,v in soles.items())))
            for j,center,half in boxes:
                inverse=np.linalg.inv(np.asarray(matrices[j-4]));outside=-math.inf
                for child in groups[j]:
                    points=body[child-4]
                    if len(points):outside=max(outside,float((np.abs(posed(points,inverse@np.asarray(matrices[child-4]))-center)-half).max()))
                hurt.append(dict(slot=slot,tick=tick,engine_joint=j,maximum_body_outside_native=outside))
            if 'on'in row and row['on']<=tick<row['off']:
                center=transform(matrices[joint],box['center']);pelvis=transform(matrices[1],(0,0,0))
                intent.append(dict(slot=slot,tick=tick,center_height_native=center[1],forward_from_pelvis_native=center[2]-pelvis[2],cleaver_top_native=float(posed(clouds[12],matrices[12])[:,1].max()),head_origin_native=transform(matrices[8],(0,0,0))[1]))
                for facing in (-1,1):
                    for factor in (.7,1.,1.3):
                        matrix=multiply(local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]),matrices[joint]);center=transform(matrix,box['center']);radius=math.trunc(2*box['radius']*factor)/2
                        contacts.append(dict(slot=slot,tick=tick,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(clouds[joint],matrix)-np.asarray(center),axis=1)-radius).max())))
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),maximum_body_hurtbox_outside_native=max(r['maximum_body_outside_native']for r in hurt),
        maximum_sole_height_delta_native=max(r['maximum_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),
        minimum_search_palm_forward_native=min(r['forward_from_pelvis_native']for r in intent),native_grip_local=list(PALM_LOCAL_NATIVE),actual_grabbing_engine_joint=10)
    if tuple(result['fist_left']['center'])!=PALM_LOCAL_NATIVE or result['fist_left']['engine_joint']!=10 or result['fist_left']['actual_native_faces']!=261:raise ValueError('Actual freeLEFT palm contract differs')
    if result['maximum_contact_outside_native']>0 or result['maximum_body_hurtbox_outside_native']>0:raise ValueError('Actual palm search or unchanged11box body coverage fails')
    if result['maximum_sole_height_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual grab support/floor fails unchanged2native bound')
    if result['minimum_search_palm_forward_native']<100:raise ValueError('Actual freeleft palm must lead the classic body')
    return result


def source_parity(profile,rig,animations,clips,recovery_proof,evidence):
    """Direct saved Blender FK of every actual packed joint cloud vs BIN FK."""
    import bpy
    from mathutils import Matrix
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();rest=runtime_world_matrices(profile);records=[]
    clouds={int(i):np.asarray(sorted({p for tri in ts for p,c in tri}),float)for i,ts in recovery_proof['actual_packed_triangles'].items()if ts}
    size=recovery_proof['geometry']['default_actor_size'];scene=bpy.context.scene
    for slot,row in ATTACKS.items():
        for tick in range(row['duration']+1):
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions['DRMUNDO_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
            source_time=tick+clips[slot]['report']['source_start'];whole=math.floor(source_time);scene.frame_set(whole,subframe=source_time-whole)
            bpy.context.view_layer.update();encoded=worlds(profile,animations[slot],tick)
            for i,points in clouds.items():
                bone=rig.pose.bones[profile['joints'][i]['name']];matrix=conversion@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@conversion.inverted()@rest[i]
                a=np.asarray(matrix);b=np.asarray(encoded[i]);source=points@a[:3,:3].T+a[:3,3];native=points@b[:3,:3].T+b[:3,3]
                records.append(dict(slot=slot,tick=tick,joint=i,maximum_actual_packed_vertex_delta_native=float(np.linalg.norm(source-native,axis=1).max())*size,actual_points=len(points)))
    evidence['direct_source_native_parity']=records;maximum=max(r['maximum_actual_packed_vertex_delta_native']for r in records);evidence['geometry']['maximum_direct_source_native_vertex_delta_native']=maximum
    if maximum>2:raise ValueError('Saved classic grab source FK differs from actual decoded packed clouds')
    return maximum
