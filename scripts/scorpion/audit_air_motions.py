"""Direct saved-source/native741 correspondence, hidden-root/floor and seam audit.

No preview reconstruction is used for the source witness. Ordinary body25 and
the three original mixed26 trees are independently interpreted. Airborne local
minima are reported, not mistaken for a grounded actor/world-floor assertion.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import struct
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.air_data import AIR_MOTIONS,action_name,markers
from scripts.scorpion.air_layout import native_clip,split_body
from scripts.scorpion.audit_specials import worlds,matrix,transform
from scripts.scorpion.native_pose import NativeGeometry
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices

CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--receipt-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.receipt_dir.exists():raise FileExistsError('Preserve prior audit evidence')
    args.receipt_dir.mkdir(parents=True);folder=args.study_dir;report=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));native=json.loads(Path(report['native_preflight_path']).read_text(encoding='utf-8'))
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items())or sha(report['native_preflight_path'])!=report['native_preflight_sha256']or not native['pass_all']:raise ValueError('Frozen candidate/current149/root preflight changed')
    native_rows={(r['slot'],r['frame'],r['initial_facing']):r for r in native['root_rows']};size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items())or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['new_action_fingerprints'].items()):raise ValueError('An original42/new10 source Action changed')
    A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']};mapping={};clouds={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups};used={i for p in obj.data.polygons for i in p.vertices};rows={}
        for i in sorted(used):
            vertex=obj.data.vertices[i];weights=[(groups[g.group],g.weight)for g in vertex.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Original exact rigid source ownership differs')
            joint=owners[weights[0][0]];q=(np.linalg.inv(bind[joint])@A@np.asarray(obj.matrix_world)@np.asarray((*vertex.co,1.)))[:3];rounded=np.rint(q);rows[i]=(joint,q,rounded);clouds.setdefault(joint,set()).add(tuple(rounded))
        mapping[obj.name]=rows
    clouds={i:np.asarray(sorted(p),float)for i,p in clouds.items()};bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    def pose(name,tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();world=[A@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ai@bind[j['index']]for j in profile['joints']];graph=bpy.context.evaluated_depsgraph_get();points={}
        for name,rows in mapping.items():
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();ow=np.asarray(evaluated.matrix_world)
            for i in rows:points[name,i]=(A@ow@np.asarray((*mesh.vertices[i].co,1.)))[:3]
            evaluated.to_mesh_clear()
        return world,points
    def prefix(slot,tick):
        p=np.eye(4)
        if AIR_MOTIONS[slot]['root']=='XRotN':p=matrix(native_rows[slot,tick,1]['actual_root_trs'])
        elif slot=='RUN_TURN':p[2,3]=native_rows[slot,tick,1]['cumulative_native_velocity_x']/size
        return p
    def native_points(world):return{(name,i):transform(q[None,:],world[joint])[0]for name,rows in mapping.items()for i,(joint,exact,q)in rows.items()}
    def max_delta(a,b):return max(float(np.linalg.norm(v-b[k]))for k,v in a.items())
    def moved(points,p):return{k:transform(v[None,:],p)[0]for k,v in points.items()}
    baseline={}
    for key,slot in(('ground','NSP_GROUND'),('air','NAIR'),('run','RUN')):
        sw,points=pose(bindings[slot]['action'],0);packed=worlds(decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26),0,profile);np_points=native_points(packed);baseline[key]=dict(source=points,native=np_points,source_world=sw,native_world=packed,codec_vertex_bound=max_delta(points,np_points))
    source_floor=min(float(v[1])*size for v in baseline['ground']['source'].values());native_floor=min(float(v[1])*size for v in baseline['ground']['native'].values());source_soles={j:min(float(v[1])*size for (name,i),v in baseline['ground']['source'].items()if mapping[name][i][0]==j)for j in(19,24)};native_soles={j:min(float(v[1])*size for (name,i),v in baseline['ground']['native'].items()if mapping[name][i][0]==j)for j in(19,24)}
    guides={(r['slot'],r['frame']):r for r in report['source_guides']};samples=[];clips={};saved={};joins=[];active=None;maximum=0.;maximum_rigid=0.;maximum_support=0.;minimum_floor=0.;fixed=0.
    try:
        for slot,row in AIR_MOTIONS.items():
            active=dict(slot=slot,phase='native-layout');body=(folder/'body-animations'/f'{slot}.bin').read_bytes();binary=(folder/'animations'/f'{slot}.bin').read_bytes();record=report['original_hidden_roots'].get(slot,{});span=bytes.fromhex(record.get('original_span_hex',''));program=bytes.fromhex(record.get('executed_program_hex',''));exported,entry=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
            if body!=exported or binary!=native_clip(slot,body,span,program)or sha(folder/'body-animations'/f'{slot}.bin')!=report['animation_reports'][slot]['sha256']or{m.name:m.frame for m in bpy.data.actions[action_name(slot)].pose_markers}!=markers(slot):raise ValueError('Frozen source/body/native/marker differs: '+slot)
            tracks=split_body(binary,body,span)if row['root']else decode_tracks(body,26);decoded=FT.load(fighter,binary,0,row['flags']);expected_order=[1 if row['root']=='TransN'else 2,*range(4,29)]if row['root']else list(range(4,29))
            if FT.joint_order(fighter,row['flags'])!=expected_order or decoded['frames']!=row['duration']+1 or decoded['loop']!=row['loop']or decoded['entries']!=26 or decoded['note']!=(None if row['root']else'26 entries, the flags 00000001 give 25 joints'):raise ValueError('Actual native mixed/ordinary tree, clock or source-dummy handling differs: '+str((slot,FT.joint_order(fighter,row['flags']),decoded['frames'],decoded['loop'],decoded['entries'],decoded['note'])))
            clips[slot]=dict(native_sha256=sha(folder/'animations'/f'{slot}.bin'),native_bytes=len(binary),strict_body_sha256=sha(folder/'body-animations'/f'{slot}.bin'),strict_body_bytes=len(body),actual_native_tree=expected_order,flags=row['flags'],native_frames=decoded['frames'],loop=decoded['loop'],original_root_span_exact=bool(row['root']))
            for tick in range(row['duration']+1):
                active=dict(slot=slot,frame=tick,phase='actual-source-native');src,actual=pose(action_name(slot),tick);local_native=worlds(tracks,tick,profile);h=prefix(slot,tick);actual=moved(actual,h);world=[h@m for m in local_native];encoded=native_points(world);rb=[];tb=[];frame_error=0.;frame_rigid=0.
                for j in profile['joints']:
                    i=j['index'];parent=j['parent'];v=unpack_pose(tracks[i].sample(tick));local=src[i]if parent is None else np.linalg.inv(src[parent])@src[i];packed=matrix(v);delta=local[:3,3]-packed[:3,3];angle=math.acos(float(np.clip((np.trace(local[:3,:3].T@packed[:3,:3])-1)/2,-1,1)))
                    if angle>.01201 or np.abs(delta).max()>.1252 or max(abs(s-1)for s in v[6:])>1e-6:raise ValueError('Existing local angular/translation/unit-scale codec contract differs: '+str((slot,tick,i,angle,delta.tolist())))
                    if i<25 and max(abs(a-b)for a,b in zip(v,(decoded['values'][f'joint_{i:02d}'][k][tick]for k in CHANNELS)))>1e-5:raise ValueError('Actual FigaTree body slot shifts a descriptor')
                    rd=float(np.linalg.norm(local[:3,:3]-packed[:3,:3],2));td=float(np.linalg.norm(delta));rb.append(rd if parent is None else rb[parent]+rd);tb.append(td if parent is None else tb[parent]+rb[parent]*float(np.linalg.norm(local[:3,3]))+td)
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                for name,rows in mapping.items():
                    for i,(joint,exact,q)in rows.items():
                        key=name,i;point=actual[key];rigid=transform(exact[None,:],h@src[joint])[0];error=float(np.linalg.norm(point-encoded[key]));rigid_error=float(np.linalg.norm(point-rigid));limit=tb[joint]+rb[joint]*float(np.linalg.norm(q))+float(np.linalg.norm(exact-q))+.01
                        if rigid_error>.003 or error>limit:raise ValueError('Actual source/packed vertex exceeds the existing derived codec bound: '+str((slot,tick,name,i,error,limit,rigid_error)))
                        frame_error=max(frame_error,error);frame_rigid=max(frame_rigid,rigid_error)
                floor=min(min(float(v[1])*size for v in actual.values())-source_floor,min(float(v[1])*size for v in encoded.values())-native_floor);support=guides[slot,tick]['support_sides'];support_error=0.
                for side,j in(('L',19),('R',24)):
                    if side not in support:continue
                    sf=min(float(v[1])*size for(name,i),v in actual.items()if mapping[name][i][0]==j)-source_soles[j];nf=min(float(v[1])*size for(name,i),v in encoded.items()if mapping[name][i][0]==j)-native_soles[j];support_error=max(support_error,abs(sf),abs(nf))
                grounded=slot in('RUN_TURN','JUMP_SQUAT','LANDING_LIGHT','LANDING_HEAVY')
                if grounded and(floor< -2 or support_error>2):raise ValueError('Actual grounded source/native floor/contact leaves unchanged2native bound: '+str((slot,tick,floor,support_error)))
                maximum=max(maximum,frame_error);maximum_rigid=max(maximum_rigid,frame_rigid);maximum_support=max(maximum_support,support_error);minimum_floor=min(minimum_floor,floor if grounded else 0.)
                samples.append(dict(slot=slot,frame=tick,maximum_actual_source_native_vertex_error_native=frame_error,maximum_source_rigid_error_native=frame_rigid,derived_local_codec_error_bound_used=True,ground_floor_test_applied=grounded,local_minimum_body_floor_change_native=floor,maximum_support_sole_error_native=support_error,support_sides=support,original_hidden_prefix=h.tolist(),air_world_translation_not_simulated=not grounded))
                if tick in(0,row['duration'],3,4)and(slot=='JUMP_SQUAT'or tick in(0,row['duration'])):saved[slot,tick]=dict(source=actual,native=encoded,codec_vertex_bound=frame_error,body=local_native)
        def join(name,a,b,extra=0.):
            source_error=max_delta(a['source'],b['source']);native_error=max_delta(a['native'],b['native']);limit=a['codec_vertex_bound']+b['codec_vertex_bound']+extra+.01
            if source_error>extra+.003 or native_error>limit:raise ValueError('Actual composed pose seam differs: '+str((name,source_error,native_error,extra,limit)))
            joins.append(dict(name=name,source_vertex_delta_native=source_error,native_vertex_delta_native=native_error,allowed_inherited_residual_native=extra,derived_existing_codec_bound_native=limit))
        for tick in(3,4):
            for slot in('JUMP_F','JUMP_B'):join('squat'+str(tick)+'_to_'+slot+'0',saved['JUMP_SQUAT',tick],saved[slot,0])
        for slot in('JUMP_F','JUMP_B','AIR_JUMP_F','FALL','FALL_AERIAL'):
            join(slot+'_terminal_to_air0',saved[slot,AIR_MOTIONS[slot]['duration']],baseline['air'])
        join('air0_to_back_aerial0',saved['AIR_JUMP_B',0],baseline['air'])
        end=AIR_MOTIONS['AIR_JUMP_B']['duration'];rv=native_rows['AIR_JUMP_B',end,1]['actual_root_trs'];pivot=np.asarray(rv[3:6]);rotation=matrix(rv)[:3,:3];residual=max(float(np.linalg.norm((v-pivot)@rotation.T+pivot-v))for v in baseline['air']['source'].values());join('back_aerial_terminal_inherited_full_flip_residual',saved['AIR_JUMP_B',end],baseline['air'],residual)
        join('RunTurn_start_to_RUN0',saved['RUN_TURN',0],baseline['run']);pi=matrix((0,math.pi,0,0,0,0,1,1,1));rt=saved['RUN_TURN',28];rt_prefix=prefix('RUN_TURN',28);without_carrier=dict(source=moved(rt['source'],np.linalg.inv(rt_prefix)),native=moved(rt['native'],np.linalg.inv(rt_prefix)),codec_vertex_bound=rt['codec_vertex_bound']);opposite=dict(source=moved(baseline['run']['source'],pi),native=moved(baseline['run']['native'],pi),codec_vertex_bound=baseline['run']['codec_vertex_bound']);join('RunTurn_terminal_body_pi_to_RUN0_opposite_TopN',without_carrier,opposite)
        for slot in('LANDING_LIGHT','LANDING_HEAVY'):join(slot+'_terminal_to_ground0',saved[slot,11],baseline['ground'])
        # The private4-update launch does not establish visible3/4 order.
        # This source/body hold makes the native source seam robust to either.
        for tick in(3.,3.25,3.5,3.75,4.):
            src,points=pose(action_name('JUMP_SQUAT'),tick);delta=max_delta(points,saved['JUMP_SQUAT',3]['source'])
            if delta>.003:raise ValueError('Shared squat3..4 takeoff hold differs at fractional clock')
            joins.append(dict(name='squat_fractional_hold',source_frame=tick,actual_source_vertex_difference_native=delta))
        if fixed>.1251:raise ValueError('Unchanged fixed-link native packing differs')
        geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if geometry.triangles!=741:raise ValueError('Actual741 source-attributed native faces differ')
        if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Read-only audit changed candidate/canonical149')
    except Exception:
        (args.receipt_dir/'source-native-air-failed.json').write_text(json.dumps(dict(pass_all=False,active_case=active,clips=clips,samples=samples,joins=joins),indent=2)+'\n',encoding='utf-8');raise
    result=dict(pass_all=True,candidate_sha256=sha(source),actual_source_attributed_native_faces=741,protected_old_files=149,protected_old_actions=42,protected_old_native_clips=41,new_clips=clips,samples=samples,composed_pose_joins=joins,maximum_actual_source_native_vertex_error_native=maximum,maximum_source_rigid_skinning_error_native=maximum_rigid,maximum_ground_support_sole_error_native=maximum_support,minimum_ground_body_floor_delta_native=minimum_floor,maximum_fixed_link_error_native=fixed,global_vertex_tolerance_not_added=True,codec_contract='Existing local .01201rad/.1252native and accumulated actual operator/translation plus vertex quantization +.01roundoff; no arbitrary global vertex limit',native_physics_and_inputs_changed=False,original_three_hidden_programs_preserved=True,RunTurn_world_carrier_applied_once=True,air_root_rotation_and_pivot_composed_once=True,air_world_physics_floor_capture_pending=True,historical_NSP_AIR_alternate_pose_unmodified=True,source_saved=False,live_gameplay_verified=False)
    (args.receipt_dir/'source-native-air-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:result[k]for k in('pass_all','actual_source_attributed_native_faces','maximum_actual_source_native_vertex_error_native','maximum_ground_support_sole_error_native','minimum_ground_body_floor_delta_native')}))


if __name__=='__main__':main()
