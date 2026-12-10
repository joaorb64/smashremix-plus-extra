"""Render the saved Skellington Actions without changing the source .blend.

The normal/held/scary-head displays follow the same Action marker intervals as
runtime. These are model/animation previews; native flames and hit effects are
not simulated. Optional sequences expose animation joins and moving joints.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]


def split_preview_heads():
    """Separate ordinary head faces in memory so display substitution is exact."""
    ordinary_heads = []
    for obj in list(bpy.context.scene.objects):
        if obj.type != 'MESH' or obj.get('skellington_role'):
            continue
        groups = {g.index for g in obj.vertex_groups if g.name == 'head'}
        if not groups:
            continue
        owners = {v.index for v in obj.data.vertices if any(g.group in groups and g.weight > .5 for g in v.groups)}
        head_faces = {f.index for f in obj.data.polygons if all(v in owners for v in f.vertices)}
        if not head_faces:
            continue
        if len(head_faces) == len(obj.data.polygons):
            obj.hide_set(False)
            ordinary_heads.append(obj)
            continue
        obj.hide_render = True
        for head in (False, True):
            clone = obj.copy()
            clone.data = obj.data.copy()
            clone.name = obj.name + ('_PreviewHead' if head else '_PreviewBody')
            bpy.context.collection.objects.link(clone)
            clone.hide_set(False)
            clone.hide_render = False
            mesh = bmesh.new()
            mesh.from_mesh(clone.data)
            mesh.faces.ensure_lookup_table()
            remove = [face for face in mesh.faces if ((face.index in head_faces) != head)]
            bmesh.ops.delete(mesh, geom=remove, context='FACES')
            mesh.to_mesh(clone.data)
            mesh.free()
            if head:
                ordinary_heads.append(clone)
    return ordinary_heads


def prepare_materials():
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nodes = mat.node_tree.nodes
        output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        surface = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not output or not surface:
            continue
        image = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
        emission = nodes.new('ShaderNodeEmission')
        if image:
            mat.node_tree.links.new(image.outputs['Color'], emission.inputs['Color'])
        else:
            rgb = surface.inputs['Base Color'].default_value[:3]
            emission.inputs['Color'].default_value = (
                *(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb), 1)
        alpha_link = image and any(link.from_socket == image.outputs['Alpha'] for link in mat.node_tree.links)
        if alpha_link:
            transparent = nodes.new('ShaderNodeBsdfTransparent')
            mix = nodes.new('ShaderNodeMixShader')
            mat.node_tree.links.new(image.outputs['Alpha'], mix.inputs[0])
            mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
            mat.node_tree.links.new(emission.outputs[0], mix.inputs[2])
            mat.node_tree.links.new(mix.outputs[0], output.inputs['Surface'])
        else:
            mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])


def head_presentation(action, frame):
    markers = {m.name: m.frame for m in action.pose_markers}
    holding = markers.get('HEAD_TAKE', math.inf) <= frame < markers.get('HEAD_RELEASE', -math.inf)
    removed = markers.get('HEAD_TAKE', math.inf) <= frame < markers.get('HEAD_RETURN', -math.inf)
    scary = markers.get('SCARE_ON', math.inf) <= frame < markers.get('SCARE_OFF', -math.inf)
    return dict(ordinary_head=not (removed or scary), held_head=holding, scare_head=scary)


def sample_frames(action, sequence=False, frames=None, step=3):
    start, end = (int(v) for v in action.frame_range)
    if frames:
        return [float(v) for v in frames.split(',')]
    if sequence:
        return sorted(set(range(start, end + 1, step)) | {end})
    markers = {m.name: m.frame for m in action.pose_markers}
    slot = action.get('skellington_slot', action.name.removeprefix('SKELLINGTON_'))
    if slot.startswith('NSP'):
        take, release, returned = (markers[name] for name in ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN'))
        return [start, take, (take + release) / 2, release, returned, end]
    if slot == 'TAUNT' and 'HEAD_TAKE' in markers:
        take, returned = markers['HEAD_TAKE'], markers['HEAD_RETURN']
        return [start, take, markers.get('GESTURE', (take + returned) / 2),
                (take + returned) / 2, returned, end]
    if slot.startswith('USP'):
        launch, on, off = (markers[name] for name in ('LAUNCH', 'HIT_1_ON', 'HIT_1_OFF'))
        return [start, max(start, launch-3), launch, (on+off)/2, off, end]
    if slot.startswith('DSP'):
        scare, off, normal = (markers[name] for name in ('SCARE_ON', 'HIT_1_OFF', 'SCARE_OFF'))
        return [start, max(start, scare-7), scare, off, normal, end]
    if slot == 'THROW_F':
        release = markers['THROW_RELEASE']
        return [start, release*.25, release*.5, release*.75, release, end]
    if 'HIT_1_ON' in markers:
        return sorted(set([start, max(1, markers['HIT_1_ON'] - 3), markers['HIT_1_ON'],
                           markers['HIT_1_OFF'], (markers['HIT_1_OFF'] + end) // 2, end]))
    return [start + (end - start) * i / 5 for i in range(6)]


def write_sheet(records, path, columns=6):
    """Assemble PNG pixels using Blender itself; no authoring dependency needed."""
    first = bpy.data.images.load(records[0]['image'], check_existing=False)
    width, height = first.size[:]
    bpy.data.images.remove(first)
    rows = math.ceil(len(records) / columns)
    sheet_width, sheet_height = width * columns, height * rows
    pixels = [.025, .035, .05, 1.] * (sheet_width * sheet_height)
    for index, item in enumerate(records):
        img = bpy.data.images.load(item['image'], check_existing=False)
        src = list(img.pixels)
        x, y = index % columns, rows - 1 - index // columns
        for row in range(height):
            start = ((y * height + row) * sheet_width + x * width) * 4
            pixels[start:start + width * 4] = src[row * width * 4:(row + 1) * width * 4]
        bpy.data.images.remove(img)
    sheet = bpy.data.images.new('SkellingtonPreviewSheet', width=sheet_width, height=sheet_height, alpha=True)
    sheet.pixels[:] = pixels
    sheet.file_format = 'PNG'
    sheet.filepath_raw = str(path)
    sheet.save()
    bpy.data.images.remove(sheet)


def main():
    sys.path.insert(0, str(ROOT))
    from scripts.skellington.preview_binding_selection_v1 import has_movement_layer
    if has_movement_layer(Path(bpy.data.filepath).parent):
        from scripts.skellington.render_binding_preview_v1 import main as bound_main
        return bound_main(default_package=Path(bpy.data.filepath).parent)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--slots', default='IDLE,WALK,RUN,NSP_GROUND,USP_GROUND,DSP_GROUND,THROW_F,JAB1,FTILT,FSMASH,FAIR,DAIR')
    parser.add_argument('--facings', default='three-quarter', help='Comma-separated three-quarter,right,left,front')
    parser.add_argument('--frames', help='Explicit comma-separated sample frames')
    parser.add_argument('--motion-sequence', action='store_true')
    parser.add_argument('--frame-step', type=int, default=3)
    parser.add_argument('--contact-only', action='store_true', help='First hit-contact pose per Action; use --slots MELEE for all A attacks')
    parser.add_argument('--width', type=int, default=256)
    parser.add_argument('--height', type=int, default=320)
    parser.add_argument('--samples', type=int, default=4)
    parser.add_argument('--sheet', action='store_true', help='One contact sheet for each sampled slot/facing')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath).resolve()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    args.output_dir = args.output_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    rig = bpy.data.objects['HumanoidRig']
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    normal_heads = split_preview_heads()
    prepare_materials()
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = args.samples
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 2.75
    scene.camera = camera
    angles = {'three-quarter': (3, -6, 1.8), 'right': (6, -.5, 1.3),
              'left': (-6, -.5, 1.3), 'front': (0, -6, 1.3)}
    if args.frame_step < 1:
        raise ValueError('--frame-step must be positive')
    slots = args.slots.split(',')
    if args.slots.upper() == 'MELEE':
        slots = sorted(action.get('skellington_slot', action.name.removeprefix('SKELLINGTON_'))
                       for action in bpy.data.actions if action.name.startswith('SKELLINGTON_')
                       and any(m.name == 'HIT_1_ON' for m in action.pose_markers)
                       and not action.name.startswith(('SKELLINGTON_USP_', 'SKELLINGTON_DSP_')))
    records = []
    for slot in slots:
        name = 'SKELLINGTON_' + slot.strip()
        action = bpy.data.actions.get(name)
        if action is None:
            raise ValueError('Missing saved Action: ' + name)
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for facing in args.facings.split(','):
            camera.location = angles[facing]
            target = Vector((0, -.05, 1.03))
            camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
            group = []
            frames = sample_frames(action, args.motion_sequence, args.frames, args.frame_step)
            if args.contact_only:
                marker = next((m for m in action.pose_markers if m.name == 'HIT_1_ON'), None)
                if marker is None:
                    raise ValueError('--contact-only needs HIT_1_ON: ' + name)
                frames = [marker.frame]
            for frame in frames:
                scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
                presentation = head_presentation(action, frame)
                for obj in normal_heads:
                    obj.hide_set(False)
                    obj.hide_render = not presentation['ordinary_head']
                for obj in scene.objects:
                    role = obj.get('skellington_role')
                    if role:
                        obj.hide_set(False)
                        obj.hide_render = not presentation.get(role, False)
                image_path = args.output_dir / f'{slot.lower()}-{facing}-{frame:05.1f}.png'
                scene.render.filepath = str(image_path)
                bpy.ops.render.render(write_still=True)
                record = dict(slot=slot, action=name, frame=frame, facing=facing,
                              presentation=presentation, image=str(image_path))
                records.append(record)
                group.append(record)
            if args.sheet and not args.contact_only:
                write_sheet(group, args.output_dir / f'{slot.lower()}-{facing}-sheet.png')
    if args.sheet and args.contact_only:
        write_sheet(records, args.output_dir / 'all-contact-poses.png')
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise AssertionError('Preview changed the canonical source')
    (args.output_dir / 'preview-manifest.json').write_text(json.dumps(dict(
        source=str(source), source_sha256=source_hash, source_saved=False,
        native_particle_effects=False, records=records), indent=2) + '\n')


if __name__ == '__main__':
    main()
