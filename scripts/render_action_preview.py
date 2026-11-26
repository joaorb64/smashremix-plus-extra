"""Render one saved native-rig Action without changing its authored scene.

Run in Blender under heavy_resource.py, then use make_preview_gif.py. This
shows authored skeletal motion, not an emulator, collision or particle test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector


def use_native_unlit_surfaces(meshes):
    """Preview the native exporter's unlit color/texture contract in memory."""
    materials={material for obj in meshes for material in obj.data.materials if material}
    for material in materials:
        if not material.use_nodes:
            raise ValueError('Native preview requires exported node materials')
        nodes=material.node_tree.nodes;links=material.node_tree.links
        surfaces=[node for node in nodes if node.type=='BSDF_PRINCIPLED']
        outputs=[node for node in nodes if node.type=='OUTPUT_MATERIAL']
        if len(surfaces)!=1 or len(outputs)!=1:
            raise ValueError('Native preview requires one Principled surface and output')
        surface,output=surfaces[0],outputs[0]
        emission=nodes.new('ShaderNodeEmission')
        color=surface.inputs['Base Color'];alpha=surface.inputs['Alpha']
        if color.is_linked:
            links.new(color.links[0].from_socket,emission.inputs['Color'])
        else:
            emission.inputs['Color'].default_value=color.default_value
        emission.inputs['Strength'].default_value=1
        for link in list(output.inputs['Surface'].links):links.remove(link)
        if alpha.is_linked:
            threshold=nodes.new('ShaderNodeMath');threshold.operation='GREATER_THAN'
            threshold.inputs[1].default_value=.5
            links.new(alpha.links[0].from_socket,threshold.inputs[0])
            transparent=nodes.new('ShaderNodeBsdfTransparent')
            mix=nodes.new('ShaderNodeMixShader')
            links.new(threshold.outputs[0],mix.inputs[0])
            links.new(transparent.outputs[0],mix.inputs[1])
            links.new(emission.outputs[0],mix.inputs[2])
            links.new(mix.outputs[0],output.inputs['Surface'])
        else:
            links.new(emission.outputs[0],output.inputs['Surface'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blend',type=Path,required=True)
    parser.add_argument('--action',required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--rig',default='HumanoidRig')
    parser.add_argument('--step',type=int,default=2)
    parser.add_argument('--width',type=int,default=384)
    parser.add_argument('--height',type=int,default=384)
    parser.add_argument('--native-unlit',action='store_true',
                        help='Read-only preview of native unlit textures/colors, without studio shading')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Invoke through scripts/heavy_resource.py')
    if min(args.step,args.width,args.height)<1:raise ValueError('Positive frame step and image dimensions required')
    source=args.blend.resolve();source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene;rig=bpy.data.objects[args.rig];action=bpy.data.actions[args.action]
    rig.animation_data_create();rig.animation_data.action=None
    for track in rig.animation_data.nla_tracks:track.mute=True
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    rig.data.pose_position='POSE';rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    start,end=action.frame_range
    frames=[float(value) for value in range(math.ceil(start),math.floor(end)+1,args.step)]
    if not frames or frames[-1]!=end:frames.append(float(end))
    if len(frames)<2 or len(frames)>180:raise ValueError('Choose a bounded motion sequence of 2..180 frames')
    meshes=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render]
    if not meshes:raise ValueError('No visible character geometry')
    if args.native_unlit:use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=2;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=args.width;scene.render.resolution_y=args.height
    scene.render.resolution_percentage=100;scene.render.film_transparent=False
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
    # Frame all poses together so limb extensions remain visible and camera
    # recentering cannot conceal authored body movement.
    points=[]
    for frame in frames:
        scene.frame_set(math.floor(frame),subframe=frame%1)
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            evaluated=obj.evaluated_get(graph)
            points.extend(evaluated.matrix_world@Vector(corner) for corner in evaluated.bound_box)
    low=Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high=Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    center=(low+high)/2
    direction=Vector((3,-6,1.1)).normalized()
    rotation=(-direction).to_track_quat('-Z','Y')
    right,up=rotation@Vector((1,0,0)),rotation@Vector((0,1,0))
    span_x=max((p-center).dot(right) for p in points)-min((p-center).dot(right) for p in points)
    span_y=max((p-center).dot(up) for p in points)-min((p-center).dot(up) for p in points)
    scale=max(span_y,span_x*args.height/args.width)*1.2
    bpy.ops.object.camera_add(location=center+direction*max(6,scale*3))
    camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=scale
    camera.rotation_euler=rotation.to_euler();scene.camera=camera
    for position,energy in (((2,-4,5),650),((-3,-1,2),300),((0,3,4),500)):
        bpy.ops.object.light_add(type='AREA',location=Vector(position)+center-Vector((0,0,1)))
        light=bpy.context.object;light.data.energy=energy;light.data.size=4
        light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for index,frame in enumerate(frames):
        scene.frame_set(math.floor(frame),subframe=frame%1)
        path=(args.output_dir/f'frame-{index:03}.png').resolve()
        scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        records.append(dict(action=action.name,frame=frame,image=str(path)))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('Preview altered the authored scene')
    manifest=dict(source=str(source),source_sha256=source_hash,source_saved=False,
                  material_preview='native_unlit' if args.native_unlit else 'authored_with_studio_lighting',
                  source_fps=scene.render.fps/scene.render.fps_base,
                  gameplay_evidence=False,particles_and_collision=False,records=records)
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(action=action.name,frames=len(records),source_sha256=source_hash)))


if __name__=='__main__':main()
