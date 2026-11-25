"""Run Blender --background skellington.blend --python-exit-code 1 --python this_file.

Checks the actual delivered mesh's edit/export path using donor bytes extracted
by the normal Python pipeline. Changes live only in this Blender process; the
file is never saved. Optionally append -- --native-dir PATH to select fixtures.
"""

from pathlib import Path
import argparse
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.export_model import collect_triangles, export_model
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.rig import RIG_NAME


def rejected(callback, text):
    try:
        callback()
    except ValueError as error:
        assert text in str(error), str(error)
    else:
        raise AssertionError(f"Expected rejection containing {text!r}")


def skeleton_snapshot(rig):
    return [(bone.name, bone.parent.name if bone.parent else None,
             tuple(tuple(row) for row in bone.matrix_local),
             tuple(tuple(row) for row in rig.pose.bones[bone.name].matrix_basis))
            for bone in rig.data.bones]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-dir", type=Path, default=ROOT / "artifacts/skellington/native-donor")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    profile = load_profile()
    rig = bpy.data.objects[RIG_NAME]
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    mesh = next(obj for obj in meshes if "upper_arm.L" in obj.vertex_groups)
    donor_main = (args.native_dir / "main.bin").read_bytes()
    donor_model = (args.native_dir / "character.bin").read_bytes()
    initial_skeleton = skeleton_snapshot(rig)
    initial_triangles = collect_triangles(profile, rig)
    initial_main, initial_model, report = export_model(profile, rig, donor_main, donor_model)
    assert initial_triangles and report["triangles"] == len(initial_triangles)

    # An ordinary Edit Mode-equivalent vertex edit must change the generated
    # model without altering the skeleton or requiring any binary hand edits.
    group = mesh.vertex_groups["upper_arm.L"]
    vertices = [vertex for vertex in mesh.data.vertices
                if any(weight.group == group.index for weight in vertex.groups)]
    original_points = [vertex.co.copy() for vertex in vertices]
    assert vertices
    try:
        for vertex in vertices:
            vertex.co.x += .01
        changed_main, changed_model, _ = export_model(profile, rig, donor_main, donor_model)
        assert changed_main == initial_main
        assert changed_model != initial_model, "Mesh edit did not reach the model binary"
        assert skeleton_snapshot(rig) == initial_skeleton, "Export changed the skeleton"
    finally:
        for vertex, point in zip(vertices, original_points):
            vertex.co = point
    restored = export_model(profile, rig, donor_main, donor_model)
    assert restored[:2] == (initial_main, initial_model), "Export retained stale edited geometry"

    # Current posing is irrelevant: exported vertices are always rest geometry.
    pose = rig.pose.bones["forearm.L"]
    prior_basis = pose.matrix_basis.copy()
    try:
        pose.rotation_euler = (.4, .6, .8)
        assert collect_triangles(profile, rig) == initial_triangles
    finally:
        pose.matrix_basis = prior_basis

    vertex = vertices[0]
    other = mesh.vertex_groups["forearm.L"]
    try:
        other.add([vertex.index], .5, "REPLACE")
        rejected(lambda: collect_triangles(profile, rig), "one full-weight runtime bone")
        other.remove([vertex.index])
        group.remove([vertex.index])
        other.add([vertex.index], 1.0, "REPLACE")
        rejected(lambda: collect_triangles(profile, rig), "crosses rigid bone ownership")
    finally:
        other.remove([vertex.index])
        group.add([vertex.index], 1.0, "REPLACE")

    # Blender must preview the same rigid ownership exported to the game.
    modifier = mesh.modifiers[0]
    for property_name, unsupported in (("use_vertex_groups", False),
                                       ("use_bone_envelopes", True),
                                       ("use_multi_modifier", True),
                                       ("show_viewport", False),
                                       ("show_render", False),
                                       ("vertex_group", "pelvis")):
        previous = getattr(modifier, property_name)
        try:
            setattr(modifier, property_name, unsupported)
            rejected(lambda: collect_triangles(profile, rig), "")
        finally:
            setattr(modifier, property_name, previous)
    owner_bone = rig.data.bones["upper_arm.L"]
    try:
        owner_bone.use_deform = False
        rejected(lambda: collect_triangles(profile, rig), "")
    finally:
        owner_bone.use_deform = True
    material = mesh.data.materials[0]
    color_input = material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]
    try:
        color_input.keyframe_insert("default_value", frame=0)
        rejected(lambda: collect_triangles(profile, rig), "")
    finally:
        material.node_tree.animation_data_clear()

    # A mesh cannot be silently exported against a reparented authoring rig.
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    edited = rig.data.edit_bones["forearm.L"]
    parent_name = edited.parent.name
    edited.parent = rig.data.edit_bones["spine"]
    bpy.ops.object.mode_set(mode="OBJECT")
    try:
        rejected(lambda: collect_triangles(profile, rig), "hierarchy differs")
    finally:
        bpy.ops.object.mode_set(mode="EDIT")
        rig.data.edit_bones["forearm.L"].parent = rig.data.edit_bones[parent_name]
        bpy.ops.object.mode_set(mode="OBJECT")
    assert collect_triangles(profile, rig) == initial_triangles
    print(f"Blender model contract passed: {report['triangles']} triangles; mesh edit changes binary; skeleton preserved; current pose ignored; invalid weights, ownership, hierarchy, modifiers and animated color rejected")


if __name__ == "__main__":
    main()
