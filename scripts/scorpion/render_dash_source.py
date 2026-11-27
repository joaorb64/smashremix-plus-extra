"""Read-only source dash study; native inherited TransN/world carry omitted."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--study-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--view',choices=('front','side','three-quarter'),default='side');ap.add_argument('--contacts',action='store_true');ap.add_argument('--step',type=int,default=2);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    report=json.loads((args.study_dir/'authoring.json').read_text());source=Path(report['candidate']);before=hashlib.sha256(source.read_bytes()).hexdigest()
    if before!=report['candidate_sha256']:raise ValueError('Source candidate changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];meshes=[o for o in scene.objects if o.type=='MESH'and not o.hide_render]
    def pose(tick):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update();action=bpy.data.actions['SCORPION_DASH_ATTACK'];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update()
    def cloud():
        graph=bpy.context.evaluated_depsgraph_get();points=[]
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();points.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
        return points
    ticks=[0,5,8,13,20,40]if args.contacts else sorted(set(range(0,41,args.step))|{40});points=[]
    for tick in range(41):pose(tick);points.extend(cloud())
    for tick in [*reversed(ticks),*ticks]:pose(tick);points.extend(cloud())
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=480;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    direction=Vector(dict(front=(0,-6,.15),side=(6,0,.15),**{'three-quarter':(3,-6,1.1)})[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0));xs=[p.dot(right)for p in points];ys=[p.dot(up)for p in points];center=Vector(tuple((min(p[i]for p in points)+max(p[i]for p in points))/2 for i in range(3)));center+=right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
    bpy.ops.object.camera_add(location=center+direction*6);camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.2;camera.rotation_euler=rotation.to_euler();scene.camera=camera;args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for order,tick in enumerate(ticks):
        pose(tick);projection=[world_to_camera_view(scene,camera,p)for p in cloud()];bounds=[min(p.x for p in projection),min(p.y for p in projection),max(p.x for p in projection),max(p.y for p in projection)];margin=min(bounds[0],bounds[1],1-bounds[2],1-bounds[3])*480
        if margin<20 or any(p.z<=0 for p in projection):raise ValueError('Actual source dash framing failed')
        path=(args.output_dir/f'frame-{order:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);records.append(dict(frame=tick,sequence_tick=tick,action='DASH_ATTACK',slot='DASH_ATTACK',source_frame=tick,image=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),margin_pixels=margin))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Source preview saved/changed input')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(dict(source=str(source),source_sha256=before,source_fps=60,view=args.view,records=records,minimum_vertex_margin_pixels=min(r['margin_pixels']for r in records),source_saved=False,
        meaning='Original actor-only40tick source forearm/palm. Actual inherited TransN0..1136.75native is preserved separately and OMITTED here; native world carry/terrain/gameplay not simulated.'),indent=2)+'\n')


if __name__=='__main__':main()
