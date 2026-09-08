#!/usr/bin/env python3
"""Generate Gengar's canonical Blender scene from the native Mewtwo ABI.

Run with Blender, not the system Python:

  blender --background --python scripts/create_gengar_runtime_blend.py

The scene is derived from the locally owned Remix ROM and Stadium 2 SMD. Bone
names retain the immutable runtime index. The original SMD armature is not
exported; its continuous surfaces are partitioned into capped rigid islands
that exactly match the representation used by the game.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import traceback
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_model_contract import (
    CONTRACT, refuse_frozen_contract_write, refuse_frozen_output_write,
    refuse_unpaired_canonical_output_write,
)
from scripts.gengar_model_geometry import (
    converted, inverse_affine, local_matrix as tuple_local_matrix,
    matmul as tuple_matmul, transform,
)
from scripts.gengar_runtime_layout import (
    BIND_LOCAL, CHARACTER_FILE_ID, EXPECTED_COUNTS,
    JOINT_COUNT as JOINTS, MATERIALS, PARENTS,
    RUNTIME_BLEND as OUTPUT, RUNTIME_TEXTURES, SMD, bone_name,
)

ACTION_POSES = {
    "GENGAR_ARTICULATION_TEST": (48, {
        4: (0, 0, -70), 5: (0, 0, -35),
        12: (0, 0, 70), 13: (0, 0, 35),
        20: (-60, 0, 0), 21: (35, 0, 0),
        26: (60, 0, 0), 27: (-35, 0, 0),
    }),
    "GENGAR_IDLE": (90, {3: (0, 0, -10), 11: (0, 0, 10)}),
    "GENGAR_RUN": (24, {3: (0, 0, -18), 11: (0, 0, 18), 19: (-16, 0, 0), 25: (16, 0, 0)}),
    "GENGAR_JUMP": (30, {15: (12, 0, 0), 19: (-24, 0, 0), 25: (24, 0, 0)}),
    "GENGAR_DOUBLE_JUMP": (36, {15: (18, 0, 0), 19: (-30, 0, 0), 25: (30, 0, 0)}),
    "GENGAR_NEUTRAL_B": (45, {3: (0, 0, -36), 11: (0, 0, 36)}),
    "GENGAR_DOWN_B": (36, {3: (22, 0, 0), 11: (-22, 0, 0), 19: (-26, 0, 0), 25: (26, 0, 0)}),
    "GENGAR_UP_B": (36, {3: (0, 0, 38), 11: (0, 0, -38)}),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--with-diagnostic-actions", action="store_true",
                        help="legacy-only: include starter pose cycles in a non-canonical scene")
    parser.add_argument("--action-library", type=Path)
    parser.add_argument("--action", action="append", default=[],
                        help="action name to preserve from --action-library")
    parser.add_argument(
        "--refresh-runtime-textures",
        action="store_true",
        help="explicitly replace checked-in N64 texture encodings (candidate only)",
    )
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def local_matrix(values: tuple[float, ...]) -> Matrix:
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    return (
        Matrix.Translation((tx, ty, tz))
        @ Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )


def runtime_bind() -> tuple[list[Matrix], list[Matrix], list[tuple]]:
    """Build Blender and tuple matrices directly from the ABI manifest."""
    local, world, tuple_world = [], [], []
    for index, values in enumerate(BIND_LOCAL):
        matrix = local_matrix(values)
        tuple_matrix = tuple_local_matrix(values)
        parent = PARENTS[index]
        local.append(matrix)
        world.append(matrix if parent is None else world[parent] @ matrix)
        tuple_world.append(
            tuple_matrix if parent is None else tuple_matmul(tuple_world[parent], tuple_matrix))
    return local, world, tuple_world


def parse_smd(tuple_world):
    vertices, faces, materials, runtime_joints = [], [], [], []
    triangles, partition = load_partition(SMD)
    inverses = [inverse_affine(matrix) for matrix in tuple_world]
    for triangle in triangles:
        face = []
        for corner in triangle.corners:
            owner = triangle.owner
            packed, _error = converted(corner, inverses[owner], tuple_world[owner])
            x, y, z, _flag, s, t, nx, ny, nz, _alpha = struct.unpack(
                ">hhhHhhbbbB", packed)
            position = transform(tuple_world[owner], (x, y, z))
            normal = transform(tuple_world[owner], (nx / 127, ny / 127, nz / 127), point=False)
            normal = Vector(normal).normalized()
            face.append(len(vertices))
            vertices.append((Vector(position), normal, (s / 1024, 1.0 - t / 1024)))
            runtime_joints.append(owner)
        faces.append(tuple(face))
        materials.append(triangle.material)
    return vertices, faces, materials, runtime_joints, partition


def clear_scene() -> None:
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials):
        for block in list(datablocks):
            datablocks.remove(block)


def create_editable_actions(rig, bone_names) -> None:
    """Add simple editable Gengar pose cycles as Blender animation starters."""
    rig.animation_data_create()
    for action_name, (end_frame, pose) in ACTION_POSES.items():
        action = bpy.data.actions.new(action_name)
        action.use_fake_user = True
        rig.animation_data.action = action
        for joint, units in pose.items():
            bone = rig.pose.bones[bone_names[joint]]
            bone.rotation_mode = "XYZ"
            for frame, scale in ((0, 0.0), (end_frame // 2, 1.0), (end_frame, 0.0)):
                bone.rotation_euler = tuple(value / 512.0 * scale for value in units)
                bone.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone.name)
            bone.rotation_euler = (0.0, 0.0, 0.0)
    rig.animation_data.action = None


def import_actions(rig, library: Path, names: list[str]) -> None:
    if not names:
        raise RuntimeError("--action-library requires at least one --action")
    wanted = tuple(names)
    with bpy.data.libraries.load(str(library), link=False) as (available, requested):
        missing = sorted(set(wanted) - set(available.actions))
        if missing:
            raise RuntimeError(f"missing actions in {library}: {missing}")
        requested.actions = list(wanted)
    imported = {action.name: action for action in requested.actions if action is not None}
    if set(imported) != set(wanted):
        raise RuntimeError(f"failed to import requested actions: {wanted}; got {sorted(imported)}")
    for action in imported.values():
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    for curve in channelbag.fcurves:
                        match = re.search(r'pose\.bones\["j(\d\d)_[^"]+"\]', curve.data_path)
                        if match:
                            old = match.group(0)
                            new = f'pose.bones["{bone_name(int(match.group(1)))}"]'
                            curve.data_path = curve.data_path.replace(old, new)
        action.use_fake_user = True
    rig.animation_data.action = imported[wanted[-1]]


def build() -> None:
    args = parse_args()
    refuse_frozen_output_write(args.output, "blender")
    refuse_unpaired_canonical_output_write(args.output, "blender")
    if args.refresh_runtime_textures:
        refuse_frozen_contract_write("refresh the canonical runtime textures")
    if ((args.with_diagnostic_actions or args.action_library)
            and args.output.resolve() == OUTPUT.resolve()):
        raise RuntimeError("the canonical Gengar Model ABI v1 scene must remain animation-free")
    clear_scene()
    _local, world, tuple_world = runtime_bind()

    armature = bpy.data.armatures.new("GengarRuntimeArmature")
    rig = bpy.data.objects.new("GengarRuntimeRig", armature)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = []
    bone_names = []
    for index in range(JOINTS):
        bone = armature.edit_bones.new(bone_name(index))
        bone_names.append(bone.name)
        # Establish Blender's +Y bone basis before assigning the runtime
        # matrix.  A freshly-created EditBone points along +Z; assigning the
        # matrix first bakes a spurious +90-degree X rotation into every rest
        # transform.
        bone.head = (0.0, 0.0, 0.0)
        bone.tail = (0.0, 12.0, 0.0)
        bone.use_connect = False
        bones.append(bone)
    for index, bone in enumerate(bones):
        if PARENTS[index] is not None:
            bone.parent = bones[PARENTS[index]]
        bone.matrix = world[index]
        bone.length = 12.0
    bpy.ops.object.mode_set(mode="OBJECT")

    source_vertices, faces, material_ids, runtime_joints, partition = parse_smd(tuple_world)
    if len(faces) != EXPECTED_COUNTS["runtime_triangles"]:
        raise RuntimeError("runtime triangle count differs from the contract")
    if len(source_vertices) != EXPECTED_COUNTS["runtime_vertices"]:
        raise RuntimeError("runtime vertex count differs from the contract")
    mesh = bpy.data.meshes.new("GengarArticulatedMesh")
    mesh.from_pydata([tuple(v[0]) for v in source_vertices], [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    mesh.normals_split_custom_set([
        tuple(source_vertices[mesh.loops[loop].vertex_index][1])
        for loop in range(len(mesh.loops))
    ])
    model = bpy.data.objects.new("GengarArticulated", mesh)
    bpy.context.collection.objects.link(model)
    for material_contract in MATERIALS:
        material = material_contract["id"]
        mat = bpy.data.materials.new(f"Texture_{material}")
        mat.diffuse_color = (0.35, 0.18, 0.45, 1.0) if material == 0 else (0.8, 0.8, 0.8, 1.0)
        mesh.materials.append(mat)
        image = bpy.data.images.load(str(SMD.parent / f"Texture_{material}.png"), check_existing=False)
        if tuple(image.size) != tuple(material_contract["size"]):
            raise RuntimeError(f"Texture_{material}.png size differs from the contract")
        pixels = list(image.pixels)
        encoded = bytearray()
        rgba_values = []
        # Blender exposes PNG rows bottom-up; reverse rows so N64 UVs retain
        # the source image's conventional top-left origin.
        for y in range(31, -1, -1):
            for x in range(32):
                offset = (y * 32 + x) * 4
                r, g, b, a = (max(0, min(255, round(pixels[offset + c] * 255))) for c in range(4))
                value = ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (a >= 128)
                rgba_values.append(int(value))
                encoded.extend(int(value).to_bytes(2, "big"))
        palette = []
        indexes = []
        for value in rgba_values:
            if value not in palette:
                palette.append(value)
            indexes.append(palette.index(value))
        bits = 4 if len(palette) <= 16 else 8
        if len(palette) > 256:
            raise RuntimeError(f"Texture_{material} has {len(palette)} RGBA5551 colors")
        expected_bits = int(material_contract["n64_format"].removeprefix("CI"))
        if bits != expected_bits or len(palette) != material_contract["palette_colors"]:
            raise RuntimeError(f"Texture_{material} encoding differs from the contract")
        if bits == 4:
            ci = bytes((indexes[i] << 4) | indexes[i + 1] for i in range(0, len(indexes), 2))
        else:
            ci = bytes(indexes)
        texture_payloads = {
            RUNTIME_TEXTURES / f"Texture_{material}.rgba16": bytes(encoded),
            RUNTIME_TEXTURES / f"Texture_{material}.ci": ci,
            RUNTIME_TEXTURES / f"Texture_{material}.palette.rgba16":
                b"".join(value.to_bytes(2, "big") for value in palette),
        }
        for texture_path, payload in texture_payloads.items():
            if args.refresh_runtime_textures:
                texture_path.parent.mkdir(parents=True, exist_ok=True)
                texture_path.write_bytes(payload)
            elif not texture_path.is_file() or texture_path.read_bytes() != payload:
                raise RuntimeError(
                    f"runtime texture differs from source encoding: {texture_path}; "
                    "use --refresh-runtime-textures only for an intentional candidate update"
                )
        metadata_path = RUNTIME_TEXTURES / f"Texture_{material}.json"
        metadata = {"bits": bits, "colors": len(palette)}
        if args.refresh_runtime_textures:
            metadata_path.write_text(
                json.dumps(metadata, indent=2) + "\n", encoding="ascii")
        else:
            try:
                actual_metadata = json.loads(metadata_path.read_text(encoding="ascii"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(
                    f"runtime texture metadata is missing or invalid: {metadata_path}"
                ) from exc
            if actual_metadata != metadata:
                raise RuntimeError(
                    f"runtime texture metadata differs from source encoding: {metadata_path}; "
                    "use --refresh-runtime-textures only for an intentional candidate update"
                )
    for polygon, material in zip(mesh.polygons, material_ids):
        polygon.material_index = material
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        for loop in polygon.loop_indices:
            uv.data[loop].uv = source_vertices[mesh.loops[loop].vertex_index][2]

    groups = {index: model.vertex_groups.new(name=bone_names[index]) for index in range(JOINTS)}
    for vertex, joint in enumerate(runtime_joints):
        groups[joint].add((vertex,), 1.0, "REPLACE")
    modifier = model.modifiers.new("RuntimeArmature", "ARMATURE")
    modifier.object = rig
    model.parent = rig
    if args.with_diagnostic_actions:
        create_editable_actions(rig, bone_names)
    if args.action_library:
        import_actions(rig, args.action_library.resolve(), args.action)

    rig["gengar_runtime_joint_count"] = JOINTS
    rig["gengar_character_source_file"] = CHARACTER_FILE_ID
    model["source_smd"] = str(SMD)
    bpy.context.scene["gengar_export_contract"] = CONTRACT["abi"]
    bpy.context.scene["gengar_contract_path"] = str(
        Path("extra_characters/Gengar/model-abi-v1.json"))
    bpy.context.scene["gengar_runtime_triangles"] = len(faces)
    bpy.context.scene["gengar_runtime_vertices"] = len(source_vertices)
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(f"wrote {args.output.resolve()}")
    print(f"runtime joints: {JOINTS}; triangles: {len(faces)}; vertices: {len(source_vertices)}; "
          f"actions: {len(bpy.data.actions)}")


if __name__ == "__main__":
    try:
        build()
    except BaseException:
        # Blender normally reports --python exceptions while returning exit 0,
        # which would let a missing half of the canonical pair look successful.
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
