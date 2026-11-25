"""Build a textured, rigidly skinned Blitz player and original animation clips.

Run with Blender --background --python-exit-code 1 --python THIS_FILE.
Outputs stay under artifacts/blitz. This is an authoring scene, not a Smash
runtime model. Every clip retains its original selected frame sequence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from blitz_formats import NAMES, PARENTS, TRANSLATION_SCALE, read_model, read_skeleton, read_wan

ROOT = HERE.parents[2]
UNIT = 0.1
CLIPS = [
    ("IDLE", "misc.wan", "breath", True),
    ("RUN", "Runs.wan", "run", True),
    ("TACKLE", "Tackles.wan", "t_dshoul", False),
    ("SPEAR_TACKLE", "Tackles.wan", "t_sprhed", False),
    ("GROUND_DROP", "misc2.wan", "m_butdrp", False),
    ("JUMP", "Runs.wan", "hurdle", False),
    ("STIFF_ARM", "Runs.wan", "stifarm", False),
    ("THROW_BALL", "Qb.wan", "throw_sr", False),
    ("GROUND_ELBOW_ALT", "misc.wan", "m_elbdrp", False),
]
TEXTURES = ["armhnd.tga", "hedshu.tga", "BEAHLOD.wms", "BEAHLOD.wms", "BEAHLOD.wms"]
PREVIEW_FRAMES = {"IDLE": 1, "RUN": 8, "TACKLE": 18, "SPEAR_TACKLE": 11,
                  "GROUND_DROP": 14, "JUMP": 20, "STIFF_ARM": 14,
                  "THROW_BALL": 32, "GROUND_ELBOW_ALT": 50}


def world(point):
    x, y, z = point
    return Vector((x * UNIT, -z * UNIT, y * UNIT))


def make_material(path, output, index):
    # These legacy uncompressed TGAs do not load in every Blender build.
    # Decode their documented 24/32-bit BGR(A) pixels without an image plug-in.
    data = path.read_bytes()
    pixels = []
    if path.suffix == ".wms":
        width, height = struct.unpack_from("<II", data, 16)
        texture_format = struct.unpack_from("<I", data, 36)[0]
        if texture_format != 11:
            raise ValueError("Expected Glide ARGB1555 uniform atlas")
        for row in range(height):
            for column in range(width):
                value = struct.unpack_from("<H", data, 40 + ((height-1-row)*width+column)*2)[0]
                pixels.extend((((value >> 10) & 31)/31, ((value >> 5) & 31)/31,
                               (value & 31)/31, float(bool(value & 0x8000))))
    else:
        id_length, color_map, kind = struct.unpack_from("<3B", data)
        width, height, depth, descriptor = struct.unpack_from("<HHBB", data, 12)
        if color_map or kind != 2 or depth not in (24, 32):
            raise ValueError(f"Unsupported TGA: {path}")
        channels = depth // 8
        for row in range(height):
            source_row = height - 1 - row if descriptor & 0x20 else row
            for column in range(width):
                source_column = width - 1 - column if descriptor & 0x10 else column
                offset = 18 + id_length + (source_row * width + source_column) * channels
                b, g, r = data[offset:offset+3]
                pixels.extend((r/255, g/255, b/255, 1.0))
    image = bpy.data.images.new(f"{path.stem}_{index}", width=width, height=height, alpha=True)
    image.pixels.foreach_set(pixels)
    # A lossless PNG copy is convenient for other editors; pack the scene too.
    image.filepath_raw = str(output / "textures" / (image.name + ".png"))
    image.file_format = "PNG"
    image.save()
    image.pack()
    material = bpy.data.materials.new(f"{path.stem}_{index}")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.85
    shader.inputs["Specular IOR Level"].default_value = 0.15
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.interpolation = "Closest"
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    if index == 4:  # Facemask/sleeve atlas includes deliberate holes.
        material.node_tree.links.new(texture.outputs["Alpha"], shader.inputs["Alpha"])
    material.diffuse_color = (0.15, 0.25, 0.45, 1)
    if hasattr(material, "surface_render_method"):
        material.surface_render_method = "DITHERED"
    return material


def make_armature(pivots, collection):
    data = bpy.data.armatures.new("Blitz15_source_skeleton")
    arm = bpy.data.objects.new("Blitz_SourceRig", data)
    collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for i, name in enumerate(NAMES):
        bone = data.edit_bones.new(name)
        bone.head = world(pivots[i])
        bone.tail = bone.head + Vector((0, 0, UNIT))
        if PARENTS[i] >= 0:
            bone.parent = data.edit_bones[NAMES[PARENTS[i]]]
        bone.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    for i, bone in enumerate(arm.data.bones):
        bone["blitz_joint_index"] = NAMES.index(bone.name)
    arm["status"] = "Original Blitz 15-joint rig; requires retargeting before Smash export"
    arm["axes"] = "Source X,Y,Z -> Blender X,-Z,Y; source unit = 0.1 Blender unit"
    return arm


def make_model(parts, arm, materials, collection, label):
    objects = []
    for part in parts:
        mesh = bpy.data.meshes.new(f"{label}_{part['name']}")
        mesh.from_pydata([world(v) for v in part["vertices"]], [], part["faces"])
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(obj)
        obj.parent = arm
        group = obj.vertex_groups.new(name=NAMES[part["joint"]])
        group.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        modifier = obj.modifiers.new("Rigid source skin", "ARMATURE")
        modifier.object = arm
        for material in materials:
            mesh.materials.append(material)
        layer = mesh.uv_layers.new(name="BlitzUV")
        for polygon, uv, material_id in zip(mesh.polygons, part["uvs"], part["materials"]):
            polygon.material_index = material_id
            for loop_index, value in zip(polygon.loop_indices, uv):
                # cvtmod -square emits 256-unit UVs. The uniform is a 128x256
                # atlas shared by jersey, leg/helmet and sleeve/mask slots.
                layer.data[loop_index].uv = (value[0]*2, value[1]) if material_id >= 2 else value
        obj["blitz_joint_index"] = part["joint"]
        obj["source_part"] = part["name"]
        objects.append(obj)
    return objects


def add_actions(arm, source):
    arm.animation_data_create()
    banks = {filename: {clip["name"]: clip for clip in read_wan(source / "anim" / filename)}
             for filename in sorted({c[1] for c in CLIPS})}
    inventory, actions = [], {}
    for label, filename, clip_name, loop in CLIPS:
        clip = banks[filename][clip_name]
        if not clip["enabled"] or not clip["selected_frames"]:
            raise ValueError(f"Unselected source animation: {clip_name}")
        action = bpy.data.actions.new(label)
        action.use_fake_user = True
        action["source_file"] = filename
        action["source_clip"] = clip_name
        action["loop_candidate"] = loop
        action["timing"] = "One selected source sample per frame at provisional 30 fps; game script timing not yet applied"
        action["root_motion"] = "Horizontal displacement removed; original vertical translation retained"
        arm.animation_data.action = action
        previous = {}
        for frame, raw in enumerate(clip["selected_frames"], 1):
            for joint, name in enumerate(NAMES):
                values = clip["matrices"][joint][raw]
                rotation = Matrix((values[0:3], values[3:6], values[6:9])).to_quaternion()
                rotation.normalize()
                if joint in previous and rotation.dot(previous[joint]) < 0:
                    rotation.negate()
                previous[joint] = rotation.copy()
                bone = arm.pose.bones[name]
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = rotation
                bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=name)
            root = arm.pose.bones["pelvis"]
            # Bone axes are the original source axes, including on the root.
            translation = clip["translations"][raw]
            root.location = (0, translation[1] * TRANSLATION_SCALE * UNIT, 0)
            root.keyframe_insert(data_path="location", frame=frame, group="pelvis")
        slot = arm.animation_data.action_slot
        track = arm.animation_data.nla_tracks.new()
        track.name = label
        track.mute = True
        strip = track.strips.new(label, 1, action)
        if hasattr(strip, "action_slot"):
            strip.action_slot = slot
        strip.extrapolation = "NOTHING"
        actions[label] = action
        inventory.append({"action": label, "source_file": filename, "source_clip": clip_name,
                          "source_frames": clip["raw_frames"], "frames": len(clip["selected_frames"]),
                          "loop_candidate": loop, "fps_provisional": 30,
                          "vertical_range_source": [min(t[1] for t in clip["translations"]),
                                                    max(t[1] for t in clip["translations"])]})
    return inventory, actions


def point_camera(camera, target):
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()


def stage(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.12, 0.12, 0.12)
    scene.view_settings.view_transform = "AgX"
    bpy.ops.object.camera_add(location=(3.2, -5.3, 2.6))
    camera = bpy.context.object
    camera.name = "Preview_Camera"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.25
    point_camera(camera, (0, 0, 1.15))
    scene.camera = camera
    for location, power, size in [((3, -4, 6), 700, 5), ((-4, -1, 3), 450, 4), ((1, 4, 5), 700, 3)]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        point_camera(light, (0, 0, 1))
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.025))
    floor = bpy.context.object
    floor.name = "Preview_Ground"
    material = bpy.data.materials.new("Preview_Ground_Material")
    material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.035, 0.045, 0.055, 1)
    material.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    floor.data.materials.append(material)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "artifacts/blitz/source/nflblitz2000")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/blitz/authoring")
    parser.add_argument("--skip-render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "textures").mkdir(exist_ok=True)
    (args.output / "previews").mkdir(exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene["project_status"] = "Blitz authoring prototype. No Smash model, moveset, projectile or runtime validation yet."
    scene["source_revision"] = "89f840d58d152a2a9f230cb8d0cdffbd554c8ded"
    scene["uniform"] = "Chicago Bears home textures as a replaceable working example"
    materials = [make_material(args.source / "img3d" / filename, args.output, index)
                 for index, filename in enumerate(TEXTURES)]
    collection = bpy.data.collections.new("BLITZ_498_MAIN")
    scene.collection.children.link(collection)
    arm = make_armature(read_skeleton(args.source / "models/skeleton.h"), collection)
    parts = read_model(args.source / "models/plyr498.h")
    main_meshes = make_model(parts, arm, materials, collection, "Blitz498")
    lod_collection = bpy.data.collections.new("BLITZ_266_LOD_REFERENCE")
    scene.collection.children.link(lod_collection)
    lod_parts = read_model(args.source / "models/plyr266.h", "266")
    make_model(lod_parts, arm, materials, lod_collection, "Blitz266")
    lod_collection.hide_render = True
    lod_collection.hide_viewport = True
    inventory, actions = add_actions(arm, args.source)
    arm.animation_data.action = actions["IDLE"]
    scene.frame_end = int(actions["IDLE"].frame_range[1])
    scene.frame_set(1)
    stage(scene)
    # Leave a useful material view when the .blend opens interactively.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "MATERIAL"
                area.spaces.active.region_3d.view_distance = 4.5
                area.spaces.active.region_3d.view_location = (0, 0, 1)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    blend = args.output / "blitz_player_first_pass.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    # glTF is a portable skinned model; all nine source actions are exported.
    for obj in main_meshes:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(args.output / "blitz_player_first_pass.glb"),
                              export_format="GLB", use_selection=True, export_animations=True,
                              export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_skins=True, export_yup=True)
    report = {"schema": "blitz-authoring-first-pass-v1", "status": "authoring_only",
              "source_game": "NFL Blitz 2000 (arcade)", "joint_count": 15,
              "main_triangles": sum(len(p["faces"]) for p in parts),
              "main_vertices": sum(len(p["vertices"]) for p in parts),
              "lod_triangles": sum(len(p["faces"]) for p in lod_parts),
              "material_slots": len(materials), "unique_texture_sources": 3, "clips": inventory,
              "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
              "not_yet_implemented": ["Smash rig retarget", "N64 model/animation export", "combat actions",
                                      "ball attachment and projectile", "emulator validation"]}
    (args.output / "authoring-report.json").write_text(json.dumps(report, indent=2) + "\n")
    if not args.skip_render:
        scene.render.filepath = str(args.output / "previews/idle.png")
        bpy.ops.render.render(write_still=True)
        for label, _, _, _ in CLIPS[1:]:
            arm.animation_data.action = actions[label]
            # Silhouette samples are previews, not approved active hit frames.
            scene.frame_set(PREVIEW_FRAMES[label])
            scene.render.filepath = str(args.output / "previews" / (label.lower() + ".png"))
            bpy.ops.render.render(write_still=True)
    print(json.dumps({k: v for k, v in report.items() if k != "clips"}, indent=2))


if __name__ == "__main__":
    main()
