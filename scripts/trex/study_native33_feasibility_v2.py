"""Measure an explicit33-frame T. rex approximation without saving source.

Four named role merges: terminal fingers34->32/35->33 and two fixed rotary
mounts->own chest9. Both spin roles/all five guns remain.31 weighted runtime
roles plus two own hip duplicates use33 frames; pelvis is the weighted root.
No stock Giga helper/callback/item/hidden compatibility is inferred.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import jointanim as JA
import model_files as MF
from scripts.trex.rig_armed_source import mesh_fingerprint

SOURCE = 'd429d315448d857fe2623502422f8494e4f9a3ac133efe73729e049724e14863'
MERGES = {'Bone_34': 'Bone_32', 'Bone_35': 'Bone_33',
          'TrexRotaryL_Mount': 'Bone_9', 'TrexRotaryR_Mount': 'Bone_9'}
HIPS = {'TrexNativeHipL': 'Bone_6', 'TrexNativeHipR': 'Bone_7'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-study', type=Path, required=True)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-explicit4merge-33frame-full-skin-source-feasibility-v2',
                  diagnosis_completed=False, within_native2_bound=False,
                  source_saved=False, native_exported=False, installed=False,
                  native_Giga_compatibility=False, pose_rows=[])

    def save():
        (output / 'native33-feasibility.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    rig = None
    try:
        source = json.loads((a.source_study / 'source-rig.json').read_text())
        need(source['pass_all'] and sha(source['candidate']) == source['candidate_sha256'] == SOURCE and
             source['total_visible_faces'] == 2526 and len(source['actual_five_muzzles']) == 5 and
             source['retained_weighted_owner_count'] == 31 and source['exact_original_blended_skin_preserved'],
             'Actual selected source43/2526/all five guns/full blended skin required')
        original_files = source['original_files']
        need(all(sha(n) == h for n, h in original_files.items()), 'Original supplied Mech Alpha files changed')
        donor = json.loads((a.donor_dir / 'manifest.json').read_text())
        f = donor['fighter_files']
        native = MF.load(a.donor_dir / f['main'], a.donor_dir / f['char'],
                         f['main_int_head'], f['main_ext_head'], f['char_int_head'])
        need(donor['source']['name'] == 'GBOWSER' and len(native.details['hi']['joints']) == 28,
             'Actual giant scale guide required; its body/rig is never substituted')
        geo, _ = MF.decode_model(native, native.details['hi']['joints'], native.details['hi']['mobjs'],
                                 [(j.index, j.dl) for j in native.details['hi']['joints']])
        carrier_points = np.asarray([(native.details['hi']['joints'][owner].world @ [*point, 1])[:3]
                                    for tri in geo.tris for owner, point, normal, st, rgba in tri.corners])
        bpy.ops.wm.open_mainfile(filepath=source['candidate'], load_ui=False)
        rig = bpy.data.objects['TrexAuthoringRig43']
        need(len(rig.data.bones) == 43 and not rig.animation_data, 'Exact source43 reference without invented historical Actions required')
        actors = sorted((o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render), key=lambda o: o.name)
        need(sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in actors) == 2526 and
             any(o.name == 'TrexRetainedSourceBody1614' for o in actors), 'Complete visible original body and all912 rotary faces required')
        result['actual_actor_mesh_inventory'] = {o.name: dict(vertices=len(o.data.vertices), polygons=len(o.data.polygons), triangles=sum(len(p.vertices)-2 for p in o.data.polygons)) for o in actors}
        fingerprints = {o.name: mesh_fingerprint(o) for o in actors}
        reference_pose = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        original_modes = {b.name: b.rotation_mode for b in rig.pose.bones}
        rest = {b.name: np.asarray(b.matrix_local) for b in rig.data.bones}
        inverse = {n: np.linalg.inv(m) for n, m in rest.items()}
        rows, positive, objects = [], set(), {}
        for obj in actors:
            objects[obj.name] = obj
            for vertex in obj.data.vertices:
                weights = [(obj.vertex_groups[g.group].name, float(g.weight)) for g in vertex.groups if g.weight > 1e-6]
                need(bool(weights) and all(n in rest for n, w in weights), 'Actual selected visible vertex lacks its source43 ownership')
                total = sum(w for n, w in weights)
                need(abs(total - 1) < .00001, 'Original full blended weight sum changed')
                weights = [(n, w / total) for n, w in weights]
                merged = Counter()
                for name, weight in weights:
                    merged[MERGES.get(name, name)] += weight
                rigid = max(merged, key=lambda n: (merged[n], n))
                unmerged_rigid = max(weights, key=lambda item: (item[1], item[0]))[0]
                point = tuple(obj.matrix_world @ vertex.co)
                rows.append(dict(object=obj.name, vertex=vertex.index, original_weights=weights,
                                 merged_weights=dict(merged), proposed_rigid_owner=rigid,
                                 original_dominant_owner=unmerged_rigid,
                                 original_world_point=point))
                positive.update(n for n, w in weights)
        need(len(positive) == 35 and set(MERGES) <= positive and
             {'TrexRotaryL_Spin', 'TrexRotaryR_Spin'} <= positive, 'Actual31 body+4 mount/spin weighted-role budget changed')
        retained = positive - set(MERGES)
        need(len(retained) == 31 and {r['proposed_rigid_owner'] for r in rows} == retained,
             'All31 remaining roles need real positive/dominant vertices; no hidden owner loss')
        by_vertex = {(r['object'], r['vertex']): r for r in rows}
        merge_regions = {}
        for original_role, target in MERGES.items():
            affected = [i for i, r in enumerate(rows) if any(n == original_role for n, weight in r['original_weights'])]
            faces = sum(any(any(n == original_role for n, weight in by_vertex[(obj.name, v)]['original_weights'])
                            for v in polygon.vertices) for obj in actors for polygon in obj.data.polygons)
            merge_regions[original_role] = dict(target=target, actual_positive_vertices=len(affected),
                                               actual_touched_source_faces=faces, full_vertex_ledger_indices=affected)
        parent = {}
        for name in retained:
            bone = rig.data.bones[name].parent
            while bone is not None and bone.name not in retained:
                bone = bone.parent
            parent[name] = bone.name if bone else None
        need([name for name, p in parent.items() if p is None] == ['Bone_4'], 'Own weighted pelvis must be the explicit single root')
        for hip, child in HIPS.items():
            parent[hip] = parent[child]
            parent[child] = hip
        order, children = [], {}
        priority = {name: index for index, name in enumerate(rig.data.bones.keys())}
        priority.update({n: priority[c] - .5 for n, c in HIPS.items()})
        for name, p_name in parent.items():
            children.setdefault(p_name, []).append(name)

        def walk(name):
            order.append(name)
            for child in sorted(children.get(name, []), key=priority.get):
                walk(child)

        walk('Bone_4')
        need(len(order) == len(set(order)) == 33, 'Exactly33 own runtime body roles required')
        native_index = {n: i for i, n in enumerate(order)}
        bind = np.asarray([r['original_world_point'] for r in rows])
        scale = float(np.ptp(carrier_points[:, 1]) / np.ptp(bind[:, 2]))
        need(scale > 0, 'Actual own giant scale guide is degenerate')
        conversion = np.array([[scale, 0, 0, 0], [0, 0, scale, -scale * float(bind[:, 2].min())],
                               [0, -scale, 0, 0], [0, 0, 0, 1]])
        frames = {}
        for name in order:
            actual = rest[HIPS.get(name, name)]
            world = np.eye(4)
            world[:3, :3] = conversion[:3, :3] / scale @ actual[:3, :3]
            world[:3, 3] = (conversion @ [*actual[:3, 3], 1])[:3]
            frames[name] = world
        for guide, thigh, knee, ankle in (('TrexNativeHipL', 'Bone_6', 'Bone_10', 'Bone_14'),
                                         ('TrexNativeHipR', 'Bone_7', 'Bone_11', 'Bone_15')):
            for target, end in ((guide, knee), (thigh, knee), (knee, ankle)):
                old = frames[target]
                axis = frames[end][:3, 3] - old[:3, 3]
                axis /= np.linalg.norm(axis)
                y = old[:3, 1] - axis * np.dot(axis, old[:3, 1])
                if np.linalg.norm(y) < 1e-6:
                    y = old[:3, 2] - axis * np.dot(axis, old[:3, 2])
                y /= np.linalg.norm(y)
                old[:3, :3] = np.stack((axis, y, np.cross(axis, y)), axis=1)
        frame_rows = []
        for name in order:
            p_name = parent[name]
            local = frames[name] if p_name is None else np.linalg.inv(frames[p_name]) @ frames[name]
            values = JA.decompose(local)
            need(np.max(np.abs(JA.matrix(values) - local)) < .00002, 'Own33 frame plan requires unsupported shear')
            frame_rows.append(dict(index=native_index[name], name=name,
                engine_id=native_index[name] + 4, parent=None if p_name is None else native_index[p_name],
                bind_world_native=frames[name].tolist(), bind_local_values=values))

        def cloud():
            graph = bpy.context.evaluated_depsgraph_get()
            evaluated = {}
            for name, obj in objects.items():
                actor = obj.evaluated_get(graph)
                mesh = actor.to_mesh()
                try:
                    evaluated[name] = np.asarray([tuple(actor.matrix_world @ v.co) for v in mesh.vertices])
                finally:
                    actor.to_mesh_clear()
            return np.asarray([evaluated[r['object']][r['vertex']] for r in rows])

        initial = cloud()
        need(float(np.linalg.norm(initial - bind, axis=1).max()) < .000002, 'Actual saved source rest skin changed')
        probes = [('rest', None, None, 0.)]
        angles = {'Bone_4': 8, 'Bone_9': 12, 'Bone_6': 15, 'Bone_7': 15,
                  'Bone_10': 20, 'Bone_11': 20, 'Bone_14': 10, 'Bone_15': 10,
                  'Bone_20': 12, 'Bone_25': 12, 'Bone_31': 20,
                  'Bone_8': 12, 'Bone_12': 12, 'Bone_16': 12, 'Bone_24': 12, 'Bone_30': 12,
                  'Bone_17': 15, 'Bone_26': 15, 'Bone_21': 15, 'Bone_28': 15,
                  'Bone_34': 20, 'Bone_35': 20}
        for name, degrees in angles.items():
            for axis in range(3):
                for sign in (-1, 1):
                    probes.append((name + ':' + 'XYZ'[axis] + ':' + str(sign * degrees), name, axis, math.radians(sign * degrees)))
        for side in 'LR':
            name = 'TrexRotary' + side + '_Spin'
            for degrees in (90, 180, 360):
                probes.append((name + ':spin:' + str(degrees), name, 1, math.radians(degrees)))
        maximum_analytic = maximum_rigid = maximum_original_rigid = maximum_merge_delta = 0.
        for label, changed, axis, angle in probes:
            for bone in rig.pose.bones:
                bone.matrix_basis = reference_pose[bone.name]
            if changed is not None:
                rotation = [0., 0., 0.]
                rotation[axis] = angle
                rig.pose.bones[changed].matrix_basis = reference_pose[changed] @ Euler(rotation, 'XYZ').to_matrix().to_4x4()
            bpy.context.view_layer.update()
            reference = cloud()
            deform = {n: np.asarray(rig.pose.bones[n].matrix) @ inverse[n] for n in positive}
            analytic, rigid, original_rigid = [], [], []
            for row in rows:
                point = [*row['original_world_point'], 1]
                analytic.append(sum((weight * (deform[name] @ point)[:3] for name, weight in row['original_weights']), np.zeros(3)))
                rigid.append((deform[row['proposed_rigid_owner']] @ point)[:3])
                original_rigid.append((deform[row['original_dominant_owner']] @ point)[:3])
            analytic_error = np.linalg.norm(reference - analytic, axis=1) * scale
            rigid_error = np.linalg.norm(reference - rigid, axis=1) * scale
            original_rigid_error = np.linalg.norm(reference - original_rigid, axis=1) * scale
            merge_delta = np.linalg.norm(np.asarray(rigid) - original_rigid, axis=1) * scale
            amax, rmax = float(analytic_error.max()), float(rigid_error.max())
            need(amax <= .02, 'Actual source modifier/analytic blended reference differs; do not mislabel it rigid approximation error')
            worst = int(rigid_error.argmax())
            maximum_analytic, maximum_rigid = max(maximum_analytic, amax), max(maximum_rigid, rmax)
            maximum_original_rigid = max(maximum_original_rigid, float(original_rigid_error.max()))
            maximum_merge_delta = max(maximum_merge_delta, float(merge_delta.max()))
            result['pose_rows'].append(dict(probe=label, changed_source_bone=changed, source_local_axis=axis,
                radians=angle, actual_complete_vertex_count=len(rows), source_blended_reference_error_native=amax,
                rigid_source_owner_maximum_error_native=rmax, vertices_over2=int(np.count_nonzero(rigid_error > 2)),
                original35_role_dominant_skin_error_native=float(original_rigid_error.max()),
                additional_four_merge_vertex_displacement_native=float(merge_delta.max()),
                worst_vertex=dict(object=rows[worst]['object'], vertex=rows[worst]['vertex'],
                                  original_weights=rows[worst]['original_weights'], proposed_owner=rows[worst]['proposed_rigid_owner'])))
            save()
        for bone in rig.pose.bones:
            bone.rotation_mode = original_modes[bone.name]
            bone.matrix_basis = reference_pose[bone.name]
        bpy.context.view_layer.update()
        repeat = float(np.linalg.norm(cloud() - initial, axis=1).max())
        need(repeat < .000002 and all(mesh_fingerprint(objects[n]) == h for n, h in fingerprints.items()) and
             sha(source['candidate']) == SOURCE and all(sha(n) == h for n, h in original_files.items()),
             'Read-only feasibility changed source43/geometry/UV/material/original bytes or depended on scrub order')
        ledger = output / 'original35-and-proposed31-owner-ledger.json'
        ledger.write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
        result.update(diagnosis_completed=True, within_native2_bound=maximum_rigid <= 2,
            source43_sha256=SOURCE, source_proof_sha256=sha(a.source_study / 'source-rig.json'),
            actual_original_weighted_body_roles=31, actual_weighted_rotary_mount_spin_roles=4,
            actual_original_total_weighted_roles=35, explicit_merges=MERGES,
            actual_four_merge_source_regions=merge_regions,
            proposed_positive_rigid_roles=31, additional_own_hip_duplicates=2, proposed_total_body_frames=33,
            mathematical_budget_without_merges=37, budget_with_all3_stock_helpers=40,
            independent_both_shoulder_spin_roles_retained=True, actual_five_muzzles=source['actual_five_muzzles'],
            complete2526_faces_and_original_mesh_UV_normals_material_fingerprints=fingerprints,
            original35_owner_and_weight_maps_preserved=str(ledger), owner_ledger_sha256=sha(ledger),
            authoring_to_runtime=conversion.tolist(), native_units_per_source_unit=scale,
            scale_reference='Only actual original native giant body height; no borrowed limb or pelvis target',
            proposed_own33_bind_frames=frame_rows, source_pose_probes=len(probes),
            maximum_analytic_blended_reference_error_native=maximum_analytic,
            maximum_rigid_source_approximation_error_native=maximum_rigid, returned_rest_error_source=repeat,
            maximum_original35_role_dominant_skin_error_native=maximum_original_rigid,
            maximum_additional_four_merge_displacement_native=maximum_merge_delta,
            source_assumptions=['Weighted own pelvis is root; no additional unweighted carrier root',
                'Two terminal fingers become rigid with their own parent hand',
                'Both rotary receiver/bracket mounts stay fixed to own chest; independent barrel spin remains',
                'No source mount-aim Action exists or is silently claimed; source43 keeps those authoring roles',
                'These are finite isolated source pose probes, not authored locomotion or a qualified native animation bank'],
            separate_required_gates=['Own full33 source-derived fit/export and actual quantized/cache/packed/native fractional surfaces',
                'Independent own item/hidden/callback/IK contract; no stock Giga helpers fit this33 proposal',
                'Source-derived motion, all five weapon surfaces/projectiles, native heap/file/material limits and full views',
                'Manual gameplay/GPU acceptance'], helper_sha256=sha(__file__))
        save()
        print(json.dumps(dict(diagnosis_completed=True, poses=len(probes), proposed_body_frames=33,
            maximum_rigid_error_native=maximum_rigid, within_native2_bound=maximum_rigid <= 2,
            native_Giga_compatibility=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
