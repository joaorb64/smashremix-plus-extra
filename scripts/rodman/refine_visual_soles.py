"""Lower only the two V4 shoe volumes after measured absolute-sole failure.

Preserve every other actual mesh/UV/material/packed pixel, rig and Action.
The -0.004metre shift equals1.4native units at actual default actor Size.
No animation, physics, threshold, canonical package or old source is changed.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman.author_visual_study import sha, inventory, render_preview
from scripts.rodman.author_kit import assets, action_record, digest
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

SHOES = {'Rodman_photo_shoe_L', 'Rodman_photo_shoe_R'}
SHIFT = -.004
RETENTION = 'Rodman_SoleStudy_OriginalMaterialRetention'


def excluding_shoe_vertices(value):
    value = copy.deepcopy(value)
    for mesh in value['meshes']:
        if mesh['name'] in SHOES:
            mesh.pop('vertices')
    return value


def material_flags():
    return {m.name: dict(use_fake_user=m.use_fake_user, use_nodes=m.use_nodes) for m in bpy.data.materials}


def retain_materials(names):
    if bpy.data.meshes.get(RETENTION):
        raise ValueError('Fresh source-only retention ID required')
    # A fake user on this NEW empty Mesh ID retains its material slots. There
    # is deliberately no scene object, modifier, parent, geometry or exporter
    # exclusion rule; old material fake-user flags remain exactly unchanged.
    holder = bpy.data.meshes.new(RETENTION); holder.use_fake_user = True
    for name in names:
        holder.materials.append(bpy.data.materials[name])
    return dict(mesh_data=RETENTION, original_material_names=names,
                has_scene_object=False, geometry_vertices=0, geometry_faces=0)


def validate_retention(record, expected_materials, flags):
    holder = bpy.data.meshes.get(record['mesh_data'])
    if holder is None or not holder.use_fake_user or len(holder.vertices) or len(holder.edges) or len(holder.polygons) or any(o.type == 'MESH' and o.data == holder for o in bpy.data.objects) or [m.name for m in holder.materials] != record['original_material_names']:
        raise ValueError('Only the declared new unlinked zero-geometry material-retention Mesh ID is allowed')
    actual = {row['name']: row for row in assets(bpy.data.objects['HumanoidRig'])['materials']}
    if actual != expected_materials or material_flags() != flags:
        raise ValueError('Original material records, nodes, packed image links or flags changed')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(); p.add_argument('--prior', type=Path, required=True)
    p.add_argument('--failed-geometry', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--material-diagnosis', type=Path, required=True)
    p.add_argument('--render', action='store_true'); a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    prior, failed, output = a.prior.resolve(), a.failed_geometry.resolve(), a.output.resolve()
    if output.exists():
        raise FileExistsError('Preserve earlier source studies')
    output.mkdir(parents=True)
    author = json.loads((prior/'visual-study.json').read_text()); failure = json.loads(failed.read_text())
    if not author['pass_all'] or failure['pass_all'] or failure['source_sha256'] != author['candidate_sha256'] or failure['active_row']['slot'] != 'IDLE' or failure['active_row']['tick'] != 0 or not 2 < failure['active_row']['grounded_absolute_sole'] < 2.8:
        raise ValueError('Exact measured V4 Idle absolute-sole counterexample required')
    before = inventory()
    if before != author['canonical62_RAW'] or sha(author['candidate']) != author['candidate_sha256']:
        raise ValueError('Preserved V4/current62 source authority required')
    bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
    rig = bpy.data.objects['HumanoidRig']; original_assets = assets(rig)
    diagnosis = json.loads(a.material_diagnosis.read_bytes())
    expected_names = set(diagnosis['expected_names']['materials']); saved_names = set(diagnosis['saved_names']['materials'])
    if not diagnosis['measurement_completed'] or not diagnosis['Actions_exact'] or len(expected_names-saved_names) != 10 or saved_names-expected_names:
        raise ValueError('Exact completed 28-to18 unused-material diagnosis required')
    original_materials = {r['name']: r for r in original_assets['materials']}; flags = material_flags()
    if set(original_materials) != expected_names or any(bpy.data.materials[n].users != 0 for n in expected_names-saved_names):
        raise ValueError('The actual ten diagnosed original material IDs must be unused before retention')
    retention = retain_materials(sorted(original_materials)); validate_retention(retention, original_materials, flags)
    original_actions = {x.name: digest(action_record(x)) for x in bpy.data.actions}
    if original_actions != author['all13_Actions']:
        raise ValueError('Original thirteen Actions changed')
    modified_vertices = 0
    for name in SHOES:
        mesh = bpy.data.objects[name].data
        for vertex in mesh.vertices:
            vertex.co.z += SHIFT; modified_vertices += 1
        mesh.update()
    changed = assets(rig)
    validate_retention(retention, original_materials, flags)
    if excluding_shoe_vertices(changed) != excluding_shoe_vertices(original_assets):
        raise ValueError('Sole correction changed another source asset or nonposition shoe data')
    for previous, current in zip(original_assets['meshes'], changed['meshes']):
        if previous['name'] not in SHOES:
            continue
        for old, new in zip(previous['vertices'], current['vertices']):
            if old[:2] != new[:2] or abs((new[2]-old[2])-SHIFT) > 2e-8:
                raise ValueError('Sole correction was not the exact narrow source-Z translation')
    profile = load_profile(ROOT/'extra_characters/Rodman/profile.json')
    bindings = json.loads((ROOT/'extra_characters/Rodman/animation_sources.json').read_text())['bindings']
    for slot, row in bindings.items():
        data, _ = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if data != (ROOT/'extra_characters/Rodman/animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Sole-only correction changed native clip: '+slot)
    candidate = output/'rodman-photo-study.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate)); bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    validate_retention(retention, original_materials, flags)
    if assets(rig) != changed or {x.name: digest(action_record(x)) for x in bpy.data.actions} != original_actions:
        raise ValueError('Saved sole-only study did not preserve exact edited assets/old Actions')
    result = copy.deepcopy(author)
    result.update(candidate=str(candidate), candidate_sha256=sha(candidate), previews=[],
        sole_refinement=dict(prior_source_sha256=author['candidate_sha256'], prior_author_sha256=sha(prior/'visual-study.json'),
            failed_geometry_sha256=sha(failed), helper_sha256=sha(__file__), changed_meshes=sorted(SHOES),
            material_name_diagnosis_sha256=sha(a.material_diagnosis), material_retention=retention,
            all_original_material_records_and_flags_exact=True,
            changed_vertices=modified_vertices, source_Z_translation=SHIFT, expected_native_default_translation=SHIFT*333.3333333333333*failure['default_size_applied_once'],
            all_other_source_assets_exact=True, all13_Actions_and12_BINS_exact=True,
            new_geometry_native_preview_and_gameplay_acceptance_pending=True))
    if a.render:
        result['previews'] = render_preview(rig, output)
    if inventory() != before:
        raise ValueError('Study changed canonical62')
    (output/'visual-study.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, source_sha256=sha(candidate), changed_shoe_vertices=modified_vertices,
                         all_other_assets_and_actions_exact=True, installed=False)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        try:
            output = Path(sys.argv[sys.argv.index('--output')+1]); output.mkdir(parents=True, exist_ok=True)
            (output/'exception.txt').write_text(traceback.format_exc())
        except BaseException:
            pass
        raise
