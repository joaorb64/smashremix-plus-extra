"""Small exact-binary pose renders and an editable derivative animation library.

Run under Blender with the ORIGINAL animation scene open. The model and all
supplied actions remain intact. Default job renders only a transparent 256px
hover portrait. --pose STEM:FRAME adds a few validation snapshots; --library
saves sparse editable actions (the packed binary remains playback authority).
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix, Vector, Euler

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.gengar_runtime_layout import CHARACTER, PACKAGE, RUNTIME_BLEND, PARENTS
from scripts.gengar_figatree_runtime import simulate
from scripts.gengar_lick import tongue_visible
from scripts.gengar_tongue_geometry import CAVITY_MATERIAL, source_contract


def set_pose(rig,world,context='preview',local=None,values=None):
    """Convert native local matrices to bone bases without inverting live parents.

    Native geometry-free helpers sometimes scale an axis to zero. Inverting a
    singular animated parent to recover its child's local pose loses rotation
    information. The original local channels are available in the simulator;
    only the nonsingular REST matrices need inversion for this conversion.
    """
    if local is None or values is None:raise ValueError('exact pose conversion requires native local channels/matrices')
    bones={int(b.name[1:3]):b for b in rig.pose.bones}
    for joint,bone in bones.items():
        parent=PARENTS[joint]
        rest_local=(bone.bone.matrix_local if parent is None else
                    bones[parent].bone.matrix_local.inverted()@bone.bone.matrix_local)
        _translation,rest_rotation,rest_scale=rest_local.decompose()
        if max(abs(value-1) for value in rest_scale)>.0001:
            raise ValueError(f'Unexpected nonunit rest scale at joint{joint}')
        # Assign channels directly: decomposing an animated matrix whose scale
        # contains zero can itself lose the otherwise explicit rotation. Native
        # Euler angles retain that information even when an axis is collapsed.
        native=values[joint]
        bone.rotation_mode='QUATERNION'
        bone.location=rest_local.inverted()@Vector(native[:3])
        bone.rotation_quaternion=rest_rotation.inverted()@Euler(native[3:6],'XYZ').to_quaternion()
        bone.scale=Vector(native[6:9])
    bpy.context.view_layer.update()
    error,joint,row,column=max((abs(bone.matrix[r][c]-world[j][r][c]),j,r,c)
                               for j,bone in bones.items() for r in range(4) for c in range(4))
    if error>.003:
        raise ValueError(f"Blender/runtime pose mismatch {context}, joint{joint}, [{row},{column}], "
                         f"maxerror{error}, actual={tuple(tuple(r) for r in bones[joint].matrix)}, expected={world[joint]}")
    return bones


def hide_tongue(model,visible=False):
    # Visibility is a moveset display-part event, not a scale trick. Hide only
    # the tongue's owned triangles in this temporary preview scene.
    group=model.vertex_groups.get('j15_tongue_base')
    if group is None: raise ValueError('missing tongue ownership group')
    owners={v.index for v in model.data.vertices if any(g.group==group.index and g.weight>.5 for g in v.groups)}
    for polygon in model.data.polygons:
        if all(v in owners for v in polygon.vertices): polygon.hide=not visible
    # Renderers do not honor polygon.hide in object mode. Remove those faces
    # only from this unsaved, temporary preview mesh.
    import bmesh
    bm=bmesh.new();bm.from_mesh(model.data)
    remove=[f for f in bm.faces if all(v.index in owners for v in f.verts)]
    if not visible: bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.to_mesh(model.data);bm.free();model.data.update()


def hide_mouth_cavity(model):
    """Mirror presentation.bin's surface selection in this unsaved mesh."""
    group=model.vertex_groups.get('j15_tongue_base')
    if group is None: raise ValueError('missing tongue ownership group')
    owners={v.index for v in model.data.vertices if any(g.group==group.index and g.weight>.5 for g in v.groups)}
    import bmesh
    bm=bmesh.new();bm.from_mesh(model.data)
    remove=[f for f in bm.faces if all(v.index in owners for v in f.verts)
            and model.data.materials[f.material_index].name.split('.')[0]==f'Texture_{CAVITY_MATERIAL}']
    if len(remove)!=16: raise ValueError(f'mouth-cavity source contract changed: {len(remove)} faces')
    bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.to_mesh(model.data);bm.free();model.data.update()


def setup(scene,model,size,texture_dir=None,native_unlit=False):
    # Headless Eevee crashes in this machine's display driver. A modest CPU
    # Cycles still avoids that GPU dependency and stays within two threads.
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU';scene.cycles.samples=16
    scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=2;scene.cycles.diffuse_bounces=1
    scene.cycles.glossy_bounces=1;scene.cycles.seed=0
    scene.render.resolution_x=size;scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.film_transparent=True
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.world.use_nodes=True
    background=scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value=(.8,.82,1.,1.)
    background.inputs['Strength'].default_value=.8
    # Preserve the decoded game palette's saturation at portrait scale.
    scene.view_settings.view_transform='Standard';scene.view_settings.exposure=0 if native_unlit else .5
    for material in model.data.materials:
        suffix=material.name.removeprefix('Texture_').split('.')[0]
        if texture_dir is not None:
            texture_path=texture_dir/f'Texture_{suffix}.png'
            if not texture_path.is_file():raise ValueError(f'Missing presentation portrait texture: {texture_path}')
            image=bpy.data.images.load(str(texture_path.resolve()),check_existing=False)
        else:
            image=bpy.data.images.get(material.name+'.png')
        if image is None:
            image=next((im for im in bpy.data.images if Path(im.filepath).name==f'Texture_{suffix}.png'),None)
        material.use_nodes=True
        nodes=material.node_tree.nodes
        bsdf=nodes.get('Principled BSDF')
        bsdf.inputs['Roughness'].default_value=.8
        bsdf.inputs['Specular IOR Level'].default_value=.1
        if image:
            texture=nodes.new('ShaderNodeTexImage');texture.image=image;texture.interpolation='Closest'
            material.node_tree.links.new(texture.outputs['Color'],bsdf.inputs['Base Color'])
            if native_unlit:
                emission=nodes.new('ShaderNodeEmission')
                emission.inputs['Strength'].default_value=1
                material.node_tree.links.new(texture.outputs['Color'],emission.inputs['Color'])
                material.node_tree.links.new(emission.outputs['Emission'],nodes.get('Material Output').inputs['Surface'])
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'): bpy.data.objects.remove(obj,do_unlink=True)
    cam_data=bpy.data.cameras.new('GhostPortraitCamera');cam_data.type='ORTHO'
    # Model coordinates are hundreds of runtime units; the default1000 far
    # plane clips an otherwise correctly framed portrait camera.
    cam_data.clip_start=.1;cam_data.clip_end=100000
    camera=bpy.data.objects.new('GhostPortraitCamera',cam_data);scene.collection.objects.link(camera);scene.camera=camera
    light_data=bpy.data.lights.new('GhostPortraitKey','AREA');light_data.energy=4000000;light_data.shape='DISK';light_data.size=900
    light=bpy.data.objects.new('GhostPortraitKey',light_data);scene.collection.objects.link(light)
    return camera,light


def frame_camera(model,camera,light,view='three-quarter'):
    depsgraph=bpy.context.evaluated_depsgraph_get();evaluated=model.evaluated_get(depsgraph)
    mesh=evaluated.to_mesh()
    points=[evaluated.matrix_world@v.co for v in mesh.vertices]
    evaluated.to_mesh_clear()
    lo=Vector(tuple(min(p[a] for p in points) for a in range(3)))
    hi=Vector(tuple(max(p[a] for p in points) for a in range(3)))
    center=(lo+hi)/2;size=max(hi-lo)
    # Runtime Y is up, +Z is Gengar's forward axis. Gentle side angle shows
    # both eyes, grin and tucked feet, matching the requested ghost silhouette.
    direction=(2.3,.2,.25) if view=='side' else (.72,.25,2.3)
    camera.location=center+Vector(direction)*size
    look_at_y_up(camera,center)
    camera.data.ortho_scale=size*1.22
    light.location=center+Vector((-size*.5,size*1.5,size*2))
    look_at_y_up(light,center)


def look_at_y_up(obj,target):
    # Runtime Y is vertical. Blender's usual track-quaternion convenience uses
    # a Z-up reference and can roll this Y-up model in three-quarter views.
    forward=(target-obj.location).normalized()
    right=forward.cross(Vector((0,1,0))).normalized()
    up=right.cross(forward).normalized()
    obj.rotation_euler=Matrix((right,up,-forward)).transposed().to_euler()


def library(rig,book,path):
    if path.resolve() in (RUNTIME_BLEND.resolve(),(PACKAGE/book['source_scene']).resolve()):
        raise ValueError('refusing canonical model or original supplied animation scene overwrite')
    character=CHARACTER.read_bytes();count=0
    for bone in rig.pose.bones:bone.rotation_mode='QUATERNION'
    for stem,entry in book['clips'].items():
        data=(PACKAGE/'animations'/f'{stem}.bin').read_bytes()
        name='GENGAR_GHOST_'+stem
        if bpy.data.actions.get(name): bpy.data.actions.remove(bpy.data.actions[name])
        action=bpy.data.actions.new(name);action.use_fake_user=True
        action['binary_sha256']=hashlib.sha256(data).hexdigest();action['game_duration']=entry['duration']
        action['source_preserved']=True;action['loop']=entry['loop'];action['pose_authority']='ghost-pose-book.json'
        frames={0,entry['duration'],*entry['attack_events'],*(round(p['frame']) for p in entry['key_poses'])}
        frames.update(range(0,entry['duration']+1,12))
        print('LIBRARY_BEGIN',stem,len(frames),'samples',flush=True)
        for frame in sorted(f for f in frames if 0<=f<=entry['duration']):
            # Disable evaluation of the partially keyed action while posing.
            # Otherwise advancing the frame can reapply the last sparse keys
            # during the dependency update and overwrite the new exact pose.
            rig.animation_data.action=None
            bpy.context.scene.frame_set(frame)
            pose=simulate(data,character,frame,entry['flags'])
            bones=set_pose(rig,pose['world'],f'{stem}:{frame}',pose['local'],pose['values'])
            rig.animation_data.action=action
            for joint,bone in bones.items():
                bone.rotation_mode='QUATERNION'
                # Location/scale tracks are preserved on helper anchors too.
                for channel in ('rotation_quaternion','location','scale'):
                    bone.keyframe_insert(channel,frame=frame,group=bone.name)
            rig.animation_data.action=None
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points: point.interpolation='LINEAR'
        count+=1
    rig.animation_data.action=None
    for bone in rig.pose.bones: bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_start=0;bpy.context.scene.frame_end=186
    bpy.context.scene.render.fps=60
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()))
    manifest=PACKAGE/'animation-actions.json';metadata=json.loads(manifest.read_text())
    metadata.setdefault('original_repair_derivative_scene',metadata['derivative_scene'])
    metadata['derivative_scene']=path.resolve().relative_to(PACKAGE.resolve()).as_posix()
    metadata['blender_actions']={stem:'GENGAR_GHOST_'+stem for stem in book['clips']}
    metadata['blender_library_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(metadata,indent=2)+'\n')
    print('EDITABLE_LIBRARY',count,path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--pose',action='append',default=[])
    parser.add_argument('--size',type=int,default=256)
    parser.add_argument('--frame-pose',help='STEM:FRAME used to frame every shot consistently, including a long tongue')
    parser.add_argument('--view',choices=('three-quarter','side'),default='three-quarter',help='fixed camera for silhouette and forward-lean review')
    parser.add_argument('--library',type=Path)
    parser.add_argument('--texture-dir',type=Path,help='decoded costume0 presentation textures for portrait colors')
    parser.add_argument('--no-render',action='store_true',help='write only the editable library; no render-device dependency')
    parser.add_argument('--native-unlit',action='store_true',help='read-only native color/texture preview without studio shading')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source_path=Path(bpy.data.filepath)
    source_hash=hashlib.sha256(source_path.read_bytes()).hexdigest()
    book=json.loads((PACKAGE/'ghost-pose-book.json').read_text())
    rig=bpy.data.objects['GengarRuntimeRig'];model=bpy.data.objects['GengarArticulated']
    for collection in bpy.data.collections:collection.hide_render=False
    for obj in (rig,model):obj.hide_render=False;obj.hide_set(False)
    rig.animation_data_create();rig.animation_data.action=None
    # Save the editable library before temporary rendering-only mesh changes.
    if args.library: library(rig,book,args.library)
    if args.no_render:
        if args.library is None: raise ValueError('--no-render requires --library')
        return
    # Never change or save the authored source. Match the installed native
    # presentation filter before deriving visible/hidden temporary meshes.
    source_mesh=model.data
    model.data=source_mesh.copy()
    hide_mouth_cavity(model)
    full_mesh=model.data
    model.data=full_mesh.copy()
    hide_tongue(model)
    hidden_mesh=model.data
    camera,light=setup(bpy.context.scene,model,args.size,args.texture_dir,args.native_unlit)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    evidence=[]
    camera_framed=False
    for spec in ['HOVER_IDLE:0']+args.pose:
        stem,frame=spec.split(':');frame=int(frame);entry=book['clips'][stem]
        data=(PACKAGE/'animations'/f'{stem}.bin').read_bytes()
        pose=simulate(data,CHARACTER.read_bytes(),frame,entry['flags'])
        set_pose(rig,pose['world'],spec,pose['local'],pose['values'])
        model.data=full_mesh if tongue_visible(stem,frame) else hidden_mesh
        # Keep the initial hover framing for the whole sequence. Recentring
        # every sample cancels the authored bob and obscures entry reveal size.
        if not camera_framed:
            if args.frame_pose:
                framing_stem,framing_frame=args.frame_pose.split(':');framing_frame=int(framing_frame)
                framing_entry=book['clips'][framing_stem]
                framing_pose=simulate((PACKAGE/'animations'/f'{framing_stem}.bin').read_bytes(),CHARACTER.read_bytes(),framing_frame,framing_entry['flags'])
                set_pose(rig,framing_pose['world'],args.frame_pose,framing_pose['local'],framing_pose['values'])
                model.data=full_mesh if tongue_visible(framing_stem,framing_frame) else hidden_mesh
                frame_camera(model,camera,light,args.view)
                set_pose(rig,pose['world'],spec,pose['local'],pose['values'])
                model.data=full_mesh if tongue_visible(stem,frame) else hidden_mesh
            else:frame_camera(model,camera,light,args.view)
            camera_framed=True
        target=args.output_dir/f'{stem.lower()}-{frame:03}.png'
        bpy.context.scene.render.filepath=str(target.resolve());bpy.ops.render.render(write_still=True)
        rendered=bpy.data.images.load(str(target.resolve()),check_existing=False)
        alpha=list(rendered.pixels)[3::4]
        bpy.data.images.remove(rendered)
        if not alpha or max(alpha)<=0:raise ValueError(f'Empty transparent render: {target}')
        evidence.append(dict(stem=stem,frame=frame,path=str(target.resolve()),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                             binary_sha256=hashlib.sha256(data).hexdigest(),exact_binary_pose=True,gameplay_evidence=False,
                             texture_dir=str(args.texture_dir.resolve()) if args.texture_dir else None,view=args.view,
                             tongue_surface_filter=source_contract(),
                             source_scene_sha256=source_hash,
                             material_preview='native_unlit' if args.native_unlit else 'studio',
                             presentation_sha256=hashlib.sha256((PACKAGE/'presentation.bin').read_bytes()).hexdigest()))
    if hashlib.sha256(source_path.read_bytes()).hexdigest()!=source_hash:
        raise ValueError('preview modified the source scene')
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(evidence,indent=2)+'\n')


if __name__=='__main__':
    try: main()
    except BaseException:
        traceback.print_exc();sys.stdout.flush();sys.stderr.flush();os._exit(1)
