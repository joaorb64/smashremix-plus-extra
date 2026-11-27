"""Independent actual MK4 fist/boot contacts and grounded A pose bounds."""
import math
import struct
import numpy as np
from scripts.blitz_humanoid.profile import chain,target
from scripts.subzero.native_specials import triangles,worlds,local,multiply,transform
from scripts.subzero.attack_data import ATTACKS


def geometry(profile,main,model,animations,evidence):
    fields=set(chain(model,profile['donor']['character']['table_head']));by_joint={}
    for j in profile['joints']:
        field=profile['descriptor']['high_offset']+j['index']*profile['descriptor']['stride_bytes']+4
        if field in fields:by_joint[j['index']]=triangles(model,target(model,field),profile['donor']['character']['table_head'])
        elif struct.unpack_from('>I',model,field)[0]:raise ValueError('Unrelocated actual A display')
    if sum(len(ts)for ts in by_joint.values())!=741:raise ValueError('Actual selected741face body changed')
    size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0];clouds={i:np.asarray(sorted({p for tri in ts for p,c in tri}),float)for i,ts in by_joint.items()if ts}
    result=dict(default_actor_size=size,actual_native_faces=741,source_game_motion_supplied=False);contacts=[];floor=[];intent=[];evidence.update(geometry=result,contacts=contacts,floor=floor,intent=intent,actual_packed_triangles=by_joint)
    for name in ('hand.L','hand.R','foot.R'):
        index=next(j['index']for j in profile['joints']if j['name']==name);points=clouds[index];center=tuple(round((points[:,axis].min()+points[:,axis].max())/2)for axis in range(3));radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max()))+3
        result[name]=dict(engine_joint=profile['joints'][index]['engine_id'],center=center,radius=math.ceil(radius*size),unscaled_radius=radius,actual_native_faces=len(by_joint[index]))
    def posed(points,matrix):m=np.asarray(matrix);return points@m[:3,:3].T+m[:3,3]
    base=worlds(profile,animations['ICE_SHOT_GROUND'],0);base_floor=min(posed(p,base[i])[:,1].min()for i,p in clouds.items());soles={i:posed(clouds[i],base[i])[:,1].min()for i in (19,24)}
    for slot,row in ATTACKS.items():
        index=next(j['index']for j in profile['joints']if j['name']==row['limb']);box=result[row['limb']]
        for tick in range(row['duration']+1):
            matrices=worlds(profile,animations[slot],tick);support=(19,)if row['limb']=='foot.R'and tick not in (0,row['duration'])else(19,24)
            floor.append(dict(slot=slot,tick=tick,support_engine_joints=[i+4 for i in support],maximum_support_sole_delta_native=max(abs(posed(clouds[i],matrices[i])[:,1].min()-soles[i])*size for i in support),
                body_floor_delta_native=(min(posed(p,matrices[i])[:,1].min()for i,p in clouds.items())-base_floor)*size))
            if row['on']<=tick<row['off']:
                center=transform(matrices[index],box['center']);pelvis=transform(matrices[1],(0,0,0));intent.append(dict(slot=slot,tick=tick,contact_center_native=center,forward_from_pelvis_native=center[2]-pelvis[2],head_origin_height_native=transform(matrices[8],(0,0,0))[1],contact_top_native=float(posed(clouds[index],matrices[index])[:,1].max())))
                for facing in (-1,1):
                    for factor in (.7,1.,1.3):
                        matrix=multiply(local([0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor]),matrices[index]);center=transform(matrix,box['center']);radius=math.trunc(2*box['radius']*factor)/2
                        contacts.append(dict(slot=slot,tick=tick,facing=facing,optional_size=factor,maximum_vertex_outside_native=float((np.linalg.norm(posed(clouds[index],matrix)-np.asarray(center),axis=1)-radius).max())))
    mean=lambda slot:sum(r['contact_center_native'][1]for r in intent if r['slot']==slot)/sum(r['slot']==slot for r in intent)
    result.update(maximum_contact_outside_native=max(r['maximum_vertex_outside_native']for r in contacts),maximum_support_sole_delta_native=max(r['maximum_support_sole_delta_native']for r in floor),minimum_body_floor_delta_native=min(r['body_floor_delta_native']for r in floor),
        forward_tilt_mean_heights={s:mean(s)for s in ('FTILT_HIGH','FTILT','FTILT_LOW')},sweep_mean_height=mean('DTILT'),uppercut_above_head_native=min(r['contact_top_native']-r['head_origin_height_native']for r in intent if r['slot']=='UTILT'),minimum_contact_forward_native=min(r['forward_from_pelvis_native']for r in intent))
    if result['maximum_contact_outside_native']>0:raise ValueError('Actual MK4 contact escapes native A sphere')
    if result['maximum_support_sole_delta_native']>2 or result['minimum_body_floor_delta_native']< -2:raise ValueError('Actual MK4 A support/floor bound fails')
    h=result['forward_tilt_mean_heights']
    if h['FTILT_HIGH']-h['FTILT']<70 or h['FTILT']-h['FTILT_LOW']<70 or h['FTILT_LOW']-mean('DTILT')<100:raise ValueError('Actual packed kick/sweep heights do not distinguish intent')
    if result['uppercut_above_head_native']<30 or result['minimum_contact_forward_native']<100:raise ValueError('Actual packed punch/kick/uppercut pose intent fails')
    return result


def source_parity(profile,rig,animations,clips,evidence,rows=None):
    """Blender FK of all actual packed points, independently of clip decoding."""
    import bpy
    from mathutils import Matrix
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    selected=ATTACKS if rows is None else rows
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();rest=runtime_world_matrices(profile);records=[]
    clouds={int(i):np.asarray(sorted({p for tri in ts for p,c in tri}),float)for i,ts in evidence['actual_packed_triangles'].items()if ts}
    size=evidence['geometry']['default_actor_size'];scene=bpy.context.scene
    for slot,row in selected.items():
        for tick in range(row['duration']+1):
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions['SUBZERO_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
            source_time=tick+clips[slot]['report']['source_start'];whole=math.floor(source_time);scene.frame_set(whole,subframe=source_time-whole)
            bpy.context.view_layer.update();encoded=worlds(profile,animations[slot],tick)
            for i,points in clouds.items():
                bone=rig.pose.bones[profile['joints'][i]['name']];matrix=conversion@rig.matrix_world@bone.matrix@bone.bone.matrix_local.inverted()@conversion.inverted()@rest[i]
                source=np.asarray(matrix);native=np.asarray(encoded[i]);a=points@source[:3,:3].T+source[:3,3];b=points@native[:3,:3].T+native[:3,3]
                records.append(dict(slot=slot,tick=tick,joint=i,maximum_actual_packed_vertex_delta_native=float(np.linalg.norm(a-b,axis=1).max())*size,actual_points=len(points)))
    evidence['direct_source_native_parity']=records;maximum=max(r['maximum_actual_packed_vertex_delta_native']for r in records);evidence['geometry']['maximum_direct_source_native_vertex_delta_native']=maximum
    if maximum>2:raise ValueError('Saved source FK differs from actual packed decoded A poses')
    return maximum
