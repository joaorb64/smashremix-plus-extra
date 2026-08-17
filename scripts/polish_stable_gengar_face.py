"""Polish Gengar's face by patching only vertex coordinates in the stable binary."""

from pathlib import Path
import struct

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE_BINARY = ROOT / "artifacts/gengar-research/authoring/assets/character_visual_blockout_backup.bin"
OUTPUT_BINARY = ROOT / "artifacts/gengar-research/authoring/assets/character_visual_stable_polished.bin"
ACTIVE_BINARY = ROOT / "extra_characters/Gengar/character.bin"
OUTPUT_BLEND = ROOT / "artifacts/gengar-research/authoring/assets/gengar_css_stable_polished.blend"

TARGETS = {
    "Eye.L": 4, "Eye.R": 4, "EyeBack.L": 4, "EyeBack.R": 4,
    "Mouth": 4, "MouthBack": 4, "Grin": 4, "GrinBack": 4,
    "MouthCut": 4, "MouthCutBack": 4,
}

# Retain the stable tetrahedral face topology, but make the layers read clearly
# at CSS scale: large bright eyes and a white grin with a much smaller dark cut.
TRANSFORMS = {
    "Eye.L": ((-0.43, -0.94, 2.00), (0.38, 0.040, 0.22)),
    "Eye.R": ((0.43, -0.94, 2.00), (0.38, 0.040, 0.22)),
    "EyeBack.L": ((-0.43, 0.94, 2.00), (0.38, 0.040, 0.22)),
    "EyeBack.R": ((0.43, 0.94, 2.00), (0.38, 0.040, 0.22)),
    "Mouth": ((0.0, -0.90, 1.29), (0.80, 0.030, 0.34)),
    "MouthBack": ((0.0, 0.90, 1.29), (0.80, 0.030, 0.34)),
    "Grin": ((0.0, -0.95, 1.28), (0.72, 0.025, 0.25)),
    "GrinBack": ((0.0, 0.95, 1.28), (0.72, 0.025, 0.25)),
    "MouthCut": ((0.0, -0.985, 1.38), (0.42, 0.018, 0.10)),
    "MouthCutBack": ((0.0, 0.985, 1.38), (0.42, 0.018, 0.10)),
}

# GoldenEditor reduced each face layer to four vertices.  Rather than keeping
# the source spheres' tetrahedral silhouette, reuse those four slots as flat,
# angular Gengar features.  Coordinates are in Blender world space and retain
# the existing front/back duplication.
CUSTOM_WORLD = {
    "Eye.L": [
        (-0.76, -1.01, 2.15), (-0.12, -1.01, 2.07),
        (-0.19, -1.01, 1.84), (-0.68, -1.01, 1.91),
    ],
    "Eye.R": [
        (0.76, -1.01, 2.15), (0.12, -1.01, 2.07),
        (0.19, -1.01, 1.84), (0.68, -1.01, 1.91),
    ],
    "EyeBack.L": [
        (-0.76, 1.01, 2.15), (-0.12, 1.01, 2.07),
        (-0.19, 1.01, 1.84), (-0.68, 1.01, 1.91),
    ],
    "EyeBack.R": [
        (0.76, 1.01, 2.15), (0.12, 1.01, 2.07),
        (0.19, 1.01, 1.84), (0.68, 1.01, 1.91),
    ],
    "Mouth": [
        (-0.76, -0.91, 1.49), (0.76, -0.91, 1.49),
        (0.63, -0.91, 1.06), (-0.63, -0.91, 1.06),
    ],
    "MouthBack": [
        (-0.76, 0.91, 1.49), (0.76, 0.91, 1.49),
        (0.63, 0.91, 1.06), (-0.63, 0.91, 1.06),
    ],
    "Grin": [
        (-0.69, -0.96, 1.41), (0.69, -0.96, 1.41),
        (0.56, -0.96, 1.13), (-0.56, -0.96, 1.13),
    ],
    "GrinBack": [
        (-0.69, 0.96, 1.41), (0.69, 0.96, 1.41),
        (0.56, 0.96, 1.13), (-0.56, 0.96, 1.13),
    ],
    "MouthCut": [
        (-0.48, -1.00, 1.39), (0.48, -1.00, 1.39),
        (0.36, -1.00, 1.25), (-0.36, -1.00, 1.25),
    ],
    "MouthCutBack": [
        (-0.48, 1.00, 1.39), (0.48, 1.00, 1.39),
        (0.36, 1.00, 1.25), (-0.36, 1.00, 1.25),
    ],
}


def converted(v):
    return -v.x * 165.0, v.z * 165.0, v.y * 165.0


def evaluated_coords(name: str):
    obj = bpy.data.objects[name]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    base = obj.evaluated_get(depsgraph).to_mesh()
    base.calc_loop_triangles()
    triangle_count = len(base.loop_triangles)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    modifier = None
    if triangle_count > TARGETS[name]:
        modifier = obj.modifiers.new(name="GE_N64_Budget", type="DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = max(0.01, TARGETS[name] / triangle_count)
        bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    matrix = evaluated.matrix_world
    coords = [converted(matrix @ vertex.co) for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    if modifier:
        obj.modifiers.remove(modifier)
    return coords


def locate(data: bytes, xyz):
    choices = [
        ("round", tuple(int(round(v)) for v in xyz)),
        ("trunc", tuple(int(v) for v in xyz)),
    ]
    hits = []
    for mode, values in choices:
        packed = struct.pack(">hhh", *values)
        start = 0
        while (offset := data.find(packed, start)) >= 0:
            if offset % 2 == 0:
                hits.append((offset, mode))
            start = offset + 1
    hits = sorted(set(hits))
    offsets = sorted({offset for offset, _ in hits})
    if len(offsets) != 1:
        raise RuntimeError(f"expected one stable vertex match for {xyz}, got {hits}")
    offset = offsets[0]
    mode = next(mode for hit, mode in hits if hit == offset)
    return offset, mode


def quantize(xyz, mode: str):
    fn = round if mode == "round" else int
    return tuple(int(fn(v)) for v in xyz)


def chain_count(data: bytes, head: int) -> int:
    seen = set()
    cursor = head
    while cursor != 0x3FFFC:
        if cursor in seen or cursor + 2 > len(data):
            raise RuntimeError(f"invalid relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return len(seen)


def main() -> None:
    source = SOURCE_BINARY.read_bytes()
    output = bytearray(source)
    old_coords = {name: evaluated_coords(name) for name in TARGETS}
    locations = {
        name: [locate(source, xyz) for xyz in coords]
        for name, coords in old_coords.items()
    }

    for name, (location, scale) in TRANSFORMS.items():
        obj = bpy.data.objects[name]
        obj.location = location
        obj.scale = scale
    bpy.context.view_layer.update()

    patched_offsets = set()
    for name in TARGETS:
        new_coords = (
            [converted(Vector((x, y, z))) for x, y, z in CUSTOM_WORLD[name]]
            if name in CUSTOM_WORLD else evaluated_coords(name)
        )
        if len(new_coords) != len(locations[name]):
            raise RuntimeError(f"vertex count changed for {name}")
        for (offset, mode), xyz in zip(locations[name], new_coords, strict=True):
            if offset in patched_offsets:
                raise RuntimeError(f"duplicate patch offset 0x{offset:X}")
            output[offset:offset + 6] = struct.pack(">hhh", *quantize(xyz, mode))
            patched_offsets.add(offset)

    if len(output) != len(source):
        raise RuntimeError("binary size changed")
    if chain_count(output, 0x1054) != 503 or chain_count(output, 0x7654) != 4:
        raise RuntimeError("stable relocation chains changed")

    OUTPUT_BINARY.write_bytes(output)
    ACTIVE_BINARY.write_bytes(output)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    print(
        f"patched {len(patched_offsets)} face vertices; "
        f"binary={len(output)} bytes, relocations=503/4"
    )


main()
