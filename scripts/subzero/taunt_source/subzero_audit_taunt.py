"""UNLAUNCHED read-only241-quarter selected741 taunt audit.

Retains Sub-Zero's strict2 motion AND evaluated-mesh bounds, original inherited
regional exposure, floor/sole, source skin, fixed links, scale, carry and joins.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix

HERE, ROOT = Path(__file__).resolve().parent, Path.cwd().resolve()
if not (ROOT / 'scripts/subzero_pipeline.py').is_file():
    raise RuntimeError('Run this ignored prospective helper from the repository root')
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from subzero_taunt_data import ACTION, DURATION, RETURN, CHANGED, MARKERS
from subzero_author_taunt import sha, sample
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.air_stage import outer_guard, record_json
from scripts.subzero.audit_air_motions import worlds, transform, region_comparison
from scripts.subzero.motion_source_vertices import correspondence, actual_parity
from scripts.subzero.motion_hurtboxes import descriptors, REGIONS
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices

PACKAGE = ROOT / 'extra_characters/SubZero'


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator sole existing lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output_dir.exists():
        raise FileExistsError('Preserve each strict audit counterexample')
    args.output_dir.mkdir(parents=True)
    result = dict(pass_all=False, quarter_samples=[], hurtbox_coverage=[], neutral_joins=[], violations=[])

    def save():
        (args.output_dir / 'source-native-taunt-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        proof, unused = outer_guard(PACKAGE)
        inherited = record_json(proof, 'audit')['inherited_hurtbox_envelope']
        author = json.loads((args.study_dir / 'authoring.json').read_text(encoding='utf-8'))
        source = Path(author['candidate'])
        if not author['saved_readback_passed'] or sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline84_files'].items()):
            raise ValueError('Exact saved candidate and unchanged installed84 required')
        profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
        main = (PACKAGE / 'main.bin').read_bytes()
        size = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
        fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
            main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        detail = fighter.details['hi']
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
        if len(geometry.tris) != 741:
            raise ValueError('Actual selected blue741 native faces required')
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        clouds = {i: np.asarray(sorted(q), float) for i, q in clouds.items()}
        if set(clouds) - {e - 4 for group in REGIONS.values() for e in group}:
            raise ValueError('Every rendered native surface must enter existing regional coverage')
        raw_hurt, boxes = descriptors(main, profile)
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        contract = json.loads(scene['subzero_taunt_original_source_contract'])
        if len(contract['actions']) != 53 or len(bpy.data.actions) != 54 or compare(contract, snapshot()):
            raise ValueError('All53 previous Actions/meshes/UV/pixels/shaders/rig/unused IDs must remain exact')
        if author['original53_pose_markers'] != {n: [[m.name, m.frame] for m in bpy.data.actions[n].pose_markers] for n in author['original53_pose_markers']}:
            raise ValueError('Previous53 markers changed')
        conversion = np.eye(4)
        conversion[:3, :3] = profile['authoring_to_runtime']
        inverse = np.linalg.inv(conversion)
        bind = [np.asarray(m) for m in runtime_world_matrices(profile)]
        rest_inverse = [np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local)) for j in profile['joints']]
        records = correspondence(scene, rig, profile, conversion, bind, geometry)
        for name in records:
            obj = bpy.data.objects[name]
            if len(obj.modifiers) != 1 or obj.modifiers[0].type != 'ARMATURE' or obj.modifiers[0].object != rig or not obj.modifiers[0].show_viewport or not obj.modifiers[0].show_render:
                raise ValueError('Selected visible source must evaluate exactly its rigid armature')

        def evaluate(name, tick):
            bases = sample(rig, bpy.data.actions[name], tick)
            matrices = [conversion @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[j['name']].matrix) @ rest_inverse[j['index']] @ inverse @ bind[j['index']] for j in profile['joints']]
            graph, points = bpy.context.evaluated_depsgraph_get(), {}
            for object_name in records:
                obj = bpy.data.objects[object_name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    if len(mesh.vertices) != len(records[object_name]['owners']):
                        raise ValueError('Actual evaluated topology differs')
                    matrix = conversion @ np.asarray(obj.matrix_world)
                    points[object_name] = np.asarray([(matrix @ np.asarray((*v.co, 1.)))[:3] for v in mesh.vertices])
                finally:
                    obj.to_mesh_clear()
            return bases, matrices, points

        def floor(points):
            return min(float(q[:, 1].min()) * size for q in points.values())

        def soles(points):
            return {i: min(float(points[n][r['owners'] == i, 1].min()) * size for n, r in records.items() if np.any(r['owners'] == i)) for i in (19, 24)}

        def packed(matrices):
            result = {}
            for n, row in records.items():
                result[n] = np.empty((len(row['owners']), 3))
                for i in sorted(set(row['owners'])):
                    mask = row['owners'] == i
                    result[n][mask] = transform(row['packed_local'][mask], matrices[i])
            return result

        def point_error(a, b):
            return max(float(np.linalg.norm(a[n] - b[n], axis=1).max()) * size for n in a)

        bindings = json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8'))
        idle_basis, idle_source_world, idle_source = evaluate(bindings['IDLE']['action'], 0)
        idle_feet = {s: rig.pose.bones['foot.' + s].matrix.copy() for s in 'LR'}
        idle_tracks = decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26)
        idle_world = worlds(idle_tracks, 0, profile)
        idle_native = packed(idle_world)
        source_floor, native_floor = floor(idle_source), floor(idle_native)
        source_soles, native_soles = soles(idle_source), soles(idle_native)
        binary = (args.study_dir / 'animations/TAUNT.bin').read_bytes()
        again, entry = export_action(profile, rig, bpy.data.actions[ACTION], loop=False)
        if again != binary or entry != author['actions']['TAUNT']['report'] or {m.name: m.frame for m in bpy.data.actions[ACTION].pose_markers} != MARKERS:
            raise ValueError('Exact saved TAUNT bytes/report/markers required')
        tracks = decode_tracks(binary, 26)
        actual = FT.load(fighter, binary, FT.first_pointer_head(binary), 1)
        if actual['entries'] != 26 or actual['frames'] != 61 or actual['loop'] or actual['names'] != ['joint_%02d' % i for i in range(25)] or actual['note'] != '26 entries, the flags 00000001 give 25 joints':
            raise ValueError('Actual ordinary25/native26 header/finite61 resource contract differs')
        maxima = dict(motion=0., evaluated=0., skin=0., rounding=0., fixed=0., carry=0., support=0.)
        minimum_floor = math.inf
        for quarter in range(DURATION * 4 + 1):
            tick = quarter / 4
            bases, source_world, points = evaluate(ACTION, tick)
            native_world = worlds(tracks, tick, profile)
            native_points = packed(native_world)
            parity = actual_parity(records, points, source_world, native_world, size)
            rounding = max(float(np.linalg.norm(transform(r['source_local'][r['owners'] == i], source_world[i]) - transform(r['packed_local'][r['owners'] == i], source_world[i]), axis=1).max()) * size for r in records.values() for i in set(r['owners']))
            motion = max(float(np.linalg.norm(transform(q, source_world[i]) - transform(q, native_world[i]), axis=1).max()) * size for i, q in clouds.items())
            theoretical = math.sqrt(3) / 2 * size
            if motion > 2 or parity['actual_evaluated_source_packed_vertex_default'] > 2:
                result['violations'].append(dict(kind='unchanged_strict2_source_and_evaluated_mesh', tick=tick, motion=motion, **parity))
            if rounding > theoretical + 1e-5 or parity['actual_evaluated_source_packed_vertex_default'] > 2 + theoretical + parity['actual_evaluated_source_rigid_error_native'] * size + 1e-5:
                raise ValueError('Independent fixed motion/grid/skin bound failed')
            fixed = 0.
            for j in profile['joints']:
                values = unpack_pose(tracks[j['index']].sample(tick))
                if any(abs(v - 1) > 1e-6 for v in values[6:]):
                    raise ValueError('Taunt scales a native bone')
                if j['index'] not in profile['authoring']['translation_joints']:
                    fixed = max(fixed, float(np.abs(np.asarray(values[3:6]) - j['bind_local']['translation']).max()))
                if j['name'] not in CHANGED and (max(abs(bases[j['name']][r][c] - idle_basis[j['name']][r][c]) for r in range(4) for c in range(4)) > 2e-5 or tracks[j['index']].sample(tick) != idle_tracks[j['index']].sample(0)):
                    result['violations'].append(dict(kind='closed_hand_or_unrelated_channel_changed', tick=tick, joint=j['name']))
            carry = float(np.abs(native_world[0][[0, 2], 3] - idle_world[0][[0, 2], 3]).max())
            sf, nf = floor(points) - source_floor, floor(native_points) - native_floor
            ss, ns = soles(points), soles(native_points)
            support = max(*(abs(ss[i] - source_soles[i]) for i in ss), *(abs(ns[i] - native_soles[i]) for i in ns))
            if fixed > .1251 or carry > .25 or sf < -2 or nf < -2 or support > 2:
                result['violations'].append(dict(kind='unchanged_fixed_carry_floor_sole', tick=tick, fixed=fixed, carry=carry, source_floor=sf, native_floor=nf, support=support))
            foot_matrix_error = max(abs(rig.pose.bones['foot.' + s].matrix[r][c] - idle_feet[s][r][c]) for s in 'LR' for r in range(4) for c in range(4))
            if foot_matrix_error > 2e-5:
                result['violations'].append(dict(kind='actual_source_fixed_feet', tick=tick, error=foot_matrix_error))
            upper, lower, hand = [rig.pose.bones[n] for n in ('upper_arm.R', 'forearm.R', 'hand.R')]
            a, b, d = (lower.head - upper.head).length, (hand.head - lower.head).length, (hand.head - upper.head).length
            reach = min(a + b - d, d - abs(a - b))
            rest_a = (lower.bone.head_local - upper.bone.head_local).length
            rest_b = (hand.bone.head_local - lower.bone.head_local).length
            if max(abs(a - rest_a), abs(b - rest_b)) > 5e-5 or d < abs(rest_a - rest_b) - 1e-6 or d > rest_a + rest_b + 1e-6:
                result['violations'].append(dict(kind='unchanged_source_fixed_link_reach', tick=tick, upper_m=a, lower_m=b, distance_m=d))
            upper, lower, hand = [native_world[i][:3, 3] for i in (10, 11, 12)]
            na, nb, nd = float(np.linalg.norm(lower - upper)), float(np.linalg.norm(hand - lower)), float(np.linalg.norm(hand - upper))
            native_reach = min(na + nb - nd, nd - abs(na - nb)) / float(np.linalg.norm(conversion[:3, 0]))
            if reach < -1e-6 or native_reach < -1e-6:
                result['violations'].append(dict(kind='actual_source_native_arm_reach', tick=tick, source_reserve_m=reach, native_reserve_m=native_reach))
            for box in boxes:
                comparison = region_comparison(box, source_world, native_world, clouds, inherited['maximum_signed_joint_local_exposure_native'][str(box['engine_joint'])])
                result['hurtbox_coverage'].append(dict(tick=tick, **comparison))
                if not comparison['within_unchanged_inherited_envelope']:
                    result['violations'].append(dict(kind='unchanged_qualified_inherited_air_region', tick=tick, **comparison))
            row = dict(tick=tick, motion_error_native=motion, rounding_native=rounding, source_floor_native=sf, native_floor_native=nf, maximum_source_native_sole_delta_native=support, fixed_link_error_native=fixed, carry_native=carry, source_reach_reserve_m=reach, native_reach_reserve_m=native_reach, source_fixed_foot_matrix_error=foot_matrix_error, **parity)
            result['quarter_samples'].append(row)
            for key, value in dict(motion=motion, evaluated=parity['actual_evaluated_source_packed_vertex_default'], skin=parity['actual_evaluated_source_rigid_error_native'], rounding=rounding, fixed=fixed, carry=carry, support=support).items():
                maxima[key] = max(maxima[key], value)
            minimum_floor = min(minimum_floor, sf, nf)
            if tick == 0 or tick >= RETURN:
                se, ne = point_error(points, idle_source), point_error(native_points, idle_native)
                result['neutral_joins'].append(dict(frame=tick, actual_evaluated_source_delta_native=se, actual_packed_delta_native=ne))
                if se > .003 or ne > 1e-7:
                    result['violations'].append(dict(kind='exact_Idle_bridge', tick=tick, source=se, native=ne))
        if len(result['quarter_samples']) != 241 or len(result['hurtbox_coverage']) != 2651 or compare(contract, snapshot()) or sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in author['baseline84_files'].items()):
            raise ValueError('Read-only complete241/2651/source84 preservation failed')
        result.update(pass_all=not result['violations'], candidate_sha256=sha(source), authoring_sha256=sha(args.study_dir / 'authoring.json'), model_sha256=sha(PACKAGE / 'character.bin'), profile_sha256=sha(PACKAGE / 'profile.json'), original53_actions_and84_files_exact=True, actual_native_faces=741,
            quarter_pose_count=241, hurtbox_rows=2651, maxima=maxima, minimum_ground_floor_native=minimum_floor,
            inherited_envelope='Exact previously qualified original11-air-route regional envelope; not full skin coverage or a new candidate-derived bound',
            inherited_hurt_descriptor_sha256=hashlib.sha256(raw_hurt).hexdigest(), source_saved=False, live_gameplay_verified=False)
        save()
        if not result['pass_all']:
            raise ValueError('Strict taunt audit failed; complete violations retained')
        print(json.dumps(dict(pass_all=True, quarters=241, hurt_regions=2651, maxima=maxima)))
    except BaseException as error:
        result['error'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
        save()
        raise


if __name__ == '__main__':
    main()
