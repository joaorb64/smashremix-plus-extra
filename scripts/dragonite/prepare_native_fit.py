"""Uninstalled own32 neutral fit of the reviewed Dragonite256 candidate.

Preserve the original27 source rig/512 image/reference. All24 weighted source
owners receive distinct native frames. Only two unweighted carrier clavicles
are removed; neck/antennae/wings/third-tail frames are added. No donor body,
animation, callback, model export or fighter acceptance is produced here.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import jointanim as JA
import jointmap as JM
import legs
import model_files as MF
from scripts.dragonite.preview_runtime_texture256 import geometry
from scripts.giants.render_supplied_source import render_views

SOURCE_SHA = '1e3995915b75b33c5c36f10d5702c80d234e616c39aa83dbf65f98790623d8cb'
PREVIEW_SHA = '48edc1dabd92fdef4cc3f9da20b0d562bba0d20ffbbb71e3d8b777f452bd79da'
REVIEW_SHA = '84f1a2400066ac024b3a94d0f2b9a4027bd86fc1967b6d87cc32c8bcc37940f2'
ORDER = [0, 1, 2, 28, 3, 29, 30, 4, 5, 7, 8, 9, 11, 12, 13, 14,
         31, 32, 15, 16, 33, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]
OWNER = {'RotN': 1, 'BustN': 2, 'NeckN': 28, 'HeadN': 3,
         'LFeelerC1': 29, 'RFeelerC1': 30, 'Jaw': 4,
         'LShoulderJ': 7, 'LArmJ': 8, 'RShoulderJ': 11, 'RArmJ': 12,
         'LFeelerA1': 31, 'RFeelerA1': 32,
         'LLegJ': 18, 'LKneeJ': 19, 'LFootJ': 20, 'LToeN': 21,
         'RLegJ': 23, 'RKneeJ': 24, 'RFootJ': 25, 'RToeN': 26,
         'Tail1': 15, 'Tail2': 16, 'Tail3': 33}
ADDED_PARENTS = {28: 2, 29: 3, 30: 3, 31: 2, 32: 2, 33: 16}
MOVED_PARENTS = {3: 28, 7: 2, 11: 2}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def along_x(world, direction):
    x = direction / np.linalg.norm(direction)
    y = world[:3, 1] - x * np.dot(x, world[:3, 1])
    if np.linalg.norm(y) < 1e-6:
        y = world[:3, 2] - x * np.dot(x, world[:3, 2])
    y /= np.linalg.norm(y)
    result = world.copy()
    result[:3, :3] = np.stack((x, y, np.cross(x, y)), axis=1)
    return result


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--preview-dir', type=Path, required=True)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='dragonite-original27-distinct24-native32-neutral-fit-v1',
                  pass_neutral_fit=False, installed=False, native_fighter=False, runtime_texture_adopted=False)

    def save():
        (output / 'native-fit-study.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    try:
        source = read(a.source_dir / 'source-rig.json')
        preview_path = a.preview_dir / 'runtime-texture-preview.json'
        preview = read(preview_path)
        need(sha(preview_path) == PREVIEW_SHA and sha(a.preview_dir / 'root-neutral-visual-review-v1.json') == REVIEW_SHA and
             preview['pass_neutral_preview'] and not preview['runtime_candidate_adopted'] and
             source['candidate_sha256'] == SOURCE_SHA and sha(source['candidate']) == SOURCE_SHA and
             sha(preview['candidate']) == preview['candidate_sha256'], 'Exact actual source27/reviewed256 candidate required')
        original_files = source['original_files']
        need(all(sha(n) == h for n, h in original_files.items()), 'Original supplied bytes changed')
        manifest = read(a.donor_dir / 'manifest.json')
        files = manifest['fighter_files']
        donor_before = {str(a.donor_dir / n): sha(a.donor_dir / n) for n in ('manifest.json', files['main'], files['char'])}
        native = MF.load(a.donor_dir / files['main'], a.donor_dir / files['char'],
                         files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        old = native.details['hi']['joints']
        need(manifest['source']['name'] == 'GBOWSER' and len(old) == 28 and MF.f32(native.main, native.attr) == 2.5,
             'Actual matched Giga28/Yoshi ABI guide required')
        bpy.ops.wm.open_mainfile(filepath=preview['candidate'], load_ui=False)
        original, source_rig = bpy.data.objects['DragoniteOriginalWiiU'], bpy.data.objects['DragoniteSourceRig27']
        before = geometry(original, source_rig)
        need(len(before['vertices']) == 785 and len(before['faces']) == 1554 and len(before['bones']) == 27,
             'Complete original785/1554/27 source required')
        weighted = {name for entries in before['weights'] for name, weight in entries if weight > 1e-6}
        need(weighted == set(OWNER) and len(set(OWNER.values())) == 24, 'All24 positive source owners must remain distinct')
        packed512 = {im.name: hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images
                     if im.packed_file and list(im.size) == [512, 512]}
        need(preview['original512_packed_image_sha256'] in packed512.values(), 'Original packed512 reference missing')
        native_geometry, _ = MF.decode_model(native, old, native.details['hi']['mobjs'], [(j.index, j.dl) for j in old])
        donor_points = np.array([(old[owner].world @ [*point, 1])[:3]
                                for tri in native_geometry.tris for owner, point, normal, st, rgba in tri.corners])
        body = np.array([tuple(original.matrix_world @ v.co) for v in original.data.vertices])
        source_height = float(np.ptp(body[:, 2]))
        native_height = float(np.ptp(donor_points[:, 1]))
        need(source_height > 1e-6 and native_height > 1, 'Actual source/carrier height guide is degenerate')
        scale = native_height / source_height
        conversion = np.array([[scale, 0, 0, 0], [0, 0, scale, -scale * float(body[:, 2].min())],
                               [0, -scale, 0, 0], [0, 0, 0, 1]], float)
        inverse = np.linalg.inv(conversion)
        runtime = {temporary: index for index, temporary in enumerate(ORDER)}
        source_owner = {temporary: name for name, temporary in OWNER.items()}
        anchors = {temporary: np.asarray(conversion @ [*source_rig.data.bones[name].head_local, 1])[:3]
                   for temporary, name in source_owner.items()}
        anchors[0] = (conversion @ [*source_rig.data.bones['TopN'].head_local, 1])[:3]
        anchors[17], anchors[22] = anchors[18].copy(), anchors[23].copy()
        hand_measurements = {}
        for hand, arm, upper, name in ((9, 8, 7, 'LArmJ'), (13, 12, 11, 'RArmJ')):
            axis = anchors[arm] - anchors[upper]
            axis /= np.linalg.norm(axis)
            ids = [i for i, entries in enumerate(before['weights']) if any(n == name and w > 1e-6 for n, w in entries)]
            points = np.array([(conversion @ [*body[i], 1])[:3] for i in ids])
            projection = points @ axis
            distal = points[projection >= np.quantile(projection, .75)]
            anchors[hand] = distal.mean(axis=0)
            hand_measurements[hand] = dict(source_owner=name, source_vertices=ids,
                distal_quartile_vertex_count=len(distal), own_native_pivot=anchors[hand].tolist(),
                reversible_policy='centroid of distal quarter of own lower-arm/hand vertices along actual source arm axis')
        worlds, parents = {}, {}
        for temporary in ORDER:
            parent = ADDED_PARENTS.get(temporary) if temporary >= 28 else MOVED_PARENTS.get(temporary, old[temporary].parent)
            parents[temporary] = parent
            if temporary in (5, 14, 27):
                local = JA.matrix(JA.rest_values(old[temporary]))
                worlds[temporary] = local if parent is None else worlds[parent] @ local
                continue
            world = np.eye(4)
            if temporary < 28:
                world[:3, :3] = old[temporary].world[:3, :3]
            else:
                source_rotation = np.asarray(source_rig.data.bones[source_owner[temporary]].matrix_local.to_3x3())
                world[:3, :3] = conversion[:3, :3] / scale @ source_rotation
            world[:3, 3] = anchors[temporary]
            worlds[temporary] = world
        for thigh, hip, knee, ankle in ((17, 18, 19, 20), (22, 23, 24, 25)):
            direction = worlds[knee][:3, 3] - worlds[hip][:3, 3]
            worlds[thigh] = along_x(worlds[thigh], direction)
            worlds[hip] = along_x(worlds[hip], direction)
            worlds[knee] = along_x(worlds[knee], worlds[ankle][:3, 3] - worlds[knee][:3, 3])
        rows = []
        for temporary in ORDER:
            parent, world = parents[temporary], worlds[temporary]
            local = world if parent is None else np.linalg.inv(worlds[parent]) @ world
            values = JA.rest_values(old[temporary]) if temporary in (5, 14, 27) else JA.decompose(local)
            need(np.max(np.abs(JA.matrix(values) - local)) <= 2e-5, 'Own frame requires shear or changes protected native helper TRS')
            rows.append(dict(index=runtime[temporary], name=f'joint_{runtime[temporary]:02d}',
                engine_id=runtime[temporary] + 4, parent=None if parent is None else runtime[parent],
                original_carrier_index=temporary if temporary < 28 else None,
                source_anchor=source_owner.get(temporary), bind_world_native=world.tolist(),
                bind_local_values={k: float(v) for k, v in values.items()}))
        added = {t: dict(parent=ADDED_PARENTS[t], head=worlds[t][:3, 3].tolist(), setup=True, animlock=False)
                 for t in ADDED_PARENTS}
        # Make the two explicit arm reparents in a layout-only clone first.
        # The shared remover rightly rejects deleting a parent with children;
        # after these named reparents the two own-unweighted clavicles are
        # leaves. Original donor topology remains the motion-transport input.
        layout = copy.deepcopy(native)
        for index in (7, 11):
            layout.details['hi']['joints'][index].parent = 2
        for joint in layout.details['hi']['joints']:
            joint.depth = 0 if joint.parent is None else layout.details['hi']['joints'][joint.parent].depth + 1
        mapping = JM.make_order(layout, ORDER, added, parents={3: 28})
        attrs = JM.remap_attrs(manifest['joint_attrs'], mapping,
                              new_bits={'setup': {t: True for t in added}, 'animlock': {t: False for t in added}})
        fitted = copy.deepcopy(native)
        fitted.details['hi']['joints'] = []
        for row in rows:
            values, parent = row['bind_local_values'], row['parent']
            depth = 0 if parent is None else fitted.details['hi']['joints'][parent].depth + 1
            fitted.details['hi']['joints'].append(MF.Joint(row['index'], depth, parent, None,
                np.array([values[k] for k in ('tx', 'ty', 'tz')]), np.array([values[k] for k in ('rx', 'ry', 'rz')]),
                np.array([values[k] for k in ('sx', 'sy', 'sz')]), np.array(row['bind_world_native'])))
        main = bytearray(fitted.main)
        # Resolve the real setup_parts field from the shared native attribute ABI.
        import jointattrs as JAT
        setup = fitted.ptr_main(fitted.attr + JAT.A_SETUP)
        need(setup is not None and setup[0] == 'main', 'Actual native setup mask storage required')
        struct.pack_into('>2I', main, setup[1], *attrs['setup'])
        fitted.main = bytes(main)
        slope = legs.expected(fitted)
        need(slope is not None and (slope['l_id'], slope['r_id']) == (runtime[17] + 4, runtime[22] + 4),
             'Actual native slope detector must accept both own +X leg chains')
        attrs['foot'] = dict(l=slope['l_id'], r=slope['r_id'], l_len=slope['l_len'], r_len=slope['r_len'])
        original.hide_render = True
        original.hide_set(True)
        source_rig.hide_render = True
        source_rig.hide_set(True)
        armature = bpy.data.armatures.new('DragoniteOwnNative32Contract')
        rig = bpy.data.objects.new('DragoniteNativeRig32', armature)
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for row in rows:
            world = inverse @ np.asarray(row['bind_world_native'])
            bone = armature.edit_bones.new(row['name'])
            author = Matrix(world.tolist())
            bone.matrix = Matrix.LocRotScale(author.translation, author.to_quaternion(), (1, 1, 1))
            bone.length = source_height * .035
        for row in rows:
            if row['parent'] is not None:
                armature.edit_bones[row['name']].parent = armature.edit_bones[rows[row['parent']]['name']]
        bpy.ops.object.mode_set(mode='OBJECT')
        actor = original.copy()
        actor.data = original.data.copy()
        actor.name = 'DragoniteNativeFit256_CANDIDATE'
        bpy.context.scene.collection.objects.link(actor)
        actor.parent = rig
        actor.matrix_world = original.matrix_world.copy()
        actor.hide_render = False
        actor.hide_set(False)
        for modifier in actor.modifiers:
            if modifier.type == 'ARMATURE':
                modifier.object = rig
        actor.vertex_groups.clear()
        groups = {i: actor.vertex_groups.new(name=f'joint_{i:02d}') for i in range(32)}
        owner_per_vertex = []
        for vertex, entries in enumerate(before['weights']):
            active = [(n, w) for n, w in entries if w > 1e-6]
            need(len(active) == 1 and active[0][1] == 1., 'Source rigid ownership changed')
            owner = runtime[OWNER[active[0][0]]]
            owner_per_vertex.append(owner)
            groups[owner].add([vertex], 1., 'REPLACE')

        def check_surface():
            evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                error = max((evaluated.matrix_world @ v.co - Vector(point)).length for v, point in zip(mesh.vertices, body))
            finally:
                evaluated.to_mesh_clear()
            need(error <= .0002 and [tuple(v.co) for v in actor.data.vertices] == before['vertices'] and
                 [tuple(p.vertices) for p in actor.data.polygons] == before['faces'] and
                 [tuple(u.uv) for u in actor.data.uv_layers['OriginalDiffuseUV'].data] == before['UV'] and
                 [tuple(n.vector) for n in actor.data.corner_normals] == before['normals'],
                 'Own native fit changed selected neutral geometry/normals/UV')
            return error

        bpy.context.view_layer.update()
        error = check_surface()
        need(geometry(original, source_rig) == before, 'Original27 source reference changed')
        candidate = output / 'dragonite-native32-neutral-CANDIDATE.blend'
        bpy.context.preferences.filepaths.save_version = 0
        actor_name, rig_name = actor.name, rig.name
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        actor, rig = bpy.data.objects[actor_name], bpy.data.objects[rig_name]
        original, source_rig = bpy.data.objects['DragoniteOriginalWiiU'], bpy.data.objects['DragoniteSourceRig27']
        error = max(error, check_surface())
        need(geometry(original, source_rig) == before and all(hashlib.sha256(bpy.data.images[n].packed_file.data).hexdigest() == h
             for n, h in packed512.items()), 'Saved source27 or original packed512 reference changed')
        measured = []
        for row in rows:
            bone = np.asarray(rig.data.bones[row['name']].matrix_local)
            frame = np.eye(4)
            # Convert points in native units and rotate unit frame bases.
            # Uniform scale must not remain in the frame basis: that would
            # cancel from parent inverses and misreport local translations.
            frame[:3, :3] = conversion[:3, :3] / scale @ bone[:3, :3]
            frame[:3, 3] = (conversion @ [*bone[:3, 3], 1])[:3]
            measured.append(frame)
        frame_rows = []
        for row, actual in zip(rows, measured):
            parent = row['parent']
            actual_local = actual if parent is None else np.linalg.inv(measured[parent]) @ actual
            frame_rows.append(dict(index=row['index'], original_carrier_index=row['original_carrier_index'],
                native_world_matrix_maximum_error=float(np.abs(actual - np.asarray(row['bind_world_native'])).max()),
                native_local_matrix_maximum_error=float(np.abs(actual_local - JA.matrix(row['bind_local_values'])).max())))
        report.update(pass_neutral_fit=True, candidate=str(candidate), candidate_sha256=sha(candidate),
            source27_sha256=SOURCE_SHA, reviewed256_preview_sha256=PREVIEW_SHA, neutral_texture_review_sha256=REVIEW_SHA,
            source_faces=1554, source_vertices=785, original_reference_bones=27, distinct_weighted_source_owners=24,
            own_runtime_frames=32, source_owner_to_runtime={n: runtime[t] for n, t in OWNER.items()},
            vertex_runtime_owners=owner_per_vertex, no_weighted_source_owner_merge=True,
            removed_only_unweighted_carrier_frames=[6, 10], native_order_old_or_temporary=ORDER,
            explicit_carrier_reparenting=MOVED_PARENTS, native_joint_attributes=attrs, joints=rows,
            authoring_to_runtime=conversion.tolist(), proposed_default_actor_Size=2.5,
            reversible_scale_policy='Match actual neutral native Giga body height; place actual source sole minimum at nativeY0',
            original_native_body_height_reference=native_height, original_source_body_height=source_height,
            uniform_native_units_per_source_unit=scale, own_source_hand_pivot_measurements=hand_measurements,
            actual_slope_contract=slope, protected_carrier_helper_local_TRS_exact=[5, 14, 27],
            protected_helper_exactness_is_authoritative_profile_not_Blender_Float32=True,
            saved_Blender_proper_native_unit_frame_measurements=frame_rows,
            maximum_neutral_source_vertex_error=error, original512_packed_sha256=packed512,
            donor_metadata=files, donor_pair_sha256=donor_before, original_supplied_files=original_files,
            raw_Bowser_callbacks_may_not_be_used=True, all_stock_motion_transport_and_new_frame_Actions_pending=True,
            material_cache_file_budget_full_motion_native_and_GPU_pending=True,
            source_reference_and_candidate_pixels_unchanged=True, helper_sha256=sha(__file__))
        report['views'] = render_views(output, [actor])
        need(sha(preview['candidate']) == preview['candidate_sha256'] and sha(source['candidate']) == SOURCE_SHA and
             all(sha(n) == h for n, h in original_files.items()) and all(sha(n) == h for n, h in donor_before.items()),
             'Read-only native fit changed source/reference/native inputs')
        save()
        print(json.dumps(dict(pass_neutral_fit=True, original_source_joints=27, weighted_owners=24,
                              own_runtime_frames=32, source_faces=1554, maximum_rest_error=error, native_fighter=False)))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
