"""Actual saved8 motion/evaluated vertices versus native25-body tree, soles and joins."""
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
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'.venv/Lib/site-packages'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint,digest
from scripts.scorpion.motion_data import MOTIONS,action_name,markers
from scripts.scorpion.audit_specials import worlds,transform,matrix
from scripts.scorpion.native_pose import NativeGeometry
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--receipt-dir',type=Path);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();receipts=(args.receipt_dir or folder).resolve();receipts.mkdir(parents=True,exist_ok=True)
    if (receipts/'source-native-motion-audit.json').exists()or (receipts/'source-native-motion-audit-failed.json').exists():raise FileExistsError('Retain prior motion evidence')
    report=json.loads((folder/'authoring.json').read_text());source=Path(report['candidate'])
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Motion source/139 baseline changed')
    profile=load_profile(PACKAGE/'profile.json');size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    if FT.joint_order(fighter,1)!=list(range(4,29)):raise ValueError('Actual ordinary owned tree differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):raise ValueError('Original34Actions changed')
    refinement=report.get('run_refinement');dash_refinement=report.get('dash_transition_refinement');run_trace=None
    if dash_refinement:
        from scripts.scorpion.refine_dash_transition import DASH_MARKERS
        if digest(refinement)!=dash_refinement['prior_run_refinement_digest']or action_fingerprint(bpy.data.actions[action_name('DASH')])!=dash_refinement['dash_action_fingerprint']or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in dash_refinement['preserved_other41_action_fingerprints'].items())or any(sha(folder/'animations'/f'{s}.bin')!=h for s,h in dash_refinement['preserved_other7_native_sha256'].items()):raise ValueError('Explicit DASH-only source overlay changed reviewed RUN/another41Action/7native identity')
        path=Path(dash_refinement['native_transition_proof']);transition=json.loads(path.read_text(encoding='utf-8'));positives=[r for r in transition['rows']if r['requested_statuses']]
        if sha(path)!=dash_refinement['native_transition_proof_sha256']or not transition['pass_all']or transition['candidate_sha256']!=dash_refinement['reference_candidate_sha256']or len(transition['rows'])!=14 or len(positives)!=6 or any(not r['first_run_pose_replaces_old_pose_without_tween']for r in positives)or dash_refinement['actual_native_run_threshold']!=16. or dash_refinement['exact_native_join_samples']!=[16,16.25,16.5,16.75,17]:raise ValueError('Measured native16..17 no-tween transition proof differs')
    if refinement:
        from scripts.scorpion.run_pose import RUN_MARKERS
        # The accepted RUN proof stays immutable. Only a separately proved
        # DASH overlay may supersede its one historical DASH identity; every
        # other old fingerprint/BIN remains a hard preservation requirement.
        if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in refinement['preserved_other41_action_fingerprints'].items()if not(dash_refinement and n==action_name('DASH')))or any(sha(folder/'animations'/f'{s}.bin')!=h for s,h in refinement['preserved_other7_native_sha256'].items()if not(dash_refinement and s=='DASH')):raise ValueError('RUN refinement changed another reviewed Action/native clip outside an explicit DASH-only overlay')
        if action_fingerprint(bpy.data.actions[action_name('RUN')])!=refinement['run_action_fingerprint']or len(refinement['actual_source_quarter_tick_leg_guards'])!=80 or refinement['maximum_quarter_tick_leg_rotation_radians']>=.5 or refinement['quarter_tick_leg_rotation_limit_radians']!=.5:raise ValueError('Refined source RUN fractional loop/curve proof differs')
        trace_path=Path(refinement['native_world_trace'])
        if sha(trace_path)!=refinement['native_world_trace_sha256']:raise ValueError('Actual native world reference changed')
        run_trace=json.loads(trace_path.read_text(encoding='utf-8'))
        if not run_trace['pass_all']or run_trace['rom_sha256']!=report['captured_native_baseline']['rom_sha256']or refinement['contact_windows']!=[[0,2,'L'],[10,12,'R']]:raise ValueError('Actual native Run trace/contact contract differs')
    A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A);bind=[np.asarray(m)for m in runtime_world_matrices(profile)];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']};mapping={};clouds={}
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups};rows={}
        for i in {i for p in obj.data.polygons for i in p.vertices}:
            v=obj.data.vertices[i];weights=[(groups[g.group],g.weight)for g in v.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Original rigid source ownership changed')
            joint=owners[weights[0][0]];q=np.linalg.inv(bind[joint])@A@np.asarray(obj.matrix_world)@np.asarray((*v.co,1.));rounded=np.rint(q[:3]);rows[i]=(joint,q[:3],rounded);clouds.setdefault(joint,set()).add(tuple(rounded))
        mapping[obj.name]=rows
    clouds={i:np.asarray(sorted(p),float)for i,p in clouds.items()}
    def pose(slot,tick):
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions[slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        return [A@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ai@bind[j['index']]for j in profile['joints']]
    def actual_clouds():
        graph=bpy.context.evaluated_depsgraph_get();points={};indexed={}
        for name,rows in mapping.items():
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();ow=np.asarray(evaluated.matrix_world)
            for i,(joint,exact,rounded)in rows.items():
                point=(A@ow@np.asarray((*mesh.vertices[i].co,1.)))[:3];points.setdefault(joint,[]).append(point);indexed[name,i]=point
            evaluated.to_mesh_clear()
        return {i:np.asarray(p)for i,p in points.items()},indexed
    baseline_binding=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']['NSP_GROUND'];source_base=pose(baseline_binding['action'],0);actual_base,unused=actual_clouds();native_base=worlds(decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26),0,profile)
    native_soles={i:float(transform(clouds[i],native_base[i])[:,1].min()*size)for i in (19,24)};source_soles={i:float(actual_base[i][:,1].min()*size)for i in (19,24)}
    native_floor=min(float(transform(p,native_base[i])[:,1].min()*size)for i,p in clouds.items());source_floor=min(float(p[:,1].min()*size)for p in actual_base.values())
    guides={(g['slot'],g['frame']):g for g in report['actual_source_support_guides']};samples=[];joins=[];max_source=0.;max_rigid=0.;max_support=0.;min_floor=0.;max_link=0.;max_body_carry=0.;physical={};run_contacts={};world_contact_rows=[];transition_joins=[]
    try:
        for slot,row in MOTIONS.items():
            data=(folder/'animations'/f'{slot}.bin').read_bytes();exported,entry=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop'])
            expected_markers=DASH_MARKERS if dash_refinement and slot=='DASH'else RUN_MARKERS if refinement and slot=='RUN'else markers(slot)
            if data!=exported or entry['duration_ticks']!=row['duration']or report['animation_reports'][slot]['markers']!=expected_markers or {m.name:m.frame for m in bpy.data.actions[action_name(slot)].pose_markers}!=expected_markers:raise ValueError('Actual saved motion differs from decoded candidate')
            tracks=decode_tracks(data,26);decoded=FT.load(fighter,data,0,1)
            expected_note='26 entries, the flags 00000001 give 25 joints'
            if decoded['names']!=[f'joint_{i:02d}'for i in range(25)]or decoded['entries']!=26 or decoded['note']!=expected_note or decoded['frames']!=row['duration']+1 or decoded['loop']!=row['loop']:raise ValueError('Native clock/25 body tree differs: '+str((slot,decoded['entries'],decoded['names'],decoded['frames'],decoded['loop'],decoded['note'])))
            unused=tracks[25];dummy=unpack_pose(unused.initial);bind_dummy=profile['joints'][25]['bind_local'];expected_dummy=(*bind_dummy['rotation_radians'],*bind_dummy['translation'],*bind_dummy['scale'])
            if unused.initial!=unused.final or any(s.initial!=s.target for s in unused.segments)or max(abs(a-b)for a,b in zip(dummy[:3],expected_dummy[:3]))>.004 or max(abs(a-b)for a,b in zip(dummy[3:6],expected_dummy[3:6]))>.1251 or dummy[6:]!=(1.,1.,1.):raise ValueError('Unused immutable29 source placeholder changed')
            pivots=[]
            for tick in range(row['duration']+1):
                src=pose(action_name(slot),tick);native=worlds(tracks,tick,profile);rb=[];tb=[];frame_error=0.;frame_rigid=0.
                for j in profile['joints']:
                    i=j['index'];parent=j['parent'];values=unpack_pose(tracks[i].sample(tick));local=src[i]if parent is None else np.linalg.inv(src[parent])@src[i];packed_local=matrix(values)
                    if i<25 and max(abs(a-b)for a,b in zip(values,(decoded['values'][f'joint_{i:02d}'][k][tick]for k in ('rx','ry','rz','tx','ty','tz','sx','sy','sz'))))>1e-5:raise ValueError('Actual native descriptor mapping shifts a body script')
                    angle=math.acos(float(np.clip((np.trace(local[:3,:3].T@packed_local[:3,:3])-1)/2,-1,1)));delta=local[:3,3]-packed_local[:3,3]
                    if angle>.01201 or np.abs(delta).max()>.1252:raise ValueError('Existing local source/native codec contract differs: '+str((slot,tick,i,angle,delta.tolist())))
                    rd=float(np.linalg.norm(local[:3,:3]-packed_local[:3,:3],2));td=float(np.linalg.norm(delta));rb.append(rd if parent is None else rb[parent]+rd);tb.append(td if parent is None else tb[parent]+rb[parent]*float(np.linalg.norm(local[:3,3]))+td)
                    if max(abs(s-1)for s in values[6:])>1e-6:raise ValueError('Motion scales a joint')
                    if i not in profile['authoring']['translation_joints']:max_link=max(max_link,float(np.abs(np.asarray(values[3:6])-j['bind_local']['translation']).max()))
                actual,indexed=actual_clouds();foot_error_bounds={19:0.,24:0.}
                for name,rows in mapping.items():
                    for i,(joint,exact,q)in rows.items():
                        point=indexed[name,i];encoded=transform(q[None,:],native[joint])[0];rigid=transform(exact[None,:],src[joint])[0];error=float(np.linalg.norm(point-encoded));rigid_error=float(np.linalg.norm(point-rigid));limit=tb[joint]+rb[joint]*float(np.linalg.norm(q))+float(np.linalg.norm(exact-q))+.01
                        if rigid_error>.003 or error>limit:raise ValueError('Actual evaluated source/native vertex differs from accumulated codec bound: '+str((slot,tick,name,i,error,limit)))
                        if joint in foot_error_bounds:foot_error_bounds[joint]=max(foot_error_bounds[joint],limit)
                        frame_error=max(frame_error,error);frame_rigid=max(frame_rigid,rigid_error)
                support=guides[slot,tick]['support_sides'];native_feet={i:float(transform(clouds[i],native[i])[:,1].min()*size)-v for i,v in native_soles.items()};source_feet={i:float(actual[i][:,1].min()*size)-v for i,v in source_soles.items()};support_error=max((abs(d[i])for d in (native_feet,source_feet)for i,s in ((19,'L'),(24,'R'))if s in support),default=0.)
                floor_delta=min(min(float(transform(p,native[i])[:,1].min()*size)for i,p in clouds.items())-native_floor,min(float(p[:,1].min()*size)for p in actual.values())-source_floor,*native_feet.values(),*source_feet.values())
                carry=float(np.abs(native[1][[0,2],3]-native_base[1][[0,2],3]).max());max_body_carry=max(max_body_carry,carry)
                if support_error>2 or floor_delta< -2 or carry>.25:raise ValueError('Actual support/floor or body-carrier exclusion fails: '+str((slot,tick,support_error,floor_delta,carry)))
                if tick in (0,row['duration']):
                    rotation=max(float(np.abs(a[:3,:3]-b[:3,:3]).max())for a,b in zip(native,native_base));translation=max(float(np.abs(a[:3,3]-b[:3,3]).max())for a,b in zip(native,native_base))
                    joins.append(dict(slot=slot,frame=tick,rotation_error=rotation,translation_error_native=translation))
                    if rotation>.004 or translation>.25:raise ValueError('Native loop/neutral stance join differs')
                max_source=max(max_source,frame_error);max_rigid=max(max_rigid,frame_rigid);max_support=max(max_support,support_error);min_floor=min(min_floor,floor_delta);pivots.append(dict(frame=tick,L=native[19][:3,3].tolist(),R=native[24][:3,3].tolist()))
                samples.append(dict(slot=slot,frame=tick,maximum_actual_source_native_vertex_error_native=frame_error,maximum_source_rigid_error_native=frame_rigid,support_sides=support,maximum_actual_native_and_source_sole_error_native=support_error,minimum_actual_source_and_native_floor_change_native=floor_delta,body_horizontal_carry_native=carry))
                if refinement and slot=='RUN':run_contacts[tick]=dict(source={i:actual[i].copy()for i in (19,24)},native={i:transform(clouds[i],native[i])for i in (19,24)},codec_bounds=foot_error_bounds)
            physical[slot]=pivots
        if dash_refinement:
            dash=decode_tracks((folder/'animations/DASH.bin').read_bytes(),26);run=decode_tracks((folder/'animations/RUN.bin').read_bytes(),26);pose(action_name('RUN'),0);unused,initial_points=actual_clouds()
            for tick in dash_refinement['exact_native_join_samples']:
                if any(dash[i].sample(tick)!=run[i].sample(0)for i in range(26)):raise ValueError('Native DASH16..17 does not match RUN0 word-for-word')
                pose(action_name('DASH'),tick);unused,points=actual_clouds();error=max(float(np.linalg.norm(v-initial_points[k]))for k,v in points.items())
                if error>.003:raise ValueError('Actual evaluated source DASH16..17 join to RUN0 differs')
                transition_joins.append(dict(frame=tick,maximum_actual_source_vertex_difference_native=error,all26_native_nine_word_poses_equal_run0=True))
        if refinement:
            trace_rows={(r['facing'],r['frame']):r for r in run_trace['frames']}
            for facing in (-1,1):
                for start,end,side in refinement['contact_windows']:
                    joint=19 if side=='L'else 24;first=None
                    for tick in range(start,end+1):
                        observed=trace_rows[facing,tick];prefix=matrix((0,facing*math.pi/2,0,*observed['actual_top_position_native'],*observed['actual_top_scale']));actual=run_contacts[tick];src=transform(actual['source'][joint],prefix);native=transform(actual['native'][joint],prefix)
                        if first is None:first=(src,native,actual['codec_bounds'][joint])
                        source_slip=float(np.linalg.norm(src-first[0],axis=1).max());native_slip=float(np.linalg.norm(native-first[1],axis=1).max());bound=(first[2]+actual['codec_bounds'][joint])*max(abs(v)for v in observed['actual_top_scale'])+.02
                        if source_slip>.02 or native_slip>bound:raise ValueError('Measured native-world stance does not lock to the actual source contact within its existing codec bound: '+str((side,facing,tick,source_slip,native_slip,bound)))
                        world_contact_rows.append(dict(side=side,frame=tick,contact_start=start,facing=facing,actual_native_actor_position=observed['actual_top_position_native'],actual_evaluated_source_world_foot_slip_native=source_slip,actual_packed_world_foot_slip_native=native_slip,derived_existing_codec_bound_native=bound))
        if max_link>.1251:raise ValueError('Unchanged fixed-link packing differs')
        proof=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if proof.triangles!=741 or sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Actual native741 faces/source139 changed')
    except Exception:
        (receipts/'source-native-motion-audit-failed.json').write_text(json.dumps(dict(pass_all=False,samples=samples,joins=joins,physical=physical,actual_native_world_contact_rows=world_contact_rows,actual_source_native_dash_run_transition_joins=transition_joins),indent=2)+'\n');raise
    result=dict(pass_all=True,candidate_sha256=sha(source),actual_native_faces=741,actual_native_tree=list(range(4,29)),native_flags=1,ordinary_source_header_entries=26,unused_descriptor29_constant_and_omitted_from_actual_native_tree=True,all_integer_frames=True,source_poses_evaluated_directly=True,preview_reconstruction_not_used=True,
        maximum_actual_source_native_vertex_error_native=max_source,maximum_source_rigid_skinning_error_native=max_rigid,world_error_guard='Existing accumulated actual local operator/translation error plus exact vertex quantization and0.01native roundoff',
        maximum_actual_native_and_source_support_sole_error_native=max_support,minimum_actual_native_and_source_floor_delta_native=min_floor,maximum_body_horizontal_carry_native=max_body_carry,maximum_fixed_link_error_native=max_link,
        old34_actions_readback=True,old33_clips_and139files_exact=True,source_saved=False,joins=joins,samples=samples,physical=physical,actual_native_world_contact_rows=world_contact_rows,actual_source_native_dash_run_transition_joins=transition_joins,run_refinement_other7_reviewed_clips_exact=bool(refinement)and not bool(dash_refinement),run_refinement_preserved_except_explicit_dash=bool(refinement)and bool(dash_refinement),actual_native_motion_physics_and_clock_execution_pending=True,live_gameplay_verified=False)
    (receipts/'source-native-motion-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ('samples','physical','joins')}))


if __name__=='__main__':main()
