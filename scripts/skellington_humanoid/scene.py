"""Create the initial editable mannequin once. Never used during export.

Run in Blender with --background --python-exit-code 1 --python ... -- --output
PATH. Existing files are refused: later mesh and Action edits belong to Blender.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.profile import load_profile, PROFILE_PATH
from scripts.skellington_humanoid.rig import create_rig, runtime_world_matrices


def make_mesh(profile, rig):
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4().inverted()
    positions = {j["name"]: (conversion @ w.translation)
                 for j, w in zip(profile["joints"], runtime_world_matrices(profile))}
    index = {j["name"]: j["index"] for j in profile["joints"]}
    vertices, faces, owners, materials = [], [], [], []

    def capsule(owner, start, end, radius_start, radius_end, material, sides=8):
        start, end = Vector(start), Vector(end)
        direction = end - start
        length = direction.length
        if length < 0.001:
            raise ValueError(f"Empty segment: {owner}")
        rotation = direction.to_track_quat("Z", "Y")
        base = len(vertices)
        rings = [(-radius_start, 0), (-radius_start * .7071, radius_start * .7071),
                 (0, radius_start), (length, radius_end),
                 (length + radius_end * .7071, radius_end * .7071),
                 (length + radius_end, 0)]
        row_ids = []
        for distance, radius in rings:
            ring = []
            for n in range(sides if radius else 1):
                angle = 2 * math.pi * n / sides
                offset = rotation @ Vector((radius * math.cos(angle), radius * math.sin(angle), distance))
                ring.append(len(vertices))
                vertices.append(tuple(start + offset))
                owners.append(index[owner])
            row_ids.append(ring)
        for lower, upper in zip(row_ids, row_ids[1:]):
            for n in range(sides):
                nxt = (n + 1) % sides
                if len(lower) == 1:
                    triangles = [(lower[0], upper[nxt], upper[n])]
                elif len(upper) == 1:
                    triangles = [(lower[n], lower[nxt], upper[0])]
                else:
                    triangles = [(lower[n], lower[nxt], upper[nxt]), (lower[n], upper[nxt], upper[n])]
                faces.extend(triangles)
                materials.extend([material] * len(triangles))

    def ellipsoid(owner, center, radii, material, sides=10, rings=4):
        center = Vector(center)
        rows = []
        for ring in range(rings + 1):
            phi = -math.pi / 2 + ring * math.pi / rings
            row = []
            for n in range(1 if ring in (0, rings) else sides):
                theta = n * 2 * math.pi / sides
                position = center + Vector((radii[0]*math.cos(phi)*math.cos(theta),
                                            radii[1]*math.cos(phi)*math.sin(theta), radii[2]*math.sin(phi)))
                row.append(len(vertices))
                vertices.append(tuple(position))
                owners.append(index[owner])
            rows.append(row)
        for lower, upper in zip(rows, rows[1:]):
            for n in range(sides):
                nxt = (n + 1) % sides
                if len(lower) == 1:
                    triangles = [(lower[0], upper[nxt], upper[n])]
                elif len(upper) == 1:
                    triangles = [(lower[n], lower[nxt], upper[0])]
                else:
                    triangles = [(lower[n], lower[nxt], upper[nxt]), (lower[n], upper[nxt], upper[n])]
                faces.extend(triangles)
                materials.extend([material] * len(triangles))

    pelvis = positions["pelvis"]
    neck = positions["neck"]
    ellipsoid("pelvis", pelvis + Vector((0, 0, -.10)), (.20, .125, .19), 0)
    ellipsoid("spine", (pelvis + neck) / 2 + Vector((0, .02, .02)), (.275, .14, .23), 1)
    capsule("neck", positions["neck"], positions["head"], .065, .065, 2, sides=8)
    ellipsoid("head", positions["head"] + Vector((0, 0, .10)), (.13, .115, .175), 2)
    for side in ("L", "R"):
        p = lambda name: positions[f"{name}.{side}"]
        capsule(f"upper_arm.{side}", p("upper_arm"), p("forearm"), .095, .065, 2)
        capsule(f"forearm.{side}", p("forearm"), p("hand"), .065, .048, 2)
        direction = (p("hand") - p("forearm")).normalized()
        capsule(f"hand.{side}", p("hand"), p("hand") + direction*.085, .049, .045, 0, sides=8)
        capsule(f"thigh.{side}", p("thigh"), p("shin"), .102, .076, 2)
        capsule(f"shin.{side}", p("shin"), p("foot"), .076, .050, 2)
        ellipsoid(f"foot.{side}", p("foot") + Vector((0, -.065, -.015)), (.072, .135, .065), 0)

    mesh = bpy.data.meshes.new("HumanoidGeometry")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("HumanoidMesh", mesh)
    bpy.context.collection.objects.link(obj)
    # Solid RGBA is the supported material surface; there is no node graph to
    # interpret differently in the runtime exporter.
    for name, color in (("Graphite", (.10,.14,.18,1)), ("Teal", (.10,.55,.60,1)),
                        ("Porcelain", (.78,.82,.84,1))):
        material = bpy.data.materials.new(name)
        material.diffuse_color = color
        material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = color
        mesh.materials.append(material)
    for polygon, material in zip(mesh.polygons, materials):
        polygon.material_index = material
        polygon.use_smooth = False
    for joint in profile["joints"]:
        group = obj.vertex_groups.new(name=joint["name"])
        ids = [i for i, owner in enumerate(owners) if owner == joint["index"]]
        if ids:
            group.add(ids, 1.0, "REPLACE")
    modifier = obj.modifiers.new("Rigid skeleton", "ARMATURE")
    modifier.object = rig
    modifier.use_deform_preserve_volume = False
    return obj


def add_diagnostic(rig):
    action = bpy.data.actions.new("ARTICULATION")
    action.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = action
    # Rest, isolated joints, and combined reach/crouch in one short sequence.
    # All values are ordinary authored Blender poses, never export corrections.
    # Angles below are about Blender world axes in the rest pose, making the
    # authored test's anatomical intent legible despite native bone rolls.
    poses = [({}, {}),
             ({"forearm.L": (-120,0,0), "hand.L": (0,20,20)}, {}),
             ({"upper_arm.R": (-120,20,0), "forearm.R": (-40,0,0), "hand.R": (0,-20,-20)}, {}),
             ({"upper_arm.L": (0,-150,0), "upper_arm.R": (0,150,0)}, {}),
             ({"spine": (20,0,30), "head": (0,0,-45), "neck": (-10,0,0)}, {}),
             ({"thigh.L": (-90,-15,10), "shin.L": (120,0,0), "foot.L": (-30,0,0)}, {}),
             ({"thigh.R": (-90,15,-10), "shin.R": (120,0,0), "foot.R": (-30,0,0)}, {}),
             ({"upper_arm.L": (-75,0,0), "upper_arm.R": (-75,0,0), "forearm.L": (-25,0,0),
               "forearm.R": (-25,0,0), "spine": (15,0,0), "thigh.L": (-45,0,0), "thigh.R": (-45,0,0),
               "shin.L": (90,0,0), "shin.R": (90,0,0), "foot.L": (-45,0,0), "foot.R": (-45,0,0)},
              {"pelvis": (0,-.10,0)}), ({}, {})]
    for step, (rotations, locations) in enumerate(poses):
        frame = step * 20
        for bone in rig.pose.bones:
            world_delta = Euler(tuple(math.radians(v) for v in rotations.get(bone.name, (0,0,0))), "XYZ").to_quaternion()
            rest_axes = bone.bone.matrix_local.to_quaternion()
            bone.rotation_euler = (rest_axes.inverted() @ world_delta @ rest_axes).to_euler("XYZ")
            bone.location = locations.get(bone.name, (0,0,0))
            if bone.name not in {"root", "item_light", "item_heavy", "accessory"}:
                bone.keyframe_insert("rotation_euler", frame=frame, group=bone.name)
            if bone.name == "pelvis":
                bone.keyframe_insert("location", frame=frame, group=bone.name)
    # Linear bake is deliberately simple and bounded by authored endpoints.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
    return action


def add_starter_idle(rig):
    action = bpy.data.actions.new("USER_IDLE")
    action.use_fake_user = True
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    pelvis = rig.pose.bones["pelvis"]
    for frame, height in ((0, 0), (30, .006), (60, 0)):
        pelvis.location = (0, height, 0)
        pelvis.keyframe_insert("location", frame=frame, group=pelvis.name)
    return action


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=PROFILE_PATH)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.output.exists():
        raise FileExistsError("Scene creation never overwrites authored Blender files")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    profile = load_profile(args.profile)
    rig = create_rig(profile)
    model = make_mesh(profile, rig)
    add_diagnostic(rig)
    add_starter_idle(rig)
    scene = bpy.context.scene
    scene.render.fps = 60
    scene.frame_start, scene.frame_end = 0, 60
    scene.frame_set(0)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_distance = 3.0
                area.spaces.active.region_3d.view_location = Vector((0,0,1))
                area.spaces.active.shading.color_type = "MATERIAL"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(f"Created {args.output}: {len(model.data.polygons)} triangles")


if __name__ == "__main__":
    main()
