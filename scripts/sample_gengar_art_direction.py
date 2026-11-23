"""Sample supplied laugh/shadow actions for reproducible pose-book adaptation.

Run with the original Gengar animation scene open in background Blender. No
scene/model write is performed; the small JSON pins source provenance and keeps
body/limb gestures available to the lightweight authored animation generator.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_gengar_action_figatree import runtime_bind
from scripts.gengar_runtime_layout import CHARACTER, RIG_NAME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rig = bpy.data.objects[RIG_NAME]
    bones = {int(b.name[1:3]): b for b in rig.pose.bones}
    bind, world_bind, parents = runtime_bind(CHARACTER.read_bytes())
    scene = bpy.context.scene
    output = {"schema": "gengar-supplied-art-direction-v1",
              "source_scene": "Gengar_Stadium2_Assets/gengar_model_v1_animation.blend",
              "source_sha256": hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
              "actions": {}}
    for name in ("GENGAR_LAUGH", "GENGAR_SHADOW_EMERGE"):
        action = bpy.data.actions[name]
        start, end = map(float, action.frame_range)
        samples = []
        for index in range(17):
            frame = start + (end - start) * index / 16
            rig.animation_data.action = None
            for bone in bones.values():
                bone.matrix_basis = Matrix.Identity(4)
            rig.animation_data.action = action
            if action.slots:
                rig.animation_data.action_slot = action.slots[0]
            scene.frame_set(math.floor(frame), subframe=frame % 1)
            world = {j: b.matrix @ b.bone.matrix_local.inverted_safe() @ world_bind[j]
                     for j, b in bones.items()}
            local = {j: world[j] if parents[j] is None else
                     world[parents[j]].inverted_safe() @ world[j] for j in bones}
            samples.append({"source_frame": frame,
                "joints": {str(j): {"translation_delta": list(local[j].translation - bind[j].translation),
                    "rotation_delta_degrees": [math.degrees(v - base) for v, base in
                        zip(local[j].to_euler("XYZ"), bind[j].to_euler("XYZ"))]}
                    for j in (1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27)}})
        output["actions"][name] = {"source_range": [start, end], "samples": samples}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Sampled supplied art direction to {args.output}")


if __name__ == "__main__":
    main()
