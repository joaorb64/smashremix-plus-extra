"""Read-only actual gamekorp baseline inventory and whole fitted front/side views."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);sha=hashlib.sha256(source.read_bytes()).hexdigest();scene=bpy.context.scene
    rig=bpy.data.objects['HumanoidRig'];rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0);meshes=[o for o in scene.objects if o.type=='MESH'];cloud=[];records=[]
    for obj in meshes:
        obj.data.calc_loop_triangles();records.append(dict(object=obj.name,vertices=len(obj.data.vertices),triangles=len(obj.data.loop_triangles),
            owner_groups=list(obj.vertex_groups.keys()),materials=[m.name for m in obj.data.materials]))
        cloud.extend(obj.matrix_world@v.co for v in obj.data.vertices)
    images=[dict(name=i.name,dimensions=list(i.size),packed=i.packed_file is not None,
        packed_sha256=hashlib.sha256(i.packed_file.data).hexdigest() if i.packed_file else None) for i in bpy.data.images if i.source!='RENDER_RESULT']
    actions=[dict(name=a.name,range=list(a.frame_range),markers=[(m.name,m.frame) for m in a.pose_markers]) for a in bpy.data.actions]
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=1;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    low=Vector(tuple(min(p[i] for p in cloud) for i in range(3)));high=Vector(tuple(max(p[i] for p in cloud) for i in range(3)));center=(low+high)/2;views={}
    for name,direction in (('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
        rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
        xs=[p.dot(right) for p in cloud];ys=[p.dot(up) for p in cloud]
        target=center+right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
        bpy.ops.object.camera_add(location=target+direction*6);camera=bpy.context.object;camera.data.type='ORTHO'
        camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.15;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        output=(args.output_dir/(name+'.png')).resolve();scene.render.filepath=str(output);bpy.ops.render.render(write_still=True)
        views[name]=dict(path=str(output),sha256=hashlib.sha256(output.read_bytes()).hexdigest());bpy.data.objects.remove(camera,do_unlink=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:raise ValueError('Read-only source audit changed source')
    report=dict(source=str(source.resolve()),source_sha256=sha,source_saved=False,meshes=records,images=images,actions=actions,
        native_rest_bones=len(rig.data.bones),idle='Baseline uses inherited native Captain idle, no authored installed idle; preserve that binding',
        provenance='Actual gamekorp CC0 fitted body/diffuse; original spear/shield; no source rig or motion',views=views)
    (args.output_dir/'source-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(source_sha256=sha,views=list(views),source_unchanged=True)))


if __name__=='__main__':main()
