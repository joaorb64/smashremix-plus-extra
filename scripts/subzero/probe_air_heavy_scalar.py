"""ONE bounded heavy key2 fold/hip scalar solve; AIR_B stays untouched.

Both saved source candidates, all native originals, codec and limits stay exact.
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
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.subzero import air_pose
from scripts.subzero.author_air_motions import sample
from scripts.subzero.audit_air_motions import worlds, transform, region_comparison
from scripts.subzero.air_layout import native_clip
from scripts.subzero.motion_hurtboxes import descriptors
from scripts.subzero.motion_source_vertices import correspondence, actual_parity
from scripts.subzero.probe_air_landing_grid import landing_fold_keys, curve_contract
from scripts.subzero.source_contract import snapshot, compare

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def invalidate(rig, action):
    action.update_tag()
    rig.update_tag(refresh={'OBJECT'})
    bpy.context.scene.frame_set(-3)
    bpy.context.view_layer.update()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    p = argparse.ArgumentParser()
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--previous-trial', type=Path, required=True)
    p.add_argument('--alignment', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists():
        raise FileExistsError('Preserve all previous private trials')
    result = dict(pass_all=False, source_saved=False, candidates=[], all_saved_actions_edited=False)
    temporary = None
    try:
        author = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
        previous = json.loads(args.previous_trial.read_text(encoding='utf-8'))
        source = Path(author['candidate'])
        if not previous['pass_all'] or previous['source_sha256'] != author['candidate_sha256'] or sha(source) != author['candidate_sha256']:
            raise ValueError('Preserved V2 and completed prior private trial required')
        if any(sha(PACKAGE / n) != h for n, h in author['baseline72_files'].items()):
            raise ValueError('Keep all72 canonical inputs')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        reference = json.loads((args.study_dir.parent / 'reference-v1/reference.json').read_text(encoding='utf-8'))
        failed = json.loads((args.study_dir / 'audit-v1/source-native-air-audit.json').read_text(encoding='utf-8'))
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
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
        if len(geometry.tris) != 741:
            raise ValueError('Actual selected741 source/model required')
        clouds = {}
        for tri in geometry.tris:
            for corner in tri.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        clouds = {i: np.asarray(sorted(v), float) for i, v in clouds.items()}
        C = np.eye(4)
        C[:3, :3] = profile['authoring_to_runtime']
        Ci = np.linalg.inv(C)
        bind = [np.asarray(m) for m in runtime_world_matrices(profile)]
        rest = [np.asarray(rig.data.bones[j['name']].matrix_local) for j in profile['joints']]
        inverse_rest = [np.linalg.inv(m) for m in rest]
        records = correspondence(scene, rig, profile, C, bind, geometry)
        raw_hurt, boxes = descriptors((PACKAGE / 'main.bin').read_bytes(), profile)
        envelope = {int(k): v for k, v in failed['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native'].items()}
        guides = {(r['slot'], r['tick']): r for r in author['source_ground_guides']}

        def evaluate(action, tick):
            sample(rig, action, tick)
            src = [C @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix)
                   @ inverse_rest[j['index']] @ Ci @ bind[j['index']] for j in profile['joints']]
            graph, skin = bpy.context.evaluated_depsgraph_get(), {}
            for name in records:
                obj = bpy.data.objects[name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    if len(mesh.vertices) != len(records[name]['owners']):
                        raise ValueError('Actual evaluated topology differs')
                    skin[name] = transform(np.asarray([v.co for v in mesh.vertices], float), C @ np.asarray(obj.matrix_world))
                finally:
                    obj.to_mesh_clear()
            return src, skin

        def floor(skin):
            return min(float(v[:, 1].min()) * size for v in skin.values())

        def soles(skin):
            return {i: min(float(skin[n][r['owners'] == i, 1].min()) * size
                           for n, r in records.items() if np.any(r['owners'] == i)) for i in (19, 24)}

        bindings = json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8'))
        unused, base_skin = evaluate(bpy.data.actions[bindings['IDLE']['action']], 0)
        source_floor0, source_soles0 = floor(base_skin), soles(base_skin)
        baseline = worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0, profile)
        native_floor0 = min(float(transform(v, baseline[i])[:, 1].min()) * size for i, v in clouds.items())
        native_soles0 = {i: float(transform(clouds[i], baseline[i])[:, 1].min()) * size for i in (19, 24)}

        def score(action, slot, binary, record):
            tracks = decode_tracks(binary, 26)
            previous_pose = None
            end = author['motion_tuning'][slot]['duration_ticks']
            for step in range(end * 4 + 1):
                tick = step / 4
                src, skin = evaluate(action, tick)
                native = worlds(tracks, tick, profile)
                parity = actual_parity(records, skin, src, native, size)
                errors = [(float(np.linalg.norm(transform(v, src[i]) - transform(v, native[i]), axis=1).max()) * size, i)
                          for i, v in clouds.items()]
                motion, owner = max(errors)
                angle = 0. if previous_pose is None else max(math.acos(float(np.clip((np.trace(previous_pose[i][:3, :3].T @ src[i][:3, :3]) - 1) / 2, -1, 1)))
                                                                for i in (16, 17, 18, 19, 21, 22, 23, 24))
                previous_pose = src
                fixed = max(float(np.abs(np.asarray(unpack_pose(tracks[j['index']].sample(tick))[3:6]) - j['bind_local']['translation']).max())
                            for j in profile['joints'] if j['index'] not in profile['authoring']['translation_joints'])
                carry = float(np.abs(native[0][[0, 2], 3] - baseline[0][[0, 2], 3]).max())
                rounding = max(float(np.linalg.norm((r['source_local'][r['owners'] == i] - r['packed_local'][r['owners'] == i]) @ src[i][:3, :3].T, axis=1).max()) * size
                               for r in records.values() for i in set(r['owners']))
                if rounding > math.sqrt(3) / 2 * size + 1e-5:
                    raise ValueError('Independent model grid bound changed')
                q = dict(tick=tick, motion_vertex_error_native=motion, worst_motion_owner=owner,
                         **parity, fixed_link_error_native=fixed, horizontal_carry_native=carry,
                         quarter_leg_angle_radians=angle, independent_model_rounding_term_native=rounding)
                if motion > 2 or parity['actual_evaluated_source_packed_vertex_default'] > 2:
                    record['violations'].append(dict(kind='strict2_mesh', **q))
                if fixed > .1251 or carry > .25 or angle >= .5:
                    record['violations'].append(dict(kind='fixed_link_carry_or_continuity', **q))
                for kind, names in (('arm', ('upper_arm', 'forearm', 'hand')), ('leg', ('thigh', 'shin', 'foot'))):
                    for side in 'LR':
                        a, b, c = (rig.pose.bones[n + '.' + side] for n in names)
                        lengths = ((b.bone.head_local - a.bone.head_local).length, (c.bone.head_local - b.bone.head_local).length)
                        actual = ((b.head - a.head).length, (c.head - b.head).length)
                        distance = (c.head - a.head).length
                        if max(abs(x - y) for x, y in zip(lengths, actual)) > 5e-5 or not abs(lengths[0] - lengths[1]) - 1e-6 <= distance <= sum(lengths) + 1e-6:
                            record['violations'].append(dict(kind='source_fixed_link_reach', tick=tick, side=side, limb_kind=kind))
                if slot == 'LANDING_HEAVY':
                    source_feet = {i: v - source_soles0[i] for i, v in soles(skin).items()}
                    native_feet = {i: float(transform(clouds[i], native[i])[:, 1].min()) * size - native_soles0[i] for i in (19, 24)}
                    source_floor = floor(skin) - source_floor0
                    native_floor = min(float(transform(v, native[i])[:, 1].min()) * size for i, v in clouds.items()) - native_floor0
                    lowest = min((float(transform(v, native[i])[:, 1].min()), i, v[int(np.argmin(transform(v, native[i])[:, 1]))].tolist()) for i, v in clouds.items())
                    q.update(source_floor_delta_native=source_floor, native_floor_delta_native=native_floor,
                             source_signed_soles_native=source_feet, native_signed_soles_native=native_feet,
                             source_support_native=max(map(abs, source_feet.values())), native_support_native=max(map(abs, native_feet.values())),
                             native_lowest_joint=lowest[1], native_lowest_local_vertex=lowest[2])
                    if min(source_floor, native_floor, *source_feet.values(), *native_feet.values()) < -2 or max(q['source_support_native'], q['native_support_native']) > 2:
                        record['violations'].append(dict(kind='signed_floor_or_sole', **q))
                for box in boxes:
                    region = region_comparison(box, src, native, clouds, envelope[box['engine_joint']])
                    record['hurtbox_rows'].append(dict(tick=tick, **region))
                    if not region['within_unchanged_inherited_envelope']:
                        record['violations'].append(dict(kind='inherited_hurt_region', tick=tick, **region))
                record['quarter_samples'].append(q)
            record['strict_candidate_pass'] = not record['violations']

        # ONE scalar solve; at most8 actual evaluations including controls.
        slot = 'LANDING_HEAVY'
        original = bpy.data.actions[author['motion_tuning'][slot]['action_name']]
        prior_heavy = next(r for r in previous['landing_candidates'] if r['slot'] == slot)
        bad_h = prior_heavy['fold_keys'][1]['new_common_hip_shift_m']
        original_h = guides[slot, 2]['acting']['source_pelvis_vertical_acting_m']
        original_tracks = decode_tracks((args.study_dir / 'body-animations' / (slot + '.bin')).read_bytes(), 26)
        alignment = json.loads(args.alignment.read_text(encoding='utf-8'))
        if not alignment['pass_all'] or alignment['source_sha256'] != author['candidate_sha256']:
            raise ValueError('Exact completed prior alignment trial required')
        cell = next(r for r in alignment['candidates'] if r['slot'] == slot)
        air = next(r for r in alignment['candidates'] if r['slot'] == 'AIR_JUMP_B')
        if not air['strict_candidate_pass'] or not air['original_integer_keys_handles_and_full_native_body_bytes_exact']:
            raise ValueError('Preserve the separately passing AIR_B midpoint; do not reauthor it here')
        prior_floor = next(r for r in prior_heavy['quarter_samples'] if r['tick'] == 2.5)['native_floor_delta_native']
        cell_floor = next(r for r in cell['quarter_samples'] if r['tick'] == 2.5)['native_floor_delta_native']
        slope = (cell_floor - prior_floor) / cell['source_key2_vertical_delta_m']
        secant = bad_h + (-2. - prior_floor) / slope
        if not original_h < bad_h or slope >= 0:
            raise ValueError('Measured bracket direction no longer matches actual two-point shin response')
        result.update(scalar_evaluations=[],maximum_scalar_evaluations=8,
                      measured_native_floor_per_source_m=slope,first_measured_secant_h=secant,
                      original_V2_key2_good_endpoint_h=original_h,
                      approved_AIR_B_alignment_sha256=sha(args.alignment),AIR_B_not_edited_or_rerun=True)

        def scalar_record(h, binary, tracks, edits):
            src, skin = evaluate(temporary, 2.5)
            native = worlds(tracks, 2.5, profile)
            lowest = min((float(transform(points, native[i])[:, 1].min()) * size, i,
                          points[int(np.argmin(transform(points, native[i])[:, 1]))].tolist()) for i, points in clouds.items())
            floor_value = lowest[0] - native_floor0
            record = dict(h=h,native_floor_2_5=floor_value,clearance_function=floor_value+2.,
                          source_floor_2_5=floor(skin)-source_floor0,
                          native_lowest_joint=lowest[1],native_lowest_local_vertex=lowest[2],
                          native_body_sha256=hashlib.sha256(binary).hexdigest(),source_key2_edits=edits,
                          decoded_key2_words={str(i):list(tracks[i].sample(2)) for i in range(26)},
                          native_2_5_words={str(i):list(tracks[i].sample(2.5)) for i in (1,16,17,18,19,21,22,23,24)},
                          original_source_feet_and_orientations_preserved=True)
            return record

        def construct(h, measure_scalar=True):
            nonlocal temporary
            if temporary is not None:
                rig.animation_data.action = None
                bpy.data.actions.remove(temporary)
            temporary = original.copy()
            temporary.name = '__SUBZERO_PRIVATE_HEAVY_SCALAR'
            fold_rows = landing_fold_keys(rig, temporary, slot, guides)
            control, unused = export_action(profile, rig, temporary, loop=False)
            if hashlib.sha256(control).hexdigest() != prior_heavy['native_body_sha256']:
                raise ValueError('Accepted heavy fold control must reproduce RAW native bytes')
            control_tracks = decode_tracks(control, 26)
            if h == bad_h:
                record = scalar_record(h, control, control_tracks, {}) if measure_scalar else None
                return control, control_tracks, {}, record
            keys = curve_contract(temporary)
            sample(rig, temporary, 2)
            bases = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
            old_eulers = {b.name: b.rotation_euler.copy() for b in rig.pose.bones}
            feet = {side: rig.pose.bones['foot.' + side].matrix.copy() for side in 'LR'}
            rig.animation_data.action = None
            for b in rig.pose.bones:
                b.matrix_basis = bases[b.name]
            bpy.context.view_layer.update()
            pelvis = rig.pose.bones['pelvis']
            pelvis.matrix = Matrix.Translation((0, 0, h - bad_h)) @ pelvis.matrix
            bpy.context.view_layer.update()
            for side in 'LR':
                air_pose.checked_solve(rig, side, Vector(guides[slot, 2]['targets'][side]), 'leg', slot, 2, guides[slot, 2]['acting']['settle'])
                if max(abs(rig.pose.bones['foot.' + side].matrix[r][c] - feet[side][r][c]) for r in range(3) for c in range(3)) > 2e-5:
                    raise ValueError('Scalar construction changed original integer foot world orientation')
            edits = {'pose.bones["pelvis"].location': list(pelvis.location)}
            for side in 'LR':
                for name in ('thigh', 'shin', 'foot'):
                    b = rig.pose.bones[name + '.' + side]
                    edits['pose.bones["' + b.name + '"].rotation_euler'] = list(b.matrix_basis.to_euler('XYZ', old_eulers[b.name]))
            for curve in _curves(temporary):
                if curve.data_path not in edits:
                    continue
                for key in curve.keyframe_points:
                    if key.co.x == 2:
                        key.co.y = edits[curve.data_path][curve.array_index]
                curve.update()
                for key, old in zip(curve.keyframe_points, keys[curve.data_path, curve.array_index]):
                    if key.co.x != 2:
                        key.handle_left, key.handle_right = old[1], old[2]
            invalidate(rig, temporary)
            sample(rig, temporary, 2)
            for path, expected in edits.items():
                b = rig.pose.bones[path.split('"')[1]]
                actual = b.location if path.endswith('location') else b.rotation_euler
                if max(abs(a - b) for a, b in zip(actual, expected)) > 2e-6:
                    raise ValueError('Actual scalar key2 evaluation differs from intended values')
            for side, target_point in guides[slot, 2]['targets'].items():
                if (rig.pose.bones['foot.' + side].head - Vector(target_point)).length > 5e-5:
                    raise ValueError('Scalar construction changed an original source foot target')
            after = curve_contract(temporary)
            for identity, values in keys.items():
                for old, new_key in zip(values, after[identity]):
                    if identity[0] not in edits or old[0][0] != 2:
                        if old != new_key:
                            raise ValueError('Scalar construction changed key1/0/3..11 or another source curve/handle')
            binary, unused = export_action(profile, rig, temporary, loop=False)
            tracks = decode_tracks(binary, 26)
            for tick in (0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                if any(tracks[i].sample(tick) != control_tracks[i].sample(tick) for i in range(26)):
                    raise ValueError('Scalar construction changed a protected packed sample')
            record = scalar_record(h, binary, tracks, edits) if measure_scalar else None
            return binary, tracks, edits, record

        bad_binary, bad_tracks, unused, bad = construct(bad_h)
        result['scalar_evaluations'].append(dict(iteration=1,role='verified measured bad fold',**bad))
        if bad['native_body_sha256'] != prior_heavy['native_body_sha256'] or abs(bad['native_floor_2_5']-prior_floor)>1e-6 or bad['clearance_function']>=0:
            raise ValueError('Exact failed bad-control native2.5 reconstruction required')
        good_binary, good_tracks, unused, good = construct(original_h)
        result['scalar_evaluations'].append(dict(iteration=2,role='verified original V2 key2 good endpoint',**good))
        for tick in (2.,2.25,2.5,2.75,3.):
            if any(good_tracks[i].sample(tick) != original_tracks[i].sample(tick) for i in range(26)):
                raise ValueError('Good endpoint does not reproduce actual V2 native2..3 independently of fixed newkey1')
        if good['clearance_function']<0:
            raise ValueError('Verified original endpoint is not a feasible clearance bracket')
        low, high = original_h, bad_h
        # Native quantization is measured at each candidate; the sign bracket
        # never substitutes a continuous approximation for the real floor.
        for iteration in range(3,9):
            h = secant if iteration==3 and low<secant<high else (low+high)/2
            binary, tracks, unused, item = construct(h)
            if any(h==r['h']for r in result['scalar_evaluations']):
                raise ValueError('Repeated scalar point cannot count as another bounded iteration')
            result['scalar_evaluations'].append(dict(iteration=iteration,role='measured secant'if iteration==3 else'actual sign-bracket bisection',**item))
            if item['clearance_function']>=0:low=h
            else:high=h
        feasible = [r for r in result['scalar_evaluations'] if r['clearance_function']>=0]
        selected = max(feasible,key=lambda r:r['h'])
        binary, tracks, edits, unused = construct(selected['h'], measure_scalar=False)
        if hashlib.sha256(binary).hexdigest() != selected['native_body_sha256'] or edits != selected['source_key2_edits']:
            raise ValueError('Selected scalar source/native must reconstruct exactly for its one full audit')
        record = dict(slot=slot,quarter_samples=[],hurtbox_rows=[],violations=[],selected_h=selected['h'],
                      selection='Largest actually evaluated h with native2.5 floor>=-2; no margin/epsilon; full audit once',
                      total_scalar_evaluations=len(result['scalar_evaluations']),native_body_sha256=hashlib.sha256(binary).hexdigest(),
                      source_key2_edits=edits,only_key2_beyond_measured_fold=True,
                      original_foot_targets_orientations_and_packed_key1_0_3_through11_exact=True)
        score(temporary, slot, binary, record)
        result['candidates'].append(record)
        rig.animation_data.action = None
        bpy.data.actions.remove(temporary)
        temporary = None
        if compare(before, snapshot()) or markers != {a.name: [[m.name, m.frame] for m in a.pose_markers] for a in bpy.data.actions}:
            raise ValueError('Private constructions changed saved source53/art/rig/markers')
        if sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline72_files'].items()):
            raise ValueError('Private constructions changed source/canonical72')
        result.update(pass_all=True, source_sha256=sha(source), previous_trial_sha256=sha(args.previous_trial),
                      all53_saved_actions_markers_art_and72_RAW_preserved=True, one_bounded_heavy_scalar_solve=True,
                      no_derivative_or_visual_acceptance=True, hurt_descriptor_sha256=hashlib.sha256(raw_hurt).hexdigest())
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
                          strict_passes={c['slot']: c['strict_candidate_pass'] for c in result['candidates']})), flush=True)


if __name__ == '__main__':
    main()
