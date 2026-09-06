#!/usr/bin/env python3
"""Export one action from Gengar's canonical runtime rig as a baked FBX.

Run with Blender:
  blender --background scene.blend --python scripts/export_gengar_action_fbx.py -- ACTION output.fbx
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 2:
        raise SystemExit("expected ACTION_NAME OUTPUT_FBX")
    action_name, output_name = args
    rig = bpy.data.objects.get("GengarRuntimeRig")
    action = bpy.data.actions.get(action_name)
    if rig is None or action is None:
        raise RuntimeError(f"missing GengarRuntimeRig or action {action_name!r}")

    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.animation_data_create()
    rig.animation_data.action = action

    start, end = (round(value) for value in action.frame_range)
    bpy.context.scene.frame_start = start
    bpy.context.scene.frame_end = end
    output = Path(output_name).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(output),
        use_selection=True,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
        path_mode="AUTO",
    )
    print(f"exported {action_name} frames {start}-{end} to {output}")


if __name__ == "__main__":
    main()
