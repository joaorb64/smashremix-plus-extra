"""Render the fitted gamekorp mesh and authored spear/shield props without saving or changing its scene."""
import argparse
import hashlib
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=ROOT/'extra_characters/Achilles/achilles.blend'
    before=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
    scene.render.resolution_x=384;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.035,.045,.065,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
    bpy.ops.object.camera_add(location=(2.8,-6,2.0))
    camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.35
    camera.rotation_euler=(Vector((0,0,1))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=camera
    for position,energy in (((2,-4,5),650),((-3,-1,2),300),((0,3,4),500)):
        bpy.ops.object.light_add(type='AREA',location=position)
        light=bpy.context.object;light.data.energy=energy;light.data.size=4
        light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat('-Z','Y').to_euler()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(args.output.resolve())
    bpy.ops.render.render(write_still=True)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before: raise RuntimeError('Preview changed source')


if __name__=='__main__': main()
