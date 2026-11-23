"""Adapt the supplied Gengar clips into a connected hover locomotion family.

Run in Blender with the animation source open. Original actions and the model
remain intact; write a separate derivative scene. Gameplay displacement belongs
to fighter physics/TransN, while these actions supply bounded visual movement.
"""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Euler, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_gengar_action_figatree import runtime_bind
from scripts.gengar_runtime_layout import CHARACTER, BIND_LOCAL, SUPPORTED_ROTATION_RANGES

SPECS = {
    "GENGAR_HOVER_IDLE": ("GENGAR_IDLE", 90, True),
    "GENGAR_HOVER_RUN": ("GENGAR_RUN", 36, True),
    "GENGAR_HOVER_JUMP": ("GENGAR_JUMP", 36, False),
    "GENGAR_HOVER_DOUBLE_JUMP": ("GENGAR_DOUBLE_JUMP", 60, False),
    "GENGAR_HOVER_FALL": ("GENGAR_IDLE", 60, True),
    "GENGAR_HOVER_LANDING": ("GENGAR_JUMP", 8, False),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rig = bpy.data.objects["GengarRuntimeRig"]
    bones = {int(bone.name[1:3]): bone for bone in rig.pose.bones}
    local_bind, world_bind, parents = runtime_bind(CHARACTER.read_bytes())
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    for name, (source_name, duration, loop) in SPECS.items():
        source = bpy.data.actions[source_name]
        poses = []
        for frame in range(duration + 1):
            rig.animation_data.action = None
            for bone in bones.values():
                bone.matrix_basis = Matrix.Identity(4)
            rig.animation_data.action = source
            phase = frame / duration
            time = float(source.frame_range[0]) + phase * float(source.frame_range[1] - source.frame_range[0])
            scene.frame_set(math.floor(time), subframe=time % 1)
            source_world = {j: bone.matrix @ bone.bone.matrix_local.inverted_safe() @ world_bind[j]
                            for j, bone in bones.items()}
            source_local = {j: source_world[j] if parents[j] is None else
                            source_world[parents[j]].inverted_safe() @ source_world[j] for j in bones}
            desired = {j: matrix.copy() for j, matrix in local_bind.items()}
            # A small continuous bob keeps the silhouette airborne. Source
            # takeoff displacement is deliberately reduced to pose anticipation:
            # it must not move the fighter a second time on top of physics.
            wave = math.sin(math.tau * phase)
            envelope = math.sin(math.pi * phase) ** 2
            body_rotation = source_local[1].to_euler("XYZ")
            lean = [max(-math.radians(12), min(math.radians(12), angle * .3)) for angle in body_rotation]
            if loop:
                lean = [0, 0, 0]
            if name.endswith("RUN"):
                lean[0] = math.radians(-8)
            bob = 5 * wave if loop else 8 * envelope
            if name.endswith("LANDING"):
                bob = -8 * envelope
                lean = [0, 0, 0]
            desired[1] = Matrix.LocRotScale(local_bind[1].translation + Vector((0, bob, 0)),
                                            Euler(lean, "XYZ"), Vector((1, 1, 1)))
            for j in (3, 11):
                base = BIND_LOCAL[j]
                angle = source_local[j].to_euler("XYZ").z - base[5]
                low, high = SUPPORTED_ROTATION_RANGES[j]["z"]
                delta = max(math.radians(low + .3), min(math.radians(high - .3), angle * .35))
                if loop:
                    # Exact common seam across idle, run and fall.
                    delta *= math.sin(math.pi * phase) ** 2
                desired[j] = Matrix.LocRotScale(Vector(base[:3]),
                    Euler((base[3], base[4], base[5] + delta), "XYZ"), Vector(base[6:]))
            # Tuck rather than stride: opposing native knee axes, fixed rigid
            # translations/scales, with a shared endpoint pose for all clips.
            tuck = 15 + (5 * wave if loop else 12 * envelope)
            for j, sign in ((20, 1), (26, -1)):
                base = BIND_LOCAL[j]
                desired[j] = Matrix.LocRotScale(Vector(base[:3]),
                    Euler((base[3] + math.radians(sign * tuck), base[4], base[5]), "XYZ"), Vector(base[6:]))
            poses.append(desired)
        rig.animation_data.action = None
        if bpy.data.actions.get(name):
            bpy.data.actions.remove(bpy.data.actions[name])
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action["derived_from"] = source_name
        action["game_duration"] = duration
        action["loop"] = loop
        rig.animation_data.action = action
        for frame, desired in enumerate(poses):
            for bone in bones.values():
                bone.matrix_basis = Matrix.Identity(4)
            bpy.context.view_layer.update()
            world = {}
            for j in bones:
                world[j] = desired[j] if parents[j] is None else world[parents[j]] @ desired[j]
                bone = bones[j]
                bone.rotation_mode = "QUATERNION"
                bone.matrix = world[j]
                bpy.context.view_layer.update()
                # Key every model joint so entry from any donor pose resets
                # all released animation locks and geometry descendants.
                bone.keyframe_insert("rotation_quaternion", frame=frame * fps / 60, group=bone.name)
                if j == 1:
                    bone.keyframe_insert("location", frame=frame * fps / 60, group=bone.name)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
        print("DERIVED", name, source_name, duration, "loop", loop)
    rig.animation_data.action = None
    for bone in bones.values():
        bone.matrix_basis = Matrix.Identity(4)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))


if __name__ == "__main__":
    main()
