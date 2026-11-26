"""Render actual saved Mises motions; packed mode reads their real FigaTrees."""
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
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.mises.native_pose import PackedPose,NativeGeometry


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--slots',default='NSP_GROUND,NSP_AIR,USP_GROUND,USP_AIR,FALL_SPECIAL,LANDING_SPECIAL')
    p.add_argument('--views',default='side,three-quarter');p.add_argument('--contacts-only',action='store_true');p.add_argument('--step',type=int,default=3);p.add_argument('--packed',action='store_true')
    p.add_argument('--frames',help='Explicit integer phase frames for a bounded diagnostic')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();report=json.loads((folder/'authoring.json').read_text());source=Path(report['candidate'])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    if sha(source)!=report['candidate_sha256']:raise ValueError('Candidate differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=load_profile(PACKAGE/'profile.json')
    if scene_fingerprint()!=report['preserved_assets'] or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):raise ValueError('Saved source changed original assets/idle')
    slots=a.slots.split(',');tracks={}
    for slot in slots:
        entry=report['animation_reports'][slot];binary,export=export_action(profile,rig,bpy.data.actions['MISES_'+slot],loop=entry['loop'])
        if sha(folder/'animations'/f'{slot}.bin')!=export['sha256']:raise ValueError('Saved source differs from actual packed '+slot)
        tracks[slot]=decode_tracks(binary,len(profile['joints']))
    packed_solver=PackedPose(rig,profile) if a.packed else None
    native_geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig) if a.packed else None
    def pose(slot,frame):
        if not a.packed:
            rig.animation_data.action=bpy.data.actions['MISES_'+slot];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(frame);return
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
        entry=report['animation_reports'][slot]
        for frame in range(0,entry['duration_ticks']+1):
            pose(slot,frame);graph=bpy.context.evaluated_depsgraph_get()
            for obj in scene.objects:
                if obj.type=='MESH':
                    evaluated=obj.evaluated_get(graph);points.extend(evaluated.matrix_world@Vector(v) for v in evaluated.bound_box)
                    mesh=evaluated.to_mesh();actual_points.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
    if a.packed:
        # Scrambled/repeated samples must equal the chronological framing pass.
        for slot in reversed(slots):
            entry=report['animation_reports'][slot]
            for frame in (entry['duration_ticks'],0,*reversed(list(entry['markers'].values())),0):pose(slot,frame)
    output=folder/('packed-review' if a.packed else 'source-review');output.mkdir(exist_ok=True);records=[];projection=[]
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
            entry=report['animation_reports'][slot];duration=entry['duration_ticks'];markers=entry['markers'];frames=sorted({0,duration,*markers.values(),duration//3,duration*2//3}) if a.contacts_only else sorted(set(range(0,duration+1,a.step))|{duration,*markers.values()})
            if a.frames:frames=[int(f) for f in a.frames.split(',')]
            if any(not 0<=f<=duration for f in frames):raise ValueError('Diagnostic frame outside clip')
            for frame in frames:
                pose(slot,frame);path=output/f'{slot.lower()}-{view}-{frame:03}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                records.append(dict(slot=slot,frame=frame,view=view,path=str(path),mode='packed' if a.packed else 'saved source'))
    if sha(source)!=report['candidate_sha256']:raise ValueError('Preview changed editable candidate')
    (output/'preview.json').write_text(json.dumps(dict(records=records,candidate_sha256=sha(source),source_fps=60,contacts_only=a.contacts_only or bool(a.frames),step=a.step,
        fixed_camera_across_selected_clips=True,actual_geometry_projection=projection,
        packed_reconstruction=dict(triangles_verified_in_actual_native=native_geometry.triangles,maximum_bone_matrix_error=packed_solver.maximum_bone_error,
            maximum_actual_native_vertex_error=native_geometry.maximum_vertex_error,repeated_scrambled_order_error=native_geometry.repeat_error,
            native_vertex_geometry_used_in_memory=True,coordinate_space='native model space before engine TopN') if a.packed else None,
        gameplay_travel_not_simulated=True,shading_approximation=True,game_footage=False),indent=2)+'\n')


if __name__=='__main__':main()
