"""Render saved Blitz native-rig Actions without saving the Blender scene.

The optional held football follows the same saved pose markers as runtime.
These are offline model/motion previews; game effects and physics are absent.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def measure_pose(rig, profile):
    """Measure visible geometry and the exact hand-local runtime spawn point."""
    from scripts.blitz_humanoid.rig import runtime_world_matrices
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = rig.evaluated_get(graph)
    hand_index = next(joint["index"] for joint in profile["joints"] if joint["name"] == "hand.R")
    football = next((obj for obj in bpy.context.scene.objects if obj.get("blitz_role") == "football"), None)
    grip = Vector(football.get("native_hand_grip", (45, 0, 20))) if football else Vector((45, 0, 20))
    rest_grip = conversion.inverted() @ runtime_world_matrices(profile)[hand_index] @ grip
    pose = evaluated.pose.bones["hand.R"].matrix @ rig.data.bones["hand.R"].matrix_local.inverted()
    author_point = rig.matrix_world @ pose @ rest_grip
    runtime_point = conversion @ author_point
    points = {}
    for name in ("hand.R", "hand.L", "head", "spine"):
        points[name] = list(conversion @ (rig.matrix_world @ evaluated.pose.bones[name].matrix.translation))
    report = dict(coordinate_system="Native runtime X lateral, Y height, Z forward at saved rest facing",
                  native_hand_grip=list(grip), football_center_runtime=list(runtime_point),
                  football_center_author=list(author_point), joint_origins_runtime=points)
    if football:
        displayed = football.evaluated_get(graph)
        mesh = displayed.to_mesh()
        vertices = [conversion @ (displayed.matrix_world @ vertex.co) for vertex in mesh.vertices]
        displayed.to_mesh_clear()
        low = Vector(tuple(min(point[axis] for point in vertices) for axis in range(3)))
        high = Vector(tuple(max(point[axis] for point in vertices) for axis in range(3)))
        center = (low+high)/2
        report.update(football_mesh_bounds_runtime=dict(min=list(low), max=list(high)),
                      football_mesh_center_runtime=list(center),
                      grip_to_mesh_center_error_runtime=(center-runtime_point).length)
    return report


def football_visible(action, frame):
    markers = {marker.name: marker.frame for marker in action.pose_markers}
    shown = markers.get("BALL_SHOW", markers.get("BALL_TAKE", math.inf))
    release = markers.get("RELEASE", markers.get("BALL_RELEASE", -math.inf))
    return shown <= frame < release


def set_displays(action, frame):
    visible = football_visible(action, frame)
    for obj in bpy.context.scene.objects:
        if obj.get("blitz_role") in ("football", "held_football"):
            obj.hide_set(False)
            obj.hide_render = not visible
    return {"held_football": visible}


def prepare_materials():
    """Use unlit source textures so preview colors match native raster art."""
    for material in bpy.data.materials:
        if not material.node_tree:
            continue
        nodes = material.node_tree.nodes
        output = next((node for node in nodes if node.type == "OUTPUT_MATERIAL"), None)
        surface = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
        if output is None or surface is None:
            continue
        texture = next((node for node in nodes if node.type == "TEX_IMAGE"), None)
        emission = nodes.new("ShaderNodeEmission")
        if texture:
            material.node_tree.links.new(texture.outputs["Color"], emission.inputs["Color"])
        else:
            emission.inputs["Color"].default_value = surface.inputs["Base Color"].default_value
        alpha_linked = texture and any(link.from_socket == texture.outputs["Alpha"]
                                       for link in material.node_tree.links)
        if alpha_linked:
            transparent = nodes.new("ShaderNodeBsdfTransparent")
            mix = nodes.new("ShaderNodeMixShader")
            material.node_tree.links.new(texture.outputs["Alpha"], mix.inputs[0])
            material.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
            material.node_tree.links.new(emission.outputs[0], mix.inputs[2])
            material.node_tree.links.new(mix.outputs[0], output.inputs["Surface"])
        else:
            material.node_tree.links.new(emission.outputs[0], output.inputs["Surface"])


def assign_action(rig, action):
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = None
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]


def sample_frames(action, sequence=False, frames=None, step=3):
    start, end = (int(value) for value in action.frame_range)
    if frames:
        return [float(value) for value in frames.split(",")]
    if sequence:
        return sorted(set(range(start, end+1, step)) | {end})
    markers = {marker.name: marker.frame for marker in action.pose_markers}
    interesting = [start, end]
    for name in ("BALL_SHOW", "BALL_RELEASE", "RELEASE", "LAUNCH", "HIT_1_ON", "HIT_1_OFF", "THROW_RELEASE"):
        if name in markers:
            interesting.append(markers[name])
    if len(interesting) > 2:
        interesting.extend((start+(end-start)*.25, start+(end-start)*.75))
        return sorted(set(interesting))
    return [start+(end-start)*i/5 for i in range(6)]


def write_sheet(records, path, columns=6):
    first = bpy.data.images.load(records[0]["image"], check_existing=False)
    width, height = first.size[:]
    bpy.data.images.remove(first)
    rows = math.ceil(len(records)/columns)
    sheet_width, sheet_height = width*columns, height*rows
    pixels = [.025, .035, .05, 1.]*(sheet_width*sheet_height)
    for index, record in enumerate(records):
        image = bpy.data.images.load(record["image"], check_existing=False)
        source = list(image.pixels)
        x, y = index % columns, rows-1-index//columns
        for row in range(height):
            offset = ((y*height+row)*sheet_width+x*width)*4
            pixels[offset:offset+width*4] = source[row*width*4:(row+1)*width*4]
        bpy.data.images.remove(image)
    image = bpy.data.images.new("BlitzPreviewSheet", width=sheet_width, height=sheet_height, alpha=True)
    image.pixels[:] = pixels
    image.file_format, image.filepath_raw = "PNG", str(path)
    image.save()
    bpy.data.images.remove(image)


from scripts.blitz.preview_binding_selection_v1 import resolve_actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--slots", default="IDLE,RUN,JUMP,NSP_GROUND,USP_GROUND,DSP_GROUND,JAB1,DASH_ATTACK,DAIR")
    parser.add_argument("--facings", default="three-quarter", help="Comma-separated three-quarter,right,left,front")
    parser.add_argument("--frames")
    parser.add_argument("--frame-map", type=Path,
                        help="JSON object mapping each selected slot to explicit review frames")
    parser.add_argument("--motion-sequence", action="store_true")
    parser.add_argument("--frame-step", type=int, default=3)
    parser.add_argument("--contact-only", action="store_true")
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--height", type=int, default=320)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--profile", type=Path, default=ROOT/"extra_characters/Blitz/profile.json")
    parser.add_argument("--sheet", action="store_true")
    parser.add_argument("--costume",type=int,default=0,choices=range(4),help="Saved team material set0..3")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.frame_step < 1 or min(args.width, args.height, args.samples) < 1:
        raise ValueError("Frame step, output dimensions and samples must be positive")
    frame_map = json.loads(args.frame_map.read_text(encoding="utf-8-sig")) if args.frame_map else {}
    if not isinstance(frame_map, dict) or any(
            not isinstance(frames, list) or not frames or any(type(value) not in (int, float)
            or not math.isfinite(value) for value in frames) for frames in frame_map.values()):
        raise ValueError("Frame map must contain nonempty arrays of finite frame numbers")
    source = Path(bpy.data.filepath).resolve()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    args.output_dir = args.output_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene, rig = bpy.context.scene, bpy.data.objects["HumanoidRig"]
    from scripts.blitz_humanoid.profile import load_profile
    profile = load_profile(args.profile)
    from scripts.blitz.bindings import load_bindings
    bindings_path = args.profile.parent / 'animation_sources.json'
    bindings_raw = bindings_path.read_bytes()
    bindings = load_bindings(bindings_path)
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    from scripts.blitz.uniform_scene import apply_costume
    selected_team=apply_costume(args.costume)
    prepare_materials()
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", args.samples
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .6
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = "ORTHO", 2.75
    scene.camera = camera
    angles = {"three-quarter": (3, -6, 1.8), "right": (6, -.3, 1.3),
              "left": (-6, -.3, 1.3), "front": (0, -6, 1.3)}
    selected = resolve_actions(bindings, bpy.data.actions, args.slots)
    records = []
    for slot, action in selected:
        assign_action(rig, action)
        for facing in args.facings.split(","):
            camera.location = angles[facing.strip()]
            target = Vector((0, -.05, 1.03))
            camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
            group = []
            frames = sample_frames(action, args.motion_sequence, args.frames, args.frame_step)
            if slot in frame_map:
                frames = frame_map[slot]
            if args.contact_only:
                marker = next((marker for marker in action.pose_markers if marker.name == "HIT_1_ON"), None)
                if marker is None:
                    raise ValueError("Contact-only requires HIT_1_ON: "+action.name)
                frames = [marker.frame]
            for frame in frames:
                scene.frame_set(math.floor(frame), subframe=frame-math.floor(frame))
                presentation = set_displays(action, frame)
                image_path = args.output_dir/f"{slot.lower()}-{facing}-{frame:05.1f}.png"
                scene.render.filepath = str(image_path)
                bpy.ops.render.render(write_still=True)
                record = dict(slot=slot, action=action.name, frame=frame, facing=facing,
                              presentation=presentation, image=str(image_path),
                              measured_pose=measure_pose(rig, profile),costume=args.costume,team=selected_team)
                records.append(record)
                group.append(record)
            if args.sheet and not args.contact_only:
                write_sheet(group, args.output_dir/f"{slot.lower()}-{facing}-sheet.png")
    if args.sheet and args.contact_only:
        write_sheet(records, args.output_dir/"all-contact-poses.png")
    if args.sheet and args.frame_map:
        write_sheet(records, args.output_dir/"review-contact-sheet.png")
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise AssertionError("Preview changed the canonical source")
    if bindings_path.read_bytes() != bindings_raw:
        raise AssertionError("Preview changed active animation bindings")
    (args.output_dir/"preview-manifest.json").write_text(json.dumps(dict(
        source=str(source), source_sha256=source_hash, source_saved=False,
        active_bindings_path=str(bindings_path), active_bindings_sha256=hashlib.sha256(bindings_raw).hexdigest(),
        native_particle_effects=False, gameplay_physics=False,costume=args.costume,team=selected_team, records=records), indent=2)+"\n")


if __name__ == "__main__":
    main()
