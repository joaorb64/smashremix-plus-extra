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

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),str(ROOT/'.venv/Lib/site-packages')]
import model_files as MF
import figatree as FT
from scripts.subzero.source_contract import snapshot,compare
PACKAGE=ROOT/'extra_characters/SubZero'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.subzero.native_specials import local

def matrix(values):return np.asarray(local(values),float)
def transform(points,m):
    m=np.asarray(m);return np.asarray(points)@m[:3,:3].T+m[:3,3]
def worlds(tracks,tick,profile):
    result=[]
    for j in profile['joints']:
        m=matrix(unpack_pose(tracks[j['index']].sample(tick)));result.append(m if j['parent']is None else result[j['parent']]@m)
    return result
from scripts.subzero.dash_data import DASH,native_clip
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--reference-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();report=json.loads((folder/'authoring.json').read_text());reference=json.loads((args.reference_dir/'reference.json').read_text());native_reference=reference['native_dash'];FLAGS=native_reference['owned_flags'];ROOT_SHA=native_reference['root_sha256'];source=Path(report['candidate'])
    if (folder/'packed-dash-audit.json').exists():raise FileExistsError('Keep prior audit evidence')
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline62_files'].items()):raise ValueError('Reviewed source/package changed')
    profile=json.loads((PACKAGE/'profile.json').read_text());model=(PACKAGE/'character.bin').read_bytes();main=(PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']]);clouds={}
    for tri in geometry.tris:
        for c in tri.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(p),float)for i,p in clouds.items()}
    if len(geometry.tris)!=741:raise ValueError('Actual selected741face body required')
    body=(folder/'body-animation.bin').read_bytes();data=(folder/'animations/DASH_ATTACK.bin').read_bytes();root=(args.reference_dir/'original-transn-script.bin').read_bytes()
    if hashlib.sha256(body).hexdigest()!=report['actions']['DASH_ATTACK']['body_sha256']or hashlib.sha256(data).hexdigest()!=report['actions']['DASH_ATTACK']['sha256']:raise ValueError('Actual new native files differ from saved author receipt')
    if native_clip(body,root,native_reference)!=data or hashlib.sha256(root).hexdigest()!=ROOT_SHA:raise ValueError('Native root copy/layout differs')
    decoded=FT.load(fighter,data,0,FLAGS);order=FT.joint_order(fighter,FLAGS)
    if order!=[1,*range(4,29)]or decoded['names']!=['TransN',*(f'joint_{i:02d}'for i in range(25))]or decoded['note']or decoded['frames']!=41 or decoded['loop']:raise ValueError('Actual native26TransN/body order/format differs')
    if decoded['values']['TransN']!=reference['native_dash']['root_values']:raise ValueError('Root carrier differs from original at actual native samples')
    tracks=decode_tracks(body,26);baseline=worlds(decode_tracks((PACKAGE/'animations/ICE_SHOT_GROUND.bin').read_bytes(),26),0,profile);soles={i:float(transform(clouds[i],baseline[i])[:,1].min()*size)for i in (19,24)};baseline_floor=min(float(transform(p,baseline[i])[:,1].min()*size)for i,p in clouds.items())
    bounds={}
    for name,i in [('upper_arm.R',10),('forearm.R',11)]:
        p=clouds[i];center=np.rint((p.min(0)+p.max(0))/2);radius=math.ceil(float(np.linalg.norm(p-center,axis=1).max())*size)+4
        bounds[name]=dict(joint_index=i,engine_joint=i+4,center_local_native=center.tolist(),radius_native=radius,actual_native_points=len(p),same_native_hit_group=0)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    contract=json.loads(scene['subzero_dash_original_source_contract'])
    if compare(contract,snapshot())or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=report['original_source_contract_sha256']:raise ValueError('All original source Actions/art/shaders/rig/unused IDs must remain exact')
    for name,expected in report['original_pose_markers'].items():
        if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Original source markers changed: '+name)
    conversion=np.eye(4);conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion);rest=[np.asarray(rig.data.bones[j['name']].matrix_local)for j in profile['joints']];bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rows=[];contacts=[];max_vertex=0.;max_support=0.;max_link=0.;min_floor=math.inf;min_body_floor=math.inf;max_pelvis_carry=0.;joins=[]
    try:
        for tick in range(41):
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            bpy.context.view_layer.update();action=bpy.data.actions['SUBZERO_DASH_ATTACK'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
            native=worlds(tracks,tick,profile);src=[conversion@np.asarray(rig.pose.bones[j['name']].matrix)@np.linalg.inv(rest[j['index']])@inverse@bind[j['index']]for j in profile['joints']];rotation_bounds=[];translation_bounds=[];frame_error=0.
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
                    if error>limit:raise ValueError('Actual741face source/native FK exceeds derived existing codec bound')
                    frame_error=max(frame_error,error)
            max_vertex=max(max_vertex,frame_error);floor={i:float(transform(clouds[i],native[i])[:,1].min()*size)-v for i,v in soles.items()};body_floor=min(float(transform(p,native[i])[:,1].min()*size)for i,p in clouds.items())-baseline_floor;min_body_floor=min(min_body_floor,body_floor);max_support=max(max_support,*map(abs,floor.values()));min_floor=min(min_floor,*floor.values());pelvis_carry=abs(float(native[1][2,3]-baseline[1][2,3]));max_pelvis_carry=max(max_pelvis_carry,pelvis_carry)
            if tick in (0,40):joins.append(dict(frame=tick,rotation_error=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(native,baseline)),translation_error=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(native,baseline))))
            if DASH['on']<=tick<DASH['off']:
                for name,box in bounds.items():
                    i=box['joint_index']
                    for facing in (-1,1):
                        for factor in (.7,1.,1.3):
                            prefix=matrix((0,facing*math.pi/2,0,0,0,0,size*factor,size*factor,size*factor));w=prefix@native[i];center=transform(np.asarray([box['center_local_native']]),w)[0];radius=math.trunc(2*box['radius_native']*factor)/2
                            outside=float((np.linalg.norm(transform(clouds[i],w)-center,axis=1)-radius).max());source_outside=float((np.linalg.norm(transform(clouds[i],prefix@src[i])-center,axis=1)-radius).max())
                            if max(outside,source_outside)>0:raise ValueError('Actual source/native contact cloud escapes finite native volume')
                            contacts.append(dict(frame=tick,contact=name,facing=facing,optional_size=factor,maximum_native_outside=outside,maximum_source_outside=source_outside))
            rows.append(dict(frame=tick,maximum_actual_packed_vertex_source_error_native=frame_error,sole_differences_native=floor,body_floor_difference_native=body_floor,body_pelvis_forward_change_native=pelvis_carry,external_native_root_z=decoded['values']['TransN']['tz'][tick],carrier_applied_to_body_FK=False))
        if max_support>2 or min_floor< -2 or min_body_floor< -2 or max_link>.1251 or max_pelvis_carry>.25 or max_vertex*size>2:raise ValueError('Dash support/fixed links/body-carrier exclusion/directsource fails')
        if any(j['rotation_error']>.004 or j['translation_error']>.25 for j in joins):raise ValueError('Dash exact stance boundary differs')
        if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['baseline62_files'].items()):raise ValueError('Read-only audit changed source/package')
        result=dict(pass_all=True,actual_native_faces=741,native_flags=FLAGS,actual_native_tree=order,raw_root_script_exact=True,raw_root_script_sha256=ROOT_SHA,root_keys=native_reference['root_keys'],original_native_root_forward_end=native_reference['root_values']['tz'][-1],
            root_is_native_world_carrier_not_rendered_body_parent=True,body_pelvis_forward_change_native=max_pelvis_carry,maximum_support_sole_error_native=max_support,minimum_sole_change_native=min_floor,minimum_body_floor_difference_native=min_body_floor,maximum_fixed_link_error_native=max_link,
            default_actor_size=size,preserved_source_action_count=report['preserved_source_action_count'],preserved_native_clips=35,maximum_source_native_packed_vertex_error_native=max_vertex,maximum_source_native_packed_vertex_error_at_default_size=max_vertex*size,joins=joins,physical_bounds=bounds,contacts=contacts,frames=rows,candidate_sha256=sha(source),source_saved=False,
            limitation='Raw inherited root curve and tree proven; actual native physics/hidden-node/root integration execution remains a scoped compiled gate, not simulated gameplay.')
    except Exception:
        (folder/'packed-dash-audit-failed.json').write_text(json.dumps(dict(pass_all=False,frames=rows,contacts=contacts),indent=2)+'\n');raise
    (folder/'packed-dash-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ('frames','contacts')}))


if __name__=='__main__':main()
