"""One-time final culling correction for newly authored Moonraker vent panels.

The first offline render used Cycles' double-sided surfaces. This source edit
orients the five positive-side vent polygons outward for native back culling.
Routine builds never run this script; create_arsenal.py includes the correction.
"""
import json
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile

evidence = ROOT / 'artifacts/boris/arsenal'
baseline = json.loads((evidence / 'source-before.json').read_text())
rig = bpy.data.objects['HumanoidRig']
prior_action, prior_slot = rig.animation_data.action, rig.animation_data.action_slot
prior_frame, prior_subframe = bpy.context.scene.frame_current, bpy.context.scene.frame_subframe
basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
rig.animation_data.action = bpy.data.actions['BORIS_NSP_GROUND']
rig.animation_data.action_slot = rig.animation_data.action.slots[0]
bpy.context.scene.frame_set(12)
deform = rig.pose.bones['hand.R'].matrix @ rig.data.bones['hand.R'].matrix_local.inverted()
mesh = bpy.data.objects['BorisMoonraker'].data
fixed = []
for polygon in mesh.polygons:
    if polygon.material_index != 2:
        continue
    points = [deform @ mesh.vertices[i].co for i in polygon.vertices]
    side = (sum(p.x for p in points) / 3 - rig.pose.bones['hand.R'].matrix.translation.x)
    if side > 0 and len({round(p.x, 6) for p in points}) == 1 and (deform.to_3x3() @ polygon.normal).x < 0:
        fixed.append(polygon.index)
        polygon.flip()
assert len(fixed) == 20, fixed
mesh.update()
rig.animation_data.action, rig.animation_data.action_slot = prior_action, prior_slot
bpy.context.scene.frame_set(prior_frame, subframe=prior_subframe)
for name, matrix in basis.items():
    rig.pose.bones[name].matrix_basis = matrix
bpy.context.view_layer.update()
compare(baseline, snapshot())
donor = ROOT / 'artifacts/boris/exports/20260920-034635-8mab7uk9/donor'
main, model, report = export_model(load_profile(), rig, (donor/'main.bin').read_bytes(), (donor/'character.bin').read_bytes())
assert len(model) <= 256000
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
(evidence/'vent-culling-correction.json').write_text(json.dumps(dict(
    flipped_new_moonraker_faces=fixed, preserved_all_original_blocks=True, model_bytes=len(model)), indent=2)+'\n')
(evidence/'source-after.json').write_text(json.dumps(snapshot(), indent=2)+'\n')
print(json.dumps({'flipped_vent_triangles': len(fixed), 'model_bytes': len(model)}))
