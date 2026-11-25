"""Offline geometry/effect-state diagnostics; no source scene is saved.

Projectile meshes use the exact packed XYZ/RGBA data generated for slot 6.
The laser impact image applies the runtime's exact one-eighth local-X scale.
The rocket blast image is explicitly a state schematic, not a reproduction of
the native engine's animated particle rasterization.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.projectile import projectile_geometry
from scripts.boris.weapons import load_weapons, projectile_config

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, required=True)
parser.add_argument('--knife-spin', action='store_true', help='Exact knife packed geometry, clockwise phases for both travel facings')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output_dir = args.output_dir.resolve()
args.output_dir.mkdir(parents=True, exist_ok=True)
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.render.resolution_x = 800
scene.render.resolution_y = 400
scene.world.color = (.06, .07, .09)
scene.view_settings.view_transform = 'Standard'
bpy.ops.object.camera_add(location=(0, -600, 210))
camera = bpy.context.object
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 350
camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = camera


def emission(name, rgba):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    light = mat.node_tree.nodes.new('ShaderNodeEmission')
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    light.inputs['Color'].default_value = (*[(v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in rgba[:3]], 1)
    mat.node_tree.links.new(light.outputs[0], output.inputs['Surface'])
    return mat


report = []
weapons = load_weapons()[3:]
if args.knife_spin:
    weapons = [weapon for weapon in weapons if weapon['key'] == 'throwing_knife']
    scene.render.resolution_x = scene.render.resolution_y = 480
    camera.location = (0,0,600)
    # Explicit pole orientation avoids to_track_quat's arbitrary180° roll
    # when looking straight down -Z. Screen up must be native +Y.
    camera.rotation_euler = (0,0,0)
for weapon in weapons:
    config = projectile_config(weapon)
    packed, triangles = projectile_geometry(config)
    decoded = [struct.unpack('>hhhHhhBBBB', vertex) for vertex in packed]
    data = bpy.data.meshes.new(weapon['key']+'PackedMesh')
    data.from_pydata([v[:3] for v in decoded], [], triangles)
    data.update()
    obj = bpy.data.objects.new(weapon['key'], data)
    scene.collection.objects.link(obj)
    # CORNER vertex colors preserve the generator's per-vertex gradients.
    attribute = data.color_attributes.new(name='NativeColor', type='FLOAT_COLOR', domain='CORNER')
    for poly in data.polygons:
        for loop in poly.loop_indices:
            color = decoded[data.loops[loop].vertex_index][6:10]
            attribute.data[loop].color_srgb = tuple(v/255 for v in color)
    mat = bpy.data.materials.new(weapon['key']+'NativeColor')
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    color = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name = 'NativeColor'
    light = mat.node_tree.nodes.new('ShaderNodeEmission')
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(color.outputs['Color'], light.inputs['Color'])
    mat.node_tree.links.new(light.outputs[0], output.inputs['Surface'])
    data.materials.append(mat)
    camera.data.ortho_scale = max(config['appearance']['length']*1.6, 200)
    scene.render.filepath = str(args.output_dir/(weapon['key']+'.png'))
    bpy.ops.render.render(write_still=True)
    report.append(dict(key=weapon['key'],kind=config['kind'],packed_vertices=len(packed),
                       triangles=len(triangles),geometry_source='projectile_geometry(projectile_config(weapon))',
                       collision_radius=config['radius'],appearance=config['appearance']))
    if args.knife_spin:
        camera.data.ortho_scale = 130
        phases = (0,-30,-60,-90,-120,-180)
        frames = []
        for facing in ('right','left'):
            for angle in phases:
                obj.rotation_euler.z = math.radians(angle)
                filename = f'knife-{facing}-{abs(angle):03d}.png'
                scene.render.filepath = str(args.output_dir/filename)
                bpy.ops.render.render(write_still=True)
                frames.append(dict(file=filename,travel_facing=facing,clockwise_z_degrees=angle))
        report[-1]['spin_preview'] = dict(camera_normal=[0,0,1],camera_up=[0,1,0],
            phase_degrees=list(phases),rotation_independent_of_travel_facing=True,frames=frames,
            packed_vertices_sha256=hashlib.sha256(b''.join(packed)).hexdigest(),
            held_length_native=179,projectile_length_native=90,held_to_projectile_ratio=179/90,
            native_rasterization=False)
    if config['kind'] == 'laser':
        obj.scale.x = .125
        camera.data.ortho_scale = 100
        scene.render.filepath = str(args.output_dir/'laser-impact-tail-packed.png')
        bpy.ops.render.render(write_still=True)
        report[-1]['impact_tail'] = dict(local_scale=[.125, 1, 1], update_ticks=2,
            attack_enabled=False, native_effect_allocation=False,
            image='laser-impact-tail-packed.png')
    bpy.data.objects.remove(obj, do_unlink=True)

if args.knife_spin:
    (args.output_dir/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.output_dir/'README.txt').write_text(
        'Exact packed knife XYZ/RGBA geometry from projectile_geometry(projectile_config(weapon)).\n'
        'Camera views XY broad face from +Z, up=+Y. NegativeZ rotation is clockwise in this view.\n'
        'Phases0,-30,-60,-90,-120,-180 apply equally to both travel facings; no sprite mirroring changes spin.\n'
        'Held source length179native units; projectile90native units (ratio1.9889).\n'
        'Offline generated-geometry inspection; not native engine rasterization or live gameplay.\n')
    sys.exit(0)

# Diagnostic collision envelope/state frames. Native effects are allocated at
# this stationary origin; collision/runtime tests verify the actual helper ABI.
camera.location = (0, -700, 0)
camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.ortho_scale = 900
for label, radius, color in [('rocket-blast-state-schematic',180,(255,230,190,255))]:
    curve = bpy.data.curves.new(label, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = 1.8
    spline = curve.splines.new('POLY')
    spline.points.add(63)
    for i,point in enumerate(spline.points):
        a = i * math.tau / 64
        point.co = (math.cos(a)*radius,0,math.sin(a)*radius,1)
    spline.use_cyclic_u = True
    ring = bpy.data.objects.new(label, curve)
    scene.collection.objects.link(ring)
    curve.materials.append(emission(label+'Color',color))
    # Center marker locates native effect allocation, not an invented fireball.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=5,location=(0,0,0))
    center=bpy.context.object
    center.data.materials.append(emission(label+'Center',color))
    scene.render.filepath = str(args.output_dir/(label+'.png'))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ring,do_unlink=True)
    bpy.data.objects.remove(center,do_unlink=True)
obsolete = args.output_dir/'laser-impact-state-schematic.png'
if obsolete.exists():
    obsolete.unlink()
(args.output_dir/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')
(args.output_dir/'README.txt').write_text(
    'Six projectile images render exact packed generated geometry and colors.\n'
    'Rocket blast state schematic: flight display hidden, stationary center, native radius180; removal on fourth subsequent update.\n'
    'Laser impact tail: exact same packed blue/white bolt geometry, local-X scale0.125, Y/Z scale1; attack disabled and velocity zero; removal after2 updates. No native effect allocation.\n'
    'Rocket blast schematic is a diagnostic collision-envelope annotation, not a native particle-effect render or live gameplay.\n')
