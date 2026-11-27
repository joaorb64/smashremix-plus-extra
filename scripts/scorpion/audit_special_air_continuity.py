"""Direct741-face saved-source/ordinary-native correspondence and neutral joins."""
import argparse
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
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.special_air_data import SPECIAL_AIR
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.scorpion.native_pose import NativeGeometry
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing shared lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--receipt-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.receipt_dir.exists():raise FileExistsError('Preserve earlier geometry evidence')
    args.receipt_dir.mkdir(parents=True);folder=args.study_dir;report=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items())or sha(report['native_preflight_path'])!=report['native_preflight_sha256']:raise ValueError('Frozen candidate/current161/native preflight differs')
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in{**report['preserved_actions'],**report['new_action_fingerprints']}.items()):raise ValueError('Original52/new2 source Action changed')
    A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']};mapping={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups};rows={}
        for i in sorted({i for p in obj.data.polygons for i in p.vertices}):
            v=obj.data.vertices[i];weights=[(groups[g.group],g.weight)for g in v.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Exact original rigid source ownership required')
            j=owners[weights[0][0]];q=(np.linalg.inv(bind[j])@A@np.asarray(obj.matrix_world)@np.asarray((*v.co,1.)))[:3];rows[i]=(j,q,np.rint(q))
        mapping[obj.name]=rows
    def pose(name,tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();w=[A@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ai@bind[j['index']]for j in profile['joints']];graph=bpy.context.evaluated_depsgraph_get();points={}
        for name,rows in mapping.items():
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();ow=np.asarray(evaluated.matrix_world)
            for i in rows:points[name,i]=(A@ow@np.asarray((*mesh.vertices[i].co,1.)))[:3]
            evaluated.to_mesh_clear()
        return w,points
    def packed_points(w):return{(name,i):transform(q[None,:],w[j])[0]for name,rows in mapping.items()for i,(j,exact,q)in rows.items()}
    def delta(a,b):return max(float(np.linalg.norm(v-b[k]))for k,v in a.items())
    anchor_world,anchor_source=pose(bindings['NAIR']['action'],0);anchor_native=packed_points(worlds(decode_tracks((PACKAGE/'animations/FALL.bin').read_bytes(),26),0,profile));anchor_codec=delta(anchor_source,anchor_native)
    samples=[];clips={};joins=[];anchors=[];saved={};maximum=rigid_max=fixed=0.;active=None
    try:
        for slot,row in SPECIAL_AIR.items():
            active=dict(slot=slot,phase='layout');binary=(folder/'animations'/f'{slot}.bin').read_bytes();exported,entry=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if exported!=binary or sha(folder/'animations'/f'{slot}.bin')!=report['animation_reports'][slot]['sha256']:raise ValueError('Saved new source/native export differs')
            tracks=decode_tracks(binary,26);decoded=FT.load(fighter,binary,0,1)
            if FT.joint_order(fighter,1)!=list(range(4,29))or decoded['entries']!=26 or decoded['frames']!=row['duration']+1 or decoded['loop']or decoded['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual ordinary25 tree/unused29/finite clock differs')
            clips[slot]=dict(sha256=sha(folder/'animations'/f'{slot}.bin'),bytes=len(binary),actual_native_tree=list(range(4,29)),unused_source_dummy_engine_joint=29,source_pointer_count=26,flags=1,native_frames=decoded['frames'])
            for tick in range(row['duration']+1):
                active=dict(slot=slot,frame=tick,phase='direct-source-native');sw,points=pose(row['action'],tick);nw=worlds(tracks,tick,profile);np_points=packed_points(nw);rb=[];tb=[];error_max=rigid_error_max=0.
                for j in profile['joints']:
                    i=j['index'];parent=j['parent'];v=unpack_pose(tracks[i].sample(tick));local=sw[i]if parent is None else np.linalg.inv(sw[parent])@sw[i];packed=matrix(v);dt=local[:3,3]-packed[:3,3];angle=math.acos(float(np.clip((np.trace(local[:3,:3].T@packed[:3,:3])-1)/2,-1,1)))
                    if angle>.01201 or np.abs(dt).max()>.1252 or max(abs(s-1)for s in v[6:])>1e-6:raise ValueError('Existing local codec/unit-scale bound differs: '+str((slot,tick,i,angle,dt.tolist())))
                    if i<25 and max(abs(a-b)for a,b in zip(v,(decoded['values'][f'joint_{i:02d}'][k][tick]for k in CHANNELS)))>1e-5:raise ValueError('Actual native body descriptor shifted')
                    r=float(np.linalg.norm(local[:3,:3]-packed[:3,:3],2));t=float(np.linalg.norm(dt));rb.append(r if parent is None else rb[parent]+r);tb.append(t if parent is None else tb[parent]+rb[parent]*float(np.linalg.norm(local[:3,3]))+t)
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                for name,rows in mapping.items():
                    for i,(j,exact,q)in rows.items():
                        point=points[name,i];rigid=transform(exact[None,:],sw[j])[0];error=float(np.linalg.norm(point-np_points[name,i]));rigid_error=float(np.linalg.norm(point-rigid));limit=tb[j]+rb[j]*float(np.linalg.norm(q))+float(np.linalg.norm(exact-q))+.01
                        if rigid_error>.003 or error>limit:raise ValueError('Actual source/native vertex exceeds existing derived operator/translation/vertex codec bound: '+str((slot,tick,name,i,error,limit,rigid_error)))
                        error_max=max(error_max,error);rigid_error_max=max(rigid_error_max,rigid_error)
                samples.append(dict(slot=slot,frame=tick,maximum_actual_source_native_vertex_error_native=error_max,maximum_source_rigid_error_native=rigid_error_max,minimum_source_local_y=min(float(p[1])for p in points.values()),minimum_native_local_y=min(float(p[1])for p in np_points.values()),air_stage_floor_assertion_applied=False))
                maximum=max(maximum,error_max);rigid_max=max(rigid_max,rigid_error_max)
                if tick in(0,row['duration']):
                    source_delta=delta(points,anchor_source);native_delta=delta(np_points,anchor_native);limit=error_max+anchor_codec+.01
                    if source_delta>.003 or native_delta>limit:raise ValueError('New complete neutral join differs: '+str((slot,tick,source_delta,native_delta,limit)))
                    joins.append(dict(slot=slot,frame=tick,source_vertex_delta_native=source_delta,native_vertex_delta_native=native_delta,existing_derived_codec_join_bound_native=limit));saved[slot,tick]=points
            # Hand/retract and mouth emission anchors stay identical under
            # both real facing rotations and default/optional Size once.
            old=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);mouth=json.loads((PACKAGE/'signature-contract.json').read_text(encoding='utf-8'))['mouth']['local_native'];size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
            for tick in([12,28]if slot=='NSP_AIR'else[12,18,24]):
                j=12 if slot=='NSP_AIR'else 8;point=np.asarray([[0.,0.,0.]if slot=='NSP_AIR'else mouth]);a=worlds(old,tick,profile)[j];b=worlds(tracks,tick,profile)[j]
                for facing in(-1,1):
                    for optional in(.5,1.,2.):
                        prefix=matrix((0,facing*math.pi/2,0,500,600,25,*((size*optional,)*3)));before=transform(point,prefix@a)[0];after=transform(point,prefix@b)[0];d=float(np.linalg.norm(before-after))
                        if d>1e-7:raise ValueError('Active native emitter/retract attachment changed')
                        anchors.append(dict(slot=slot,frame=tick,facing=facing,optional_size=optional,default_actor_size=size,engine_joint=j+4,local_point=point[0].tolist(),previous_native_point=before.tolist(),new_native_point=after.tolist(),actual_attachment_difference_native=d))
        for slot,row in reversed(list(SPECIAL_AIR.items())):
            for tick in(row['duration'],0,row['duration'],0):
                unused,points=pose(row['action'],tick)
                if delta(points,saved[slot,tick])>.003:raise ValueError('Saved neutral pose depends on previous Action/order')
        if fixed>.1251:raise ValueError('Unchanged fixed-link packing differs')
        geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if geometry.triangles!=741:raise ValueError('Exact source/native741 face attribution differs')
        if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Read-only audit changed source/current161')
    except Exception:
        (args.receipt_dir/'source-native-special-air-failed.json').write_text(json.dumps(dict(pass_all=False,active_case=active,clips=clips,samples=samples,neutral_joins=joins,attachment_rows=anchors),indent=2)+'\n',encoding='utf-8');raise
    result=dict(pass_all=True,candidate_sha256=sha(source),actual_source_attributed_native_faces=741,protected_files=161,preserved_original_actions=52,preserved_original_action_reexports=51,only_new_native_slots=list(SPECIAL_AIR),samples=samples,new_clips=clips,neutral_joins=joins,active_attachment_rows=anchors,maximum_actual_source_native_vertex_error_native=maximum,maximum_source_rigid_error_native=rigid_max,maximum_fixed_link_error_native=fixed,global_vertex_tolerance_not_added=True,codec_contract='Existing .01201rad/.1252localNative and accumulated operator/translation/vertex quantization +.01roundoff',air_stage_floor_assertion_applied=False,projectile_geometry_runtime_and_physics_unchanged=True,source_saved=False,live_gameplay_verified=False)
    (args.receipt_dir/'source-native-special-air-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:result[k]for k in('pass_all','actual_source_attributed_native_faces','maximum_actual_source_native_vertex_error_native','maximum_fixed_link_error_native')}))


if __name__=='__main__':main()
