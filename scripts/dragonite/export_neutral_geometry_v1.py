"""Read accepted Blender source785/1554/native32 into a neutral export payload.

No scene save, animation authoring or material/model emission occurs here.
The selected original27/512 reference and reviewed256 candidate stay intact.
"""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.preview_runtime_texture256 import geometry
from scripts.dragonite.motion_support import actions_record


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fit', type=Path, required=True)
    p.add_argument('--tiles', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:]); a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-neutral785-1554-native32-source-export-v1', pass_source_export=False,
        scene_written=False, installed=False, model_or_animation_adopted=False)
    try:
        fit, plan, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve())
        bpy.ops.wm.open_mainfile(filepath=str(Path(fit['candidate']).resolve()), load_ui=False)
        original, source_rig = bpy.data.objects['DragoniteOriginalWiiU'], bpy.data.objects['DragoniteSourceRig27']
        actor, rig = bpy.data.objects['DragoniteNativeFit256_CANDIDATE'], bpy.data.objects['DragoniteNativeRig32']
        reference, actions = geometry(original, source_rig), actions_record(bpy)
        image_raw = {im.name: hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
        D.need(len(reference['vertices']) == 785 and len(reference['faces']) == 1554 and len(reference['bones']) == 27 and
            len(rig.data.bones) == 32 and len(set(fit['vertex_runtime_owners'])) == 24,
            'All selected source geometry/references and24 distinct native owners required')
        D.need([tuple(v.co) for v in actor.data.vertices] == reference['vertices'] and
            [tuple(p.vertices) for p in actor.data.polygons] == reference['faces'] and
            [tuple(u.uv) for u in actor.data.uv_layers['OriginalDiffuseUV'].data] == reference['UV'] and
            [tuple(n.vector) for n in actor.data.corner_normals] == reference['normals'],
            'Fitted source geometry/normals/UV differs from preserved source reference')
        conversion = np.asarray(fit['authoring_to_runtime']); scale = fit['uniform_native_units_per_source_unit']
        object_world = np.asarray(actor.matrix_world); normal_world = np.linalg.inv(object_world[:3, :3]).T
        positions = [(conversion @ object_world @ np.r_[np.asarray(v.co), 1.])[:3].tolist() for v in actor.data.vertices]
        faces = []
        for polygon, planned in zip(actor.data.polygons, plan['faces']):
            D.need(list(polygon.vertices) == planned['vertices'] and len(polygon.vertices) == 3,
                'Original Blender/DAE face order differs from actual texture pass plan')
            normals, uvs, owners = [], [], []
            for loop in polygon.loop_indices:
                uv = np.asarray(actor.data.uv_layers['OriginalDiffuseUV'].data[loop].uv)
                v = actor.data.loops[loop].vertex_index
                owner = fit['vertex_runtime_owners'][v]
                weighted = [(actor.vertex_groups[g.group].name, g.weight) for g in actor.data.vertices[v].groups if g.weight > 1e-6]
                D.need(weighted == [(f'joint_{owner:02d}', 1.)], 'Actual source rigid owner/weight changed')
                normal = conversion[:3, :3] / scale @ normal_world @ np.asarray(actor.data.corner_normals[loop].vector)
                normal /= np.linalg.norm(normal)
                uvs.append(uv.tolist()); normals.append(normal.tolist()); owners.append(owner)
            D.need(np.array_equal(np.asarray(uvs, np.float32), np.asarray(planned['source_uv'], np.float32)),
                'Actual selected source UV no longer matches the preserved whole-triangle tile plan')
            faces.append(dict(face=planned['face'], vertices=list(polygon.vertices), source_UV=uvs,
                native_normals=normals, owners=owners, native_ST_texels=planned['quantized_native_period_normalized_ST_texels'],
                tile_passes=planned['tile_passes']))
        payload = dict(schema='dragonite-neutral-source785-native32-geometry-v1', source_fit_sha256=D.FIT,
            source_candidate_sha256=D.SOURCE, tile_plan_sha256=D.TILES, source_positions_native=positions, faces=faces,
            joints=fit['joints'], native_joint_attributes=fit['native_joint_attributes'],
            native_order_old_or_temporary=fit['native_order_old_or_temporary'], source_owner_to_runtime=fit['source_owner_to_runtime'],
            vertices785_reference=reference, original_reference_actions=actions, packed_image_RAW_sha256=image_raw,
            actor_Size=D.SIZE, geometry_values_are_native_before_actor_Size=True,
            native_global_ST_bias_texels=plan['native_global_ST_bias_texels'])
        D.write(a.output / 'source-geometry.json', payload)
        D.need(geometry(original, source_rig) == reference and actions_record(bpy) == actions and
            all(hashlib.sha256(bpy.data.images[n].packed_file.data).hexdigest() == h for n, h in image_raw.items()) and
            all(D.sha(path) == h for path, h in inputs.items()), 'Read-only source export changed original source/reference inputs')
        result.update(pass_source_export=True, source_geometry_sha256=D.sha(a.output / 'source-geometry.json'),
            actual_input_RAW_sha256=inputs, source_vertices=785, source_faces=1554, source_references=27,
            native_descriptors=32, distinct_source_owners=24, helper_sha256=D.sha(__file__))
        D.write(a.output / 'source-export.json', result)
    except BaseException:
        result['exception'] = traceback.format_exc(); (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(a.output / 'source-export.json', result); raise


if __name__ == '__main__':
    main()
