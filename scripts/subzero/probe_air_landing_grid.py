"""One private landing fold construction and unchanged AIR_B grid diagnosis.

No saved Action/scene, native patch, codec change or tolerance adjustment.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero import air_pose
from scripts.subzero.author_air_motions import sample
from scripts.subzero.audit_air_motions import worlds, transform, region_comparison
from scripts.subzero.motion_hurtboxes import descriptors
from scripts.subzero.motion_source_vertices import correspondence, actual_parity
from scripts.subzero.source_contract import snapshot, compare

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def curve_contract(action):
    return {(c.data_path, c.array_index): [
        (list(k.co), list(k.handle_left), list(k.handle_right), k.interpolation)
        for k in c.keyframe_points] for c in _curves(action)}


def landing_fold_keys(rig, action, slot, guides):
    """Only keys1/2: measured fold, real links, unchanged explicit foot targets."""
    sample(rig, action, 0)
    neutral_hips = {s: rig.pose.bones['thigh.' + s].head.copy() for s in 'LR'}

    def fold(side):
        upper, middle, end = (rig.pose.bones[n + '.' + side].head.copy()
                              for n in ('thigh', 'shin', 'foot'))
        a, b = middle - upper, end - middle
        return math.acos(max(-1., min(1., a.dot(b) / (a.length * b.length))))

    start = {s: fold(s) for s in 'LR'}
    sample(rig, action, 3)
    peak = {s: fold(s) for s in 'LR'}
    before = curve_contract(action)
    edits, rows = {}, []
    allowed = {'pose.bones["pelvis"].location'} | {
        'pose.bones["' + n + '.' + s + '"].rotation_euler'
        for n in ('thigh', 'shin', 'foot') for s in 'LR'}
    for tick in (1, 2):
        sample(rig, action, tick)
        bases = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        eulers = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
        feet = {s: rig.pose.bones['foot.' + s].matrix.copy() for s in 'LR'}
        guide = guides[slot, tick]
        targets = {s: Matrix.Translation(q).translation for s, q in guide['targets'].items()}
        sides = []
        for side in 'LR':
            upper, lower, end = (rig.pose.bones[n + '.' + side] for n in ('thigh', 'shin', 'foot'))
            a = (lower.bone.head_local - upper.bone.head_local).length
            b = (end.bone.head_local - lower.bone.head_local).length
            angle = start[side] + (peak[side] - start[side]) * tick / 3
            distance2 = a * a + b * b + 2 * a * b * math.cos(angle)
            target, hip = targets[side], neutral_hips[side]
            horizontal = (target.x - hip.x) ** 2 + (target.y - hip.y) ** 2
            if distance2 <= horizontal:
                raise ValueError('Original target cannot admit the measured landing fold')
            shift = target.z + math.sqrt(distance2 - horizontal) - hip.z
            sides.append(dict(side=side, upper_m=a, lower_m=b,
                              neutral_fold_radians=start[side], peak3_fold_radians=peak[side],
                              target_fold_radians=angle, derived_hip_shift_m=shift,
                              unchanged_original_foot_target=list(target)))
        shift = max(r['derived_hip_shift_m'] for r in sides)
        original = guide['acting']['source_pelvis_vertical_acting_m']
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = bases[bone.name]
        bpy.context.view_layer.update()
        pelvis = rig.pose.bones['pelvis']
        pelvis.matrix = Matrix.Translation((0, 0, shift - original)) @ pelvis.matrix
        bpy.context.view_layer.update()
        for side in 'LR':
            air_pose.checked_solve(rig, side, targets[side], 'leg', slot, tick,
                                   guide['acting']['settle'])
            actual = rig.pose.bones['foot.' + side].matrix
            orientation_error = max(abs(actual[r][c] - feet[side][r][c])
                                    for r in range(3) for c in range(3))
            if orientation_error > 2e-5:
                raise ValueError('Target-preserving leg solve changed integer foot world orientation')
        edits['pose.bones["pelvis"].location', tick] = list(pelvis.location)
        for side in 'LR':
            for name in ('thigh', 'shin', 'foot'):
                bone = rig.pose.bones[name + '.' + side]
                edits['pose.bones["' + bone.name + '"].rotation_euler', tick] = list(
                    bone.matrix_basis.to_euler('XYZ', eulers[bone.name]))
        rows.append(dict(slot=slot, tick=tick, original_hip_shift_m=original,
                         new_common_hip_shift_m=shift, per_side=sides,
                         actual_new_fold_radians={s: fold(s) for s in 'LR'},
                         common_selection='Maximum shift; neither side folds beyond its measured target'))
    for curve in _curves(action):
        if curve.data_path not in allowed:
            continue
        saved = before[curve.data_path, curve.array_index]
        for key in curve.keyframe_points:
            if key.co.x in (1, 2):
                key.co.y = edits[curve.data_path, int(key.co.x)][curve.array_index]
        curve.update()
        for key, old in zip(curve.keyframe_points, saved):
            if key.co.x not in (1, 2):
                key.handle_left, key.handle_right = old[1], old[2]
    action.update_tag()
    rig.update_tag(refresh={'OBJECT'})
    bpy.context.scene.frame_set(-3)
    bpy.context.view_layer.update()
    after = curve_contract(action)
    for identity, keys in before.items():
        for old, new in zip(keys, after[identity]):
            if identity[0] not in allowed or old[0][0] not in (1, 2):
                if old != new:
                    raise ValueError('Landing construction changed an undeclared source key/handle')
    for tick in (1, 2):
        sample(rig, action, tick)
        for (path, time), expected in edits.items():
            if time != tick:
                continue
            bone = rig.pose.bones[path.split('"')[1]]
            actual = bone.location if path.endswith('location') else bone.rotation_euler
            if max(abs(a - b) for a, b in zip(actual, expected)) > 2e-6:
                raise ValueError('Edited landing key evaluation is stale or differs from intended value')
        for side, target in guides[slot, tick]['targets'].items():
            if np.linalg.norm(np.asarray(rig.pose.bones['foot.' + side].head) - target) > 5e-5:
                raise ValueError('Reevaluated landing solve changed an original foot target')
    return rows


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser()
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists():
        raise FileExistsError('Preserve every earlier diagnostic')
    result = dict(pass_all=False, source_saved=False, saved_actions_edited=False,
                  landing_candidates=[], air_back_diagnosis=[])
    temporary = None
    try:
        author = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
        source = Path(author['candidate'])
        failed_path = args.study_dir / 'audit-v1/source-native-air-audit.json'
        failed = json.loads(failed_path.read_text(encoding='utf-8'))
        if sha(source) != author['candidate_sha256'] or failed['pass_all'] or len(failed['violations']) != 7:
            raise ValueError('Exact preserved seven-violation V2 is required')
        if any(sha(PACKAGE / n) != h for n, h in author['baseline72_files'].items()):
            raise ValueError('Canonical72 changed')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        reference = json.loads((args.study_dir.parent / 'reference-v1/reference.json').read_text(encoding='utf-8'))
        size = reference['actual_attribute_size']
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        before = snapshot()
        markers = {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}
        fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
                          main_int_head=profile['donor']['main']['table_head'],
                          main_ext_head=profile['donor']['main']['resource_head'],
                          char_int_head=profile['donor']['character']['table_head'])
        detail = fighter.details['hi']
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'],
                                            [(j.index, j.dl) for j in detail['joints']])
        if len(geometry.tris) != 741:
            raise ValueError('Actual selected741 body required')
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        clouds = {i: np.asarray(sorted(v), float) for i, v in clouds.items()}
        C = np.eye(4)
        C[:3, :3] = profile['authoring_to_runtime']
        Ci = np.linalg.inv(C)
        bind = [np.asarray(m) for m in runtime_world_matrices(profile)]
        inverses = [np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']]
        records = correspondence(scene, rig, profile, C, bind, geometry)
        raw_hurt, boxes = descriptors((PACKAGE / 'main.bin').read_bytes(), profile)
        envelope = {int(k): v for k, v in failed['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native'].items()}

        def evaluate(action, tick):
            sample(rig, action, tick)
            src = [C @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix)
                   @ inverses[j['index']] @ Ci @ bind[j['index']] for j in profile['joints']]
            graph, skin = bpy.context.evaluated_depsgraph_get(), {}
            for name in records:
                obj = bpy.data.objects[name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    if len(mesh.vertices) != len(records[name]['owners']):
                        raise ValueError('Actual source topology differs')
                    skin[name] = transform(np.asarray([v.co for v in mesh.vertices], float), C @ np.asarray(obj.matrix_world))
                finally:
                    obj.to_mesh_clear()
            return src, skin

        def floor(skin):
            return min(float(v[:, 1].min()) * size for v in skin.values())

        def soles(skin):
            return {i: min(float(skin[n][r['owners'] == i, 1].min()) * size
                           for n, r in records.items() if np.any(r['owners'] == i)) for i in (19, 24)}

        # Unchanged AIR_B only: actual evaluated vertex and a vector decomposition.
        slot = 'AIR_JUMP_B'
        action = bpy.data.actions[author['motion_tuning'][slot]['action_name']]
        tracks = decode_tracks((args.study_dir / 'body-animations' / (slot + '.bin')).read_bytes(), 26)
        for step in range(16, 29):
            tick = step / 4
            src, skin = evaluate(action, tick)
            native = worlds(tracks, tick, profile)
            worst = None
            for name, row in records.items():
                for owner in set(row['owners']):
                    indices = np.flatnonzero(row['owners'] == owner)
                    packed = transform(row['packed_local'][indices], native[owner])
                    errors = np.linalg.norm(skin[name][indices] - packed, axis=1) * size
                    at = int(errors.argmax())
                    if worst is None or float(errors[at]) > worst['evaluated_error_native']:
                        index = int(indices[at])
                        ideal = transform(row['source_local'][index:index + 1], src[owner])[0]
                        quantized = transform(row['packed_local'][index:index + 1], src[owner])[0]
                        actual, endpoint = skin[name][index], packed[at]
                        worst = dict(object=name, source_vertex_index=index, owner=int(owner),
                                     source_local=row['source_local'][index].tolist(),
                                     packed_local=row['packed_local'][index].tolist(),
                                     evaluated_error_native=float(errors[at]),
                                     actual_evaluated_point=actual.tolist(), source_rigid_point=ideal.tolist(),
                                     source_quantized_point=quantized.tolist(), native_point=endpoint.tolist(),
                                     skin_vector_native=((actual - ideal) * size).tolist(),
                                     grid_vector_native=((ideal - quantized) * size).tolist(),
                                     motion_vector_native=((quantized - endpoint) * size).tolist(),
                                     total_vector_native=((actual - endpoint) * size).tolist())
            chain, index = [], worst['owner']
            while index is not None:
                chain.append(index)
                index = profile['joints'][index]['parent']
            chain.reverse()
            source_local, native_local, bones = {}, {}, []
            for j in profile['joints']:
                i, parent = j['index'], j['parent']
                source_local[i] = src[i] if parent is None else np.linalg.inv(src[parent]) @ src[i]
                native_local[i] = native[i] if parent is None else np.linalg.inv(native[parent]) @ native[i]
            last = np.asarray(worst['native_point'])
            for at, i in enumerate(chain):
                replacement = np.eye(4)
                for pos, joint in enumerate(chain):
                    replacement = replacement @ (source_local[joint] if pos <= at else native_local[joint])
                current = transform(np.asarray([worst['packed_local']]), replacement)[0]
                a, b = source_local[i], native_local[i]
                angles = Matrix(a).to_euler('XYZ', Matrix(b).to_euler('XYZ'))
                delta = math.acos(float(np.clip((np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2, -1, 1)))
                name = profile['joints'][i]['name']
                bones.append(dict(joint=i, bone=name, source_basis_euler=list(rig.pose.bones[name].rotation_euler),
                                  source_native_local_euler=list(angles), source_local_matrix=a.tolist(),
                                  decoded_native_local_matrix=b.tolist(), native_words=list(tracks[i].sample(tick)),
                                  native_TRS=list(unpack_pose(tracks[i].sample(tick))),
                                  local_rotation_disagreement_radians=delta,
                                  top_down_telescoping_point_vector_native=((current - last) * size).tolist(),
                                  integer_neighbor_words={str(t): list(tracks[i].sample(t)) for t in (4, 5, 6, 7)}))
                last = current
            actual_parity(records, skin, src, native, size)
            result['air_back_diagnosis'].append(dict(tick=tick, worst_actual_evaluated_vertex=worst,
                                                    upstream_chain=bones, hidden_common_prefix_omitted=True,
                                                    decomposition='Actual skin + integer vertex grid + local-motion chart; all vectors Size-scaled'))

        bindings = json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8'))
        unused, base_skin = evaluate(bpy.data.actions[bindings['IDLE']['action']], 0)
        source_basefloor, source_basese = floor(base_skin), soles(base_skin)
        baseline = worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0, profile)
        native_basefloor = min(float(transform(v, baseline[i])[:, 1].min()) * size for i, v in clouds.items())
        native_basese = {i: float(transform(clouds[i], baseline[i])[:, 1].min()) * size for i in (19, 24)}
        guides = {(r['slot'], r['tick']): r for r in author['source_ground_guides']}
        for slot in ('LANDING_LIGHT', 'LANDING_HEAVY'):
            row = author['motion_tuning'][slot]
            original = bpy.data.actions[row['action_name']]
            control, unused = export_action(profile, rig, original, loop=False)
            if control != (args.study_dir / 'body-animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Unchanged landing export control differs from frozen V2')
            control_tracks = decode_tracks(control, 26)
            temporary = original.copy()
            temporary.name = '__SUBZERO_PRIVATE_LANDING_FOLD_' + slot
            fold_rows = landing_fold_keys(rig, temporary, slot, guides)
            binary, export_report = export_action(profile, rig, temporary, loop=False)
            tracks = decode_tracks(binary, 26)
            record = dict(slot=slot, quarter_samples=[], hurtbox_rows=[], violations=[],
                          fold_keys=fold_rows, native_body_sha256=hashlib.sha256(binary).hexdigest(),
                          control_native_body_sha256=hashlib.sha256(control).hexdigest(), export_report=export_report,
                          original_foot_targets_and_integer_world_orientations_preserved=True,
                          source_keys0_and3_through11_raw_exact=True, undeclared_packed_word_changes=[])
            for tick in (0, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                for i in range(26):
                    if tracks[i].sample(tick) != control_tracks[i].sample(tick):
                        record['undeclared_packed_word_changes'].append(dict(tick=tick, joint=i))
            if record['undeclared_packed_word_changes']:
                raise ValueError('Landing trial changed a packed endpoint/peak/late sample')
            previous = None
            for step in range(45):
                tick = step / 4
                src, skin = evaluate(temporary, tick)
                native = worlds(tracks, tick, profile)
                parity = actual_parity(records, skin, src, native, size)
                motion, worst = 0., None
                for i, points in clouds.items():
                    errors = np.linalg.norm(transform(points, src[i]) - transform(points, native[i]), axis=1) * size
                    at = int(errors.argmax())
                    if float(errors[at]) > motion:
                        motion, worst = float(errors[at]), dict(joint=i, point=points[at].tolist())
                source_feet = {i: v - source_basese[i] for i, v in soles(skin).items()}
                native_feet = {i: float(transform(clouds[i], native[i])[:, 1].min()) * size - native_basese[i] for i in (19, 24)}
                source_floor = floor(skin) - source_basefloor
                native_floor = min(float(transform(v, native[i])[:, 1].min()) * size for i, v in clouds.items()) - native_basefloor
                lowest = min((float(transform(v, native[i])[:, 1].min()), i,
                              v[int(np.argmin(transform(v, native[i])[:, 1]))].tolist()) for i, v in clouds.items())
                source_name, source_index = min(((n, int(v[:, 1].argmin())) for n, v in skin.items()),
                                                key=lambda q: skin[q[0]][q[1], 1])
                fixed = max(float(np.abs(np.asarray(unpack_pose(tracks[j['index']].sample(tick))[3:6]) - j['bind_local']['translation']).max())
                            for j in profile['joints'] if j['index'] not in profile['authoring']['translation_joints'])
                carry = float(np.abs(native[0][[0, 2], 3] - baseline[0][[0, 2], 3]).max())
                angle = 0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[i][:3, :3].T @ src[i][:3, :3]) - 1) / 2, -1, 1)))
                                                           for i in (16, 17, 18, 19, 21, 22, 23, 24))
                previous = src
                q = dict(tick=tick, motion_vertex_error_native=motion, worst=worst, **parity,
                         source_floor_delta_native=source_floor, native_floor_delta_native=native_floor,
                         source_signed_soles_native=source_feet, native_signed_soles_native=native_feet,
                         source_support_native=max(map(abs, source_feet.values())),
                         native_support_native=max(map(abs, native_feet.values())),
                         native_lowest_joint=lowest[1], native_lowest_bone=profile['joints'][lowest[1]]['name'],
                         native_lowest_local_vertex=lowest[2], source_lowest_object=source_name,
                         source_lowest_vertex=source_index, source_lowest_owner=int(records[source_name]['owners'][source_index]),
                         source_lowest_world_point=skin[source_name][source_index].tolist(),
                         fixed_link_error_native=fixed, horizontal_carry_native=carry, quarter_leg_angle_radians=angle)
                rounding = max(float(np.linalg.norm((r['source_local'][r['owners'] == i] - r['packed_local'][r['owners'] == i])
                                                   @ src[i][:3, :3].T, axis=1).max()) * size
                               for r in records.values() for i in set(r['owners']))
                q['independent_model_rounding_term_native'] = rounding
                q['theoretical_integer_grid_bound_native'] = math.sqrt(3) / 2 * size
                if rounding > q['theoretical_integer_grid_bound_native'] + 1e-5:
                    raise ValueError('Model integer rounding exceeds the independent fixed grid bound')
                if parity['actual_evaluated_source_packed_vertex_default'] > 2 + q['theoretical_integer_grid_bound_native'] + parity['actual_evaluated_source_rigid_error_native'] + 1e-5:
                    raise ValueError('Total evaluated mesh exceeds the fixed independent motion/grid/skin bound')
                record['quarter_samples'].append(q)
                if motion > 2 or parity['actual_evaluated_source_packed_vertex_default'] > 2:
                    record['violations'].append(dict(kind='strict2_mesh', **q))
                if min(source_floor, native_floor, *source_feet.values(), *native_feet.values()) < -2 or max(q['source_support_native'], q['native_support_native']) > 2:
                    record['violations'].append(dict(kind='signed_floor_or_sole', **q))
                if fixed > .1251 or carry > .25 or angle >= .5:
                    record['violations'].append(dict(kind='fixed_link_carry_or_continuity', **q))
                for box in boxes:
                    region = region_comparison(box, src, native, clouds, envelope[box['engine_joint']])
                    record['hurtbox_rows'].append(dict(tick=tick, **region))
                    if not region['within_unchanged_inherited_envelope']:
                        record['violations'].append(dict(kind='inherited_hurt_region', tick=tick, **region))
            record['strict_candidate_pass'] = not record['violations']
            result['landing_candidates'].append(record)
            rig.animation_data.action = None
            bpy.data.actions.remove(temporary)
            temporary = None
        if compare(before, snapshot()) or markers != {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}:
            raise ValueError('Private trial changed a saved Action, marker, art or rig')
        if sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline72_files'].items()):
            raise ValueError('Private trial changed source/canonical72')
        result.update(pass_all=True, source_sha256=sha(source), authoring_sha256=sha(args.study_dir / 'authoring.json'),
                      failed_audit_sha256=sha(failed_path), actual_native_faces=741,
                      all_original53_action_curves_markers_and72_RAW_preserved=True,
                      one_construction_per_landing_only=True, air_back_source_unchanged=True,
                      candidate_derivative_and_visual_acceptance_pending=True,
                      hurt_descriptor_sha256=hashlib.sha256(raw_hurt).hexdigest())
    except BaseException as error:
        result['error'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
        raise
    finally:
        if temporary is not None:
            rig.animation_data.action = None
            bpy.data.actions.remove(temporary)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, output=str(args.output),
                          landing_passes={r['slot']: r['strict_candidate_pass'] for r in result['landing_candidates']})), flush=True)


if __name__ == '__main__':
    main()
