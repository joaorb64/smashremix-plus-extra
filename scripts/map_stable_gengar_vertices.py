"""Map the stable Blender model's evaluated vertices into its verified binary."""

from pathlib import Path
import struct

import bpy


ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "artifacts/gengar-research/authoring/assets/character_visual_blockout_backup.bin"

OBJECTS = (
    "Body", "Brow", "Ear.L", "Ear.R", "BackSpike.0", "BackSpike.1",
    "BackSpike.2", "Eye.L", "Eye.R", "Mouth", "Grin", "MouthCut",
    "EyeBack.L", "EyeBack.R", "MouthBack", "GrinBack", "MouthCutBack",
    "Arm.L", "Hand.-1", "Arm.R", "Hand.1", "Leg.-1", "Foot.-1",
    "Leg.1", "Foot.1",
)

TARGETS = {
    "Body": 80, "Brow": 20, "Ear.L": 6, "Ear.R": 6,
    "BackSpike.0": 6, "BackSpike.1": 6, "BackSpike.2": 6,
    "Arm.L": 20, "Arm.R": 20, "Hand.-1": 8, "Hand.1": 8,
    "Leg.-1": 16, "Leg.1": 16, "Foot.-1": 16, "Foot.1": 16,
    "Eye.L": 4, "Eye.R": 4, "Mouth": 4, "Grin": 4, "MouthCut": 4,
    "EyeBack.L": 4, "EyeBack.R": 4, "MouthBack": 4, "GrinBack": 4,
    "MouthCutBack": 4,
}


def converted(v):
    return -v.x * 165.0, v.z * 165.0, v.y * 165.0


def main() -> None:
    data = BINARY.read_bytes()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = mapped = unique = 0
    by_object = []

    for name in OBJECTS:
        obj = bpy.data.objects[name]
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
        vertex_count = len(mesh.vertices)
        matrix = evaluated.matrix_world
        object_mapped = object_unique = 0
        for vertex in mesh.vertices:
            total += 1
            xyz = converted(matrix @ vertex.co)
            candidates = {
                tuple(int(round(value)) for value in xyz),
                tuple(int(value) for value in xyz),
            }
            offsets = set()
            for candidate in candidates:
                packed = struct.pack(">hhh", *candidate)
                start = 0
                while (hit := data.find(packed, start)) >= 0:
                    if hit % 2 == 0:
                        offsets.add(hit)
                    start = hit + 1
            if offsets:
                mapped += 1
                object_mapped += 1
            if len(offsets) == 1:
                unique += 1
                object_unique += 1

        evaluated.to_mesh_clear()
        if modifier:
            obj.modifiers.remove(modifier)
        by_object.append((name, vertex_count, object_mapped, object_unique))

    for row in by_object:
        print("MAP", *row)
    print(f"SUMMARY total={total} mapped={mapped} unique={unique}")


main()
