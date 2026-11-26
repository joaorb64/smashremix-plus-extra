"""Read-only fitted-source orthographic review, including the actual horse mesh."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);identity=hashlib.sha256(source.read_bytes()).hexdigest()
    scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    if not {'CuChariotHorse.L','CuChariotHorse.R','CuChariotWheel.L','CuChariotWheel.R'}<={o.name for o in meshes}:
        raise ValueError('Actual two-horse/two-wheel source fit required')
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.cycles.use_denoising=False;scene.cycles.max_bounces=1
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=768;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    graph=bpy.context.evaluated_depsgraph_get();cloud=[];objects=[]
    for obj in meshes:
        evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
        points=[evaluated.matrix_world@v.co for v in mesh.vertices];mesh.calc_loop_triangles()
        low=[min(p[i] for p in points) for i in range(3)];high=[max(p[i] for p in points) for i in range(3)]
        objects.append(dict(name=obj.name,triangles=len(mesh.loop_triangles),min=low,max=high,
                            source_part=obj.get('cu_source_part'),native_role=obj.get('cu_native_prop')))
        cloud.extend(points);evaluated.to_mesh_clear()
    low=Vector(tuple(min(p[i] for p in cloud) for i in range(3)))
    high=Vector(tuple(max(p[i] for p in cloud) for i in range(3)));center=(low+high)/2
    previews={}
    for name,direction in (('front',Vector((0,-1,0))),('side',Vector((1,0,0))),('mounted',Vector((3,-5,1.3)).normalized())):
        rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
        spanx=max(p.dot(right) for p in cloud)-min(p.dot(right) for p in cloud)
        spany=max(p.dot(up) for p in cloud)-min(p.dot(up) for p in cloud)
        target=center+right*((max(p.dot(right) for p in cloud)+min(p.dot(right) for p in cloud))/2-center.dot(right))+up*((max(p.dot(up) for p in cloud)+min(p.dot(up) for p in cloud))/2-center.dot(up))
        bpy.ops.object.camera_add(location=target+direction*max(6,(high-low).length*2))
        camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=max(spanx,spany*768/512)*1.15
        camera.rotation_euler=rotation.to_euler();scene.camera=camera
        image=(args.output_dir/(name+'.png')).resolve();scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
        previews[name]=dict(image=str(image),sha256=hashlib.sha256(image.read_bytes()).hexdigest())
        bpy.data.objects.remove(camera,do_unlink=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=identity:raise ValueError('Fit review changed source')
    rig=bpy.data.objects['HumanoidRig']
    report=dict(source=str(source.resolve()),source_sha256=identity,source_saved=False,frame=0,
        actor_source='recorded original warrior baseline; no acquired human game rip',
        prop_sources='actual Quaternius horse/Run, adapted Lotnik wheel/board/axle parts; new flat cart finish',
        actor_study_only=True,native_world_travel_or_collision_shown=False,
        object_bounds=objects,previews=previews,
        posed_native_joints={name:list(rig.matrix_world@rig.pose.bones[name].head) for name in ('hand.R','hand.L','foot.R','foot.L')})
    (args.output_dir/'fit-preview.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(source_sha256=identity,previews=list(previews),source_unchanged=True)))


if __name__=='__main__':main()
