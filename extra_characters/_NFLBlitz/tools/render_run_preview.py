"""Render a small RUN loop from the saved authoring scene; run in Blender."""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[3]
out = ROOT / "artifacts/blitz/authoring"
bpy.ops.wm.open_mainfile(filepath=str(out / "blitz_player_first_pass.blend"))
scene = bpy.context.scene
scene.render.resolution_x = 480
scene.render.resolution_y = 480
scene.cycles.samples = 12
arm = bpy.data.objects["Blitz_SourceRig"]
arm.animation_data.action = bpy.data.actions["RUN"]
frames = out / "previews/run_frames"
frames.mkdir(exist_ok=True)
for frame in range(1, 31, 2):
    scene.frame_set(frame)
    scene.render.filepath = str(frames / f"{frame:03d}.png")
    bpy.ops.render.render(write_still=True)
