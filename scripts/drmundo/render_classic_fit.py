"""Full-frame front/side review of a saved classic candidate, without saving."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blend',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--action');p.add_argument('--frame',type=float,default=0);p.add_argument('--stem',default='classic-fit')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=args.blend.resolve();before=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
    rig.animation_data.action=None
    for track in rig.animation_data.nla_tracks:track.mute=True
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    if args.action:
        action=bpy.data.actions[args.action];rig.animation_data.action=action
        if action.slots:rig.animation_data.action_slot=action.slots[0]
    scene.frame_set(int(args.frame),subframe=args.frame%1);bpy.context.view_layer.update()
    meshes=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
    use_native_unlit_surfaces(meshes)
    graph=bpy.context.evaluated_depsgraph_get()
    points=[obj.evaluated_get(graph).matrix_world@Vector(v) for obj in meshes for v in obj.evaluated_get(graph).bound_box]
    low=Vector(tuple(min(p[i] for p in points) for i in range(3)));high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center=(low+high)/2;scale=max(high-low)*1.18
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.05,1)
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale;scene.camera=camera
    args.output_dir=args.output_dir.resolve();args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for view,direction in (('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
        camera.location=center+direction*max(8,scale*3)
        camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        path=args.output_dir/f'{args.stem}-{view}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        records.append(dict(view=view,path=str(path)))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Preview changed saved candidate')
    manifest='fit-preview.json' if args.stem=='classic-fit' else args.stem+'-preview.json'
    (args.output_dir/manifest).write_text(json.dumps(dict(blend_sha256=before,action=args.action,frame=args.frame,
        bounds=dict(min=list(low),max=list(high)),orthographic_span=scale,source_preserved=True,
        live_gameplay_verified=False,records=records),indent=2)+'\n')


if __name__=='__main__':main()
