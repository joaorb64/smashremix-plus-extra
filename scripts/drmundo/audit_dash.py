"""Bounded actual dash tree/root-copy/body-FK/source/sole/contact audit."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.drmundo.source_contract import snapshot,compare
PACKAGE=ROOT/'extra_characters/DrMundo'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.drmundo.native_recovery import local

def matrix(values):return np.asarray(local(values),float)
def transform(points,m):
    m=np.asarray(m);return np.asarray(points)@m[:3,:3].T+m[:3,3]
def worlds(tracks,tick,profile):
    result=[]
    for j in profile['joints']:
        m=matrix(unpack_pose(tracks[j['index']].sample(tick)));result.append(m if j['parent']is None else result[j['parent']]@m)
    return result
from scripts.drmundo.dash_data import DASH,native_clip
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--reference-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();report=json.loads((folder/'authoring.json').read_text());reference=json.loads((args.reference_dir/'reference.json').read_text());native_reference=reference['native_dash'];FLAGS=native_reference['owned_flags'];ROOT_SHA=native_reference['root_sha256'];source=Path(report['candidate'])
    if (folder/'packed-dash-audit.json').exists():raise FileExistsError('Keep prior audit evidence')
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline229_files'].items()):raise ValueError('Reviewed source/package changed')
    profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes();main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);clouds={}
    for tri in geometry.tris:
        for c in tri.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(p),float)for i,p in clouds.items()}
    if len(geometry.tris)!=5295:raise ValueError('Actual selected5295face body required')
    body=(folder/'body-animation.bin').read_bytes();data=(folder/'animations/DASH_ATTACK.bin').read_bytes();root=(args.reference_dir/'original-transn-script.bin').read_bytes()
    if hashlib.sha256(body).hexdigest()!=report['actions']['DASH_ATTACK']['body_sha256']or hashlib.sha256(data).hexdigest()!=report['actions']['DASH_ATTACK']['sha256']:raise ValueError('Actual new native files differ from saved author receipt')
    if native_clip(body,root,native_reference)!=data or hashlib.sha256(root).hexdigest()!=ROOT_SHA:raise ValueError('Native root copy/layout differs')
    decoded=FT.load(fighter,data,0,FLAGS);order=FT.joint_order(fighter,FLAGS)
    if order!=[1,*range(4,29)]or decoded['names']!=['TransN',*(f'joint_{i:02d}'for i in range(25))]or decoded['note']or decoded['frames']!=41 or decoded['loop']:raise ValueError('Actual native26TransN/body order/format differs')
    if decoded['values']['TransN']!=reference['native_dash']['root_values']:raise ValueError('Root carrier differs from original at actual native samples')
    tracks=decode_tracks(body,26);baseline=worlds(decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26),0,profile);soles={i:float(transform(clouds[i],baseline[i])[:,1].min()*size)for i in (19,24)};baseline_floor=min(float(transform(p,baseline[i])[:,1].min()*size)for i,p in clouds.items())
    bounds={}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    contract=json.loads(scene['drmundo_dash_original_source_contract'])
    if compare(contract,snapshot())or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=report['original_source_contract_sha256']:raise ValueError('All original source Actions/art/shaders/rig/unused IDs must remain exact')
    for name,expected in report['original_pose_markers'].items():
        if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Original source markers changed: '+name)
    # Match every actual source-held weapon subface, excluding only those104
    # from body hurt coverage. The independently retained thrown source has86
    # original faces; neither geometry is substituted or refitted here.
    from collections import Counter
    from mathutils import Vector
    source_mesh=bpy.data.objects['DrMundo_Riot_import'].data
    attribute=source_mesh.attributes['ClassicSourceWeapon']
    to_hand=runtime_world_matrices(profile)[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()
    held=[[tuple(round(v)for v in to_hand@source_mesh.vertices[i].co)for i in face.vertices]for face in source_mesh.polygons if attribute.data[face.index].value]
    if len(held)!=104:raise ValueError('Exact104actual UV-held cleaver source faces required')
    remaining=Counter(tuple(sorted(tuple(p)for p in face))for face in held);body_clouds={}
    for triangle in geometry.tris:
        index=triangle.corners[0][0];points=[tuple(corner[1])for corner in triangle.corners];key=tuple(sorted(points))
        if index==12 and remaining[key]:remaining[key]-=1;continue
        body_clouds.setdefault(index,set()).update(points)
    if any(remaining.values()):raise ValueError('Packed104held cleaver identity differs from saved source')
    body_clouds={i:np.asarray(sorted(points),float)for i,points in body_clouds.items()}
    weapon=np.asarray(held,float).reshape(-1,3)
    for name,i,points,faces in [('cleaver',12,weapon,104),('shoulder',10,clouds[10],sum(1 for tri in geometry.tris if tri.corners[0][0]==10))]:
        center=np.rint((points.min(0)+points.max(0))/2);radius=math.ceil(float(np.linalg.norm(points-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=i,engine_joint=profile['joints'][i]['engine_id'],center_local_native=center.tolist(),radius_native=radius,actual_native_points=len(points),actual_native_faces=faces,same_native_hit_group=0,default_actor_size_baked_once=size)
    contact_clouds={'cleaver':weapon,'shoulder':clouds[10]}
    groups={5:(5,),6:(6,),12:(12,),14:(14,),8:(8,),15:(15,16),9:(9,10),25:(25,),20:(20,),26:(26,28),21:(21,23)};boxes=[];hurt=[]
    for index in range(11):
        joint,placement,grab,*values=struct.unpack_from('>3i6f',main,profile['engine']['attribute_offset']+0x104+index*36)
        boxes.append((joint,np.asarray(values[:3]),np.asarray(values[3:])/2))
    conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);rest=[np.asarray(rig.data.bones[j['name']].matrix_local)for j in profile['joints']];bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rows=[];contacts=[];intent=[];max_vertex=0.;max_support=0.;max_link=0.;min_floor=math.inf;min_body_floor=math.inf;max_pelvis_carry=0.;joins=[]
    try:
        for tick in range(41):
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions['DRMUNDO_DASH_ATTACK'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
            native=worlds(tracks,tick,profile);src=[conversion@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@np.linalg.inv(rest[j['index']])@inverse@bind[j['index']]for j in profile['joints']];rotation_bounds=[];translation_bounds=[];frame_error=0.
            for j in profile['joints']:
                i=j['index'];p=j['parent'];v=unpack_pose(tracks[i].sample(tick))
                if i<25:
                    values=decoded['values'][f'joint_{i:02d}'];actual=tuple(values[k][tick]for k in ('rx','ry','rz','tx','ty','tz','sx','sy','sz'))
                    if max(abs(a-b)for a,b in zip(actual,v))>1e-5:raise ValueError('Native TransN tree shifts an actual body channel: '+str((tick,i)))
                if max(abs(s-1)for s in v[6:])>1e-6:raise ValueError('Dash scales a body joint')
                if i not in profile['authoring']['translation_joints']:max_link=max(max_link,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                a=src[i]if p is None else np.linalg.inv(src[p])@src[i];b=matrix(v);angular=math.acos(float(np.clip((np.trace(a[:3,:3].T@b[:3,:3])-1)/2,-1,1)));delta=a[:3,3]-b[:3,3]
                if angular>.01201 or float(np.abs(delta).max())>.1252:raise ValueError('Actual local source/native packing contract differs')
                rd=float(np.linalg.norm(a[:3,:3]-b[:3,:3],2));td=float(np.linalg.norm(delta));rotation_bounds.append(rd if p is None else rotation_bounds[p]+rd);translation_bounds.append(td if p is None else translation_bounds[p]+rotation_bounds[p]*float(np.linalg.norm(a[:3,3]))+td)
                if i in clouds:
                    error=float(np.linalg.norm(transform(clouds[i],src[i])-transform(clouds[i],native[i]),axis=1).max());limit=translation_bounds[i]+rotation_bounds[i]*float(np.linalg.norm(clouds[i],axis=1).max())+.01
                    if error>limit:raise ValueError('Actual5295face source/native FK exceeds derived existing codec bound')
                    frame_error=max(frame_error,error)
            max_vertex=max(max_vertex,frame_error);floor={i:float(transform(clouds[i],native[i])[:,1].min()*size)-v for i,v in soles.items()};body_floor=min(float(transform(p,native[i])[:,1].min()*size)for i,p in clouds.items())-baseline_floor;min_body_floor=min(min_body_floor,body_floor);max_support=max(max_support,*map(abs,floor.values()));min_floor=min(min_floor,*floor.values());pelvis_carry=abs(float(native[1][2,3]-baseline[1][2,3]));max_pelvis_carry=max(max_pelvis_carry,pelvis_carry)
            if tick in (0,40):joins.append(dict(frame=tick,rotation_error=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(native,baseline)),translation_error=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(native,baseline))))
            for joint,center,half in boxes:
                inverse_body=np.linalg.inv(native[joint-4]);inverse_source=np.linalg.inv(src[joint-4]);outside=source_outside=-math.inf
                for child in groups[joint]:
                    if child-4 in body_clouds:
                        outside=max(outside,float((np.abs(transform(body_clouds[child-4],inverse_body@native[child-4])-center)-half).max()))
                        source_outside=max(source_outside,float((np.abs(transform(body_clouds[child-4],inverse_source@src[child-4])-center)-half).max()))
                hurt.append(dict(frame=tick,engine_joint=joint,maximum_body_outside_native=outside,maximum_source_body_outside_native=source_outside))
            if DASH['on']<=tick<DASH['off']:
                intent.append(dict(frame=tick,cleaver_forward_surface_from_pelvis_native=float(transform(weapon,native[12])[:,2].max()-native[1][2,3]),shoulder_forward_surface_from_pelvis_native=float(transform(clouds[10],native[10])[:,2].max()-native[1][2,3])))
                for name,box in bounds.items():
                    i=box['joint_index']
                    for facing in (-1,1):
                        for factor in (.7,1.,1.3):
                            prefix=matrix((0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor));w=prefix@native[i];center=transform(np.asarray([box['center_local_native']]),w)[0];radius=math.trunc(2*box['radius_native']*factor)/2
                            outside=float((np.linalg.norm(transform(contact_clouds[name],w)-center,axis=1)-radius).max());source_outside=float((np.linalg.norm(transform(contact_clouds[name],prefix@src[i])-center,axis=1)-radius).max())
                            if max(outside,source_outside)>0:raise ValueError('Actual source/native contact cloud escapes finite native volume')
                            contacts.append(dict(frame=tick,contact=name,facing=facing,optional_size=factor,maximum_native_outside=outside,maximum_source_outside=source_outside))
            rows.append(dict(frame=tick,maximum_actual_packed_vertex_source_error_native=frame_error,sole_differences_native=floor,body_floor_difference_native=body_floor,body_pelvis_forward_change_native=pelvis_carry,external_native_root_z=decoded['values']['TransN']['tz'][tick],carrier_applied_to_body_FK=False))
        if max(max(row['maximum_body_outside_native'],row['maximum_source_body_outside_native'])for row in hurt)>0:raise ValueError('Unchanged eleven actual body hurtboxes do not cover dash source/native poses')
        if min(row['cleaver_forward_surface_from_pelvis_native']for row in intent)<120:raise ValueError('Actual cleaver must visibly lead the classic torso')
        if max_support>2 or min_floor< -2 or min_body_floor< -2 or max_link>.1251 or max_pelvis_carry>.25 or max_vertex*size>2:raise ValueError('Dash support/fixed links/body-carrier exclusion/directsource fails')
        if any(j['rotation_error']>.004 or j['translation_error']>.25 for j in joins):raise ValueError('Dash exact stance boundary differs')
        if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline229_files'].items()):raise ValueError('Read-only audit changed source/package')
        result=dict(pass_all=True,actual_native_faces=5295,native_flags=FLAGS,actual_native_tree=order,raw_root_script_exact=True,raw_root_script_sha256=ROOT_SHA,root_keys=native_reference['root_keys'],original_native_root_forward_end=native_reference['root_values']['tz'][-1],
            root_is_native_world_carrier_not_rendered_body_parent=True,body_pelvis_forward_change_native=max_pelvis_carry,maximum_support_sole_error_native=max_support,minimum_sole_change_native=min_floor,minimum_body_floor_difference_native=min_body_floor,maximum_fixed_link_error_native=max_link,
            default_actor_size=size,preserved_source_action_count=report['preserved_source_action_count'],preserved_native_clips=35,held_cleaver_faces=104,original_thrown_cleaver_faces=86,maximum_body_hurtbox_outside_native=max(row['maximum_body_outside_native']for row in hurt),hurtbox_coverage=hurt,directional_intent=intent,maximum_source_native_packed_vertex_error_native=max_vertex,maximum_source_native_packed_vertex_error_at_default_size=max_vertex*size,joins=joins,physical_bounds=bounds,contacts=contacts,frames=rows,candidate_sha256=sha(source),source_saved=False,
            limitation='Raw inherited root curve and tree proven; actual native physics/hidden-node/root integration execution remains a scoped compiled gate, not simulated gameplay.')
    except Exception:
        (folder/'packed-dash-audit-failed.json').write_text(json.dumps(dict(pass_all=False,frames=rows,contacts=contacts,hurtbox_coverage=hurt,directional_intent=intent),indent=2)+'\n');raise
    (folder/'packed-dash-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ('frames','contacts','hurtbox_coverage','directional_intent')}))


if __name__=='__main__':main()
