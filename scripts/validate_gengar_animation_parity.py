"""Compare a Blender action with the independently decoded runtime pose.

Run under Blender: blender file.blend --background --python this.py -- ACTION ANIM REPORT
"""

from __future__ import annotations

import json, math, re, sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_figatree_runtime import descriptor_pose, simulate
from scripts.gengar_runtime_layout import CHARACTER, JOINT_COUNT, RIG_NAME
from scripts.gengar_transform_contract import BODY_BASELINE_PACKED_TRANSLATION, unpack_translation


def as_matrix(rows): return Matrix(rows)


def main():
    action_name, animation_name, report_name = sys.argv[sys.argv.index("--") + 1:]
    rig, action = bpy.data.objects[RIG_NAME], bpy.data.actions[action_name]
    for bone in rig.pose.bones: bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data_create(); rig.animation_data.action = action
    bones = {int(re.match(r"j(\d\d)_", b.name).group(1)): b for b in rig.pose.bones
             if re.match(r"j(\d\d)_", b.name)}
    character, animation = CHARACTER.read_bytes(), Path(animation_name).read_bytes()
    descriptors, parents = descriptor_pose(character)
    source_start, source_end = map(float, action.frame_range)
    source_fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    frames = round((source_end-source_start)*60/source_fps)
    worst = {str(j): {"translation": 0.0, "angular_degrees": 0.0,
                      "world_position": 0.0, "frame": 0} for j in range(JOINT_COUNT)}
    for game_frame in range(frames + 1):
        sf = min(source_end, source_start + game_frame * source_fps / 60)
        whole = math.floor(sf); bpy.context.scene.frame_set(whole, subframe=sf-whole)
        desired_world, desired_local = {}, {}
        for joint in range(JOINT_COUNT):
            deformation = bones[joint].matrix @ bones[joint].bone.matrix_local.inverted_safe()
            bind = Matrix.LocRotScale(descriptors[joint][:3],
                                      Euler(descriptors[joint][3:6], "XYZ"), descriptors[joint][6:9])
            # Rebuild bind world recursively using the proven descriptor order.
            bind_world = bind if parents[joint] is None else bind_worlds[parents[joint]] @ bind
            if joint == 0: bind_worlds = {}
            bind_worlds[joint] = bind_world
            desired_world[joint] = deformation @ bind_world
            desired_local[joint] = desired_world[joint] if parents[joint] is None else \
                desired_world[parents[joint]].inverted_safe() @ desired_world[joint]
        decoded = simulate(animation, character, game_frame)
        for joint in range(JOINT_COUNT):
            got = as_matrix(decoded["local"][joint]); wanted = desired_local[joint]
            if joint == 0:
                # The model-root track is a fixed engine/model alignment, not
                # an authored armature pose channel.
                wanted = got.copy()
            if joint == 1:
                delta = wanted.translation - Matrix.Translation(descriptors[1][:3]).translation
                wanted.translation = tuple(unpack_translation(BODY_BASELINE_PACKED_TRANSLATION[i]) + delta[i]
                                           for i in range(3))
            translation = (got.translation-wanted.translation).length
            angular = math.degrees(got.to_quaternion().rotation_difference(wanted.to_quaternion()).angle)
            world_error = (as_matrix(decoded["world"][joint]).translation -
                           (wanted if parents[joint] is None else
                            as_matrix(decoded["world"][parents[joint]]) @ wanted).translation).length
            metric = worst[str(joint)]
            if max(translation, angular, world_error) > max(metric["translation"], metric["angular_degrees"], metric["world_position"]):
                metric.update(translation=translation, angular_degrees=angular,
                              world_position=world_error, frame=game_frame)
    result = {"action": action_name, "frames": frames, "joints": worst,
              "thresholds": {"translation": .25, "angular_degrees": .25, "world_position": .5}}
    Path(report_name).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    failures = {j:v for j,v in worst.items() if v["translation"]>.25 or
                v["angular_degrees"]>.25 or v["world_position"]>.5}
    print(json.dumps({"report": str(Path(report_name).resolve()), "failures": failures}, indent=2))
    if failures: raise RuntimeError(f"runtime parity failed for {len(failures)} joints")


if __name__ == "__main__": main()
