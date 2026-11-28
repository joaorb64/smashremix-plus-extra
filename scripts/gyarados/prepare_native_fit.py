"""Separate own33 giant neutral fit/payload, preserving the selected62/40 source.

The giant ratio uses actual recovered source height and the actual Giga model
height. Its native default Size is recorded separately and is never baked into
vertices. This is a neutral source/geometry study; materials/cache/File, posed
rigid-skin error and actual constructor/callback contracts remain separate.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
RECOVERY_SHA = '8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
SOURCE_SHA = '92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
PLAN_SHA = 'c2a1c068335d9161fe48ea4f6965d32edae09b73a3e7720c6434801ec224459c'
REVIEW_SHA = '9eb172e68846f34525fa9c17465369008d48b15d2875da8614afb93bd9a7dd93'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(value, message):
    if not value:
        raise ValueError(message)


def proper_basis(matrix):
    """Remove only bind-frame scale; retain measured proper source orientation."""
    u, singular, vt = np.linalg.svd(matrix)
    need(min(singular) > 1e-8, 'Degenerate actual source bind frame')
    rotation = u @ vt
    need(np.linalg.det(rotation) > .999999, 'Mirrored source frame needs an explicit source-specific policy')
    return rotation, singular.tolist()


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recovery', type=Path, required=True)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--geometry', choices=('full5598', 'local-lod'), required=True)
    parser.add_argument('--lod-dir', type=Path)
    parser.add_argument('--lod-proof-sha256')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='gyarados-own33-neutral-giant-fit-source-payload-v1', pass_neutral_study=False,
        native_cache_or_File_pass=False, native_materials_adopted=False, functional_fighter=False,
        inherited_Giga_motion_or_callback_compatible=False, installed=False)

    def save():
        (output / 'native-fit-study.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        import bpy
        from mathutils import Matrix, Vector
        import model_files as MF
        import gbi_writer as GW
        from scripts.gyarados.recover_source_rig import mesh_record, bone_record
        from scripts.giants.render_supplied_source import render_views
        recovery = read(args.recovery / 'source-recovery.json')
        plan = read(args.plan)
        need(sha(args.recovery / 'source-recovery.json') == RECOVERY_SHA and recovery['pass_all'] and
             sha(recovery['candidate']) == SOURCE_SHA and sha(args.plan) == PLAN_SHA and
             sha(args.recovery / 'reference-rigid-views-v1/root-full-source-visual-review-v1.json') == REVIEW_SHA,
             'Actual selected source62/40/5598/recovered33 and full original/rigid source review required')
        need(plan['source_unit'] == dict(name='inch', meter='0.0254') and
             plan['native_maximum_total_joints'] == 37 and plan['proposed_body_joints'] == 33,
             'Actual source-unit/native37-minus4 roots contract changed')
        selected = Path(recovery['candidate'])
        actor_name = 'Gyarados_Rigid33Study'
        lod = None
        if args.geometry == 'local-lod':
            need(args.lod_dir is not None and args.lod_proof_sha256 is not None, 'Actual separately measured localLOD receipt required')
            path = args.lod_dir / 'local-cache-lod.json'
            lod = read(path)
            need(sha(path) == args.lod_proof_sha256 and lod['pass_all'] and lod['source_study_only'] and
                 lod['source_recovery_sha256'] == RECOVERY_SHA and lod['original_source_sha256'] == SOURCE_SHA and
                 lod['full_original62_40_5598_UVs_weights_pixels_untouched'] and
                 sha(lod['candidate']) == lod['candidate_sha256'], 'Exact saved local candidate/reference required; no adoption inferred')
            selected, actor_name = Path(lod['candidate']), lod['derived_rigid_mesh']
        else:
            need(args.lod_dir is None and args.lod_proof_sha256 is None, 'Full5598 branch cannot silently select a reduced source')
        before_files = {str(p): sha(p) for p in (selected, args.plan, args.recovery / 'source-recovery.json')}
        manifest = read(args.donor_dir / 'manifest.json')
        files = manifest['fighter_files']
        for name in ('manifest.json', files['main'], files['char']):
            path = args.donor_dir / name
            before_files[str(path)] = sha(path)
        native = MF.load(args.donor_dir / files['main'], args.donor_dir / files['char'],
            files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        need(manifest['source']['name'] == 'GBOWSER' and MF.f32(native.main, native.attr) == 2.5,
             'Actual Giga geometric/default-Size guide required; no native ABI adoption follows')
        guide = native.details['hi']
        decoded, _ = MF.decode_model(native, guide['joints'], guide['mobjs'], [(j.index, j.dl) for j in guide['joints']])
        guide_points = np.asarray([(guide['joints'][owner].world @ [*point, 1])[:3]
            for tri in decoded.tris for owner, point, normal, st, rgba in tri.corners])
        native_height = float(np.ptp(guide_points[:, 1]))
        need(native_height > 1, 'Native unscaled model height is degenerate')
        bpy.ops.wm.open_mainfile(filepath=str(selected), load_ui=False)
        source, source_rig = bpy.data.objects['GyaradosM'], bpy.data.objects['Armature']
        actor, rig = bpy.data.objects[actor_name], bpy.data.objects['Gyarados_Runtime33Study']
        original_mesh, original_bones = mesh_record(source), bone_record(source_rig)
        actor_before, rig_before = mesh_record(actor), bone_record(rig)
        actor_material_names = [m.name for m in actor.data.materials]
        need(len(source_rig.data.bones) == 62 and len(source.data.vertices) == 2940 and
             len(source.data.polygons) == 5598 and len(rig.data.bones) == 33 and not bpy.data.actions,
             'Full original62/40/5598 and separate33, with no supplied motions, must remain')
        need(len({name for weights in original_mesh['weights'] for name, value in weights if value > 1e-6}) == 40,
             'Actual40 positive source skin roles changed')
        need(max(abs(b.matrix_basis[r][k] - int(r == k)) for b in rig.pose.bones for r in range(4) for k in range(4)) <= 2e-5,
             'Actual saved neutral runtime33 basis must be identity; do not reset an unreviewed pose')
        packed = {**recovery['packed_original_PNGs'], **recovery['packed_shiny_PNGs']}
        need(all(bpy.data.images[name].packed_file and hashlib.sha256(bytes(bpy.data.images[name].packed_file.data)).hexdigest() == h
                 for name, h in packed.items()), 'Original normal/shiny source pixels changed')
        source_points = np.asarray([list(source.matrix_world @ v.co) for v in source.data.vertices])
        points = np.asarray([list(actor.matrix_world @ v.co) for v in actor.data.vertices])
        height = float(np.ptp(source_points[:, 2]))
        need(height > 1e-6, 'Recovered source height degenerate')
        scale = native_height / height
        bottom = float(source_points[:, 2].min())
        # Source coordinates have ALREADY been imported using their inch unit.
        # Fit in measured Blender world units; .0254 and default Size2.5 are
        # not multiplied a second time. Game/model axes are X,Y-up,Z-front.
        conversion = np.asarray([[scale, 0, 0, 0], [0, 0, scale, -bottom * scale],
                                 [0, -scale, 0, 0], [0, 0, 0, 1]], float)
        display_conversion = np.diag([scale, scale, scale, 1.])
        display_conversion[2, 3] = -bottom * scale
        rows = plan['proposed_joints']
        need([r['index'] for r in rows] == list(range(33)) and all(r['parent'] is None or r['parent'] < r['index'] for r in rows),
             'Actual source33 topological order changed')
        worlds, joints = [], []
        for row in rows:
            bone = rig.data.bones['joint_' + str(row['index']).zfill(2)]
            source_world = np.asarray(rig.matrix_world @ bone.matrix_local)
            bind = np.eye(4)
            bind[:3, :3], singular = proper_basis(conversion[:3, :3] @ source_world[:3, :3])
            bind[:3, 3] = (conversion @ source_world[:, 3])[:3]
            worlds.append(bind)
            local = bind if row['parent'] is None else np.linalg.inv(worlds[row['parent']]) @ bind
            joints.append(dict(row, bind_world_native=bind.tolist(), bind_local_native=local.tolist(),
                original_selected_source_frame_world=source_world.tolist(), removed_frame_singular_values=singular,
                default_Size_baked_into_bind_or_vertices=False))
        names = {g.index: g.name for g in actor.vertex_groups}
        owners = []
        for vertex in actor.data.vertices:
            weights = [(names[g.group], g.weight) for g in vertex.groups if g.weight > 1e-6]
            need(len(weights) == 1 and weights[0][0].startswith('joint_') and abs(weights[0][1] - 1) <= 1e-6,
                 'Runtime candidate must retain its measured one-owner skin, not silently select an influence')
            owners.append(int(weights[0][0][6:]))
        native_points = (conversion[:3, :3] @ points.T).T + conversion[:3, 3]
        need(min(owners) >= 0 and max(owners) < 33, 'Owner escaped body33')
        rest_error, packed_error, packed_positions = 0., 0., []
        for point, owner in zip(native_points, owners):
            local = np.linalg.inv(worlds[owner]) @ [*point, 1.]
            rest_error = max(rest_error, float(np.linalg.norm((worlds[owner] @ local)[:3] - point)))
            need(np.abs(local[:3]).max() < 32767.5, 'Actual own native local position exceeds signed16; no saturation')
            encoded = GW.vertex(local[:3], np.asarray((0., 1., 0.)), np.zeros(2))
            decoded = __import__('struct').unpack_from('>3h', encoded)
            packed_positions.append(list(decoded))
            packed_error = max(packed_error, float(np.linalg.norm((worlds[owner] @ [*decoded, 1.])[:3] - point)))
        need(rest_error <= 2e-5, 'Own native33 bind reconstruction exceeds unchanged guard')
        need(packed_error <= 2., 'Actual native signed16 neutral vertices exceed unchanged2-unit source bound')
        # One record per original/derived mesh corner; native tile passes must
        # later be recomputed from THIS exact UV/geometry set, never old5598
        # per-face IDs applied blindly to a changed localLOD topology.
        uv = actor.data.uv_layers.active
        need(uv is not None, 'Actual runtime candidate UV layer required')
        corner_positions, normals, original_uv, corner_owner, triangles = [], [], [], [], []
        normal_conversion = np.linalg.inv(conversion[:3, :3] @ np.asarray(actor.matrix_world)[:3, :3]).T
        for face in actor.data.polygons:
            need(len(face.vertices) == 3, 'Actual candidate must retain its measured triangulation')
            indices = []
            for li in face.loop_indices:
                loop = actor.data.loops[li]
                indices.append(len(corner_positions))
                corner_positions.append(native_points[loop.vertex_index].tolist())
                normal = normal_conversion @ np.asarray(actor.data.corner_normals[li].vector)
                normal /= np.linalg.norm(normal)
                normals.append(normal.tolist())
                original_uv.append(list(uv.data[li].uv))
                corner_owner.append(owners[loop.vertex_index])
            triangles.append([actor.data.materials[face.material_index].name, indices])
        if args.geometry == 'full5598':
            need(len(triangles) == 5598 and Counter(owners) == Counter({int(k): v for k, v in recovery['actual_runtime_owner_histogram'].items()}),
                 'Complete measured original5598/dominant owner assignment changed')
        # Make a separate display copy in Blender Z-up with the exact same
        # uniform ratio as game Y-up. The reference objects/skin remain exact.
        fit_rig = rig.copy()
        fit_rig.data = rig.data.copy()
        fit_rig.name = 'Gyarados_GiantFitRig33Study'
        bpy.context.scene.collection.objects.link(fit_rig)
        fit_rig.matrix_world = Matrix(display_conversion) @ rig.matrix_world
        fit_actor = actor.copy()
        fit_actor.data = actor.data.copy()
        fit_actor.name = 'Gyarados_GiantFit33Study'
        bpy.context.scene.collection.objects.link(fit_actor)
        fit_actor.parent = fit_rig
        fit_actor.matrix_world = Matrix(display_conversion) @ actor.matrix_world
        for modifier in fit_actor.modifiers:
            if modifier.type == 'ARMATURE':
                need(modifier.object == rig, 'Foreign armature modifier on actual runtime candidate')
                modifier.object = fit_rig
        bpy.context.view_layer.update()
        evaluated = fit_actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated_mesh = evaluated.to_mesh()
        try:
            actual = np.asarray([list(evaluated.matrix_world @ v.co) for v in evaluated_mesh.vertices])
            expected = (display_conversion[:3, :3] @ points.T).T + display_conversion[:3, 3]
            displayed_error = float(np.linalg.norm(actual - expected, axis=1).max())
            need(displayed_error <= 2e-4, 'Actual fitted Blender skin applies the uniform giant ratio incorrectly')
        finally:
            evaluated.to_mesh_clear()
        for obj in bpy.context.scene.objects:
            if obj.type in ('MESH', 'ARMATURE'):
                obj.hide_render = obj not in (fit_actor, fit_rig)
                obj.hide_set(obj not in (fit_actor, fit_rig))
        need(mesh_record(source) == original_mesh and bone_record(source_rig) == original_bones and
             mesh_record(actor) == actor_before and bone_record(rig) == rig_before, 'Giant study changed source/reference/candidate records')
        candidate = output / 'gyarados-giant-native33-study.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        need(mesh_record(bpy.data.objects['GyaradosM']) == original_mesh and bone_record(bpy.data.objects['Armature']) == original_bones,
             'Saved original62/40/reference records changed')
        payload = dict(schema='gyarados-own33-neutral-source-corners-v1', geometry=args.geometry,
            source_recovery_sha256=RECOVERY_SHA, selected_candidate_sha256=sha(selected),
            actual_source_reference62_40_5598_exact=True, native_body_joints=33, total_engine_slots=37,
            joints=joints, pos=corner_positions, nrm=normals, joint=corner_owner,
            original_Blender_UV=original_uv, tris=triangles, default_Size=2.5,
            source_vertex_native_local_s16=packed_positions,
            authoring_world_to_native_model=conversion.tolist(), source_unit_already_applied_by_importer=True,
            default_Size_not_baked=True, native_materials_and_cache_not_emitted=True,
            material_names=actor_material_names, original_material_records=actor_before['material_names'])
        path = output / 'source-geometry.json'
        path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
        views = render_views(output, [bpy.data.objects['Gyarados_GiantFit33Study']])
        need(all(sha(p) == h for p, h in before_files.items()), 'Read-only inputs changed')
        result.update(pass_neutral_study=True, geometry=args.geometry, candidate=str(candidate), candidate_sha256=sha(candidate),
            helper_sha256=sha(__file__), source_geometry_sha256=sha(path), original_reference_sha256=SOURCE_SHA,
            source_recovery_sha256=RECOVERY_SHA, source33_plan_sha256=PLAN_SHA, actual_input_SHA256=before_files,
            source_unit=plan['source_unit'], unit_policy='Recovered Blender world coordinates already imported; no second .0254 factor',
            source_height_world_units=height, actual_Giga_model_height_before_default_Size=native_height,
            native_model_units_per_recovered_world_unit=scale, prospective_default_Size=2.5,
            physical_height_after_native_default_Size=native_height * 2.5, default_Size_applied_in_geometry_zero_times=True,
            original62_40_5598_UVs_weights_pixels_preserved=True, runtime_vertices=len(points), runtime_faces=len(triangles),
            runtime_owner_histogram=dict(Counter(owners)), maximum_neutral_native_bind_error=rest_error,
            maximum_actual_s16_neutral_surface_error_native=packed_error,
            maximum_evaluated_Blender_display_fit_error=displayed_error,
            actual_localLOD_report_sha256=args.lod_proof_sha256, fitted_front_side_and_threequarter_views=views,
            all_source33_roles_retained_including_zero_dominant_frames=True,
            boundaries=['Giga is a geometric height/default-Size guide only; no donor model, motion, helper, IK or callback substitution',
                'Actual source33 hierarchy uses all37 game slots; original62/40/source5598 remain exact hidden references',
                'Neutral rest reconstruction only; actual scaled soft-vs-rigid full motion and original/derived views require review',
                'Recompute every periodic tile/ST pass from this payload; old5598 per-face pass records cannot index reduced topology',
                'Actual emitted cache32/MIN9, full relocatable File cap262140, costumes/LOD/forms, original role constructor/hidden paths pending',
                'Own neutral/movement/attacks, Main attributes/hurtboxes/item attachments, File resources/heap/boot/GPU/manual fighter acceptance pending'])
        save()
        print(json.dumps(dict(pass_neutral_study=True, geometry=args.geometry, faces=len(triangles), body_joints=33,
            units_per_source_world_unit=scale, cache_File_accepted=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
