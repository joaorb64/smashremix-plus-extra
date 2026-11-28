"""Inspect the acquired Quaternius T. rex without saving or fitting its scene.

Run through the existing heavy-resource helper. Inventory is actual Blender
data; source views use original material colors and do not establish a native
rig, giant scale, animation compatibility, or gameplay acceptance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

SOURCE_SHA256 = '7b80199bfdbb044add14497006ac7defe516dbeee95196e7ec262a7f34fbe77e'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def curves(action):
    if hasattr(action, 'fcurves'):
        return list(action.fcurves)
    rows = []
    for layer in action.layers:
        for strip in layer.strips:
            for slot in action.slots:
                bag = strip.channelbag(slot, ensure=False)
                if bag is not None:
                    rows.extend(bag.fcurves)
    return rows


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner)
              for obj in objects for corner in obj.bound_box]
    if not points:
        raise ValueError('Actual mesh bounds are required')
    return [[min(p[i] for p in points) for i in range(3)],
            [max(p[i] for p in points) for i in range(3)]]


def material_record(material):
    return dict(name=material.name, diffuse_color=list(material.diffuse_color),
                use_nodes=material.use_nodes,
                nodes=[] if material.node_tree is None else [
                    dict(name=node.name, type=node.bl_idname,
                         image=None if not hasattr(node, 'image') or node.image is None
                         else node.image.name)
                    for node in material.node_tree.nodes])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the existing coordinator lease; do not nest it')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--render-source-views', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, output = args.source.resolve(), args.output_dir.resolve()
    if sha(source) != SOURCE_SHA256:
        raise ValueError('Only the actual acquired unmodified creator scene is accepted')
    output.mkdir(parents=True, exist_ok=False)
    record = dict(pass_all=False, source_sha256=SOURCE_SHA256,
                  helper_sha256=sha(__file__), source_saved=False,
                  fitted_or_native_or_giant_acceptance=False)

    def save():
        (output / 'source-inspection.json').write_text(
            json.dumps(record, indent=2) + '\n', encoding='utf-8', newline='\n')

    try:
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene = bpy.context.scene
        meshes = [obj for obj in scene.objects if obj.type == 'MESH']
        rigs = [obj for obj in scene.objects if obj.type == 'ARMATURE']
        mesh_rows = []
        for obj in meshes:
            mesh = obj.data
            mesh.calc_loop_triangles()
            mesh_rows.append(dict(
                object=obj.name, mesh=mesh.name,
                parent=None if obj.parent is None else obj.parent.name,
                world_matrix=[list(row) for row in obj.matrix_world],
                vertices=len(mesh.vertices), polygons=len(mesh.polygons),
                actual_loop_triangles=len(mesh.loop_triangles),
                vertices_without_any_weight=sum(not v.groups for v in mesh.vertices),
                groups=[group.name for group in obj.vertex_groups],
                group_vertex_counts={group.name: sum(
                    any(g.group == group.index and g.weight > 0 for g in vertex.groups)
                    for vertex in mesh.vertices) for group in obj.vertex_groups},
                uv_layers=[layer.name for layer in mesh.uv_layers],
                color_attributes=[attr.name for attr in mesh.color_attributes],
                materials=[None if m is None else m.name for m in mesh.materials],
                modifiers=[dict(name=m.name, type=m.type,
                                target=None if not hasattr(m, 'object') or m.object is None
                                else m.object.name) for m in obj.modifiers],
                hidden_viewport=obj.hide_viewport, hidden_render=obj.hide_render))
        rig_rows = []
        for obj in rigs:
            animation = obj.animation_data
            rig_rows.append(dict(
                object=obj.name, rig=obj.data.name,
                active_action=None if animation is None or animation.action is None
                else animation.action.name,
                world_matrix=[list(row) for row in obj.matrix_world],
                bones=[dict(name=bone.name,
                            parent=None if bone.parent is None else bone.parent.name,
                            use_deform=bone.use_deform,
                            head=list(bone.head_local), tail=list(bone.tail_local),
                            rest_matrix=[list(row) for row in bone.matrix_local])
                       for bone in obj.data.bones],
                NLA=[] if animation is None else [
                    dict(track=track.name, strips=[
                        dict(name=strip.name,
                             action=None if strip.action is None else strip.action.name,
                             frame_start=strip.frame_start, frame_end=strip.frame_end,
                             action_frame_start=strip.action_frame_start,
                             action_frame_end=strip.action_frame_end)
                        for strip in track.strips]) for track in animation.nla_tracks]))
        record.update(
            blender_version=bpy.app.version_string,
            scene_fps=scene.render.fps, scene_fps_base=scene.render.fps_base,
            scene_frame=scene.frame_current,
            scene_frame_range=[scene.frame_start, scene.frame_end],
            meshes=mesh_rows, rigs=rig_rows,
            source_world_bounds=bounds(meshes),
            materials=[material_record(m) for m in bpy.data.materials],
            images=[dict(name=i.name, path=i.filepath, size=list(i.size),
                         packed=i.packed_file is not None) for i in bpy.data.images],
            actions=[dict(name=action.name, frame_range=list(action.frame_range),
                          curves=len(curves(action)),
                          keyed_paths=sorted({curve.data_path for curve in curves(action)}),
                          markers=[[m.name, m.frame] for m in action.pose_markers])
                     for action in bpy.data.actions],
            object_inventory=[dict(name=o.name, type=o.type) for o in scene.objects])
        save()
        if not meshes or not rigs:
            raise ValueError('Record actual source inventory; do not infer a usable rig')
        if args.render_source_views:
            # The source's currently saved pose is intentional. Action-name
            # inventories do not establish usable motion samples.
            lo, hi = [Vector(x) for x in record['source_world_bounds']]
            center = (lo + hi) / 2
            extent = hi - lo
            if min(extent) <= 0:
                raise ValueError('Finite three-dimensional source bounds required')
            scene.render.engine = 'BLENDER_WORKBENCH'
            scene.display.shading.light = 'STUDIO'
            scene.display.shading.color_type = 'MATERIAL'
            scene.display.shading.show_shadows = True
            scene.display.shading.show_cavity = True
            scene.display.shading.background_type = 'WORLD'
            if scene.world is None:
                scene.world = bpy.data.worlds.new('SourceInspectionWorld')
            scene.world.color = (0.07, 0.08, 0.10)
            scene.render.resolution_x = 1000
            scene.render.resolution_y = 800
            scene.render.resolution_percentage = 100
            scene.render.image_settings.file_format = 'PNG'
            camera_data = bpy.data.cameras.new('SourceInspectionCamera')
            camera = bpy.data.objects.new('SourceInspectionCamera', camera_data)
            scene.collection.objects.link(camera)
            scene.camera = camera
            camera_data.type = 'ORTHO'
            camera_data.clip_end = max(extent) * 30
            camera_data.ortho_scale = max(extent) * 1.35
            distance = max(extent) * 4
            views = {}
            # These are honest source-axis views. Front identity is reviewed
            # from actual anatomy before any fit/orientation contract is chosen.
            for label, direction in (('source-negative-Y', (0, -1, 0)),
                                     ('source-positive-X', (1, 0, 0)),
                                     ('source-three-quarter', (1, -1, 0.3))):
                camera.location = center + Vector(direction).normalized() * distance
                camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
                scene.render.filepath = str(output / (label + '.png'))
                bpy.ops.render.render(write_still=True)
                views[label] = dict(path=scene.render.filepath,
                                    sha256=sha(scene.render.filepath),
                                    camera_location=list(camera.location),
                                    ortho_scale=camera_data.ortho_scale)
            record['source_axis_views'] = views
        if sha(source) != SOURCE_SHA256:
            raise ValueError('Source scene bytes changed')
        record.update(pass_all=True, source_bytes_unchanged=True,
                      native_donor_selected=False, motion_compatibility_verified=False)
        save()
        print(json.dumps(dict(pass_all=True, meshes=len(meshes), rigs=len(rigs),
                              actions=len(bpy.data.actions), output=str(output))))
    except BaseException:
        record['error'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
