"""Check source-to-Blender deformation and the portable GLB independently.

Run in Blender background, using --python-exit-code 1. This validates the
authoring conversion only; it cannot establish Smash runtime compatibility.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from blitz_formats import NAMES, PARENTS, TRANSLATION_SCALE, read_model, read_skeleton, read_wan
from build_authoring_scene import CLIPS, UNIT, world

ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/blitz/authoring")
    parser.add_argument("--source", type=Path, default=ROOT / "artifacts/blitz/source/nflblitz2000")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    bpy.ops.wm.open_mainfile(filepath=str(args.output / "blitz_player_first_pass.blend"))
    arm = bpy.data.objects["Blitz_SourceRig"]
    parts = read_model(args.source / "models/plyr498.h")
    pivots = read_skeleton(args.source / "models/skeleton.h")
    banks = {filename: {c["name"]: c for c in read_wan(args.source / "anim" / filename)}
             for filename in {c[1] for c in CLIPS}}
    errors, frames_checked = [], 0
    for label, filename, clip_name, loop in CLIPS:
        action = bpy.data.actions[label]
        arm.animation_data.action = action
        clip = banks[filename][clip_name]
        selected = clip["selected_frames"]
        assert tuple(map(int, action.frame_range)) == (1, len(selected)), label
        for sample in sorted({0, len(selected)//4, len(selected)//2, 3*len(selected)//4, len(selected)-1}):
            raw = selected[sample]
            bpy.context.scene.frame_set(sample+1)
            bpy.context.view_layer.update()
            # Reproduce the original renderer's parent*T(pivot)*R*T(-pivot).
            root = Matrix.Translation(Vector((0, clip["translations"][raw][1]*TRANSLATION_SCALE, 0)))
            transforms = []
            for joint, pivot in enumerate(pivots):
                values = clip["matrices"][joint][raw]
                rotation = Matrix((values[0:3], values[3:6], values[6:9])).to_4x4()
                p = Vector(pivot)
                local = Matrix.Translation(p) @ rotation @ Matrix.Translation(-p)
                parent = root if PARENTS[joint] == -1 else transforms[PARENTS[joint]]
                transforms.append(parent @ local)
            graph = bpy.context.evaluated_depsgraph_get()
            for part in parts:
                obj = bpy.data.objects[f"Blitz498_{part['name']}"]
                evaluated = obj.evaluated_get(graph)
                mesh = evaluated.to_mesh()
                assert len(mesh.vertices) == len(part["vertices"])
                for source_vertex, actual in zip(part["vertices"], mesh.vertices):
                    expected = world(transforms[part["joint"]] @ Vector(source_vertex))
                    error = (expected - (evaluated.matrix_world @ actual.co)).length
                    assert math.isfinite(error)
                    errors.append(error)
                evaluated.to_mesh_clear()
            frames_checked += 1
    maximum = max(errors)
    # Legacy source matrices have small floating-point orthogonality errors.
    assert maximum < 0.0002, f"Source deformation mismatch: {maximum}"
    for obj in bpy.data.collections["BLITZ_498_MAIN"].objects:
        if obj.type != "MESH":
            continue
        assert all(len(v.groups) == 1 and abs(v.groups[0].weight-1) < 1e-6 for v in obj.data.vertices)
        assert all(math.isfinite(c) for uv in obj.data.uv_layers.active.data for c in uv.uv)
    glb = (args.output / "blitz_player_first_pass.glb").read_bytes()
    magic, version, size = struct.unpack_from("<4sII", glb)
    assert magic == b"glTF" and version == 2 and size == len(glb)
    json_size, kind = struct.unpack_from("<II", glb, 12)
    document = json.loads(glb[20:20+json_size])
    names = sorted(action["name"] for action in document["animations"])
    assert names == sorted(c[0] for c in CLIPS), names
    assert len(document["skins"]) == 1 and len(document["skins"][0]["joints"]) == 15
    assert len(document["meshes"]) == 15
    report = {"passed": True, "scope": "Blender authoring conversion and GLB structure",
              "clips_checked": len(CLIPS), "sampled_frames": frames_checked,
              "vertex_comparisons": len(errors), "max_source_deformation_error": maximum,
              "tolerance": 0.0002, "glb_animation_names": names,
              "rigid_weights_valid": True, "uvs_finite": True,
              "runtime_validated": False}
    (args.output / "validation-report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
