"""Saved-source or actual741-face air preview, composing original hidden root once."""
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
from scripts.scorpion.air_data import AIR_MOTIONS,action_name
from scripts.scorpion.air_layout import split_body
from scripts.scorpion.native_pose import PackedPose,NativeGeometry
from scripts.scorpion.audit_specials import matrix
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--mode',choices=('source','packed'),default='source');ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--slots',default=','.join(AIR_MOTIONS));ap.add_argument('--contacts',action='store_true');ap.add_argument('--step',type=int,default=2);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output_dir.exists():raise FileExistsError('Preserve earlier preview attempts')
    report=json.loads((args.study_dir/'authoring.json').read_text(encoding='utf-8'));source=Path(report['candidate']);slots=args.slots.split(',')
    if sha(source)!=report['candidate_sha256']or not set(slots)<=AIR_MOTIONS.keys()or args.step<1 or any(sha(PACKAGE/n)!=h for n,h in report['canonical_package_sha256'].items()):raise ValueError('Frozen source/baseline or requested slots differ')
    native=json.loads(Path(report['native_preflight_path']).read_text(encoding='utf-8'))
    if not native['pass_all']or sha(report['native_preflight_path'])!=report['native_preflight_sha256']:raise ValueError('Actual native root/phase provider changed')
    native_rows={(r['slot'],r['frame'],r['initial_facing']):r for r in native['root_rows']};bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):raise ValueError('An original42 source Action changed')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));A=Matrix(profile['authoring_to_runtime']).to_4x4();Ai=A.inverted();rest=[rig.data.bones[j['name']].matrix_local.copy()for j in profile['joints']];bind=runtime_world_matrices(profile);tracks={};solver=geometry=None;scale=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    if args.mode=='packed':
        for slot in slots:
            body=(args.study_dir/'body-animations'/f'{slot}.bin').read_bytes();native_binary=(args.study_dir/'animations'/f'{slot}.bin').read_bytes();root=report['original_hidden_roots'].get(slot)
            if sha(args.study_dir/'body-animations'/f'{slot}.bin')!=report['animation_reports'][slot]['sha256']:raise ValueError('Frozen strict body clip differs')
            tracks[slot]=split_body(native_binary,body,bytes.fromhex(root['original_span_hex']))if root else decode_tracks(native_binary,26)
        solver=PackedPose(rig,profile);geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
        if geometry.triangles!=741:raise ValueError('Actual selected741 native faces required')
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    def pose(slot,tick):
        if solver:solver.set(tracks[slot],tick);body=[m.copy()for m in solver.world]
        else:
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            action=bpy.data.actions[action_name(slot)];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update();body=[A@rig.pose.bones[j['name']].matrix@rest[j['index']].inverted()@Ai@bind[j['index']]for j in profile['joints']];rig.animation_data.action=None
        prefix=Matrix.Identity(4);row=AIR_MOTIONS[slot]
        if row['root']=='XRotN':prefix=Matrix(matrix(native_rows[slot,tick,1]['actual_root_trs']).tolist())
        elif row['root']=='TransN':
            # Actual native carrier velocity is in worldX for initial facing+1.
            # Express its accumulated displacement back in modelZ after the
            # measured default1.05 TopN scale. It is applied here once only.
            trace=native_rows[slot,tick,1];prefix=Matrix.Translation((0,0,trace['cumulative_native_velocity_x']/scale))
        world=[prefix@m for m in body];desired=[Ai@world[i]@bind[i].inverted()@A@rest[i]for i in range(len(rest))]
        for joint in profile['joints']:
            i=joint['index'];parent=joint['parent'];rig.pose.bones[joint['name']].matrix_basis=rest[i].inverted()@desired[i]if parent is None else(rest[parent].inverted()@rest[i]).inverted()@desired[parent].inverted()@desired[i]
        bpy.context.view_layer.update()
        if geometry:geometry.check(world,(slot,tick))
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(tuple(evaluated.matrix_world@v.co)for v in mesh.vertices);evaluated.to_mesh_clear()
        return np.asarray(points,float)
    samples={};maximum_repeat=0.
    for slot in slots:
        for tick in range(AIR_MOTIONS[slot]['duration']+1):pose(slot,tick);samples[slot,tick]=cloud()
    for slot in reversed(slots):
        end=AIR_MOTIONS[slot]['duration']
        for tick in(end,0,end//4,end//2,end*3//4,0):
            pose(slot,tick);error=float(np.abs(cloud()-samples[slot,tick]).max());maximum_repeat=max(maximum_repeat,error)
            if error>1e-5:raise ValueError('Composed source/packed frame depends on prior pose/order')
    points=np.concatenate(list(samples.values()));use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    direction=Vector(dict(front=(0,-6,.15),side=(6,0,.15),**{'three-quarter':(3,-6,1.1)})[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=np.asarray(rotation@Vector((1,0,0)));up=np.asarray(rotation@Vector((0,1,0)));xs=points@right;ys=points@up;center=(points.min(0)+points.max(0))/2;center+=right*((xs.min()+xs.max())/2-center@right)+up*((ys.min()+ys.max())/2-center@up);bpy.ops.object.camera_add(location=Vector(center)+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(float(xs.max()-xs.min()),float(ys.max()-ys.min()))*1.2;camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update()
    projection=[world_to_camera_view(scene,camera,Vector(p))for p in points];bounds=[min(p.x for p in projection),min(p.y for p in projection),max(p.x for p in projection),max(p.y for p in projection)];margin=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480
    evidence=dict(camera_matrix_world=[list(r)for r in camera.matrix_world],ortho_scale=camera.data.ortho_scale,normalized_bounds=bounds,minimum_margin_pixels=float(margin),required_margin_pixels=20,minimum_projected_depth=min(p.z for p in projection),all_integer_frames=len(samples),actual_evaluated_vertices=len(points),maximum_repeated_pose_error_m=maximum_repeat)
    if margin<20 or any(p.z<=0 for p in projection):args.output_dir.with_name(args.output_dir.name+'-projection-failed.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8');raise ValueError('Whole composed motion family is cropped')
    args.output_dir.mkdir(parents=True);(args.output_dir/'projection-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8');records=[]
    for slot in slots:
        end=AIR_MOTIONS[slot]['duration'];phase_ticks=report['animation_reports'][slot]['markers'].values();ticks=sorted({0,end//4,end//2,end*3//4,end,*phase_ticks})if args.contacts else sorted(set(range(0,end+1,args.step))|{end,*phase_ticks})
        for tick in ticks:
            pose(slot,tick);path=(args.output_dir/f'{slot.lower()}-{tick:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(frame=tick,sequence_tick=tick,action=slot,slot=slot,source_frame=tick,image=str(path),sha256=sha(path)))
    if sha(source)!=report['candidate_sha256']:raise ValueError('Read-only preview changed saved source')
    result=dict(source=str(source),source_sha256=sha(source),source_fps=60,view=args.view,mode=args.mode,records=records,contacts_only=args.contacts,fixed_camera_across_selected_family=True,evaluated_all_integer_pose_samples=len(samples),minimum_vertex_margin_pixels=float(margin),maximum_repeated_pose_error_m=maximum_repeat,original_XRotN_composed_exactly_once=True,original_TransN_native_velocity_integrated_once=True,air_world_translation_omitted=True,ordinary_jump_gravity_and_stage_omitted=True,source_saved=False,meaning='Original actor study. Actual original hidden-root rotation/moving pivot and RunTurn carrier included once. Native jump world travel/terrain/camera are omitted; no game-footage claim.')
    if geometry:result.update(actual_native_faces=geometry.triangles,maximum_actual_native_vertex_error=geometry.maximum_vertex_error,maximum_native_bone_matrix_error=solver.maximum_bone_error)
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
