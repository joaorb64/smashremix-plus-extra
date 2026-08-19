"""Build the superseded Captain-derived Blender research prototype.

Run with Blender, not CPython:
  blender -b --python scripts/build_gengar_rig_prototype.py

The script reads only the committed Stadium 2 SMD and PNG textures. It writes
the preserved prototype blend, a contact sheet, and individual diagnostic
renders. This output is historical research, not Gengar's authoritative
production rig after the structural-Mewtwo-clone direction change. It does not
read or modify Gengar's production runtime binaries.
"""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "extra_characters/Gengar/Gengar_Stadium2_Assets"
SOURCE = ASSETS / "gengar.smd"
OUTPUT = ASSETS / "gengar_authoritative_rig_prototype.blend"
RENDER_DIR = ASSETS / "rig_prototype_renders"
CONTACT_SHEET = ASSETS / "gengar_rig_contact_sheet.png"

JOINTS = [
    (0, "root_world", None),
    (1, "body_main", 0),
    (2, "chest_anchor", 1),
    (3, "arm_l_socket", 2),
    (4, "arm_l", 3),
    (5, "hand_l", 4),
    (6, "hand_l_variant_reserved", 5),
    (7, "neck_anchor", 2),
    (8, "head_anchor", 7),
    (9, "arm_r_socket", 2),
    (10, "arm_r", 9),
    (11, "hand_r", 10),
    (12, "eyes_blink_variant", 11),
    (13, "item_light_attach", 12),
    (14, "jaw", 1),
    (15, "foot_l_socket", 1),
    (16, "foot_l_hurt_anchor", 15),
    (17, "foot_l", 16),
    (18, "foot_l_end", 17),
    (19, "foot_l_tip", 18),
    (20, "foot_r_socket", 1),
    (21, "foot_r_hurt_anchor", 20),
    (22, "foot_r", 21),
    (23, "foot_r_end", 22),
    (24, "foot_r_tip", 23),
    (25, "item_heavy_attach", 0),
    (26, "tongue_base", 14),
    (27, "tongue_tip", 26),
]

# Source Stadium rigid groups to permanent runtime controls. Source groups not
# listed here are non-rendering helper bones.
SOURCE_TO_RUNTIME = {
    1: 1, 2: 1, 3: 1, 20: 1, 21: 1,       # body, face, teeth
    5: 17, 6: 17, 7: 17,                   # left foot
    10: 22, 11: 22, 12: 22,                # right foot
    24: 4,                                  # left short arm
    25: 5, 26: 5, 27: 5, 29: 5,           # left hand/spikes
    30: 10,                                 # right short arm
    31: 11, 32: 11, 33: 11, 35: 11,       # right hand/spikes
    15: 14, 36: 14,                         # mouth cavity and lower jaw
    16: 26, 17: 26,                         # tongue base
    18: 27, 19: 27,                         # tongue tip
}


def converted_xyz(values):
    x, y, z = values
    return Vector((-x * 5.0, z * 5.0, y * 5.0))


def parse_smd(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    section = None
    material = None
    triangles = []
    current = []
    for raw in lines:
        line = raw.strip()
        if line in {"nodes", "triangles"}:
            section = line
            continue
        if line == "end":
            section = None
            continue
        if section != "triangles":
            continue
        fields = line.split()
        if len(fields) == 1:
            material = fields[0]
            current = []
        elif len(fields) >= 9:
            source_bone = int(fields[0])
            current.append(
                (
                    source_bone,
                    converted_xyz(tuple(map(float, fields[1:4]))),
                    converted_xyz(tuple(map(float, fields[4:7]))).normalized(),
                    (float(fields[7]), 1.0 - float(fields[8])),
                )
            )
            if len(current) == 3:
                triangles.append((material, tuple(current)))
                current = []
    if len(triangles) != 680:
        raise RuntimeError(f"expected 680 source triangles, got {len(triangles)}")
    return triangles


def clear_scene():
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.armatures, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def make_materials():
    result = {}
    for index in range(6):
        filename = f"Texture_{index}.png"
        path = ASSETS / filename
        image = bpy.data.images.load(str(path), check_existing=False)
        image.name = f"Gengar_{filename}"
        image.colorspace_settings.name = "sRGB"
        image.pack()
        material = bpy.data.materials.new(f"m{index}ClampSClampT")
        material.use_nodes = True
        nodes = material.node_tree.nodes
        nodes.clear()
        output = nodes.new("ShaderNodeOutputMaterial")
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        texture.interpolation = "Closest"
        texture.extension = "EXTEND"
        shader.inputs["Roughness"].default_value = 0.8
        shader.inputs["Specular IOR Level"].default_value = 0.25
        material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
        material.node_tree.links.new(texture.outputs["Alpha"], shader.inputs["Alpha"])
        material.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
        result[filename] = material
    return result


def make_mesh(triangles, materials):
    vertices = []
    faces = []
    normals = []
    uvs = []
    owners = []
    material_indices = []
    material_order = list(materials)
    for material, corners in triangles:
        runtime_bones = [SOURCE_TO_RUNTIME.get(corner[0]) for corner in corners]
        if None in runtime_bones:
            raise RuntimeError(f"triangle has unmapped ownership: {runtime_bones}")
        # Smash model parts are rigid. Source seam triangles can name different
        # rigid bones per corner, so freeze the whole triangle to its majority
        # owner (first-corner tie break) rather than creating stretched seams.
        counts = Counter(runtime_bones)
        owner = max(counts, key=lambda candidate: (counts[candidate], -runtime_bones.index(candidate)))
        base = len(vertices)
        for _, position, normal, uv in corners:
            vertices.append(position)
            normals.append(normal)
            uvs.append(uv)
            owners.append(owner)
        faces.append((base, base + 1, base + 2))
        material_indices.append(material_order.index(material))

    mesh = bpy.data.meshes.new("Gengar_Stadium2_Partitioned")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for material in material_order:
        mesh.materials.append(materials[material])
    for polygon, material_index in zip(mesh.polygons, material_indices, strict=True):
        polygon.material_index = material_index
        polygon.use_smooth = True
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        uv_layer.data[loop.index].uv = uvs[loop.vertex_index]
    mesh.normals_split_custom_set([tuple(normal) for normal in normals])

    obj = bpy.data.objects.new("Gengar_Partitioned_Mesh", mesh)
    bpy.context.collection.objects.link(obj)
    for index, name, _ in JOINTS:
        group = obj.vertex_groups.new(name=name)
        indices = [i for i, owner in enumerate(owners) if owner == index]
        if indices:
            group.add(indices, 1.0, "REPLACE")
    obj["source"] = "gengar.smd"
    obj["partition_contract"] = "SUPERSEDED Captain-derived RIG_CONTRACT.md / 2026-08-18"
    obj["source_triangle_count"] = len(triangles)
    return obj


def pivots():
    # Measured in the converted Stadium scene. Structural joints deliberately
    # share or interpolate visible pivots; they remain distinct runtime tracks.
    return {
        0: (0, 0, 0), 1: (0, 125, 0), 2: (0, 165, 0),
        3: (100, 180, -25), 4: (112, 180, -28), 5: (132, 122, -31),
        6: (143, 104, -31), 7: (0, 190, 0), 8: (0, 225, 0),
        9: (-100, 180, -25), 10: (-112, 180, -28), 11: (-132, 122, -31),
        12: (0, 202, -91), 13: (-145, 115, -31),
        14: (0, 151, -116),
        15: (77, 67, -16), 16: (82, 48, -25), 17: (88, 28, -31),
        18: (90, 18, -34), 19: (92, 10, -35),
        20: (-77, 67, -16), 21: (-82, 48, -25), 22: (-88, 28, -31),
        23: (-90, 18, -34), 24: (-92, 10, -35),
        25: (0, 145, 45), 26: (0, 151, -125), 27: (0, 157, -185),
    }


def make_armature():
    data = bpy.data.armatures.new("Gengar_Runtime_Rig_28")
    armature = bpy.data.objects.new("Gengar_Runtime_Rig_28", data)
    bpy.context.collection.objects.link(armature)
    bpy.context.view_layer.objects.active = armature
    armature.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    locations = pivots()
    edit_bones = {}
    for index, name, parent_index in JOINTS:
        bone = data.edit_bones.new(name)
        bone.head = locations[index]
        direction = Vector((0, 12, 0))
        if index in {4, 5, 6}:
            direction = Vector((12, -6, 0))
        elif index in {10, 11, 12, 13}:
            direction = Vector((-12, -6, 0))
        elif index in {14, 26, 27}:
            direction = Vector((0, 0, -12))
        elif index in {17, 18, 19, 22, 23, 24}:
            direction = Vector((0, -12, 0))
        bone.tail = Vector(locations[index]) + direction
        bone.use_connect = False
        bone["runtime_index"] = index
        bone["contract_name"] = name
        edit_bones[index] = bone
    for index, _, parent_index in JOINTS:
        if parent_index is not None:
            edit_bones[index].parent = edit_bones[parent_index]
    bpy.ops.object.mode_set(mode="POSE")
    for index, name, _ in JOINTS:
        pose_bone = armature.pose.bones[name]
        pose_bone.rotation_mode = "XYZ"
        pose_bone.custom_shape_scale_xyz = (0.7, 0.7, 0.7)
    bpy.ops.object.mode_set(mode="OBJECT")
    armature.show_in_front = True
    armature.data.display_type = "BBONE"
    armature["runtime_joint_count"] = 28
    armature["existing_runtime_joint_count"] = 26
    armature["prototype_only_new_joints"] = "26 tongue_base; 27 tongue_tip"
    armature["research_status"] = "SUPERSEDED Captain-derived prototype; not production"
    return armature


def bind_mesh(mesh_obj, armature):
    modifier = mesh_obj.modifiers.new("Rigid_Runtime_Armature", "ARMATURE")
    modifier.object = armature
    modifier.use_vertex_groups = True
    mesh_obj.parent = armature


def key_transform(bone, frame, *, location=None, rotation=None, scale=None):
    if location is not None:
        bone.location = location
    if rotation is not None:
        bone.rotation_euler = rotation
    if scale is not None:
        bone.scale = scale
    bone.keyframe_insert("location", frame=frame)
    bone.keyframe_insert("rotation_euler", frame=frame)
    bone.keyframe_insert("scale", frame=frame)


def make_diagnostic_action(armature):
    frames = [1, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220]
    controls = [1, 4, 5, 10, 11, 14, 17, 22, 26, 27]
    bones = {i: armature.pose.bones[JOINTS[i][1]] for i in controls}
    for frame in frames:
        for bone in bones.values():
            key_transform(bone, frame, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1))
    key_transform(bones[4], 20, rotation=(0, math.radians(-20), math.radians(55)))
    key_transform(bones[10], 40, rotation=(0, math.radians(20), math.radians(-55)))
    key_transform(bones[5], 60, rotation=(math.radians(35), math.radians(-35), math.radians(25)))
    key_transform(bones[11], 60, rotation=(math.radians(-35), math.radians(35), math.radians(-25)))
    key_transform(bones[17], 80, location=(0, 32, 0), rotation=(math.radians(-25), 0, math.radians(18)))
    key_transform(bones[22], 100, location=(0, 32, 0), rotation=(math.radians(-25), 0, math.radians(-18)))
    key_transform(bones[1], 120, rotation=(0, math.radians(-10), math.radians(18)))
    key_transform(bones[1], 140, location=(0, -12, 0), scale=(1.14, 0.76, 1.12))
    key_transform(bones[1], 160, location=(0, 14, 0), scale=(0.92, 1.22, 0.92))
    key_transform(bones[14], 180, rotation=(math.radians(-25), 0, 0))
    key_transform(bones[14], 200, rotation=(math.radians(-18), 0, 0))
    key_transform(bones[26], 200, location=(0, 0, -28), scale=(1, 1, 1.35))
    key_transform(bones[27], 200, location=(0, 0, -55), rotation=(math.radians(18), 0, 0), scale=(1, 1, 1.25))
    key_transform(bones[1], 220, rotation=(0, math.radians(-13), math.radians(20)), scale=(1.10, 0.85, 1.08))
    key_transform(bones[4], 220, rotation=(math.radians(15), math.radians(-25), math.radians(70)))
    key_transform(bones[10], 220, rotation=(math.radians(-15), math.radians(25), math.radians(-70)))
    key_transform(bones[5], 220, rotation=(math.radians(40), math.radians(-40), math.radians(30)))
    key_transform(bones[11], 220, rotation=(math.radians(-40), math.radians(40), math.radians(-30)))
    key_transform(bones[17], 220, location=(0, 22, 0), rotation=(math.radians(-25), 0, math.radians(20)))
    key_transform(bones[22], 220, location=(0, 22, 0), rotation=(math.radians(-25), 0, math.radians(-20)))
    key_transform(bones[14], 220, rotation=(math.radians(-28), 0, 0))
    key_transform(bones[26], 220, location=(0, 0, -35), rotation=(math.radians(-10), 0, 0), scale=(1, 1, 1.4))
    key_transform(bones[27], 220, location=(0, 0, -70), rotation=(math.radians(30), 0, 0), scale=(1, 1, 1.35))
    action = armature.animation_data.action
    action.name = "DIAGNOSTIC_extreme_partition_test"
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 220


def add_floor():
    bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, -45))
    floor = bpy.context.object
    floor.name = "Diagnostic_Ground"
    material = bpy.data.materials.new("Diagnostic_Ground_Material")
    material.diffuse_color = (0.035, 0.045, 0.07, 1)
    material.use_nodes = True
    material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.035, 0.045, 0.07, 1)
    material.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    floor.data.materials.append(material)


def setup_render():
    scene = bpy.context.scene
    # Workbench is deliberately used for deterministic diagnostic renders.
    # Eevee 5.2 currently crashes in this host's headless GPU shader compiler.
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.render.resolution_x = 600
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.015, 0.02, 0.04)
    scene.view_settings.look = "AgX - Medium High Contrast"
    bpy.ops.object.camera_add(location=(430, 310, -590))
    camera = bpy.context.object
    camera.name = "Diagnostic_Camera"
    direction = Vector((0, 125, 0)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 470
    scene.camera = camera
    bpy.ops.object.light_add(type="AREA", location=(250, 420, -350))
    key = bpy.context.object
    key.name = "Key_Light"
    key.data.energy = 1100
    key.data.shape = "DISK"
    key.data.size = 350
    key.rotation_euler = (math.radians(45), 0, math.radians(145))
    bpy.ops.object.light_add(type="AREA", location=(-300, 220, -180))
    fill = bpy.context.object
    fill.name = "Fill_Light"
    fill.data.energy = 800
    fill.data.size = 300
    fill.rotation_euler = (math.radians(70), 0, math.radians(-70))
    bpy.ops.object.light_add(type="AREA", location=(0, 300, 300))
    rim = bpy.context.object
    rim.name = "Rim_Light"
    rim.data.energy = 950
    rim.data.size = 260
    rim.rotation_euler = (math.radians(-35), 0, math.radians(180))


def render_frames():
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    frames = [
        (1, "Neutral_bind"), (20, "Left_arm"), (40, "Right_arm"),
        (60, "Hands"), (80, "Left_foot"), (100, "Right_foot"),
        (120, "Body_lean"), (140, "Body_squash"), (160, "Body_stretch"),
        (180, "Jaw"), (200, "Tongue"), (220, "Extreme_combo"),
    ]
    scene = bpy.context.scene
    for frame, label in frames:
        scene.frame_set(frame)
        scene.render.filepath = str(RENDER_DIR / f"{frame:03d}_{label}.png")
        bpy.ops.render.render(write_still=True)
    return frames


def contact_sheet(frames):
    source_scene = bpy.context.scene
    sheet = bpy.data.scenes.new("CONTACT_SHEET")
    sheet.render.engine = "BLENDER_WORKBENCH"
    sheet.display.shading.light = "FLAT"
    sheet.display.shading.color_type = "TEXTURE"
    sheet.render.resolution_x = 1800
    sheet.render.resolution_y = 1600
    sheet.render.resolution_percentage = 100
    sheet.render.image_settings.file_format = "PNG"
    sheet.render.film_transparent = False
    sheet.world = bpy.data.worlds.new("Contact_Sheet_World")
    sheet.world.color = (0.008, 0.01, 0.02)
    camera_data = bpy.data.cameras.new("Contact_Sheet_Camera")
    camera = bpy.data.objects.new("Contact_Sheet_Camera", camera_data)
    sheet.collection.objects.link(camera)
    camera.location = (0, 0, 30)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 16
    sheet.camera = camera
    for panel, (frame, label) in enumerate(frames):
        row, col = divmod(panel, 4)
        x = (col - 1.5) * 4.1
        y = (1 - row) * 5.0 + 0.45
        image = bpy.data.images.load(str(RENDER_DIR / f"{frame:03d}_{label}.png"), check_existing=False)
        material = bpy.data.materials.new(f"Contact_{frame:03d}")
        material.use_nodes = True
        nodes = material.node_tree.nodes
        nodes.clear()
        output = nodes.new("ShaderNodeOutputMaterial")
        emission = nodes.new("ShaderNodeEmission")
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        material.node_tree.links.new(texture.outputs["Color"], emission.inputs["Color"])
        material.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
        bpy.ops.mesh.primitive_plane_add(size=2, location=(x, y, 0))
        plane = bpy.context.object
        for collection in list(plane.users_collection):
            collection.objects.unlink(plane)
        sheet.collection.objects.link(plane)
        plane.name = f"Panel_{frame:03d}_{label}"
        plane.scale = (1.85, 1.85, 1)
        plane.data.materials.append(material)
        font_curve = bpy.data.curves.new(f"Label_{frame:03d}", "FONT")
        font_curve.body = f"{frame:03d}  {label.replace('_', ' ')}"
        font_curve.align_x = "CENTER"
        font_curve.size = 0.30
        text = bpy.data.objects.new(f"Label_{frame:03d}", font_curve)
        sheet.collection.objects.link(text)
        text.location = (x, y - 2.05, 0.1)
        text.data.materials.append(bpy.data.materials.new(f"LabelMat_{frame:03d}"))
        text.data.materials[0].diffuse_color = (0.9, 0.92, 1.0, 1)
    sheet.render.filepath = str(CONTACT_SHEET)
    bpy.context.window.scene = sheet
    bpy.ops.render.render(write_still=True)
    bpy.context.window.scene = source_scene


def add_contract_text(armature):
    text = bpy.data.texts.new("RUNTIME_JOINT_ORDER.txt")
    text.write("Gengar permanent prototype runtime order\n")
    text.write("Indices 0-25 preserve the inspected hierarchy. 26-27 are Blender-only prototype additions.\n\n")
    for index, name, parent in JOINTS:
        text.write(f"{index:02d} parent={'root' if parent is None else f'{parent:02d}'} {name}\n")
    notes = bpy.data.texts.new("PROTOTYPE_NOTES.txt")
    notes.write(
        "Source: committed gengar.smd and Texture_0.png through Texture_5.png.\n"
        "All images are packed into this blend. Mesh uses rigid one-control ownership.\n"
        "Body contains source body/face/teeth groups. Arms and hands use the original rigid Stadium branches.\n"
        "Feet use the original left/right rigid branches. Jaw uses mouth cavity and lower-jaw groups.\n"
        "Tongue base/tip use the original red tongue segments. Extreme frame 220 is diagnostic, not an expected gameplay range.\n"
        "Known limitation: rigid source boundaries can expose small seams during extreme squash or rotations; normal ranges are assessed in the contact sheet.\n"
        "Part 12 blink overlay is represented as a named reserved control; production blink geometry was not imported or changed.\n"
    )
    armature["authoritative_prototype"] = True


def main():
    clear_scene()
    materials = make_materials()
    triangles = parse_smd(SOURCE)
    mesh = make_mesh(triangles, materials)
    armature = make_armature()
    bind_mesh(mesh, armature)
    make_diagnostic_action(armature)
    add_floor()
    setup_render()
    add_contract_text(armature)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    frames = render_frames()
    contact_sheet(frames)
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    print(f"PROTOTYPE {OUTPUT}")
    print(f"CONTACT_SHEET {CONTACT_SHEET}")
    print(f"JOINTS {len(JOINTS)} TRIANGLES {len(triangles)}")


if __name__ == "__main__":
    main()
