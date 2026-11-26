"""Read-only front/side/detail and source Action review of the visual candidate.

Uses exported byte colors (Raw emission), not flattering studio illumination.
Never writes native identity files or the source scene. Use heavy_resource.py.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.cu_chulainn.render_signatures import sync_props


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--action',default='CUCHULAINN_IDLE');ap.add_argument('--frames',default='0')
    ap.add_argument('--width',type=int,default=720);ap.add_argument('--height',type=int,default=900)
    ap.add_argument('--views',default='front,side,three-quarter,head')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);digest=hashlib.sha256(source.read_bytes()).hexdigest()
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    action=bpy.data.actions[args.action];rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    scene.frame_set(0);sync_props(scene);bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    use_native_unlit_surfaces(meshes)
    # RSP colors are bytes. Raw emission reproduces their numeric RGB values;
    # Standard would add an extra display transfer to these flat source colors.
    scene.view_settings.view_transform='Raw'
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=1
    scene.cycles.use_denoising=False;scene.cycles.max_bounces=1
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.resolution_x=args.width;scene.render.resolution_y=args.height;scene.render.resolution_percentage=100
    scene.render.film_transparent=False;scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.065,.076,.09,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=1
    for obj in list(scene.objects):
        if obj.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(obj,do_unlink=True)
    frames=[int(x) for x in args.frames.split(',')];records=[]
    for frame in frames:
        scene.frame_set(frame);sync_props(scene);bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get();cloud=[]
        # Frame the fighter, independent of how far the spear extends.
        for name in ('CuChulainnOriginalWarrior','CuChulainnVisualShield'):
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            cloud.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
        low=Vector(tuple(min(p[i] for p in cloud) for i in range(3)));high=Vector(tuple(max(p[i] for p in cloud) for i in range(3)));center=(low+high)/2
        for view,direction in (('front',Vector((0,-1,0))),('side',Vector((1,0,0))),('three-quarter',Vector((2,-5,.55)).normalized()),('head',Vector((0,-1,.025)).normalized())):
            if view not in args.views.split(','):continue
            target=center.copy();scale=max(high.z-low.z,(high.x-low.x)*args.height/args.width)*1.12
            if view=='head':
                target=rig.pose.bones['head'].head.copy()+Vector((0,-.01,.075));scale=.46
                scene.render.film_transparent=True
            else:scene.render.film_transparent=False
            rotation=(-direction).to_track_quat('-Z','Y');bpy.ops.object.camera_add(location=target+direction*7)
            camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
            path=(args.output_dir/f'{view}-{frame:03}.png').resolve();scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            records.append(dict(view=view,action=args.action,frame=frame,path=str(path),image=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            bpy.data.objects.remove(camera,do_unlink=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Read-only preview changed source')
    report=dict(source=str(source),source_sha256=digest,source_saved=False,action=args.action,records=records,
        material_mode='raw native-byte RGB, baked authored surface shading; no added light',gameplay_verified=False)
    (args.output_dir/'visual-review.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
