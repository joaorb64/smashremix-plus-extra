"""Source-first ten original air/RunTurn motions on the qualified native rig."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.pose import apply_pose,copy_pose
from scripts.scorpion.air_data import AIR_MOTIONS,ROOT_PROGRAM_SHA,action_name,markers
from scripts.scorpion.air_pose import AirPosing
from scripts.scorpion.air_layout import native_clip,split_body
from scripts.scorpion.dash_layout import native_clip as dash_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices

CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def root_values(reference,slot,tick):
    hidden=reference.get(slot,{}).get('hidden_root')
    if not hidden:return (0.,0.,0.,0.,0.,0.,1.,1.,1.)
    values=hidden['values'];return tuple(values[k][tick]for k in CHANNELS)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing shared lease')
    p=argparse.ArgumentParser();p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--native-proof',type=Path,required=True);p.add_argument('--air-seed-audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve();target=folder/'scorpion-air-motions.blend'
    if folder.exists():raise FileExistsError('Preserve earlier author attempts; choose a fresh directory')
    manifest=verify(PACKAGE);snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};source=PACKAGE/'scorpion.blend';reference=json.loads((args.reference_dir/'probe.json').read_text(encoding='utf-8'));native=json.loads(args.native_proof.read_text(encoding='utf-8'));rows={r['slot']:r for r in reference['routes']}
    if len(snapshot)!=149 or len(manifest['animations'])!=41 or not manifest.get('own_major_motions')or snapshot!=reference['canonical_package_sha256']:raise ValueError('Qualified149-file/41-clip baseline differs')
    if not native['pass_all']or native['reference_sha256']!=sha(args.reference_dir/'probe.json')or native['rom_sha256']!=reference['capture_rom_sha256']:raise ValueError('Actual root/phase preflight is not qualified against this source')
    if len(native['root_rows'])!=212 or len(native['phase_rows'])!=32 or native['actual_native_model_faces']!=741 or native['source_saved']or not native['root_programs_preserved']:raise ValueError('Complete measured root/phase/actual-model witness required')
    terminal=[r for r in native['root_rows']if r['slot']=='RUN_TURN'and r['frame']==28]
    if len(terminal)!=2 or any(r['old_root_physics_executed']or not r['terminal_resource_sample_only']or abs(r['terminal_RUN_requests'][0]['new_top_yaw']+r['initial_facing']*math.pi/2)>1e-6 for r in terminal):raise ValueError('Actual native terminal RUN/opposite-TopN seam witness differs')
    seed_audit=json.loads(args.air_seed_audit.read_text(encoding='utf-8'))
    if not seed_audit['pass_all']or seed_audit['air_anchor']!='NAIR'or seed_audit['air_anchor_sha256']!=snapshot['animations/NAIR.bin']or seed_audit['profile_sha256']!=snapshot['profile.json']or seed_audit['model_sha256']!=snapshot['character.bin']or seed_audit['actual_faces']!=741:raise ValueError('Measured accepted complete combat-air seed bridge differs')
    if any(r['source_clip_sha256']!=snapshot['animations/'+r['slot']+'.bin']for r in seed_audit['rows']):raise ValueError('A seed bridge localTRS/world row differs from the protected old clip')
    for slot,row in AIR_MOTIONS.items():
        r=rows[row.get('reference',slot)]
        if r['action']!=row['actions'][0]or r['duration_ticks']!=row['duration']or r['loop']!=row['loop']or r['proposed_own_flags']!=row['flags']:raise ValueError('Measured native route/clock/tree differs: '+slot)
        if slot in ROOT_PROGRAM_SHA and r['hidden_root']['executed_program_sha256']!=ROOT_PROGRAM_SHA[slot]:raise ValueError('Pinned original hidden program differs: '+slot)
    if rows['SHIELD_JUMP_SQUAT']['action']!=0x15 or rows['SHIELD_JUMP_SQUAT']['file_id']!=rows['JUMP_SQUAT']['file_id']or rows['SHIELD_JUMP_SQUAT']['moveset']==rows['JUMP_SQUAT']['moveset']:raise ValueError('Two shared JumpSquat source bindings must preserve distinct native event offsets')
    profile=load_profile(PACKAGE/'profile.json');bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();old={a.name:action_fingerprint(a)for a in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];old_root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text(encoding='utf-8'))['root_script_hex'])
    if len(old)!=42 or len(bindings)!=41:raise ValueError('All42 original Actions/41 clips required')
    def old_export(slot):
        binding=bindings[slot];data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);return dash_clip(data,old_root)if slot=='DASH_ATTACK'else data
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Qualified original source/native differs: '+slot)
    def read_pose(slot,tick=0):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[bindings[slot]['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update();result=copy_pose(rig);rig.animation_data.action=None;return result
    ground,air,run=[read_pose(s)for s in('NSP_GROUND','NAIR','RUN')]
    A=Matrix(profile['authoring_to_runtime']).to_4x4();Ai=A.inverted();bind=runtime_world_matrices(profile);rest_inverse=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
    def source_world():return[A@rig.pose.bones[j['name']].matrix@rest_inverse[j['index']]@Ai@bind[j['index']]for j in profile['joints']]
    def source_cloud():
        graph=bpy.context.evaluated_depsgraph_get();points={}
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            for i in sorted({i for polygon in obj.data.polygons for i in polygon.vertices}):points[obj.name,i]=A@evaluated.matrix_world@mesh.vertices[i].co
            evaluated.to_mesh_clear()
        return points
    read_pose('NAIR');seed_world=source_world();seed_points=source_cloud();source_bridges=[]
    for slot in('NAIR','FAIR','BAIR','UAIR','DAIR','NSP_AIR'):
        end=0 if slot=='NSP_AIR'else round(bpy.data.actions[bindings[slot]['action']].frame_range[1]);basis=read_pose(slot,end);world=source_world();points=source_cloud();joints=[]
        for j in profile['joints']:
            i=j['index'];parent=j['parent'];local=world[i]if parent is None else world[parent].inverted()@world[i];target_local=seed_world[i]if parent is None else seed_world[parent].inverted()@seed_world[i]
            joints.append(dict(joint=i,source_basis_maximum_matrix_difference=max(abs(basis[j['name']][r][c]-air[j['name']][r][c])for r in range(4)for c in range(4)),native_local_maximum_matrix_difference=max(abs(local[r][c]-target_local[r][c])for r in range(4)for c in range(4)),native_world_maximum_matrix_difference=max(abs(world[i][r][c]-seed_world[i][r][c])for r in range(4)for c in range(4))))
        vertex=max((point-seed_points[key]).length for key,point in points.items());difference=max(r['source_basis_maximum_matrix_difference']for r in joints)
        if slot!='NSP_AIR'and(difference>2e-5 or max(r['native_local_maximum_matrix_difference']for r in joints)>.002 or vertex>.003):raise ValueError('Old accepted source aerial endpoint does not meet complete NAIR0 seed: '+str((slot,difference,vertex)))
        source_bridges.append(dict(slot=slot,frame=end,joints=joints,maximum_actual_evaluated_source_vertex_difference_native=vertex,joins_selected_air_anchor=slot!='NSP_AIR',historical_alternate_unmodified=slot=='NSP_AIR'))
    posing=AirPosing(rig,profile,ground,air,run)
    kinds=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects');ids={k:[v.name for v in getattr(bpy.data,k)]for k in kinds};retained=[]
    for kind in kinds:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:item.use_fake_user=True;retained.append([kind,item.name])
    visible={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for name in visible:bpy.data.objects[name].hide_viewport=True
    folder.mkdir(parents=True);(folder/'animations').mkdir();(folder/'body-animations').mkdir();(folder/'original-hidden-roots').mkdir();reports={};guides=[];source_curves={};root_records={}
    for slot,row in AIR_MOTIONS.items():
        if action_name(slot)in bpy.data.actions:raise ValueError('Do not replace an existing editable Action')
        action=bpy.data.actions.new(action_name(slot));action.use_fake_user=True;previous={};span=program=b''
        if slot in ROOT_PROGRAM_SHA:
            span=(args.reference_dir/(slot.lower()+'-root-span.bin')).read_bytes();program=(args.reference_dir/(slot.lower()+'-root-program.bin')).read_bytes();(folder/'original-hidden-roots'/f'{slot}.bin').write_bytes(span);root_records[slot]=dict(original_span_hex=span.hex(),original_span_sha256=hashlib.sha256(span).hexdigest(),executed_program_hex=program.hex(),executed_program_sha256=hashlib.sha256(program).hexdigest(),reference=rows[slot]['hidden_root'])
        for tick in range(row['duration']+1):
            rig.animation_data.action=None;scene.frame_set(tick);rv=root_values(rows,slot,tick);targets,support,hands=posing.pose(slot,tick,rv);errors={s:(rig.pose.bones['foot.'+s].head-v).length for s,v in targets.items()};hand_errors={s:(rig.pose.bones['hand.'+s].head-v).length for s,v in hands.items()}
            if max((*errors.values(),*hand_errors.values()),default=0)>.005:raise ValueError('Actual authored fixed-link target differs by more than5mm: '+str((slot,tick,errors,hand_errors)))
            support_height={s:abs(rig.pose.bones['foot.'+s].head.z-posing.ground_pose.feet[s].z)for s in support}
            if max(support_height.values(),default=0)>.005:raise ValueError('Declared ground support leaves original contact height: '+str((slot,tick,support_height)))
            guides.append(dict(slot=slot,frame=tick,support_sides=support,source_foot_targets_m={s:list(v)for s,v in targets.items()},source_hand_targets_m={s:list(v)for s,v in hands.items()},source_foot_target_error_m=errors,source_hand_target_error_m=hand_errors,source_support_height_error_m=support_height,original_hidden_root_trs=rv,pivot_compensation_native=[-v for v in rv[3:6]]if slot=='AIR_JUMP_B'else[0,0,0]))
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index']in profile['authoring']['immutable_joints']:continue
                bone=rig.pose.bones[joint['name']];angles=bone.matrix_basis.to_euler('XYZ',previous[bone.name])if bone.name in previous else bone.matrix_basis.to_euler('XYZ');bone.rotation_euler=angles;previous[bone.name]=angles.copy();bone.keyframe_insert('rotation_euler',frame=tick,group=bone.name)
                if joint['index']in profile['authoring']['translation_joints']:bone.keyframe_insert('location',frame=tick,group=bone.name)
            rig.animation_data.action=None
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,frame in markers(slot).items():action.pose_markers.new(name).frame=frame
        action['hidden_root_program_external']=row['root']or'NONE';action['world_motion_baked']=False;action['native_route_input_physics_unchanged']=True;action['moving_pivot_translation_compensation']=slot=='AIR_JUMP_B'
        body,entry=export_action(profile,rig,action,loop=row['loop']);binary=native_clip(slot,body,span,program);entry.update(markers=markers(slot),native_flags=row['flags'],native_tree=[1 if row['root']=='TransN'else 2,*range(4,29)]if row['root']else list(range(4,29)));reports[slot]=entry
        (folder/'body-animations'/f'{slot}.bin').write_bytes(body);(folder/'animations'/f'{slot}.bin').write_bytes(binary)
        if row['root']:split_body(binary,body,span)
        source_curves[action.name]=action_fingerprint(action)
    for name,value in visible.items():bpy.data.objects[name].hide_viewport=value
    rig.animation_data.action=None;apply_pose(rig,ground)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Original model/profile/rig/shaders/pixels/42Actions changed')
    scene.frame_start=0;scene.frame_end=50;scene.render.fps=60;scene.frame_set(0);scene['scorpion_air_motion_study']='Original body-only ninja acting. Compose original XRotN once for back jumps; AIR_JUMP_B has translation-only pelvis compensation. RunTurn body turns pi to match RUN0 under next native opposite TopN yaw; TransN world carry remains external. Ordinary world jumps/input/physics not baked.'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False);rig=bpy.data.objects['HumanoidRig']
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in old.items()):raise ValueError('Saved original source/art/rig/42Actions differ')
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in source_curves.items()):raise ValueError('Saved ten new Action curves differ')
    for kind,names in ids.items():
        if set(names)-{v.name for v in getattr(bpy.data,kind)}:raise ValueError('Saved original zero-user IDs lost: '+kind)
    for slot in bindings:
        if old_export(slot)!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved original41 native clips differ: '+slot)
    for slot,row in AIR_MOTIONS.items():
        body,unused=export_action(profile,rig,bpy.data.actions[action_name(slot)],loop=row['loop']);record=root_records.get(slot,{});native=native_clip(slot,body,bytes.fromhex(record.get('original_span_hex','')),bytes.fromhex(record.get('executed_program_hex','')))
        if body!=(folder/'body-animations'/f'{slot}.bin').read_bytes()or native!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Saved new source/native differs: '+slot)
    if any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only author changed current149 canonical inputs')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=sha(source),canonical_package_sha256=snapshot,preserved_assets=before,preserved_actions=old,all41_original_native_clips_exact={s:sha(PACKAGE/'animations'/f'{s}.bin')for s in bindings},original_datablock_ids=ids,retained_zero_user_ids=retained,new_action_fingerprints=source_curves,animation_reports=reports,source_guides=guides,original_hidden_roots=root_records,measured_native_routes=reference['routes'],reference_sha256=sha(args.reference_dir/'probe.json'),native_preflight_sha256=sha(args.native_proof),native_preflight_path=str(args.native_proof.resolve()),accepted_air_anchor='NAIR0/adapted actual native Fall terminal',accepted_air_seed_audit_sha256=sha(args.air_seed_audit),accepted_air_seed_audit=seed_audit,complete_old_source_local_world_vertex_air_bridges=source_bridges,original_smash_acting=True,source_game_motion_rip_claimed=False,original_root_rotation_not_baked=True,moving_air_back_pivot_translation_only=True,world_jump_physics_not_baked=True,native_inputs_and_physics_unchanged=True,source_visual_review_pending=True,native_full_geometry_phase_and_join_audit_pending=True,uninstalled=True,source_saved_to_canonical=False,live_gameplay_verified=False)
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(candidate=str(target),sha256=sha(target),preserved_files=149,preserved_actions=42,preserved_clips=41,new_actions=len(reports))))


if __name__=='__main__':main()
