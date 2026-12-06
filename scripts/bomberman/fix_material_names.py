"""Preserve four distinct source materials across the importer's suffix rules."""
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'extra_characters/Bomberman/bomberman.blend'
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
mapping={'Shape':'BombermanBuckle','Shape.001':'BombermanBody','Shape.006':'BombermanBalls','Shape.015':'BombermanBoots'}
for old,new in mapping.items():
    if old in bpy.data.materials:bpy.data.materials[old].name=new
for ob in bpy.data.collections['Costume 0'].objects:
    if ob.type=='MESH':
        assert all(not m.name.startswith('Shape')for m in ob.data.materials)
bpy.ops.wm.save_as_mainfile(filepath=str(path))
