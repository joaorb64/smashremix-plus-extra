"""Read-only owned Action preview with the same prop-visibility state contract.

Horse Run/wheels are editable source motion; native export uses three exact
sampled phases. No flying spear, native world translation or collision is
composited into this actor/prop study.
"""
import json
import argparse
import hashlib
import math
import os
from pathlib import Path
import sys
import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn.signature_data import SPEAR_RELEASE,MOUNT_SHOW,MOUNT_HIDE


def presentation(action,frame):
    slot=action.removeprefix('CUCHULAINN_')
    vehicle=(slot=='MOUNT_RUN' or slot=='MOUNT_START' and frame>=MOUNT_SHOW or slot=='MOUNT_END' and frame<MOUNT_HIDE)
    lance=slot in ('MOUNT_START','MOUNT_RUN') or slot=='MOUNT_END' and frame<MOUNT_HIDE
    sword=slot in ('SWORD_GROUND','SWORD_AIR')
    spear=not(lance or sword or slot in ('SPEAR_GROUND','SPEAR_AIR') and frame>=SPEAR_RELEASE)
    return dict(vehicle=vehicle,mounted_lance=lance,sword=sword,baseline_spear=spear)


@persistent
def sync_props(scene,*unused):
    rig=bpy.data.objects.get('HumanoidRig');action=rig.animation_data.action if rig and rig.animation_data else None
    if action is None:return
    shown=presentation(action.name,scene.frame_current+scene.frame_subframe)
    for obj in scene.objects:
        role=obj.get('cu_native_prop')
        if role:obj.hide_render=not shown[role if role in ('mounted_lance','sword') else 'vehicle']
    bpy.data.objects['CuChulainnVisualSpear'].hide_render=not shown['baseline_spear']


def main():
    from scripts.render_action_preview import use_native_unlit_surfaces
    ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--action',required=True)
    ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--step',type=int,default=2)
    ap.add_argument('--width',type=int,default=640);ap.add_argument('--height',type=int,default=480)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    if min(args.step,args.width,args.height)<1:raise ValueError('Positive preview dimensions/step required')
    source=args.blend.resolve();identity=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.app.handlers.frame_change_post.append(sync_props)
    try:
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[args.action];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        start,end=action.frame_range;frames=list(range(math.ceil(start),math.floor(end)+1,args.step))
        if not frames or frames[-1]!=end:frames.append(float(end))
        if not 2<=len(frames)<=120:raise ValueError('Bounded2..120frame source preview required')
        # Include props hidden at the initial source frame. Visibility changes
        # with native state timing, so an initial-only mesh list crops horses.
        originals={'CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield'}
        meshes=[o for o in scene.objects if o.type=='MESH' and (o.name in originals or o.get('cu_native_prop'))]
        use_native_unlit_surfaces(meshes)
        for obj in list(scene.objects):
            if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
        scene.cycles.use_denoising=False;scene.cycles.max_bounces=1
        scene.render.threads_mode='FIXED';scene.render.threads=2
        scene.render.resolution_x=args.width;scene.render.resolution_y=args.height;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
        scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
        scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
        cloud=[]
        for frame in frames:
            scene.frame_set(math.floor(frame),subframe=frame%1);sync_props(scene);graph=bpy.context.evaluated_depsgraph_get()
            for obj in meshes:
                if obj.hide_render:continue
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();cloud.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
        direction=Vector((3,-6,1.1)).normalized();rotation=(-direction).to_track_quat('-Z','Y')
        right,up=rotation@Vector((1,0,0)),rotation@Vector((0,1,0));low=Vector(tuple(min(p[i] for p in cloud) for i in range(3)));high=Vector(tuple(max(p[i] for p in cloud) for i in range(3)))
        center=(low+high)/2;x=[p.dot(right) for p in cloud];y=[p.dot(up) for p in cloud]
        center+=right*((min(x)+max(x))/2-center.dot(right))+up*((min(y)+max(y))/2-center.dot(up))
        scale=max(max(x)-min(x),(max(y)-min(y))*args.width/args.height)*1.15
        bpy.ops.object.camera_add(location=center+direction*max(6,(high-low).length*2));camera=bpy.context.object
        camera.data.type='ORTHO';camera.data.ortho_scale=scale;camera.rotation_euler=rotation.to_euler();scene.camera=camera
        args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
        for index,frame in enumerate(frames):
            scene.frame_set(math.floor(frame),subframe=frame%1);sync_props(scene)
            image=(args.output_dir/f'frame-{index:03}.png').resolve();scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
            records.append(dict(action=action.name,frame=frame,image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),presentation=presentation(action.name,frame)))
        if hashlib.sha256(source.read_bytes()).hexdigest()!=identity:raise ValueError('Preview changed source')
        report=dict(source=str(source),source_sha256=identity,source_saved=False,source_fps=60,material_preview='actual native unlit source flat colors',
            gameplay_evidence=False,native_world_translation_or_flying_spear_composited=False,
            horse_motion='actual retained source Run, retimed12ticks; native export independently audits sampled0/4/8 phases',records=records)
        (args.output_dir/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(action=action.name,frames=len(records),source_sha256=identity,source_unchanged=True)))
    finally:bpy.app.handlers.frame_change_post.remove(sync_props)


if __name__=='__main__':main()
