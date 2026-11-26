"""Render the accepted saved classic head for native identity assets, read-only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir=args.output_dir.resolve();args.output_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath).resolve();before=hashlib.sha256(source.read_bytes()).hexdigest();scene=bpy.context.scene
    rig=bpy.data.objects['HumanoidRig'];rig.animation_data.action=bpy.data.actions['DRMUNDO_IDLE'];scene.frame_set(0)
    for obj in list(bpy.data.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render];use_native_unlit_surfaces(meshes)
    points=[];graph=bpy.context.evaluated_depsgraph_get()
    for obj in meshes:
        group=obj.vertex_groups.get('head')
        if group is None:continue
        evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
        points.extend(evaluated.matrix_world@mesh.vertices[v.index].co for v in obj.data.vertices
            if any(g.group==group.index and g.weight>.99 for g in v.groups));evaluated.to_mesh_clear()
    if not points:raise ValueError('Saved classic head geometry absent')
    low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)));center=(low+high)/2
    bpy.ops.object.camera_add(location=center+Vector((.15,-6,.05)));camera=bpy.context.object
    camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO'
    camera.data.ortho_scale=max(high.x-low.x,high.z-low.z)*1.20;scene.camera=camera
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=256
    scene.render.resolution_percentage=100;scene.render.film_transparent=True;scene.view_settings.view_transform='Standard'
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    output=args.output_dir/'classic-head.png';scene.render.filepath=str(output);bpy.ops.render.render(write_still=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Identity render changed source')
    (args.output_dir/'identity-render.json').write_text(json.dumps(dict(source=str(source),source_sha256=before,
        source_variant='classic-11.11',action='DRMUNDO_IDLE',frame=0,head_bounds=[list(low),list(high)],
        pixels=[256,256],source_preserved=True,live_gameplay_verified=False),indent=2)+'\n')
    print(json.dumps(dict(preview=str(output),source_preserved=True)))


if __name__=='__main__':main()
