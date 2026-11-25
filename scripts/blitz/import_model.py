"""Fit the actual segmented Blitz mesh to the unchanged native HumanoidRig.

Every triangle remains owned by exactly one anatomical bone. Atlas boundaries
are geometrically clipped, rather than stretching a large image into TMEM.
The saved source scene owns the resulting editable geometry and packed images.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import math

import bpy
from mathutils import Matrix, Vector

from scripts.blitz.blitz_formats import NAMES, read_model, read_skeleton
from scripts.blitz_humanoid.rig import runtime_world_matrices

SOURCE_TO_AUTHOR = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
OWNER_NAMES = tuple("spine" if name == "torso" else name for name in NAMES)
CHILDREN = {2: 3, 3: 4, 5: 6, 6: 7, 9: 10, 10: 11, 12: 13, 13: 14}


def make_calibration(rig, pivots):
    """Return per-segment rest-fit rotations, axial/radial scales and anchors.

Blitz's rest limbs point upward. Native limbs have their donor rest directions.
Their individual basis changes are also used by retarget.py; copying source
Euler values would rotate the native limbs around the wrong anatomical axes.
"""
    target = {bone.name: bone.matrix_local.translation.copy() for bone in rig.data.bones}
    calibration = {}
    for index, name in enumerate(OWNER_NAMES):
        origin = Vector(pivots[index])
        destination = target[name]
        if index in CHILDREN:
            child = CHILDREN[index]
            axis = Vector(pivots[child]) - origin
            length = target[OWNER_NAMES[child]] - destination
            rotation = (SOURCE_TO_AUTHOR @ axis.normalized()).rotation_difference(length.normalized()).to_matrix() @ SOURCE_TO_AUTHOR
            axial = length.length / axis.length
            radial = 0.092 if name.startswith("upper_arm") else 0.085 if name.startswith("forearm") else 0.100
            axis.normalize()
        elif name.startswith("hand."):
            parent = index - 1
            axis = (origin - Vector(pivots[parent])).normalized()
            direction = (destination - target[OWNER_NAMES[parent]]).normalized()
            rotation = (SOURCE_TO_AUTHOR @ axis).rotation_difference(direction).to_matrix() @ SOURCE_TO_AUTHOR
            axial, radial = 0.072, 0.090
        elif name.startswith("foot."):
            axis = Vector((0, 1, 0))
            # Source toes also point up in rest. Fit them forward in native rest.
            direction = Vector((0, -1, 0))
            rotation = (SOURCE_TO_AUTHOR @ axis).rotation_difference(direction).to_matrix() @ SOURCE_TO_AUTHOR
            axial, radial = 0.075, 0.095
        else:
            axis = Vector((0, 1, 0))
            rotation = SOURCE_TO_AUTHOR.copy()
            axial = 0.073 if name == "spine" else 0.080 if name == "head" else 0.090
            radial = 0.105 if name == "spine" else 0.095 if name == "head" else 0.105
        calibration[index] = dict(name=name, origin=origin, destination=destination,
                                  axis=axis, rotation=rotation, axial=axial, radial=radial)
    return calibration


def fit_point(point, calibration):
    delta = Vector(point) - calibration["origin"]
    axial = calibration["axis"] * delta.dot(calibration["axis"])
    return calibration["destination"] + calibration["rotation"] @ (
        axial * calibration["axial"] + (delta - axial) * calibration["radial"])


def clip_uv(polygon, axis, threshold, keep_upper):
    result = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        va, vb = a[1][axis], b[1][axis]
        inside_a = va >= threshold - 1e-10 if keep_upper else va <= threshold + 1e-10
        inside_b = vb >= threshold - 1e-10 if keep_upper else vb <= threshold + 1e-10
        if inside_a:
            result.append(a)
        if inside_a != inside_b:
            t = (threshold - va) / (vb - va)
            result.append((a[0].lerp(b[0], t), a[1].lerp(b[1], t)))
    return result


def load_tile_material(texture_dir, surface, column, row, alpha):
    path = texture_dir / f"Blitz_{surface}_{column}_{row}.png"
    name = path.stem + ("_mask" if alpha else "_opaque")
    image = bpy.data.images.get(path.stem)
    if image is None:
        image = bpy.data.images.load(str(path.resolve()), check_existing=False)
        image.name = path.stem
        image.colorspace_settings.name = "sRGB"
        image.alpha_mode = "STRAIGHT"
        image.pack()
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    surface_node = nodes.new("ShaderNodeBsdfPrincipled")
    surface_node.inputs["Roughness"].default_value = 0.9
    texture = nodes.new("ShaderNodeTexImage")
    texture.image, texture.interpolation, texture.extension = image, "Closest", "EXTEND"
    material.node_tree.links.new(texture.outputs["Color"], surface_node.inputs["Base Color"])
    if alpha:
        material.node_tree.links.new(texture.outputs["Alpha"], surface_node.inputs["Alpha"])
        if hasattr(material, "surface_render_method"):
            material.surface_render_method = "DITHERED"
    material.node_tree.links.new(surface_node.outputs["BSDF"], output.inputs["Surface"])
    return material


def import_model(rig, profile, source_dir: Path, texture_dir: Path, evidence_dir: Path):
    source_model = source_dir / "models/plyr498.h"
    parts = read_model(source_model)
    pivots = read_skeleton(source_dir / "models/skeleton.h")
    calibration = make_calibration(rig, pivots)
    manifest = json.loads((texture_dir / "texture-manifest.json").read_text(encoding="utf-8"))
    surfaces = {item["index"]: item for item in manifest["source_surfaces"]}
    before = {bone.name: [list(row) for row in bone.matrix_local] for bone in rig.data.bones}
    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    worlds = runtime_world_matrices(profile)
    local = {joint["name"]: worlds[joint["index"]].inverted() @ conversion for joint in profile["joints"]}
    vertices, faces, uvs, material_indices, owners = [], [], [], [], []
    material_lookup, materials, index_by_key = {}, [], {}
    dropped = 0
    for part in parts:
        owner = OWNER_NAMES[part["joint"]]
        fitted = [fit_point(point, calibration[part["joint"]]) for point in part["vertices"]]
        for face, uv, slot in zip(part["faces"], part["uvs"], part["materials"]):
            surface = slot if slot < 2 else 2
            dimensions = surfaces[surface]
            columns, rows = dimensions["columns"], dimensions["rows"]
            polygon = [(fitted[index], Vector((max(0, min(1, value[0] * (2 if slot >= 2 else 1))),
                                               max(0, min(1, value[1]))))) for index, value in zip(face, uv)]
            for row in range(rows):
                for column in range(columns):
                    clipped = polygon
                    for axis, threshold, keep_upper in ((0, column / columns, True), (0, (column + 1) / columns, False),
                                                         (1, row / rows, True), (1, (row + 1) / rows, False)):
                        clipped = clip_uv(clipped, axis, threshold, keep_upper)
                        if len(clipped) < 3:
                            break
                    for offset in range(1, len(clipped) - 1):
                        triangle = (clipped[0], clipped[offset], clipped[offset + 1])
                        packed = [Vector(tuple(round(value) for value in local[owner] @ corner[0])) for corner in triangle]
                        if (packed[1] - packed[0]).cross(packed[2] - packed[0]).length_squared == 0:
                            dropped += 1
                            continue
                        material_key = (surface, column, row, slot == 4)
                        if material_key not in material_lookup:
                            material_lookup[material_key] = len(materials)
                            materials.append(load_tile_material(texture_dir, *material_key))
                        indices = []
                        for point, _ in triangle:
                            key = (owner, *(round(value, 7) for value in point))
                            if key not in index_by_key:
                                index_by_key[key] = len(vertices)
                                vertices.append(tuple(point))
                                owners.append(owner)
                            indices.append(index_by_key[key])
                        faces.append(indices)
                        uvs.append([(corner[1].x * columns - column, corner[1].y * rows - row) for corner in triangle])
                        material_indices.append(material_lookup[material_key])
    mesh = bpy.data.meshes.new("BlitzNativeGeometry")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("BlitzMesh", mesh)
    bpy.context.collection.objects.link(obj)
    for material in materials:
        mesh.materials.append(material)
    layer = mesh.uv_layers.new(name="BlitzNativeUV")
    for polygon, coordinates, material_index in zip(mesh.polygons, uvs, material_indices):
        polygon.material_index = material_index
        for index, uv in zip(polygon.loop_indices, coordinates):
            layer.data[index].uv = uv
    for owner in sorted(set(owners)):
        group = obj.vertex_groups.new(name=owner)
        group.add([index for index, value in enumerate(owners) if value == owner], 1, "REPLACE")
    modifier = obj.modifiers.new("Native rigid skeleton", "ARMATURE")
    modifier.object = rig
    obj["source_asset"] = "NFL Blitz 2000 arcade plyr498.h; pinned revision 89f840d58d152a2a9f230cb8d0cdffbd554c8ded"
    obj["rigid_segments"] = 15
    assert before == {bone.name: [list(row) for row in bone.matrix_local] for bone in rig.data.bones}
    report = dict(schema="blitz-model-fit-v1", source_triangles=sum(len(part["faces"]) for part in parts),
                  native_triangles=len(faces), native_vertices=len(vertices), source_segments=15,
                  rigid_owners=sorted(set(owners)), triangles_by_owner=dict(Counter(owners[face[0]] for face in faces)),
                  quantized_degenerates_removed=dropped, materials=len(materials),
                  source_sha256=hashlib.sha256(source_model.read_bytes()).hexdigest(),
                  rig_unchanged=True, texture_surface_limit_bytes=4096)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "model-import.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    serial = {str(index): {key: list(value) if key in ("origin", "destination", "axis") else
                            [list(row) for row in value] if key == "rotation" else value
                            for key, value in item.items()} for index, item in calibration.items()}
    (evidence_dir / "retarget-calibration.json").write_text(json.dumps(serial, indent=2) + "\n", encoding="utf-8")
    return obj, calibration, report


def import_football(rig, profile, source_dir: Path, texture_dir: Path, evidence_dir: Path,
                    replace=False):
    """Install the actual 48-triangle source football as a native hand variant.

    Geometry is authored in right-hand native coordinates before conversion to
    the editable mesh's authoring rest coordinates. The native serializer can
    reuse this exact surface for a centered projectile without duplicating it.
    """
    prior = bpy.data.objects.get("BlitzFootball")
    if prior is not None:
        if not replace:
            raise ValueError("The authored football already exists")
        bpy.data.objects.remove(prior, do_unlink=True)
    path = source_dir / "models/medball2.sdl"
    text = path.read_text(encoding="utf-8")
    points = [Vector(tuple(map(float, item.split(","))))
              for item in re.findall(r"cv\(\(([^)]+)\),\s*1\)", text)]
    texture_coords = [tuple(map(float, item.split(",")))
                      for item in re.findall(r"st\(\s*([^)]*)\)", text)]
    records = [(tuple(map(int, vertices.split(","))), tuple(map(int, uv.split(","))))
               for vertices, uv in re.findall(r"polygon\s*\(\(([^)]*)\),\(([^)]*)\),\s*0\s*\)", text)]
    if (len(points), len(texture_coords), len(records)) != (26, 66, 48):
        raise ValueError("Pinned source football topology differs")
    center = Vector(tuple((min(point[k] for point in points) + max(point[k] for point in points)) / 2 for k in range(3)))
    grip = Vector((45, 0, 20))
    native = [grip + Vector(((point.z - center.z) * 26,
                             (point.x - center.x) * 26,
                             (point.y - center.y) * 26)) for point in points]
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    worlds = runtime_world_matrices(profile)
    hand_index = next(joint["index"] for joint in profile["joints"] if joint["name"] == "hand.R")
    to_author = conversion.inverted() @ worlds[hand_index]
    vertices = [to_author @ point for point in native]
    # Ensure exterior winding rather than depending on SDL converter options.
    signed = 0.0
    for face, _ in records:
        a, b, c = (native[index] for index in face)
        signed += (b - a).cross(c - a).dot((a + b + c) / 3 - grip)
    if signed < 0:
        records = [(face[::-1], uv[::-1]) for face, uv in records]
    mesh = bpy.data.meshes.new("BlitzFootballGeometry")
    mesh.from_pydata(vertices, [], [face for face, _ in records])
    mesh.update()
    obj = bpy.data.objects.new("BlitzFootball", mesh)
    bpy.context.collection.objects.link(obj)
    # The entire source ball occupies the lower hedshu tile. SDL ST values are
    # bottom-origin normalized coordinates; they need no C-array V reversal.
    material = bpy.data.materials.get("Blitz_1_0_0_opaque") or load_tile_material(texture_dir, 1, 0, 0, False)
    mesh.materials.append(material)
    layer = mesh.uv_layers.new(name="BlitzFootballUV")
    for polygon, (_, indices) in zip(mesh.polygons, records):
        for loop_index, index in zip(polygon.loop_indices, indices):
            u, v = texture_coords[index]
            if not 0 <= u <= 1 or not 0 <= v <= .5:
                raise ValueError("Football texture escapes its native 4KiB tile")
            layer.data[loop_index].uv = (u, v * 2)
    group = obj.vertex_groups.new(name="hand.R")
    group.add(list(range(len(vertices))), 1, "REPLACE")
    modifier = obj.modifiers.new("Native rigid skeleton", "ARMATURE")
    modifier.object = rig
    obj["blitz_role"] = "football"
    obj["source_asset"] = "NFL Blitz 2000 arcade models/medball2.sdl"
    obj["native_hand_grip"] = list(grip)
    obj.hide_render = True
    obj.hide_set(True)
    report = dict(schema="blitz-football-fit-v1", source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  source_vertices=len(points), source_triangles=len(records), mesh=obj.name,
                  role="football", rigid_owner="hand.R", native_grip=list(grip),
                  held_bounds={side: [function(point[k] for point in native) for k in range(3)]
                               for side, function in (("min", min), ("max", max))},
                  native_texture_bytes=4096, source_texture="hedshu.tga; lower64x32 tile",
                  default_visible=False, projectile_uses_same_geometry=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "football-import.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return obj, report


def add_waist_cap(rig, evidence_dir: Path, replace=False):
    """Close the rigid torso/pelvis seam with a small overlapping navy surface.

    Both native joints share this pivot. A rounded pelvis-owned insert stays
    inside the jersey in idle and fills the exposed opening when the spine
    twists. Existing source mesh vertices, rest bones and Action poses stay put.
    """
    prior = bpy.data.objects.get("BlitzWaistCap")
    if prior is not None:
        if not replace:
            raise ValueError("The authored waist cap already exists")
        bpy.data.objects.remove(prior, do_unlink=True)
    center = rig.data.bones["pelvis"].matrix_local.translation.copy()
    count = 12
    rings = ((-.145, .135, .105), (.015, .180, .135), (.155, .135, .105))
    vertices = [center + Vector((rx * math.cos(2 * math.pi * index / count),
                                ry * math.sin(2 * math.pi * index / count), height))
                for height, rx, ry in rings for index in range(count)]
    bottom, top = len(vertices), len(vertices) + 1
    vertices.extend((center + Vector((0, 0, rings[0][0])), center + Vector((0, 0, rings[-1][0]))))
    faces = []
    for ring in range(len(rings) - 1):
        for index in range(count):
            next_index = (index + 1) % count
            a, b = ring * count + index, ring * count + next_index
            c, d = (ring + 1) * count + index, (ring + 1) * count + next_index
            faces.extend(((a, b, d), (a, d, c)))
    for index in range(count):
        next_index = (index + 1) % count
        faces.extend(((bottom, next_index, index),
                      (top, 2 * count + index, 2 * count + next_index)))
    mesh = bpy.data.meshes.new("BlitzWaistCapGeometry")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("BlitzWaistCap", mesh)
    bpy.context.collection.objects.link(obj)
    material = bpy.data.materials.get("Blitz_2_0_3_opaque")
    if material is None:
        raise ValueError("The saved jersey tile is required for a matching waist seam")
    mesh.materials.append(material)
    uv = mesh.uv_layers.new(name="BlitzWaistCapUV")
    for corner in uv.data:
        corner.uv = (32.5 / 64, 16.5 / 32)
    group = obj.vertex_groups.new(name="pelvis")
    group.add(list(range(len(vertices))), 1, "REPLACE")
    modifier = obj.modifiers.new("Native rigid skeleton", "ARMATURE")
    modifier.object = rig
    obj["authoring_purpose"] = "Navy overlapping torso/waist rigid seam cap; no source motion changes"
    report = dict(schema="blitz-waist-cap-v1", mesh=obj.name, owner="pelvis", triangles=len(faces),
                  center=list(center), rings=[list(ring) for ring in rings],
                  material=material.name, additional_texture_bytes=0,
                  original_body_vertices_unchanged=True, native_rest_unchanged=True)
    (evidence_dir / "waist-cap.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return obj, report


def use_rom_football_texture(rig, profile, texture_path: Path, evidence_dir: Path):
    """Apply the supplied ROM's unmodified dedicated lace tile cylindrically."""
    obj = bpy.data.objects["BlitzFootball"]
    before = [vertex.co.copy() for vertex in obj.data.vertices]
    image = bpy.data.images.load(str(texture_path.resolve()), check_existing=False)
    image.name = "BlitzFootballROM32"
    if tuple(image.size) != (32, 32):
        raise ValueError("Expected the supplied ROM's original32x32 football tile")
    image.alpha_mode, image.colorspace_settings.name = "STRAIGHT", "sRGB"
    image.pack()
    material = bpy.data.materials.new("BlitzFootballROMLaces")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output, surface, texture = (nodes.new(kind) for kind in
                                ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexImage"))
    surface.inputs["Roughness"].default_value = .9
    texture.image, texture.interpolation, texture.extension = image, "Closest", "REPEAT"
    material.node_tree.links.new(texture.outputs["Color"], surface.inputs["Base Color"])
    material.node_tree.links.new(surface.outputs["BSDF"], output.inputs["Surface"])
    obj.data.materials.clear()
    obj.data.materials.append(material)
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    hand = next(joint["index"] for joint in profile["joints"] if joint["name"] == "hand.R")
    to_hand = runtime_world_matrices(profile)[hand].inverted() @ conversion
    points = [to_hand @ vertex.co for vertex in obj.data.vertices]
    grip = Vector(obj["native_hand_grip"])
    minimum, maximum = min(point.x for point in points), max(point.x for point in points)
    layer = obj.data.uv_layers.active
    for polygon in obj.data.polygons:
        coordinates = []
        for vertex in polygon.vertices:
            point = points[vertex] - grip
            angle = (math.atan2(point.z, point.y) / (2 * math.pi)) % 1
            longitudinal = (points[vertex].x - minimum) / (maximum - minimum)
            coordinates.append([angle, max(.5 / 32, min(1 - .5 / 32, longitudinal))])
        # Unwrap each triangle across the cylinder seam. The native RDP surface
        # repeats with a power-of-two mask; no triangle crosses the whole atlas.
        if max(uv[0] for uv in coordinates) - min(uv[0] for uv in coordinates) > .5:
            for uv in coordinates:
                if uv[0] < .5:
                    uv[0] += 1
        for loop_index, coordinate in zip(polygon.loop_indices, coordinates):
            layer.data[loop_index].uv = coordinate
    assert all(vertex.co == point for vertex, point in zip(obj.data.vertices, before))
    obj["football_texture"] = "Supplied NFL Blitz ROM ball_1.png, unmodified dedicated lace tile"
    report = dict(schema="blitz-football-rom-texture-v1", source=str(texture_path.resolve()),
                  sha256=hashlib.sha256(texture_path.read_bytes()).hexdigest(), pixels=[32, 32],
                  rgba16_bytes=2048, colors_unmodified=True, uv="cylindrical, nativeX longitudinal, nativeZ+ lace side",
                  native_grip=list(grip), geometry_unchanged=True, body_materials_unchanged=True)
    (evidence_dir / "football-texture.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    import_path = evidence_dir / "football-import.json"
    if import_path.exists():
        imported = json.loads(import_path.read_text(encoding="utf-8"))
        imported["original_mesh_texture"] = "hedshu.tga; lower64x32 tile"
        imported["source_texture"] = "Supplied ROM ball_1.png; unmodified32x32 dedicated lace tile"
        imported["native_texture_bytes"] = 2048
        imported["texture_report"] = "football-texture.json"
        import_path.write_text(json.dumps(imported, indent=2) + "\n", encoding="utf-8")
    return report
