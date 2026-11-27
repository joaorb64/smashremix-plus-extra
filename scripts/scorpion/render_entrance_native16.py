"""Saved-source and actual741-face original quiet entrance actor preview."""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.entrance_data import ENTRY as MENU,MARKERS
from scripts.scorpion.entrance_native16 import split_body
TAUNT={slot:dict(action=row['action'],duration=row['duration_ticks'])for slot,row in MENU.items()}
from scripts.scorpion.native_pose import PackedPose,NativeGeometry
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--audit',type=Path,required=True);ap.add_argument('--host-preflight',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--mode',choices=('source','packed'),default='source');ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--slots',default=','.join(TAUNT));ap.add_argument('--contacts',action='store_true');ap.add_argument('--step',type=int,default=2);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output_dir.exists():raise FileExistsError('Preserve earlier preview attempts')
    report=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);slots=args.slots.split(',')
    audit=json.loads(args.audit.read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['candidate_sha256']!=report['candidate_sha256']or audit['source_native_quarter_samples']!=482 or audit['actual_source_attributed_native_faces']!=741:raise ValueError('Full saved-source482-quarter/741-face entrance audit required')
    if audit.get('root_format_version')!=1 or not audit['explicit_neutral16_root_program']or not audit['source_native_body_geometry_reused_by_exact_scene_and_strict_body_identities']:raise ValueError('Explicit native16 root proof with exact body geometry bridge required')
    host=json.loads(args.host_preflight.read_text(encoding='utf-8'))
    if sha(args.host_preflight)!=report['host_preflight_sha256']or not host['full_host_package_verification_passed']or host['canonical177_RAW_sha256']!=report['canonical_package_sha256']:raise ValueError('Exact verified HOST image/package preflight required')
    if sha(source)!=report['candidate_sha256']or not set(slots)<=TAUNT.keys()or args.step<1 or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Frozen source/baseline or requested slots differ')
    if len(report['preserved_actions'])!=59 or len(report['all56_original_action_reexports_exact'])!=56:raise ValueError('Preserve all59 original Actions/56 clips')
    clip_hashes={}
    for slot in MENU:
        native=args.study_dir/'animations'/f'{slot}.bin';body=args.study_dir/'strict-body'/f'{slot}.bin';row=report['animation_reports'][slot]
        if sha(native)!=row['native_sha256']or sha(body)!=row['strict_body_sha256']:raise ValueError('Reviewed mixed/root and source-body native clips differ')
        clip_hashes[slot]=dict(mixed_native_sha256=sha(native),strict_body_sha256=sha(body))
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in {**report['preserved_actions'],**report['new_action_fingerprints']}.items()):raise ValueError('An original59/new2 source Action changed')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));A=Matrix(profile['authoring_to_runtime']).to_4x4();Ai=A.inverted();rest=[rig.data.bones[j['name']].matrix_local.copy()for j in profile['joints']];bind=runtime_world_matrices(profile);tracks={};solver=geometry=None;scale=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    if args.mode=='packed':
        for slot in slots:
            path=args.study_dir/'animations'/f'{slot}.bin'
            if sha(path)!=report['animation_reports'][slot]['native_sha256']:raise ValueError('Frozen ordinary native clip differs')
            tracks[slot]=split_body(path.read_bytes(),(args.study_dir/'strict-body'/f'{slot}.bin').read_bytes(),MENU[slot]['duration_ticks'])
        solver=PackedPose(rig,profile);geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if geometry.triangles!=741:raise ValueError('Actual selected741 native faces required')
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    def pose(slot,tick):
        if solver:solver.set(tracks[slot],tick);body=[m.copy()for m in solver.world]
        else:
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            action=bpy.data.actions[TAUNT[slot]['action']];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update();body=[A@rig.pose.bones[j['name']].matrix@rest[j['index']].inverted()@Ai@bind[j['index']]for j in profile['joints']];rig.animation_data.action=None
        if geometry:geometry.check(body,(slot,tick))
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(tuple(evaluated.matrix_world@v.co)for v in mesh.vertices);evaluated.to_mesh_clear()
        return np.asarray(points,float)
    samples={};maximum_repeat=0.
    for slot in slots:
        for tick in range(TAUNT[slot]['duration']+1):pose(slot,tick);samples[slot,tick]=cloud()
    for slot in reversed(slots):
        end=TAUNT[slot]['duration']
        for tick in(end,0,end//4,end//2,end*3//4,0):
            pose(slot,tick);error=float(np.abs(cloud()-samples[slot,tick]).max());maximum_repeat=max(maximum_repeat,error)
            if error>1e-5:raise ValueError('Source/packed frame depends on prior pose/order')
    points=np.concatenate(list(samples.values()));use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    direction=Vector(dict(front=(0,-6,.15),side=(6,0,.15),**{'three-quarter':(3,-6,1.1)})[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=np.asarray(rotation@Vector((1,0,0)));up=np.asarray(rotation@Vector((0,1,0)));xs=points@right;ys=points@up;center=(points.min(0)+points.max(0))/2;center+=right*((xs.min()+xs.max())/2-center@right)+up*((ys.min()+ys.max())/2-center@up);bpy.ops.object.camera_add(location=Vector(center)+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(float(xs.max()-xs.min()),float(ys.max()-ys.min()))*1.2;camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update()
    projection=[world_to_camera_view(scene,camera,Vector(p))for p in points];bounds=[min(p.x for p in projection),min(p.y for p in projection),max(p.x for p in projection),max(p.y for p in projection)];margin=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480
    evidence=dict(camera_matrix_world=[list(r)for r in camera.matrix_world],ortho_scale=camera.data.ortho_scale,normalized_bounds=bounds,minimum_margin_pixels=float(margin),required_margin_pixels=20,minimum_projected_depth=min(p.z for p in projection),all_integer_frames=len(samples),actual_evaluated_vertices=len(points),maximum_repeated_pose_error_m=maximum_repeat)
    if margin<20 or any(p.z<=0 for p in projection):args.output_dir.with_name(args.output_dir.name+'-projection-failed.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8');raise ValueError('Whole screen-acting sequence is cropped')
    args.output_dir.mkdir(parents=True);(args.output_dir/'projection-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8');records=[]
    for slot in slots:
        row=TAUNT[slot];end=row['duration'];phase_ticks=MARKERS[slot].values();ticks=sorted({0,end//4,end//2,end*3//4,end,*phase_ticks})if args.contacts else sorted(set(range(0,end+1,args.step))|{end}|set(phase_ticks))
        for tick in ticks:
            pose(slot,tick);path=(args.output_dir/f'{slot.lower()}-{tick:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(frame=tick,sequence_tick=tick,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path)))
    host=json.loads(args.host_preflight.read_text(encoding='utf-8'))
    if sha(args.host_preflight)!=report['host_preflight_sha256']or not host['full_host_package_verification_passed']or host['canonical177_RAW_sha256']!=report['canonical_package_sha256']:raise ValueError('Exact verified HOST image/package preflight required')
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Read-only preview changed saved source/qualified177 inputs')
    result=dict(source=str(source),source_sha256=sha(source),author_sha256=sha(args.study_dir/'authoring.json'),geometry_audit=str(args.audit.resolve()),geometry_audit_sha256=sha(args.audit),host_preflight_sha256=sha(args.host_preflight),native_clips=clip_hashes,source_fps=60,view=args.view,mode=args.mode,records=records,contacts_only=args.contacts,fixed_camera_across_selected_family=True,evaluated_all_integer_pose_samples=len(samples),minimum_vertex_margin_pixels=float(margin),maximum_repeated_pose_error_m=maximum_repeat,original_quiet_entry_acting=True,neutral_root_only_body_presentation=True,native_entry_status_and_audio_omitted=True,world_travel_and_audio_omitted=True,source_saved=False,meaning='Original grounded guard arrival/settle on actual selected MK4 source,90+30 native timeline. Neutral TransN means no actor world travel. TeleportFX, car, audio, stage/scheduler/GPU presentation are omitted. Native begin/facing/anchor proof is separate. No imported game-motion claim; not game footage.')
    if geometry:result.update(actual_native_faces=geometry.triangles,maximum_actual_native_vertex_error=geometry.maximum_vertex_error,maximum_native_bone_matrix_error=solver.maximum_bone_error)
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
