"""Actual741-face/quarter-frame source and packed finite-taunt correspondence."""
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
from scripts.scorpion.taunt_data import ACTION,DURATION,RETURN,MARKERS
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.scorpion.native_pose import NativeGeometry
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use root existing lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--receipt-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.receipt_dir.exists():raise FileExistsError('Keep prior audits')
    args.receipt_dir.mkdir(parents=True);folder=args.study_dir;report=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items())or sha(report['native_clock_path'])!=report['native_clock_sha256']or sha(report['native_cancel_path'])!=report['native_cancel_sha256']:raise ValueError('Actual frozen source162/native references differ')
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in{**report['preserved_actions'],**report['new_action_fingerprints']}.items()):raise ValueError('Original54/new1 source curves changed')
    A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']};mapping={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups};rows={}
        for i in sorted({i for p in obj.data.polygons for i in p.vertices}):
            v=obj.data.vertices[i];weights=[(groups[g.group],g.weight)for g in v.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Original rigid source ownership differs')
            j=owners[weights[0][0]];q=(np.linalg.inv(bind[j])@A@np.asarray(obj.matrix_world)@np.asarray((*v.co,1.)))[:3];rows[i]=(j,q,np.rint(q))
        mapping[obj.name]=rows
    def pose(action_name,tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[action_name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update();w=[A@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ai@bind[j['index']]for j in profile['joints']];graph=bpy.context.evaluated_depsgraph_get();points={}
        for name,rows in mapping.items():
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();ow=np.asarray(evaluated.matrix_world)
            for i in rows:points[name,i]=(A@ow@np.asarray((*mesh.vertices[i].co,1.)))[:3]
            evaluated.to_mesh_clear()
        return w,points
    def packed_points(w):return{(n,i):transform(q[None,:],w[j])[0]for n,rows in mapping.items()for i,(j,exact,q)in rows.items()}
    def delta(a,b):return max(float(np.linalg.norm(v-b[k]))for k,v in a.items())
    def footmin(points,side):return min(float(p[1])for(n,i),p in points.items()if mapping[n][i][0]==owners['foot.'+side])
    idle_world,idle_source=pose(bindings['IDLE']['action'],0);idle_tracks=decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26);idle_native=packed_points(worlds(idle_tracks,0,profile));idle_floor=(min(p[1]for p in idle_source.values()),min(p[1]for p in idle_native.values()));idle_feet={side:(footmin(idle_source,side),footmin(idle_native,side))for side in'LR'}
    idle_basis={b.name:np.asarray(b.matrix_basis).copy()for b in rig.pose.bones};changed={'spine','head','upper_arm.R','forearm.R'};samples=[];joins=[];hands={};active=None;maximum=rigid_max=fixed=max_support=carry=0.;minimum_floor=math.inf;minimum_reach=math.inf
    try:
        binary=(folder/'animations/TAUNT.bin').read_bytes();exported,entry=export_action(profile,rig,bpy.data.actions[ACTION],loop=False)
        if exported!=binary or sha(folder/'animations/TAUNT.bin')!=report['animation_reports']['TAUNT']['sha256']or {m.name:m.frame for m in bpy.data.actions[ACTION].pose_markers}!=MARKERS:raise ValueError('Saved source/native/markers differ')
        tracks=decode_tracks(binary,26);decoded=FT.load(fighter,binary,0,1)
        if FT.joint_order(fighter,1)!=list(range(4,29))or decoded['entries']!=26 or decoded['frames']!=DURATION+1 or decoded['loop']or decoded['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual ordinary25-body/26-header/finite clock differs')
        for quarter in range(DURATION*4+1):
            tick=quarter/4;active=dict(frame=tick,phase='actual_source_native');sw,points=pose(ACTION,tick);nw=worlds(tracks,tick,profile);native=packed_points(nw);rb=[];tb=[];frame_error=rigid_error=0.
            for j in profile['joints']:
                i=j['index'];parent=j['parent'];v=unpack_pose(tracks[i].sample(tick));local=sw[i]if parent is None else np.linalg.inv(sw[parent])@sw[i];packed=matrix(v);dt=local[:3,3]-packed[:3,3];angle=math.acos(float(np.clip((np.trace(local[:3,:3].T@packed[:3,:3])-1)/2,-1,1)))
                if angle>.01201 or np.abs(dt).max()>.1252 or max(abs(s-1)for s in v[6:])>1e-6:raise ValueError('Existing local codec/unit-scale bound differs: '+str((tick,i,angle,dt.tolist())))
                if quarter%4==0 and i<25 and max(abs(a-b)for a,b in zip(v,(decoded['values'][f'joint_{i:02d}'][k][int(tick)]for k in CHANNELS)))>1e-5:raise ValueError('Actual native body descriptor shifted')
                rd=float(np.linalg.norm(local[:3,:3]-packed[:3,:3],2));td=float(np.linalg.norm(dt));rb.append(rd if parent is None else rb[parent]+rd);tb.append(td if parent is None else tb[parent]+rb[parent]*float(np.linalg.norm(local[:3,3]))+td)
                if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                if j['name']not in changed:
                    basis=np.asarray(rig.pose.bones[j['name']].matrix_basis)
                    if np.abs(basis-idle_basis[j['name']]).max()>2e-5 or tracks[i].sample(tick)!=idle_tracks[i].sample(0):raise ValueError('Unrelated/closed-hand/fixed-lower-body channel changed: '+str((tick,j['name'])))
            for name,rows in mapping.items():
                for i,(j,exact,q)in rows.items():
                    point=points[name,i];rigid=transform(exact[None,:],sw[j])[0];error=float(np.linalg.norm(point-native[name,i]));rerror=float(np.linalg.norm(point-rigid));limit=tb[j]+rb[j]*float(np.linalg.norm(q))+float(np.linalg.norm(exact-q))+.01
                    if rerror>.003 or error>limit:raise ValueError('Actual source/native vertex exceeds derived existing codec bound: '+str((tick,name,i,error,limit,rerror)))
                    frame_error=max(frame_error,error);rigid_error=max(rigid_error,rerror)
            foot=max(abs(footmin(points,s)-idle_feet[s][0])for s in'LR');foot=max(foot,max(abs(footmin(native,s)-idle_feet[s][1])for s in'LR'));floor=min(min(p[1]for p in points.values())-idle_floor[0],min(p[1]for p in native.values())-idle_floor[1]);carry=max(carry,float(np.linalg.norm(nw[0][[0,2],3]-worlds(idle_tracks,0,profile)[0][[0,2],3])))
            if foot>2 or floor< -2 or carry>.25:raise ValueError('Unchanged source/native support/floor/root-carry contract differs: '+str((tick,foot,floor,carry)))
            u,l,h=[rig.pose.bones[n].head.copy()for n in('upper_arm.R','forearm.R','hand.R')];source_reach=(l-u).length+(h-l).length-(h-u).length;u,l,h=[nw[owners[n]][:3,3]for n in('upper_arm.R','forearm.R','hand.R')];units=float(np.linalg.norm(A[:3,0]));native_reach=(np.linalg.norm(l-u)+np.linalg.norm(h-l)-np.linalg.norm(h-u))/units
            if min(source_reach,native_reach)<.020:raise ValueError('Quarter-frame actual arm reach reserve below20mm: '+str((tick,source_reach,native_reach)))
            minimum_reach=min(minimum_reach,source_reach,native_reach);maximum=max(maximum,frame_error);rigid_max=max(rigid_max,rigid_error);max_support=max(max_support,foot);minimum_floor=min(minimum_floor,floor);hands[tick]=nw[owners['hand.R']][:3,3].tolist();samples.append(dict(frame=tick,maximum_source_native_vertex_error_native=frame_error,maximum_source_rigid_error_native=rigid_error,maximum_sole_difference_native=foot,minimum_body_floor_delta_native=floor,source_arm_reach_reserve_m=source_reach,native_arm_reach_reserve_m=float(native_reach)))
            if tick==0 or tick>=RETURN:
                ds=delta(points,idle_source);dn=delta(native,idle_native)
                if ds>.003 or dn>1e-7:raise ValueError('Actual complete source/native Idle join differs: '+str((tick,ds,dn)))
                joins.append(dict(frame=tick,source_vertex_delta_native=ds,native_vertex_delta_native=dn))
        gesture=[]
        for reach,pull,minimum in((18,28,15),(34,42,12)):
            difference=hands[reach][2]-hands[pull][2]
            if difference<minimum:raise ValueError('Actual packed whole-arm pull is indistinct: '+str((reach,pull,difference)))
            gesture.append(dict(reach_frame=reach,pull_frame=pull,reach_native_hand_position=hands[reach],pull_native_hand_position=hands[pull],actual_forward_draw_native=difference,required_forward_draw_native=minimum))
        for tick in(60,0,42,18,54,0):
            unused,points=pose(ACTION,tick)
            if (tick==0 or tick>=RETURN)and delta(points,idle_source)>.003:raise ValueError('Source neutral depends on prior pose/order')
        if fixed>.1251:raise ValueError('Fixed native link packing changed')
        geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if geometry.triangles!=741 or sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Read-only actual741/source162 identity differs')
    except Exception:
        (args.receipt_dir/'source-native-taunt-failed.json').write_text(json.dumps(dict(pass_all=False,active_case=active,samples=samples,neutral_joins=joins),indent=2)+'\n',encoding='utf-8');raise
    result=dict(pass_all=True,candidate_sha256=sha(source),actual_source_attributed_native_faces=741,protected_files=162,preserved_original_actions=54,preserved_original_action_reexports=51,native_flags=1,actual_native_tree=list(range(4,29)),ordinary_pointer_count=26,unused_dummy29_not_in_actual_tree=True,native_frames=DURATION+1,source_native_quarter_samples=len(samples),samples=samples,neutral_joins=joins,actual_native_whole_arm_pulls=gesture,maximum_source_native_vertex_error_native=maximum,maximum_source_rigid_error_native=rigid_max,maximum_fixed_link_error_native=fixed,maximum_support_sole_difference_native=max_support,minimum_body_floor_delta_native=minimum_floor,maximum_body_horizontal_carry_native=carry,minimum_actual_source_and_native_arm_reach_reserve_m=float(minimum_reach),global_vertex_tolerance_not_added=True,codec_contract='Existing .01201rad/.1252localNative; derived accumulated operator/translation/vertex quantization +.01native roundoff',unrelated_and_closed_hand_basis_and_native_channels_exact=True,source_saved=False,world_physics_and_audio_not_claimed=True,live_gameplay_verified=False)
    (args.receipt_dir/'source-native-taunt-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items()if k not in('samples','neutral_joins','actual_native_whole_arm_pulls')}))


if __name__=='__main__':main()
