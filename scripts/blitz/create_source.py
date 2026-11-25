"""Explicitly author the canonical Blitz scene once; routine exports only read it.

Run with Blender --background --python-exit-code1 --python THIS_FILE -- ...
Texture preparation uses the locked system-Python environment before Blender.
The --refresh-actions mode preserves the saved fitted mesh and packed images.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import RIG_NAME, expected_bone_matrices


def stage(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.07, 0.08, 0.10)
    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.object.camera_add(location=(3.0, -5.0, 2.5))
    camera = bpy.context.object
    camera.name = "BlitzPreviewCamera"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.5
    camera.rotation_euler = (Vector((0, 0, 1.05)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for index, (position, energy) in enumerate((((3, -4, 5), 600), ((-3, -1, 3), 350), ((1, 4, 4), 650))):
        bpy.ops.object.light_add(type="AREA", location=position)
        light = bpy.context.object
        light.name = f"BlitzPreviewLight{index}"
        light.data.energy, light.data.size = energy, 4
        light.rotation_euler = (Vector((0, 0, 1)) - light.location).to_track_quat("-Z", "Y").to_euler()


def validate_rest(profile, rig):
    names = {joint["name"] for joint in profile["joints"]}
    if set(rig.data.bones.keys()) != names:
        raise ValueError("The source must contain exactly the native26-bone HumanoidRig")
    expected = expected_bone_matrices(profile)
    maximum = 0.0
    for joint, matrix in zip(profile["joints"], expected):
        bone = rig.data.bones[joint["name"]]
        maximum = max(maximum, max(abs(bone.matrix_local[row][column] - matrix[row][column])
                                   for row in range(4) for column in range(4)))
        if rig.pose.bones[bone.name].constraints:
            raise ValueError(f"Unbaked constraints on native bone {bone.name}")
    if maximum > 2e-5:
        raise ValueError(f"Native rest transform differs by {maximum}")
    return maximum


def motion_audit(rig, evidence_dir):
    action = bpy.data.actions["BLITZ_RUN"]
    rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]
    records = []
    rotations = {}
    for frame in (0, 8, 16, 24, 32):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        records.append(dict(frame=frame, joints={name: list(evaluated.pose.bones[name].matrix.translation)
                                                for name in ("pelvis", "head", "hand.L", "hand.R", "foot.L", "foot.R")}))
        rotations[frame] = {name: evaluated.pose.bones[name].matrix.to_quaternion()
                            for name in ("upper_arm.L", "upper_arm.R", "thigh.L", "thigh.R", "shin.L", "shin.R")}
    deltas = {name: max(rotations[0][name].rotation_difference(pose[name]).angle for pose in rotations.values())
              for name in rotations[0]}
    if max(deltas.values()) < .05:
        raise ValueError("RUN limbs are static; source motion was not evaluated")
    report = dict(schema="blitz-motion-audit-v1", action=action.name,
                  sampled_joint_world_positions=records, rotation_range_radians=deltas,
                  substantial_limb_motion=True)
    (evidence_dir / "motion-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def action_fingerprint(action):
    from scripts.blitz.retarget import curves
    value = dict(curves=[(curve.data_path, curve.array_index,
                          [(list(key.co), key.interpolation, list(key.handle_left), list(key.handle_right))
                           for key in curve.keyframe_points]) for curve in curves(action)],
                 markers=[(marker.name, marker.frame) for marker in action.pose_markers])
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def polish_audit(rig, profile, slots, evidence_dir):
    from scripts.blitz.render_preview import assign_action, measure_pose
    from scripts.blitz_humanoid.export_animation import export_action
    from scripts.blitz.bindings import LOOPS
    records = []
    for slot in slots:
        action = bpy.data.actions['BLITZ_' + slot]
        _, validation = export_action(profile, rig, action, loop=slot in LOOPS)
        if slot not in ('NSP_GROUND', 'NSP_AIR', 'USP_GROUND', 'USP_AIR'):
            records.append(dict(slot=slot, duration_ticks=validation['duration_ticks'],
                                native_export_validation=validation, samples=[]))
            continue
        assign_action(rig, action)
        markers = {marker.name: marker.frame for marker in action.pose_markers}
        frames = (2, 4, 6, 8, 10, 11, 12, 13, 15, 20, 34) if slot.startswith('NSP_') else (0, 4, 7, 10, 13, 18, 26, 40)
        samples = []
        for frame in frames:
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            measured = measure_pose(rig, profile)
            samples.append(dict(frame=frame, football_center_native=measured['football_center_runtime'],
                                football_center_after_native_scale=[value * 1.05 for value in measured['football_center_runtime']],
                                joints_native=measured['joint_origins_runtime']))
        records.append(dict(slot=slot, markers=markers, duration_ticks=validation['duration_ticks'],
                            native_export_validation=validation, samples=samples))
    report = dict(schema='blitz-polish-pose-audit-v1', native_scale=1.05, actions=records,
                  note='Body-local native coordinates; gameplay TopN translation is not included')
    (evidence_dir / 'polish-pose-audit.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def preview_candidate(rig, evidence_dir, actions=None):
    """Render edits in memory; exit without writing the canonical scene."""
    from scripts.blitz.render_preview import assign_action, prepare_materials, set_displays
    scene = bpy.context.scene
    prepare_materials()
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 4
    scene.render.resolution_x, scene.render.resolution_y = 320, 400
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .6
    camera = scene.camera
    camera.data.type, camera.data.ortho_scale = "ORTHO", 2.75
    directory = evidence_dir / ("polish-candidate" if actions else "waist-cap-candidate")
    directory.mkdir(parents=True, exist_ok=True)
    if actions:
        frames = {'NSP_GROUND': (4, 8, 11, 12, 15), 'NSP_AIR': (12,),
                  'USP_GROUND': (4, 7, 10, 13), 'USP_AIR': (10,),
                  'IDLE': (0,), 'JUMP': (18,), 'JUMP_SQUAT': (4,), 'LANDING': (12,)}
        samples = [(slot, frame) for slot in actions for frame in frames.get(slot, (0,))]
    else:
        samples = (("JAB1", 5), ("DASH_ATTACK", 7), ("IDLE", 0))
    for slot, frame in samples:
        action = bpy.data.actions["BLITZ_" + slot]
        assign_action(rig, action)
        scene.frame_set(frame)
        set_displays(action, frame)
        for facing, position in (("right", (6, -.3, 1.3)), ("three-quarter", (3, -6, 1.8))):
            camera.location = position
            camera.rotation_euler = (Vector((0, -.05, 1.03)) - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str((directory / f"{slot.lower()}-{facing}-{frame:03}.png").resolve())
            bpy.ops.render.render(write_still=True)
    return directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, default=ROOT / "artifacts/blitz/reference/humanoid.blend")
    parser.add_argument("--source-dir", type=Path, default=ROOT / "artifacts/blitz/source/nflblitz2000")
    parser.add_argument("--texture-dir", type=Path, default=ROOT / "artifacts/blitz/native-textures")
    parser.add_argument("--output", type=Path, default=ROOT / "extra_characters/Blitz/blitz.blend")
    parser.add_argument("--evidence-dir", type=Path, default=ROOT / "artifacts/blitz/native-authoring")
    parser.add_argument("--profile", type=Path, default=ROOT / "extra_characters/Blitz/profile.json")
    parser.add_argument("--replace-authored", action="store_true", help="Explicitly replace an existing canonical scene")
    parser.add_argument("--refresh-actions", action="store_true", help="Update gameplay actions while preserving fitted model/source motions")
    parser.add_argument("--add-football", action="store_true", help="Explicit phase2 edit: append the source football hand variant")
    parser.add_argument("--add-source-clips", action="store_true", help="Append original shoulder charge and overhead catch source motions")
    parser.add_argument("--normalize-source-modes", action="store_true", help="Bake source references to XYZ with sampled FK pose parity")
    parser.add_argument("--all-actions", action="store_true", help="Explicitly author every current Blitz binding slot")
    parser.add_argument("--add-waist-cap", action="store_true", help="Close the rigid torso/pelvis seam using the existing navy jersey tile")
    parser.add_argument("--preview-only", action="store_true", help="Render edited JAB/DASH/IDLE candidates without saving a scene")
    parser.add_argument("--preview-actions", nargs='+', help="Render targeted polish candidates while preserving the canonical file")
    parser.add_argument("--rom-football-texture", type=Path, help="Use the supplied ROM's unmodified32x32 lace tile on the existing football")
    parser.add_argument("--slots", nargs="*", help="Gameplay actions to author; helper default is the phase1 locomotion set")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.output.exists() and not (args.replace_authored or args.refresh_actions):
        raise FileExistsError("Preserve the authored scene; use an explicit replacement flag to recreate it")
    bpy.ops.wm.open_mainfile(filepath=str((args.output if args.refresh_actions else args.template).resolve()), load_ui=False)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 60, 1
    profile = load_profile(args.profile)
    rig = bpy.data.objects[RIG_NAME]
    rig.data.pose_position = "POSE"
    rest_error = validate_rest(profile, rig)
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    if not args.refresh_actions:
        from scripts.blitz.import_model import import_model
        from scripts.blitz.retarget import bake_source_actions
        _, calibration, _ = import_model(rig, profile, args.source_dir, args.texture_dir, args.evidence_dir)
        bake_source_actions(rig, profile, args.source_dir, calibration, args.evidence_dir)
        stage(scene)
    if args.add_football:
        from scripts.blitz.import_model import import_football
        import_football(rig, profile, args.source_dir, args.texture_dir, args.evidence_dir,
                        replace=args.refresh_actions)
    if args.add_waist_cap:
        from scripts.blitz.import_model import add_waist_cap
        add_waist_cap(rig, args.evidence_dir, replace=args.refresh_actions)
    if args.rom_football_texture:
        from scripts.blitz.import_model import use_rom_football_texture
        use_rom_football_texture(rig, profile, args.rom_football_texture, args.evidence_dir)
    if args.add_source_clips:
        from scripts.blitz.retarget import ADDITIONAL_CLIPS, bake_source_actions
        values = json.loads((args.evidence_dir / "retarget-calibration.json").read_text(encoding="utf-8"))
        calibration = {int(index): {key: Vector(value) if key in ("origin", "destination", "axis") else
                                    Matrix(value) if key == "rotation" else value
                                    for key, value in item.items()} for index, item in values.items()}
        bake_source_actions(rig, profile, args.source_dir, calibration, args.evidence_dir,
                            replace=True, clips=ADDITIONAL_CLIPS)
    if args.normalize_source_modes:
        from scripts.blitz.retarget import normalize_source_rotation_modes
        normalize_source_rotation_modes(rig, args.evidence_dir)
    from scripts.blitz.create_actions import create_actions
    if args.all_actions and args.slots is not None:
        raise ValueError("Choose --all-actions or explicit --slots")
    if args.all_actions:
        from scripts.blitz.bindings import SLOTS
        args.slots = SLOTS
    selected = set('BLITZ_' + slot for slot in (args.slots or ()))
    protected = {action.name: action_fingerprint(action) for action in bpy.data.actions
                 if action.name.startswith('SOURCE_') or (args.slots and action.name not in selected)}
    create_actions(rig=rig, replace=args.refresh_actions, slots=args.slots)
    changed = [name for name, digest in protected.items() if action_fingerprint(bpy.data.actions[name]) != digest]
    if changed:
        raise ValueError('Targeted authoring changed protected Actions: ' + ', '.join(changed))
    (args.evidence_dir / 'preserved-actions.json').write_text(json.dumps(dict(
        preserved=protected, protected_action_count=len(protected), changed=[]), indent=2)+'\n', encoding='utf-8')
    motion_audit(rig, args.evidence_dir)
    polish_audit(rig, profile, args.slots or (), args.evidence_dir)
    rest_error = max(rest_error, validate_rest(profile, rig))
    if args.preview_only:
        print(json.dumps(dict(preview_only=True, directory=str(preview_candidate(rig, args.evidence_dir, args.preview_actions)),
                              canonical_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))
        return
    rig.animation_data.action = bpy.data.actions.get("BLITZ_IDLE") or bpy.data.actions.get("SOURCE_IDLE")
    if rig.animation_data.action and rig.animation_data.action.slots:
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    scene.frame_start = 0
    scene.frame_end = int(rig.animation_data.action.frame_range[1])
    scene.frame_set(0)
    scene["character"] = "Blitz"
    scene["canonical_source"] = "Editable rigid model, packed native tiles and baked FK actions; routine exports read this scene without saving"
    scene["source_revision"] = "89f840d58d152a2a9f230cb8d0cdffbd554c8ded"
    scene["uniform"] = "Chicago Bears home working example"
    scene["runtime_validation"] = "Native export/build and live emulator evidence are recorded separately"
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "MATERIAL"
                area.spaces.active.region_3d.view_distance = 3.5
                area.spaces.active.region_3d.view_location = (0, 0, 1)
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), check_existing=False)
    report = dict(schema="blitz-canonical-scene-v1", blend=str(args.output.resolve()),
                  sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(), source_fps=60,
                  rig=rig.name, native_bones=len(rig.data.bones), maximum_rest_matrix_error=rest_error,
                  meshes=[dict(name=obj.name, vertices=len(obj.data.vertices), triangles=len(obj.data.polygons))
                          for obj in bpy.data.objects if obj.type == "MESH"],
                  actions=[dict(name=action.name, frames=list(action.frame_range)) for action in bpy.data.actions],
                  packed_images=sum(image.packed_file is not None for image in bpy.data.images),
                  refreshed_actions_only=args.refresh_actions)
    (args.evidence_dir / "canonical-scene.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        error_path = ROOT / "artifacts/blitz/native-authoring/source-save-error.log"
        error_path.parent.mkdir(parents=True, exist_ok=True)
        error_path.write_text(traceback.format_exc(), encoding="utf-8")
        raise
