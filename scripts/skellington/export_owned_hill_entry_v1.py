"""Saved hill export with an explicit owned original65 source role.

Preparation-only successor: the actual entry geometry/animation algorithm and
legacy profile/material/Action guards remain intact. No canonical source path
is read or replaced; the caller supplies the original scene in its own package.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import bpy
from scripts.skellington import entrance_study as base
from scripts.skellington.entry_resource import build,double_winding
from scripts.skellington.entry_source_contract import verify_profile
from scripts.skellington.import_animation_return import action_fingerprint,asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.export_animation import export_action


def run(a):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing coordinator lease required')
    contract=json.loads(a.contract.read_text());folder=a.contract.parent;source=folder/contract['source'];profile_path=a.profile.resolve()
    if source.resolve()==a.original_source.resolve():raise ValueError('Secondary entry source must remain separate from original scene')
    if base.sha(source)!=contract['source_sha256']:raise ValueError('Source contract mismatch')
    actual_profile=verify_profile(profile_path,contract)
    if base.sha(a.original_source)!=contract['original_source_sha256']:raise ValueError('Original source changed')
    output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Use fresh saved-source export output')
    output.mkdir(parents=True);bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    for name,fingerprint in contract['original_action_fingerprints'].items():
        if action_fingerprint(bpy.data.actions[name])!=fingerprint:raise ValueError('Original Action changed: '+name)
    assets=json.loads(json.dumps(asset_fingerprints()));before=contract['original_assets'];materials=fingerprint_materials()
    for name,value in before['meshes'].items():
        if assets['meshes'][name]!=value:raise ValueError('Original mesh changed: '+name)
    for key in ('bones','rig_transform','packed_images'):
        if assets[key]!=before[key]:raise ValueError('Original rig/pixels changed: '+key)
    if any(materials[name]!=value for name,value in contract['original_materials'].items()):raise ValueError('Original material changed')
    rig=bpy.data.objects['HumanoidRig'];hill=bpy.data.objects[contract['hill_object']];scene=bpy.context.scene
    if len(hill.data.vertices)!=68 or len(hill.data.polygons)!=132 or any(len(p.vertices)!=3 for p in hill.data.polygons):raise ValueError('Review changed actual prop topology')
    faces=[(*p.vertices,p.material_index)for p in hill.data.polygons];colors=[]
    for material in hill.data.materials:
        if not material.use_nodes:raise ValueError('Expected saved hill Principled palette')
        color=material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        colors.append(tuple(round(float(v)*255)for v in color))
    samples=[]
    for t in range(61):
        scene.frame_set(t);hill.hide_viewport=False;bpy.context.view_layer.update();evaluated=hill.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
        samples.append([tuple(evaluated.matrix_world@v.co)for v in mesh.vertices]);evaluated.to_mesh_clear()
    body,body_report=export_action(load_profile(profile_path),rig,bpy.data.actions[contract['body_action']],loop=False)
    actor_path=output/'animations/ENTRY_HILL.bin';actor_path.parent.mkdir();actor_path.write_bytes(body)
    if base.sha(actor_path)!=contract['body_native_sha256']:raise ValueError('Saved body differs from qualified native motion')
    coordinate=base.native_prop(output,vertices=lambda t:samples[t],faces=faces,colors=colors,clear_mode=0xD9FDF9FF)
    if coordinate['sha256']!=contract['coordinate_prop_sha256']:raise ValueError('Actual saved-source prop differs from reviewed coordinate export; preserve this candidate for explicit review')
    immutable,report=double_winding(*build((output/'hill-native-feasibility.bin').read_bytes(),body,coordinate))
    (output/'entry_hill.bin').write_bytes(immutable)
    if base.sha(output/'entry_hill.bin')!=contract['immutable_prop_sha256']:raise ValueError('Saved source produced a different immutable prop')
    if actor_path.resolve()==(output/'entry_hill.bin').resolve()or actor_path.read_bytes()!=body or len(body)!=10304 or (output/'entry_hill.bin').read_bytes()!=immutable or len(immutable)!=251216:raise ValueError('Final actor/prop files collided, changed or have incorrect byte counts')
    (output/'entry-hill-report.json').write_text(json.dumps(report,indent=2)+'\n')
    result=dict(schema='skellington-secondary-saved-source-export-v1',pass_all=True,source_sha256=base.sha(source),original_source_sha256=base.sha(a.original_source),**actual_profile,
        all_original_actions_exact=len(contract['original_action_fingerprints']),original_assets_materials_exact=True,actual_saved_mesh_faces=132,submitted_oriented_triangles=264,
        actual_saved_prop_samples=61*68,actual_source_palette=colors,no_procedural_pose_or_prop_recipe_used=True,body=body_report,body_sha256=base.sha(actor_path),prop_sha256=report['sha256'],
        actor_file=dict(path='animations/ENTRY_HILL.bin',bytes=actor_path.stat().st_size,sha256=base.sha(actor_path)),
        prop_file=dict(path='entry_hill.bin',bytes=len(immutable),sha256=base.sha(output/'entry_hill.bin')),final_actor_and_prop_files_separately_verified=True,installed=False)
    (output/'source-export.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract',type=Path,required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--original-source',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
