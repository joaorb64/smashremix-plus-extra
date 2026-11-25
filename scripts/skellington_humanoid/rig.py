"""Blender armature derived from the native skeleton profile.

Authoring bone axes are a coordinate basis, not an animation correction.
Long limb bones use Blender's longitudinal +Y in place of native +X. Export
conjugates the pose/rest deformation, so the donor's rest matrices stay intact.
"""
from __future__ import annotations

import math
import bpy
from mathutils import Matrix, Vector

RIG_NAME = "HumanoidRig"
LONG_BONES = ("upper_arm.", "forearm.", "hand.", "thigh.", "shin.")
VISIBLE_BONES = ("pelvis", "spine", "neck", "head", "upper_arm.L", "forearm.L",
                 "hand.L", "upper_arm.R", "forearm.R", "hand.R", "thigh.L",
                 "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R")


def local_matrix(bind):
    tx, ty, tz = bind["translation"]
    rx, ry, rz = bind["rotation_radians"]
    return (Matrix.Translation((tx, ty, tz)) @ Matrix.Rotation(rz, 4, "Z") @
            Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X") @
            Matrix.Diagonal((*bind["scale"], 1.0)))


def runtime_world_matrices(profile):
    matrices = []
    for joint in profile["joints"]:
        local = local_matrix(joint["bind_local"])
        parent = joint["parent"]
        matrices.append(local if parent is None else matrices[parent] @ local)
    return matrices


def expected_bone_matrices(profile):
    conversion = Matrix(profile["authoring_to_runtime"]).to_4x4()
    inverse = conversion.inverted()
    result = []
    for joint, world in zip(profile["joints"], runtime_world_matrices(profile)):
        authoring = inverse @ world
        # Blender bones have unit scale. Keep the converted origin and native
        # axis directions, removing only the uniform unit conversion scale.
        authoring = Matrix.LocRotScale(authoring.translation, authoring.to_quaternion(), (1, 1, 1))
        if joint["name"].startswith(LONG_BONES):
            authoring = authoring @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        result.append(authoring)
    return result


def create_rig(profile):
    if bpy.data.objects.get(RIG_NAME):
        raise ValueError("A Humanoid rig already exists; initialization will not overwrite it")
    armature = bpy.data.armatures.new("HumanoidSkeleton")
    rig = bpy.data.objects.new(RIG_NAME, armature)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    matrices = expected_bone_matrices(profile)
    bones = []
    for joint in profile["joints"]:
        bone = armature.edit_bones.new(joint["name"])
        bone.head, bone.tail = (0, 0, 0), (0, 0.1, 0)
        bone.use_connect = False
        bones.append(bone)
    for joint, bone, matrix in zip(profile["joints"], bones, matrices):
        parent = joint["parent"]
        if parent is not None:
            bone.parent = bones[parent]
        bone.matrix = matrix
        child_lengths = [(matrices[j["index"]].translation - matrix.translation).length
                         for j in profile["joints"] if j["parent"] == joint["index"]]
        useful_lengths = [v for v in child_lengths if 0.015 < v < 0.7]
        bone.length = min(useful_lengths) if useful_lengths else 0.12
    bpy.ops.object.mode_set(mode="OBJECT")
    controls = armature.collections.new("Pose")
    compatibility = armature.collections.new("Runtime compatibility")
    compatibility.is_visible = False
    for joint in profile["joints"]:
        bone = armature.bones[joint["name"]]
        bone["runtime_joint"] = joint["index"]
        (controls if bone.name in VISIBLE_BONES else compatibility).assign(bone)
        pose = rig.pose.bones[bone.name]
        pose.rotation_mode = "XYZ"
        pose.lock_scale = (True, True, True)
        pose.lock_location = (bone.name != "pelvis",) * 3
    rig.show_in_front = True
    rig["skeleton_schema"] = profile["schema"]
    return rig
