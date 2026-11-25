"""Render a tightly framed native Blitz helmet/bust without saving the scene."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz.render_preview import assign_action, prepare_materials, set_displays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--size", type=int, default=384)
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if min(args.size, args.samples) < 1:
        raise ValueError("Render size and samples must be positive")
    args.output = args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source = Path(bpy.data.filepath).resolve()
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rig = bpy.data.objects["HumanoidRig"]
    action = bpy.data.actions["BLITZ_IDLE"]
    assign_action(rig, action)
    scene = bpy.context.scene
    scene.frame_set(int(action.frame_range[0]))
    set_displays(action, scene.frame_current)
    prepare_materials()
    points = []
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != "MESH" or obj.get("blitz_role") or obj.hide_render:
            continue
        group = obj.vertex_groups.get("head")
        if group is None:
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        for vertex in obj.data.vertices:
            if any(weight.group == group.index and weight.weight > .5 for weight in vertex.groups):
                points.append(evaluated.matrix_world @ mesh.vertices[vertex.index].co)
        evaluated.to_mesh_clear()
    if not points:
        raise ValueError("No native head geometry for Blitz portrait framing")
    low = Vector(tuple(min(point[axis] for point in points) for axis in range(3)))
    high = Vector(tuple(max(point[axis] for point in points) for axis in range(3)))
    target = (low+high)/2
    # Slightly lower framing includes the broad orange-striped pads. The face
    # remains large enough to identify at the native 32px CSS portrait scale.
    span = max(high.x-low.x, high.z-low.z)
    target.z -= span*.17
    bpy.ops.object.camera_add(location=target+Vector((.8, -6, .26)))
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type, camera.data.ortho_scale = "ORTHO", span*1.65
    scene.camera = camera
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", args.samples
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = str(args.output)
    bpy.ops.render.render(write_still=True)
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise AssertionError("Identity render changed the canonical source")
    args.output.with_suffix(".json").write_text(json.dumps(dict(
        schema="blitz-identity-render-v1", source=str(source), source_sha256=digest,
        source_saved=False, action=action.name, frame=scene.frame_current,
        head_bounds=[list(low), list(high)], size=args.size,
        purpose="Offline portrait source, not live gameplay evidence"), indent=2)+"\n")


if __name__ == "__main__":
    main()
