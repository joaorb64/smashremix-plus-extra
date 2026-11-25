"""Check Boris's authored packed-image/UV export in a disposable Blender process.

Run Blender --background boris.blend --python-exit-code 1 --python this_file
-- --native-dir PATH. The source .blend is never saved or modified on disk.
"""
import argparse
from pathlib import Path
import struct
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
from boris_model_fixture import collect_triangles, export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import RIG_NAME


def rejected(callback, description):
    try:
        callback()
    except ValueError:
        return
    raise AssertionError(f"Exporter accepted {description}")


def skeleton_snapshot(rig):
    return [(bone.name, bone.parent.name if bone.parent else None,
             tuple(tuple(row) for row in bone.matrix_local),
             tuple(tuple(row) for row in rig.pose.bones[bone.name].matrix_basis))
            for bone in rig.data.bones]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-dir", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    donor_main = (args.native_dir / "main.bin").read_bytes()
    donor_model = (args.native_dir / "character.bin").read_bytes()
    read = lambda: collect_triangles(profile, rig)
    export = lambda: export_model(profile, rig, donor_main, donor_model)
    initial_skeleton = skeleton_snapshot(rig)
    initial_triangles = read()
    initial = export()
    assert any("texture" in triangle for triangle in initial_triangles), "Boris has no authored textured geometry"
    assert initial == export(), "Unchanged authored source did not export deterministically"

    selected = None
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for polygon in obj.data.polygons:
            material = obj.data.materials[polygon.material_index]
            nodes = [node for node in material.node_tree.nodes if node.type == "TEX_IMAGE"]
            if nodes:
                selected = obj, polygon.index, material, nodes[0]
                break
        if selected:
            break
    assert selected, "No image-backed material found on Boris"
    mesh, polygon_index, material, image_node = selected
    authored_image = image_node.image
    assert authored_image is not None and authored_image.packed_file, "Boris texture is not packed in the source"

    # Editing the actual image datablock must affect the binary without needing
    # to reopen an external PNG or save the .blend to invalidate a cache.
    original_pixels = list(authored_image.pixels[:])
    try:
        changed = original_pixels[:]
        changed[:3] = [1.0 - value for value in changed[:3]]
        authored_image.pixels.foreach_set(changed)
        authored_image.update()
        result = export()
        assert result[0] == initial[0]
        assert result[1] != initial[1], "Packed image edit did not reach character.bin"
    finally:
        authored_image.pixels.foreach_set(original_pixels)
        authored_image.update()
    assert export() == initial, "Image export retained stale edited pixels"

    uv_layer = mesh.data.uv_layers.active
    assert uv_layer is not None
    loop_index = mesh.data.polygons[polygon_index].loop_indices[0]
    original_uv = uv_layer.data[loop_index].uv.copy()
    try:
        uv_layer.data[loop_index].uv.x += 0.125
        changed = export()
        assert changed[0] == initial[0]
        assert changed[1] != initial[1], "UV edit did not reach character.bin"
    finally:
        uv_layer.data[loop_index].uv = original_uv
    assert export() == initial, "UV export retained stale edited coordinates"

    # Exact primary colors avoid sRGB transfer/rounding ambiguity. Blender row
    # zero is the bottom; native texture bytes must start with the red top row.
    sample_image = bpy.data.images.new("BorisTextureContractProbe", width=8, height=4, alpha=True)
    sample_image.colorspace_settings.name = "sRGB"
    sample_image.pixels.foreach_set([component for row in range(4) for _ in range(8)
                                    for component in ((0, 0, 1, 1) if row < 2 else (1, 0, 0, 1))])
    sample_image.update()
    sample_image.pack()
    sample_pixels = list(sample_image.pixels[:])
    alpha_link = None
    try:
        image_node.image = sample_image
        encoded = {triangle["texture"]["rgba16"] for triangle in read()
                   if triangle.get("texture", {}).get("width") == 8
                   and triangle["texture"]["height"] == 4}
        expected = struct.pack(">16H", *([0xF801] * 16)) + struct.pack(">16H", *([0x003F] * 16))
        assert expected in encoded, "Blender pixel rows or RGBA5551 channel bytes are reversed"
        bsdf = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        if not bsdf.inputs["Alpha"].is_linked:
            alpha_link = material.node_tree.links.new(image_node.outputs["Alpha"], bsdf.inputs["Alpha"])
        fractional = sample_pixels[:]
        fractional[3] = 0.5
        sample_image.pixels.foreach_set(fractional)
        sample_image.update()
        rejected(read, "fractional alpha that RGBA5551 cannot represent")
    finally:
        if alpha_link is not None:
            material.node_tree.links.remove(alpha_link)
        image_node.image = authored_image
        bpy.data.images.remove(sample_image)

    # Unsupported material features must fail before they can silently diverge
    # from Blender's authored appearance.
    for property_name, unsupported in (("projection", "BOX"),
                                       ("interpolation", "Cubic"),
                                       ("extension", "MIRROR"),
                                       ("mute", True)):
        original = getattr(image_node, property_name)
        try:
            setattr(image_node, property_name, unsupported)
            rejected(read, f"Image Texture {property_name}={unsupported}")
        finally:
            setattr(image_node, property_name, original)
    for owner, property_name, unsupported in ((authored_image, "alpha_mode", "PREMUL"),
                                              (authored_image.colorspace_settings, "name", "Non-Color")):
        original = getattr(owner, property_name)
        try:
            setattr(owner, property_name, unsupported)
            rejected(read, f"image {property_name}={unsupported}")
        finally:
            setattr(owner, property_name, original)
    extra = material.node_tree.nodes.new("ShaderNodeMath")
    try:
        rejected(read, "an unsupported shader node")
    finally:
        material.node_tree.nodes.remove(extra)
    coordinate = material.node_tree.nodes.new("ShaderNodeTexCoord")
    link = material.node_tree.links.new(coordinate.outputs["Generated"], image_node.inputs["Vector"])
    try:
        rejected(read, "generated texture coordinates")
    finally:
        material.node_tree.links.remove(link)
        material.node_tree.nodes.remove(coordinate)
    try:
        image_node.image = None
        rejected(read, "a missing material image")
    finally:
        image_node.image = authored_image
    for bad_uv in ((float("nan"), 0), (0, float("inf")), (10000, 0)):
        try:
            uv_layer.data[loop_index].uv = bad_uv
            rejected(export, "nonfinite or unrepresentable UV coordinates")
        finally:
            uv_layer.data[loop_index].uv = original_uv

    # Use a copied datablock for this destructive in-memory mutation, so exact
    # original UV-layer names/order and loop coordinates remain available.
    original_mesh_data = mesh.data
    disposable_mesh_data = mesh.data.copy()
    try:
        mesh.data = disposable_mesh_data
        mesh.data.uv_layers.new(name="AmbiguousUV")
        rejected(read, "multiple UV maps with ambiguous render coordinates")
        for layer in list(mesh.data.uv_layers):
            mesh.data.uv_layers.remove(layer)
        rejected(read, "a textured mesh without a UV map")
    finally:
        mesh.data = original_mesh_data
        bpy.data.meshes.remove(disposable_mesh_data)

    assert read() == initial_triangles, "Texture checks modified authored scene data"
    assert export() == initial, "Restored source does not reproduce the starting binaries"
    assert skeleton_snapshot(rig) == initial_skeleton, "Texture export altered the skeleton"
    print("Blender Boris texture contract passed: packed image and UV edits change binary; "
          "RGBA5551 channels and top-row orientation exact; invalid graphs, sampling, "
          "missing images/UVs and invalid UV values rejected; source and rig preserved")


if __name__ == "__main__":
    main()
