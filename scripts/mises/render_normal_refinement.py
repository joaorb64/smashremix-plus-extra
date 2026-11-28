"""Render saved25 Mises normal refinement and exact existing-reader CUBIC poses."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector,Euler

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
from scripts.mises.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import pack_pose,unpack_pose
from scripts.mises.cubic_interval import BITS
from scripts.mises.attack_data import ATTACKS
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.mises.native_pose import PackedPose,NativeGeometry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-study','normals-study','dtilt-study','body-study','output-dir'):
        p.add_argument('--'+name,type=Path,required=True)
    for name in ('source-sha256','normals-report-sha256','dtilt-report-sha256','body-report-sha256'):
        p.add_argument('--'+name,required=True)
    p.add_argument('--slots',default='JAB_1,JAB_2,FTILT_HIGH,FTILT,FTILT_LOW,UTILT,DTILT_CROUCH')
    p.add_argument('--views',default='front,side');p.add_argument('--contacts-only',action='store_true')
    p.add_argument('--step',type=int,default=1);p.add_argument('--packed',action='store_true')
    p.add_argument('--frames',help='Explicit diagnostic frames; never a full movie claim')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();folder.mkdir(parents=True,exist_ok=True)
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole heavy lease required')
    report=json.loads((a.source_study/'authoring.json').read_text());source=Path(report['candidate'])
    normals_path=a.normals_study/'source-packed-quarter.json';normals=json.loads(normals_path.read_text())
    dt_path=a.dtilt_study/'source-packed-quarter.json';dtilt=json.loads(dt_path.read_text())
    body_path=a.body_study/'body-hurtboxes.json';body=json.loads(body_path.read_text())
    if (sha(source)!=a.source_sha256 or report['candidate_sha256']!=a.source_sha256 or
            report['schema']!='mises-appended25-owned-CrouchWait-DTilt-source-v1' or
            not report['saved_readback_passed']or report['total_editable_Actions']!=25 or
            not report['all26_start_recovery_final_channels_match_actual_CrouchWait']):
        raise ValueError('Actual saved25 matched ownCrouchWait source required')
    if (sha(normals_path)!=a.normals_report_sha256 or not normals['fitting_completed']or not normals['pass_codec_geometry']or
            len(normals['quarter_poses'])!=879 or normals['candidate_sha256']!=report['original24_source_sha256'] or
            sha(body_path)!=a.body_report_sha256 or not body['pass_all']or body['actual_pose_rows']!=1267 or
            body['candidate_source_sha256']!=report['original24_source_sha256']or body['full879_report_sha256']!=sha(normals_path)or
            sha(dt_path)!=a.dtilt_report_sha256 or not dtilt['fitting_completed']or not dtilt['pass_all_original_physical_guards']or
            len(dtilt['quarter_poses'])!=145 or dtilt['candidate_sha256']!=a.source_sha256 or
            dtilt['actual_body_main_sha256']!=body['candidate_main_sha256']or sha(a.body_study/'main.bin')!=body['candidate_main_sha256']):
        raise ValueError('Actual same-source879/1267/145 geometry/support/body/book gates required')
    before=report['complete_package_RAW_before']
    if len(before)!=27 or any(sha(PACKAGE/n)!=h for n,h in before.items()):raise ValueError('Protected physical27 changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    profile=load_profile(PACKAGE/'profile.json')
    if scene_fingerprint()!=report['preserved_assets']or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):
        raise ValueError('Saved25 source changed original24/body/book/rig')
    slots=a.slots.split(',');allowed={'JAB_1','JAB_2','FTILT_HIGH','FTILT','FTILT_LOW','UTILT','DTILT_CROUCH'}
    if not slots or len(set(slots))!=len(slots)or not set(slots)<=allowed or a.step<1:
        raise ValueError('Explicit bounded refined normal slots required')
    entries={};tracks={}
    class IntegerTrack:
        def __init__(self,poses):self.poses=poses
        def sample(self,frame):
            if int(frame)!=frame or not 0<=frame<len(self.poses):raise ValueError('Full movies use actual integer native ticks')
            return self.poses[int(frame)]
    for slot in slots:
        proof,study=(dtilt,a.dtilt_study)if slot=='DTILT_CROUCH'else(normals,a.normals_study)
        entry=proof['clips'][slot];path=study/'animations'/(slot+'.bin');surface=study/(slot+'-actual-quarter-surfaces.npz')
        if sha(path)!=entry['sha256']or sha(surface)!=entry['surface_npz_sha256']:raise ValueError('Actual fitted packet/surface archive changed')
        values=np.load(surface,allow_pickle=False)['local_native_values'];binary=path.read_bytes();tracks[slot]={}
        duration=entry['duration'];name=report['animation_report']['action']if slot=='DTILT_CROUCH'else'MISES_'+slot+'_PLANTED'
        entries[slot]=dict(action=name,duration_ticks=duration,markers=entry['markers'],loop=False)
        if name not in bpy.data.actions:raise ValueError('Actual saved25 lacks the bound source Action')
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4;poses,end=FT.simulate16(binary,pointer,duration+1)
            matrix=np.array([[pose[b]for b in BITS]for pose in poses])
            if end!=duration or not np.array_equal(matrix,values[::4,j]):raise ValueError('Existing independent CUBIC reader changed an exact integer endpoint')
            tracks[slot][j]=IntegerTrack([pack_pose(pose)for pose in matrix])
    packed_solver=PackedPose(rig,profile) if a.packed else None
    native_geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig) if a.packed else None
    def pose(slot,frame):
        if not a.packed:
            rig.animation_data.action=bpy.data.actions[entries[slot]['action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(frame);return
        packed_solver.set(tracks[slot],frame);native_geometry.check(packed_solver.world,(slot,frame))
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    for material in bpy.data.materials:
        nodes=material.node_tree.nodes;surface=nodes.get('Principled BSDF');emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=surface.inputs['Base Color'].default_value[:]
        material.node_tree.links.new(emission.outputs[0],nodes.get('Material Output').inputs['Surface'])
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=320;scene.render.resolution_y=400;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    camera=bpy.data.objects.new('MisesMotionCamera',bpy.data.cameras.new('MisesMotionCamera'));scene.collection.objects.link(camera);camera.data.type='ORTHO';camera.data.sensor_fit='VERTICAL';scene.camera=camera
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    points=[];actual_points=[]
    for slot in slots:
        entry=entries[slot]
        for frame in range(0,entry['duration_ticks']+1):
            pose(slot,frame);graph=bpy.context.evaluated_depsgraph_get()
            for obj in scene.objects:
                if obj.type=='MESH':
                    evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(v) for v in evaluated.bound_box)
                    mesh=evaluated.to_mesh();actual_points.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
    if a.packed:
        # Scrambled/repeated samples must equal the chronological framing pass.
        for slot in reversed(slots):
            entry=entries[slot]
            for frame in (entry['duration_ticks'],0,*reversed(list(entry['markers'].values())),0):pose(slot,frame)
    output=folder/('packed-review' if a.packed else 'source-review');output.mkdir(exist_ok=False);records=[];projection=[]
    for view in a.views.split(','):
        direction=Vector((6,-.2,.3) if view=='side' else (3,-5.5,.6) if view=='three-quarter' else (0,-6,.2)).normalized();right=direction.cross(Vector((0,0,1))).normalized();up=right.cross(direction)
        lowh,highh=min(p.dot(right) for p in points),max(p.dot(right) for p in points);lowv,highv=min(p.dot(up) for p in points),max(p.dot(up) for p in points)
        center=right*((lowh+highh)/2)+up*((lowv+highv)/2);camera.location=center+direction*8;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=max(highv-lowv,(highh-lowh)*400/320)*1.12
        bpy.context.view_layer.update();inverse_camera=np.asarray(camera.matrix_world.inverted());cloud=np.asarray(actual_points)
        local=cloud@inverse_camera[:3,:3].T+inverse_camera[:3,3];frame=camera.data.view_frame(scene=scene)
        minx,maxx=min(v.x for v in frame),max(v.x for v in frame);miny,maxy=min(v.y for v in frame),max(v.y for v in frame)
        pixels=np.stack(((local[:,0]-minx)/(maxx-minx)*320,(local[:,1]-miny)/(maxy-miny)*400),axis=1)
        low=pixels.min(0);high=pixels.max(0);margin=min(*low,320-high[0],400-high[1])
        if margin<2 or np.any(local[:,2]>=0):raise ValueError(f'Actual evaluated {view} geometry is cropped: {margin}px margin')
        projection.append(dict(view=view,actual_evaluated_vertex_samples=len(actual_points),scope='all integer frames of every selected clip',
            image_bounds=dict(min=low.tolist(),max=high.tolist()),minimum_margin_pixels=float(margin),required_margin_pixels=2))
        for slot in slots:
            entry=entries[slot];duration=entry['duration_ticks'];markers=entry['markers'];frames=sorted({0,duration,*markers.values(),duration//3,duration*2//3}) if a.contacts_only else sorted(set(range(0,duration+1,a.step))|{duration,*markers.values()})
            if a.frames:frames=[int(f) for f in a.frames.split(',')]
            if any(not 0<=f<=duration for f in frames):raise ValueError('Diagnostic frame outside clip')
            for frame in frames:
                pose(slot,frame);path=output/f'{slot.lower()}-{view}-{frame:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                records.append(dict(slot=slot,frame=frame,view=view,path=str(path),sha256=sha(path),mode='packed' if a.packed else 'saved source'))
    if sha(source)!=report['candidate_sha256']or any(sha(PACKAGE/n)!=h for n,h in before.items()):raise ValueError('Preview changed editable candidate/canonical27')
    (output/'preview.json').write_text(json.dumps(dict(records=records,candidate_sha256=sha(source),source_fps=60,contacts_only=a.contacts_only or bool(a.frames),step=a.step,
        fixed_camera_across_selected_clips=True,actual_geometry_projection=projection,
        source_actions={slot:entry['action']for slot,entry in entries.items()},all_selected_animations_finite=True,
        normals_report_sha256=sha(normals_path),dtilt_report_sha256=sha(dt_path),body_report_sha256=sha(body_path),
        actual_registered_resources=9,protected_physical_package_files=27,new_native_bindings_not_installed=True,
        packed_reconstruction=dict(triangles_verified_in_actual_native=native_geometry.triangles,maximum_bone_matrix_error=packed_solver.maximum_bone_error,
            maximum_actual_native_vertex_error=native_geometry.maximum_vertex_error,repeated_scrambled_order_error=native_geometry.repeat_error,
            native_vertex_geometry_used_in_memory=True,coordinate_space='native model space before engine TopN') if a.packed else None,
        gameplay_travel_not_simulated=True,shading_approximation=True,game_footage=False),indent=2)+'\n')


if __name__=='__main__':main()
