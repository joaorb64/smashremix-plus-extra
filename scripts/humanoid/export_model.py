"""Export the actual editable Blender mesh into the Humanoid package.

Supports identity mesh transforms, triangles, solid colors or small RGBA16
image materials and one full-weight bone owner per triangle. Reads rest
geometry, never a posed mesh.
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
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.profile import load_profile, PROFILE_PATH
from scripts.humanoid.rig import RIG_NAME, expected_bone_matrices, runtime_world_matrices
from scripts.humanoid.model import build_model
from scripts.humanoid.textures import validate_texture
from scripts.humanoid.neutral_special import validate_muzzle
from scripts.boris.weapons import load_weapons


def collect_material(material):
    """Accept an explicit solid or single-image Principled surface."""
    if material is None or material.node_tree is None:
        raise ValueError("Use a Principled material connected to Material Output")
    if material.animation_data or material.node_tree.animation_data:
        raise ValueError("Animated materials are unsupported; use static Base Color")
    nodes = list(material.node_tree.nodes)
    if any(node.mute for node in nodes):
        raise ValueError("Muted material nodes cannot represent the exported surface")
    surface = [node for node in nodes if node.type == "BSDF_PRINCIPLED"]
    outputs = [node for node in nodes if node.type == "OUTPUT_MATERIAL"]
    images = [node for node in nodes if node.type == "TEX_IMAGE"]
    links = list(material.node_tree.links)
    if len(surface) != 1 or len(outputs) != 1:
        raise ValueError("Only one Principled surface and Material Output are supported")
    bsdf, output = surface[0], outputs[0]
    allowed = {(bsdf.outputs["BSDF"], output.inputs["Surface"])}
    color = bsdf.inputs["Base Color"].default_value
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in color):
        raise ValueError("Base Color components must be finite values from zero to one")
    if not images:
        if (len(nodes) != 2 or len(links) != 1 or
                {(link.from_socket, link.to_socket) for link in links} != allowed):
            raise ValueError("Only a solid Principled Base Color or one image texture is supported; shader graphs cannot export")
        if abs(color[3] - 1) > 1e-6 or abs(bsdf.inputs["Alpha"].default_value - 1) > 1e-6:
            raise ValueError("Transparent solid materials are outside the rigid model format")
        return {"color": [round(value * 255) for value in color]}
    if len(images) != 1 or len(nodes) != 3:
        raise ValueError("Only one Image Texture directly connected to Base Color is supported")
    node = images[0]
    allowed.add((node.outputs["Color"], bsdf.inputs["Base Color"]))
    use_alpha = bsdf.inputs["Alpha"].is_linked
    if use_alpha:
        allowed.add((node.outputs["Alpha"], bsdf.inputs["Alpha"]))
    elif abs(bsdf.inputs["Alpha"].default_value - 1) > 1e-6:
        raise ValueError("Image surfaces require opaque alpha or the same image's binary Alpha link")
    if (len(links) != len(allowed) or
            {(link.from_socket, link.to_socket) for link in links} != allowed):
        raise ValueError("Image Texture must directly drive Base Color and optionally Alpha; shader graphs cannot export")
    image = node.image
    if (image is None or image.source not in ("FILE", "GENERATED") or
            image.is_float or image.channels != 4 or
            image.colorspace_settings.name != "sRGB" or image.alpha_mode != "STRAIGHT"):
        raise ValueError("Texture image must be static, byte RGBA, straight alpha and sRGB")
    if image.source == "FILE" and image.packed_file is None:
        raise ValueError("Pack texture images into the authored Blender file before export")
    if node.projection != "FLAT":
        raise ValueError("Image texture projection must be FLAT with the active UV map")
    width, height = tuple(image.size)
    # Byte-backed sRGB image.pixels contains normalized source bytes. Do not
    # apply another transfer curve; only quantize those bytes to RGBA5551.
    pixels = list(image.pixels)
    if len(pixels) != width * height * 4:
        raise ValueError("Texture pixels are missing or have an unexpected channel count")
    rgba16 = bytearray()
    for y in range(height - 1, -1, -1):  # Blender rows bottom-up, RDP rows top-down
        for x in range(width):
            rgba = pixels[(y * width + x) * 4:(y * width + x + 1) * 4]
            if any(not math.isfinite(value) or not 0 <= value <= 1 for value in rgba):
                raise ValueError("Texture components must be finite values from zero to one")
            if use_alpha and min(abs(rgba[3]), abs(rgba[3] - 1)) > 1e-6:
                raise ValueError("RGBA16 supports only binary texture alpha; partial transparency is unsupported")
            red, green, blue = (round(value * 255) >> 3 for value in rgba[:3])
            alpha = int(rgba[3] >= .5) if use_alpha else 1
            rgba16.extend(struct.pack(">H", red << 11 | green << 6 | blue << 1 | alpha))
    texture = {"width": width, "height": height, "rgba16": bytes(rgba16),
               "extension": node.extension, "filter": node.interpolation, "alpha": use_alpha}
    validate_texture(texture)
    return {"color": [255, 255, 255, 255], "texture": texture}


def collect_triangles(profile, rig, weapons=None, special_props=None):
    weapons = load_weapons() if weapons is None else weapons
    special_props = [] if special_props is None else special_props
    seen_props = set()
    for prop in special_props:
        prop_id, mesh = prop.get("prop_id"), prop.get("mesh")
        if not isinstance(prop_id, str) or not prop_id or not isinstance(mesh, str) or not mesh:
            raise ValueError("Special props require nonempty prop_id and mesh names")
        if prop_id in seen_props:
            raise ValueError(f"Duplicate special prop: {prop_id}")
        seen_props.add(prop_id)
    expected = expected_bone_matrices(profile)
    if rig is None or rig.type != "ARMATURE":
        raise ValueError("Humanoid armature is missing")
    identity = Matrix.Identity(4)
    if max(abs(rig.matrix_world[r][c]-identity[r][c]) for r in range(4) for c in range(4)) > 1e-6:
        raise ValueError("Armature object transforms must be identity")
    names = {j["name"]: j["index"] for j in profile["joints"]}
    if set(rig.data.bones.keys()) != set(names):
        raise ValueError("Mesh export rig differs from profile")
    for joint in profile["joints"]:
        bone = rig.data.bones[joint["name"]]
        parent = joint["parent"]
        if (bone.parent.name if bone.parent else None) != (profile["joints"][parent]["name"] if parent is not None else None):
            raise ValueError("Mesh export rig hierarchy differs from profile")
        if max(abs(bone.matrix_local[r][c]-expected[joint["index"]][r][c]) for r in range(4) for c in range(4)) > 2e-5:
            raise ValueError(f"Rest matrix changed: {bone.name}")
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    inverse_bind = [world.inverted() for world in runtime_world_matrices(profile)]
    triangles = []
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise ValueError("Scene contains no mesh")
    expected_objects = {weapon[field]: (role, weapon["key"])
                        for weapon in weapons
                        for field, role in (("mesh", "weapon"), ("flash_mesh", "weapon_flash"))
                        if weapon[field] is not None}
    for prop in special_props:
        if prop["mesh"] in expected_objects:
            raise ValueError(f"Special-prop mesh collides with a weapon mesh: {prop['mesh']}")
        expected_objects[prop["mesh"]] = ("special_prop", prop["prop_id"])
    missing = set(expected_objects) - {obj.name for obj in meshes}
    if missing:
        raise ValueError("Missing registered attachment meshes: " + ", ".join(sorted(missing)))
    # Body first, then registry order; scene object insertion order cannot alter offsets.
    order = {name: index for index, name in enumerate(expected_objects)}
    meshes.sort(key=lambda obj: (2 if obj.get("boris_role") == "hand_variant" else int(obj.name in order),
                                order.get(obj.name, 0), obj.name))
    seen_variants = set()
    for obj in meshes:
        role = obj.get("boris_role")
        weapon_id = obj.get("boris_weapon_id")
        prop_id = obj.get("boris_prop_id")
        if role not in (None, "weapon", "weapon_flash", "hand_variant", "special_prop"):
            raise ValueError(f"Unsupported Boris mesh role: {obj.name}")
        variant_id = None
        if role == "hand_variant":
            size_class, side = obj.get("boris_hand_size"), obj.get("boris_hand_side")
            hand_scale = obj.get("boris_hand_scale")
            if (type(size_class) is not int or size_class not in (2, 4) or side not in ("L", "R") or
                    obj.name != f"BorisSlapper{size_class}x.{side}" or weapon_id is not None or prop_id is not None):
                raise ValueError(f"Invalid hand variant metadata: {obj.name}")
            if type(hand_scale) not in (int, float) or not math.isfinite(hand_scale) or hand_scale <= 0:
                raise ValueError(f"Hand variant requires a finite positive boris_hand_scale: {obj.name}")
            variant_id = f"slapper_{size_class}x_{side.lower()}"
            if variant_id in seen_variants:
                raise ValueError(f"Duplicate hand variant: {variant_id}")
            seen_variants.add(variant_id)
        elif role == "special_prop":
            if (not isinstance(prop_id, str) or not prop_id or weapon_id is not None or
                    expected_objects.get(obj.name) != (role, prop_id)):
                raise ValueError(f"Special-prop mesh role/identity differs from registry or is duplicated: {obj.name}")
        elif prop_id is not None or expected_objects.get(obj.name, (None, None)) != (role, weapon_id):
            raise ValueError(f"Weapon mesh role/identity differs from registry or is duplicated: {obj.name}")
        if role == "weapon":
            validate_muzzle(obj.get("boris_muzzle_local"))
        if role is not None and not obj.data.polygons:
            raise ValueError(f"Attachment mesh has no geometry: {obj.name}")
        if max(abs(obj.matrix_world[r][c]-identity[r][c]) for r in range(4) for c in range(4)) > 1e-6:
            raise ValueError(f"Apply mesh object transforms: {obj.name}")
        if obj.data.shape_keys or obj.data.animation_data or obj.animation_data or obj.constraints:
            raise ValueError(f"Unsupported mesh deformation or object animation: {obj.name}")
        if len(obj.modifiers) != 1 or obj.modifiers[0].type != "ARMATURE" or obj.modifiers[0].object != rig:
            raise ValueError(f"Mesh requires exactly its Humanoid armature modifier: {obj.name}")
        modifier = obj.modifiers[0]
        if modifier.use_deform_preserve_volume:
            raise ValueError("Dual-quaternion preview does not represent rigid runtime geometry")
        if (not modifier.use_vertex_groups or modifier.use_bone_envelopes or
                modifier.use_multi_modifier or modifier.vertex_group or
                not modifier.show_viewport or not modifier.show_render):
            raise ValueError(f"Armature modifier must use unmasked vertex groups in viewport and render: {obj.name}")
        groups = {group.index: names.get(group.name) for group in obj.vertex_groups}
        owners = []
        for vertex in obj.data.vertices:
            weighted = [(groups[g.group], g.weight) for g in vertex.groups if g.weight > 1e-6]
            if len(weighted) != 1 or weighted[0][0] is None or abs(weighted[0][1]-1) > 1e-6:
                raise ValueError(f"Vertex {vertex.index} of {obj.name} needs one full-weight runtime bone")
            owner = weighted[0][0]
            owner_name = profile["joints"][owner]["name"]
            if not rig.data.bones[owner_name].use_deform:
                raise ValueError(f"Weighted bone must have deformation enabled: {owner_name}")
            owners.append(owner)
        materials = [collect_material(material) for material in obj.data.materials]
        uv_layer = obj.data.uv_layers.active
        for polygon in obj.data.polygons:
            if len(polygon.vertices) != 3:
                raise ValueError("Triangulate the edited mesh before export")
            owner_set = {owners[i] for i in polygon.vertices}
            if len(owner_set) != 1:
                raise ValueError("A triangle crosses rigid bone ownership; split the mesh at the joint")
            owner = owner_set.pop()
            if role == "hand_variant" and profile["joints"][owner]["name"] != f"hand.{side}":
                raise ValueError(f"Hand variant must use its matching hand owner: {obj.name}")
            if polygon.material_index >= len(materials):
                raise ValueError("A triangle references a missing material")
            points = [tuple(inverse_bind[owner] @ conversion @ obj.data.vertices[i].co)
                      for i in polygon.vertices]
            triangle = {"joint": owner, "vertices": points, **materials[polygon.material_index]}
            if role is not None:
                triangle["role"] = role
                if role == "hand_variant":
                    triangle["hand_variant_id"] = variant_id
                    triangle["hand_scale"] = hand_scale
                elif role == "special_prop":
                    triangle["prop_id"] = prop_id
                else:
                    triangle["weapon_id"] = weapon_id
            if "texture" in triangle:
                if uv_layer is None:
                    raise ValueError("Textured mesh requires an active UV map")
                if len(obj.data.uv_layers) != 1:
                    raise ValueError("Textured mesh requires one unambiguous active UV map")
                triangle["uv"] = [tuple(uv_layer.data[index].uv) for index in polygon.loop_indices]
            triangles.append(triangle)
    if seen_variants and seen_variants != {f"slapper_{scale}x_{side}" for scale in (2, 4) for side in ("l", "r")}:
        raise ValueError("Slapper requires both hands for normal and smash presentation classes")
    return triangles


def export_model(profile, rig, native_main, native_model, weapons=None, special_props=None):
    weapons = load_weapons() if weapons is None else weapons
    special_props = [] if special_props is None else special_props
    main, model, report = build_model(profile, native_main, native_model,
                                      collect_triangles(profile, rig, weapons, special_props))
    stock_path = ROOT / 'extra_characters/Boris/stock_icon.png'
    if stock_path.is_file():
        from scripts.boris.lifecycle import stock_pixels, install_stock
        image=bpy.data.images.load(str(stock_path),check_existing=False)
        try:
            image.colorspace_settings.name='Non-Color'
            indices,palette=stock_pixels(image)
        finally:
            bpy.data.images.remove(image)
        model,report['stock_icon']=install_stock(profile,main,model,indices,palette)
        report['model_bytes']=len(model)
        report['character_sha256']=hashlib.sha256(model).hexdigest()
    for weapon in weapons:
        report["attachments"][weapon["key"]]["muzzle_local"] = list(validate_muzzle(
            bpy.context.scene.objects[weapon["mesh"]]["boris_muzzle_local"]))
    return main, model, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=PROFILE_PATH)
    parser.add_argument("--donor-dir", type=Path, required=True,
                        help="Native resources extracted by the system-Python pipeline")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    profile = load_profile(args.profile)
    main_bytes, model_bytes, report = export_model(
        profile, bpy.data.objects.get(RIG_NAME),
        (args.donor_dir / "main.bin").read_bytes(), (args.donor_dir / "character.bin").read_bytes())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "main.bin").write_bytes(main_bytes)
    (args.output_dir / "character.bin").write_bytes(model_bytes)
    (args.output_dir / "model-report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({key: value for key,value in report.items() if key != "packed_triangles"}))


if __name__ == "__main__":
    main()
