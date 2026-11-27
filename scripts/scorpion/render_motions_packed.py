"""Actual native741-face8-motion preview; external native world/facing omitted."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.append(str(ROOT/'.venv/Lib/site-packages'))
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.scorpion.motion_data import MOTIONS,action_name,markers
from scripts.scorpion.source_contract import PACKAGE,assert_preserved,action_fingerprint,sha
from scripts.scorpion.native_pose import PackedPose,NativeGeometry
from scripts.blitz_humanoid.animation import decode_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--contacts',action='store_true');ap.add_argument('--slots',default=','.join(MOTIONS));ap.add_argument('--step',type=int,default=2);ap.add_argument('--dash-run',action='store_true');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output_dir.exists():raise FileExistsError('Keep earlier preview evidence')
    report=json.loads((args.study_dir/'authoring.json').read_text());source=Path(report['candidate']);source_hash=sha(source)
    if source_hash!=report['candidate_sha256']:raise ValueError('Reviewed motion source changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in report['preserved_actions'].items()):raise ValueError('An old34 source Action changed')
    slots=['DASH','RUN']if args.dash_run else args.slots.split(',')
    if args.dash_run and(args.contacts or args.step!=1 or report.get('dash_transition_refinement',{}).get('actual_native_run_threshold')!=16.):raise ValueError('Actual16-tick Dash-to-Run sequence requires reviewed join and all ticks/step1')
    if not set(slots)<=MOTIONS.keys()or args.step<1:raise ValueError('Unknown source motion/nonpositive step')
    meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    profile=json.loads((PACKAGE/'profile.json').read_text());tracks={}
    for slot in slots:
        path=args.study_dir/'animations'/f'{slot}.bin'
        if sha(path)!=report['animation_reports'][slot]['sha256']:raise ValueError('Reviewed native motion BIN changed')
        tracks[slot]=decode_tracks(path.read_bytes(),26)
    solver=PackedPose(rig,profile);geometry=NativeGeometry(profile,(PACKAGE/'character.bin').read_bytes(),rig)
    if geometry.triangles!=741:raise ValueError('Actual741 body faces required')
    def pose(slot,tick):
        solver.set(tracks[slot],tick);geometry.check(solver.world,(slot,tick));bpy.context.view_layer.update()
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(tuple(evaluated.matrix_world@v.co)for v in mesh.vertices);evaluated.to_mesh_clear()
        return np.asarray(points,float)
    samples={};maximum_repeat=0.
    for slot in slots:
        for tick in range(MOTIONS[slot]['duration']+1):pose(slot,tick);samples[slot,tick]=cloud()
    for slot in reversed(slots):
        end=MOTIONS[slot]['duration']
        for tick in (end,0,end//4,end//2,end*3//4,0):
            pose(slot,tick);error=float(np.abs(cloud()-samples[slot,tick]).max());maximum_repeat=max(maximum_repeat,error)
            if error>1e-5:raise ValueError('Packed frame depends on prior pose/order')
    points=np.concatenate(list(samples.values()));use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    direction=Vector(dict(front=(0,-6,.15),side=(6,0,.15),**{'three-quarter':(3,-6,1.1)})[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=np.asarray(rotation@Vector((1,0,0)));up=np.asarray(rotation@Vector((0,1,0)));xs=points@right;ys=points@up;center=(points.min(0)+points.max(0))/2;center+=right*((xs.min()+xs.max())/2-center@right)+up*((ys.min()+ys.max())/2-center@up)
    bpy.ops.object.camera_add(location=Vector(center)+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(float(xs.max()-xs.min()),float(ys.max()-ys.min()))*1.2;camera.rotation_euler=rotation.to_euler();scene.camera=camera;bpy.context.view_layer.update()
    projection=[world_to_camera_view(scene,camera,Vector(p))for p in points];bounds=[min(p.x for p in projection),min(p.y for p in projection),max(p.x for p in projection),max(p.y for p in projection)];margin=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480
    projection_evidence=dict(camera_matrix_world=[list(r)for r in camera.matrix_world],ortho_scale=camera.data.ortho_scale,normalized_bounds=bounds,minimum_margin_pixels=float(margin),required_margin_pixels=20,minimum_projected_depth=min(p.z for p in projection),all_integer_frames=len(samples),actual_evaluated_vertices=len(points),explicit_camera_dependency_update=True)
    if margin<20 or any(p.z<=0 for p in projection):
        args.output_dir.parent.mkdir(parents=True,exist_ok=True);args.output_dir.with_name(args.output_dir.name+'-projection-failed.json').write_text(json.dumps(projection_evidence,indent=2)+'\n');raise ValueError('Whole evaluated motion family/source frame cropped: '+str(projection_evidence))
    args.output_dir.mkdir(parents=True);(args.output_dir/'projection-evidence.json').write_text(json.dumps(projection_evidence,indent=2)+'\n');records=[]
    sequence=[]
    if args.dash_run:sequence=[('DASH',t,t,'DASH_TO_RUN')for t in range(16)]+[('RUN',t,16+t,'DASH_TO_RUN')for t in range(21)]
    else:
        for slot in slots:
            end=MOTIONS[slot]['duration'];phase_ticks=report['animation_reports'][slot]['markers'].values();ticks=sorted({0,end//4,end//2,end*3//4,end,*phase_ticks})if args.contacts else sorted(set(range(0,end+1,args.step))|{end,*phase_ticks});sequence.extend((slot,t,t,slot)for t in ticks)
    for slot,tick,sequence_tick,action in sequence:
        pose(slot,tick);path=(args.output_dir/f'{action.lower()}-{sequence_tick:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(frame=sequence_tick,sequence_tick=sequence_tick,action=action,slot=slot,source_frame=tick,image=str(path),sha256=sha(path)))
    if sha(source)!=source_hash:raise ValueError('Read-only preview changed source')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(dict(source=str(source),source_sha256=source_hash,source_fps=60,view=args.view,records=records,contacts_only=args.contacts,fixed_camera_across_selected_family=True,
        evaluated_all_integer_pose_samples=len(samples),actual_evaluated_vertex_samples=len(points),minimum_vertex_margin_pixels=float(margin),required_margin_pixels=20,maximum_repeated_pose_error_m=maximum_repeat,actual_native_run_switch_tick=16 if args.dash_run else None,sequence_duration_ticks=36 if args.dash_run else None,
        meaning='Actual741-face decoded native actor-only ground gait/neutral/brake/turn. Native world movement, native Turn facing switch, terrain and air transitions are OMITTED; these are not game footage.',source_saved=False,mode='actual packed native25-body tree/ordinary26 source codec',actual_native_faces=geometry.triangles,maximum_native_bone_matrix_error=solver.maximum_bone_error,maximum_actual_native_vertex_error=geometry.maximum_vertex_error,maximum_native_repeated_vertex_error=geometry.repeat_error),indent=2)+'\n')


if __name__=='__main__':main()
