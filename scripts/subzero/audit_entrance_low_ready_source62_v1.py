"""Fresh source62 read-only audit:482 quarters/5302 unchanged inherited regions.

Sub-Zero TOTAL evaluated2 AND motion2 stay independent hard bounds. The grid
term is an additional check, never permission to exceed either strict2 bound.
No scene, source curve, native clip, envelope or canonical output is written.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.subzero import entrance_low_ready_contract_v1 as D
from scripts.subzero.entrance_low_ready_contract_v1 import ENTRY as MENU, baseline_guard, sample_counts
from scripts.subzero import run_articulated_public_contract_v1 as P
from scripts.subzero.author_run_articulated_study_v2 import context_record
C=P.C
from scripts.subzero.entrance_low_ready_pose_v1 import CHANGED,pose
from scripts.subzero.author_entrance_low_ready_source62_v1 import sha, read, sample
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.air_stage import record_json
from scripts.subzero.air_data import SLOTS as AIR
from scripts.subzero.air_layout import native_clip as air_clip
from scripts.subzero.dash_data import native_clip as dash_clip
from scripts.subzero.audit_air_motions import worlds, transform, region_comparison
from scripts.subzero.motion_source_vertices import correspondence, actual_parity
from scripts.subzero.motion_hurtboxes import descriptors, REGIONS
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices

PACKAGE = ROOT / 'extra_characters/SubZero'


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',type=Path,default=ROOT/'extra_characters/SubZero')
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    package=args.package.resolve();args.study_dir=args.study_dir.resolve();args.output_dir=D.output_guard(args.output_dir,package)
    if args.output_dir.exists():
        raise FileExistsError('Preserve every complete or failed strict audit')
    args.output_dir.mkdir(parents=True)
    result = dict(schema='subzero-current97-low-ready-source62-strict482-v1',pass_all=False, quarter_samples=[], hurtbox_coverage=[], pose_joins=[], violations=[])

    def save():
        (args.output_dir / 'source-native-entrance-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        view=baseline_guard(package)
        author = read(args.study_dir / 'authoring.json')
        source = Path(author['candidate'])
        if (author['schema']!='subzero-current97-low-ready-source62-author-v1'
                or not author['saved_readback_passed'] or source.resolve()!=(args.study_dir/D.CANDIDATE_NAME).resolve()
                or sha(source)!=author['candidate_sha256'] or author['baseline97_files']!=view['RAW']
                or author['baseline_source_sha256']!=D.SOURCE or author['source_Actions']!=62
                or author['author_helper_sha256']!=sha(ROOT/'scripts/subzero/author_entrance_low_ready_source62_v1.py')
                or author['pose_helper_sha256']!=sha(Path(pose.__code__.co_filename))
                or author['contract_helper_sha256']!=sha(Path(D.__file__))
                or author['public_contract_sha256']!=sha(Path(P.__file__))):
            raise ValueError('Actual savedsource62/author/current97/helper subject required')
        air_proof = read(package / 'air-source.json')
        inherited = record_json(air_proof, 'audit')['inherited_hurtbox_envelope']
        air_reference = record_json(air_proof, 'reference')
        profile, manifest = read(package / 'profile.json'), read(package / 'export-manifest.json')
        main = (package / 'main.bin').read_bytes()
        size = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
        fighter = MF.load(package / 'main.bin', package / 'character.bin',
            main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        detail = fighter.details['hi']
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(joint.index, joint.dl) for joint in detail['joints']])
        if len(geometry.tris) != 741 or len(manifest['model']['textures']) != 32:
            raise ValueError('Actual selected blue741/32 payload contract required')
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        clouds = {index: np.asarray(sorted(points), float) for index, points in clouds.items()}
        if set(clouds) - {engine - 4 for group in REGIONS.values() for engine in group}:
            raise ValueError('Every rendered native surface must enter existing regional coverage')
        raw_hurt, boxes = descriptors(main, profile)
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        contract = json.loads(scene[D.CONTRACT_KEY])
        if len(contract['actions']) != 60 or len(bpy.data.actions) != 62 or compare(contract, snapshot()) or hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest() != author['original60_source_contract_sha256']:
            raise ValueError('All60 old source Actions/meshes/pixels/rig/shaders/unused IDs exact')
        current_context=context_record()
        for spec in MENU.values():current_context['actions'].pop(spec['action'],None)
        if C.digest(C.encode(current_context))!=author['original60_context_sha256']:
            raise ValueError('Protected60 source RNA/NLA/modes/constraints differ')
        saved = json.loads(scene[D.AUTHOR_KEY])
        identity = {'candidate', 'candidate_sha256', 'saved_readback_passed', 'all60_old_source_Actions_current59_native_reexports_and97_RAW_exact'}
        if {key: value for key, value in saved.items() if key not in identity} != {key: value for key, value in author.items() if key not in identity}:
            raise ValueError('Actual saved source report differs from the closed author receipt')
        if author['original60_pose_markers'] != {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers] for name in author['original60_pose_markers']}:
            raise ValueError('Previous60 markers changed')
        bindings = read(package / 'animation_sources.json')
        if len(author['protected_current59_native_clips']) != 59 or set(author['protected_current59_native_clips']) != set(manifest['animations']):
            raise ValueError('Complete named59 old source/native subjects required')
        for slot, expected in author['protected_current59_native_clips'].items():
            row = bindings[slot]
            body, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
            if slot == 'DASH_ATTACK':
                dash = manifest['dash_authoring']
                binary = dash_clip(body, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
            else:
                binary = air_clip(slot, body, air_reference) if slot in AIR else body
            if binary != (package / 'animations' / (slot + '.bin')).read_bytes() or hashlib.sha256(binary).hexdigest() != expected:
                raise ValueError('Actual previous59 source/native reexport differs: ' + slot)
        historical_action=json.loads(view['profile']['historical_bindings_RAW'])['RUN']['action']
        historical,_=export_action(profile,rig,bpy.data.actions[historical_action],loop=True)
        if historical!=bytes.fromhex(view['profile']['historical_RUN_hex']) or hashlib.sha256(historical).hexdigest()!=author['historical_unbound_RUN_native_sha256']:
            raise ValueError('Fresh historical unboundRUN reexport differs')
        conversion = np.eye(4)
        conversion[:3, :3] = profile['authoring_to_runtime']
        inverse = np.linalg.inv(conversion)
        bind = [np.asarray(matrix) for matrix in runtime_world_matrices(profile)]
        rest_inverse = [np.linalg.inv(np.asarray(rig.data.bones[joint['name']].matrix_local)) for joint in profile['joints']]
        records = correspondence(scene, rig, profile, conversion, bind, geometry)
        for name in records:
            obj = bpy.data.objects[name]
            if len(obj.modifiers) != 1 or obj.modifiers[0].type != 'ARMATURE' or obj.modifiers[0].object != rig or not obj.modifiers[0].show_viewport or not obj.modifiers[0].show_render:
                raise ValueError('Selected source must evaluate exactly its rigid armature')

        def evaluate(name, tick):
            bases = sample(rig, bpy.data.actions[name], tick)
            matrices = [conversion @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[joint['name']].matrix) @ rest_inverse[joint['index']] @ inverse @ bind[joint['index']] for joint in profile['joints']]
            graph, points = bpy.context.evaluated_depsgraph_get(), {}
            for object_name in records:
                obj = bpy.data.objects[object_name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    if len(mesh.vertices) != len(records[object_name]['owners']) or len(mesh.polygons) != len(bpy.data.objects[object_name].data.polygons):
                        raise ValueError('Evaluated source topology differs')
                    matrix = conversion @ np.asarray(obj.matrix_world)
                    points[object_name] = np.asarray([(matrix @ np.asarray((*vertex.co, 1.)))[:3] for vertex in mesh.vertices])
                finally:
                    obj.to_mesh_clear()
            return bases, matrices, points

        def floor(points):
            return min(float(points_array[:, 1].min()) * size for points_array in points.values())

        def soles(points):
            return {index: min(float(points[name][row['owners'] == index, 1].min()) * size for name, row in records.items() if np.any(row['owners'] == index)) for index in (19, 24)}

        def packed(matrices):
            points = {}
            for name, row in records.items():
                points[name] = np.empty((len(row['owners']), 3))
                for index in sorted(set(row['owners'])):
                    mask = row['owners'] == index
                    points[name][mask] = transform(row['packed_local'][mask], matrices[index])
            return points

        def point_error(a, b):
            return max(float(np.linalg.norm(a[name] - b[name], axis=1).max()) * size for name in a)

        idle_basis, unused, idle_source = evaluate(bindings['IDLE']['action'], 0)
        idle_feet = {side: rig.pose.bones['foot.' + side].matrix.copy() for side in 'LR'}
        idle_tracks = decode_tracks((package / 'animations/IDLE.bin').read_bytes(), 26)
        idle_world = worlds(idle_tracks, 0, profile)
        idle_native = packed(idle_world)
        source_floor, native_floor = floor(idle_source), floor(idle_native)
        source_soles, native_soles = soles(idle_source), soles(idle_native)
        maxima = dict(motion=0., evaluated=0., skin=0., rounding=0., fixed=0., carry=0., support=0., foot_matrix=0.)
        minimum_floor = math.inf
        result['actual_resource_headers'] = {}
        for slot, spec in MENU.items():
            name = author['actions'][slot]['action']
            action = bpy.data.actions[name]
            binary = (args.study_dir / 'animations' / (slot + '.bin')).read_bytes()
            again, entry = export_action(profile, rig, action, loop=spec['loop'])
            if again != binary or entry != author['actions'][slot]['report'] or hashlib.sha256(binary).hexdigest() != author['actions'][slot]['sha256'] or [[marker.name, marker.frame] for marker in action.pose_markers] != author['actions'][slot]['markers']:
                raise ValueError('Exact saved new entrance source/native/report/markers required: ' + slot)
            tracks = decode_tracks(binary, 26)
            header = FT.load(fighter, binary, FT.first_pointer_head(binary), 1)
            if header['entries'] != 26 or header['frames'] != spec['duration'] + 1 or header['loop'] != spec['loop'] or header['names'] != ['joint_%02d' % index for index in range(25)] or header['note'] != '26 entries, the flags 00000001 give 25 joints':
                raise ValueError('Measured ordinary25/owned26-pointer entrance proposal differs: ' + slot)
            result['actual_resource_headers'][slot] = dict(pointer_entries=26, consumed_body_joints=25, frames=header['frames'], loop=header['loop'], no_hidden_root=True, owned_flag1_still_requires_compiled_proof=True)
            unused, unused, first_source = evaluate(name, 0)
            first_native = packed(worlds(tracks, 0, profile))
            unused, unused, final_source = evaluate(name, spec['duration'])
            final_native = packed(worlds(tracks, spec['duration'], profile))
            for quarter in range(spec['duration'] * 4 + 1):
                tick = quarter / 4
                bases, source_world, points = evaluate(name, tick)
                native_world = worlds(tracks, tick, profile)
                native_points = packed(native_world)
                parity = actual_parity(records, points, source_world, native_world, size)
                rounding = max(float(np.linalg.norm(transform(row['source_local'][row['owners'] == index], source_world[index]) - transform(row['packed_local'][row['owners'] == index], source_world[index]), axis=1).max()) * size for row in records.values() for index in set(row['owners']))
                motion = max(float(np.linalg.norm(transform(points_array, source_world[index]) - transform(points_array, native_world[index]), axis=1).max()) * size for index, points_array in clouds.items())
                theoretical = math.sqrt(3) / 2 * size
                if motion > 2 or parity['actual_evaluated_source_packed_vertex_default'] > 2:
                    result['violations'].append(dict(kind='unchanged_strict2_motion_AND_TOTAL_evaluated', slot=slot, tick=tick, motion=motion, **parity))
                if rounding > theoretical + 1e-5:
                    raise ValueError('Independent theoretical grid bound failed; strict TOTAL2 is unchanged')
                fixed = 0.
                for joint in profile['joints']:
                    values = unpack_pose(tracks[joint['index']].sample(tick))
                    if any(abs(value - 1) > 1e-6 for value in values[6:]):
                        raise ValueError('Entrance study scales a native bone')
                    if joint['index'] not in profile['authoring']['translation_joints']:
                        fixed = max(fixed, float(np.abs(np.asarray(values[3:6]) - joint['bind_local']['translation']).max()))
                    if joint['name'] not in CHANGED and (max(abs(bases[joint['name']][r][c] - idle_basis[joint['name']][r][c]) for r in range(4) for c in range(4)) > 2e-5 or tracks[joint['index']].sample(tick) != idle_tracks[joint['index']].sample(0)):
                        result['violations'].append(dict(kind='closed_hand_or_unrelated_source_native_channel_changed', slot=slot, tick=tick, joint=joint['name']))
                carry = float(np.abs(native_world[0][[0, 2], 3] - idle_world[0][[0, 2], 3]).max())
                sf, nf = floor(points) - source_floor, floor(native_points) - native_floor
                ss, ns = soles(points), soles(native_points)
                support = max(*(abs(ss[index] - source_soles[index]) for index in ss), *(abs(ns[index] - native_soles[index]) for index in ns))
                if fixed > .1251 or carry > .25 or sf < -2 or nf < -2 or support > 2:
                    result['violations'].append(dict(kind='unchanged_fixed_carry_floor_sole', slot=slot, tick=tick, fixed=fixed, carry=carry, source_floor=sf, native_floor=nf, support=support))
                foot_error = max(abs(rig.pose.bones['foot.' + side].matrix[r][c] - idle_feet[side][r][c]) for side in 'LR' for r in range(4) for c in range(4))
                if foot_error > 2e-5:
                    result['violations'].append(dict(kind='unchanged_actual_source_fixed_feet', slot=slot, tick=tick, error=foot_error))
                reach = {}
                for side, indices in (('L', (4, 5, 6)), ('R', (10, 11, 12))):
                    upper, lower, hand = [rig.pose.bones[part + '.' + side] for part in ('upper_arm', 'forearm', 'hand')]
                    a, b, distance = (lower.head - upper.head).length, (hand.head - lower.head).length, (hand.head - upper.head).length
                    ra, rb = (lower.bone.head_local - upper.bone.head_local).length, (hand.bone.head_local - lower.bone.head_local).length
                    u, l, h = [native_world[index][:3, 3] for index in indices]
                    na, nb, nd = float(np.linalg.norm(l - u)), float(np.linalg.norm(h - l)), float(np.linalg.norm(h - u))
                    sr = min(a + b - distance, distance - abs(a - b))
                    nr = min(na + nb - nd, nd - abs(na - nb)) / float(np.linalg.norm(conversion[:3, 0]))
                    if max(abs(a - ra), abs(b - rb)) > 5e-5 or distance < abs(ra - rb) - 1e-6 or distance > ra + rb + 1e-6 or sr < -1e-6 or nr < -1e-6:
                        result['violations'].append(dict(kind='unchanged_source_native_fixed_links_reach', slot=slot, tick=tick, side=side, source_lengths_m=[a, b], rest_lengths_m=[ra, rb], source_reserve_m=sr, native_reserve_m=nr))
                    reach[side] = dict(source_reserve_m=sr, native_reserve_m=nr)
                for box in boxes:
                    comparison = region_comparison(box, source_world, native_world, clouds, inherited['maximum_signed_joint_local_exposure_native'][str(box['engine_joint'])])
                    result['hurtbox_coverage'].append(dict(slot=slot, tick=tick, **comparison))
                    if not comparison['within_unchanged_inherited_envelope']:
                        result['violations'].append(dict(kind='unchanged_qualified_inherited_air_region', slot=slot, tick=tick, **comparison))
                result['quarter_samples'].append(dict(slot=slot, tick=tick, motion_error_native=motion, rounding_native=rounding, source_floor_native=sf, native_floor_native=nf, maximum_source_native_sole_delta_native=support, fixed_link_error_native=fixed, carry_native=carry, source_fixed_foot_matrix_error=foot_error, arm_reach=reach, **parity))
                for key, value in dict(motion=motion, evaluated=parity['actual_evaluated_source_packed_vertex_default'], skin=parity['actual_evaluated_source_rigid_error_native'], rounding=rounding, fixed=fixed, carry=carry, support=support, foot_matrix=foot_error).items():
                    maxima[key] = max(maxima[key], value)
                minimum_floor = min(minimum_floor, sf, nf)
                target = None
                if spec['loop'] and tick in (0, spec['duration']):
                    target = first_source, first_native, 'exact_loop_endpoint'
                elif not spec['loop'] and tick >= spec['duration'] - 6:
                    target = final_source, final_native, 'exact_last6_tick_held_terminal_NOT_Idle'
                if target:
                    se, ne = point_error(points, target[0]), point_error(native_points, target[1])
                    result['pose_joins'].append(dict(slot=slot, frame=tick, kind=target[2], actual_evaluated_source_delta_native=se, actual_packed_delta_native=ne))
                    if se > .003 or ne > 1e-7:
                        result['violations'].append(dict(kind=target[2], slot=slot, tick=tick, source=se, native=ne))
        result['source_lifecycle_joins'] = []
        for left, lt, right, rt, kind in (
            (bindings['IDLE']['action'], 0, author['actions']['ENTRY_START']['action'], 0, 'Idle0_to_Start0'),
            (author['actions']['ENTRY_START']['action'], 90, author['actions']['ENTRY_END']['action'], 0, 'Start90_to_End0'),
            (author['actions']['ENTRY_END']['action'], 30, bindings['IDLE']['action'], 0, 'End30_to_Idle0')):
            unused, unused, a = evaluate(left, lt)
            unused, unused, b = evaluate(right, rt)
            se = point_error(a, b)
            def at(name, t):
                if name == bindings['IDLE']['action']:
                    return packed(worlds(idle_tracks, t, profile))
                slot = next(k for k, v in author['actions'].items() if v['action'] == name)
                return packed(worlds(decode_tracks((args.study_dir / 'animations' / (slot + '.bin')).read_bytes(), 26), t, profile))
            ne = point_error(at(left, lt), at(right, rt))
            result['source_lifecycle_joins'].append(dict(kind=kind, source=se, packed=ne, native_constructor_clock_not_claimed=True))
            if se > .003 or ne > 1e-7:
                result['violations'].append(dict(kind=kind, source=se, packed=ne))
        counts = sample_counts()
        if counts != dict(integer_poses=122, quarter_poses=482, contact_poses=20) or len(result['quarter_samples']) != 482 or len(result['hurtbox_coverage']) != 5302 or len(result['pose_joins']) != 50 or compare(contract, snapshot()) or sha(source) != author['candidate_sha256'] or any(sha(package / name) != value for name, value in author['baseline97_files'].items()):
            raise ValueError('Complete482/5302/50holds+3joins/source60/canonical97 preservation required')
        if baseline_guard(package)['RAW']!=author['baseline97_files']:
            raise ValueError('Current97/priorstudy changed during fresh audit')
        result.update(pass_all=not result['violations'], candidate_sha256=sha(source), authoring_sha256=sha(args.study_dir / 'authoring.json'), current_public97_manifest_sha256=view['RAW']['export-manifest.json'],complete_previous_visual_HOLD_sha256=D.FULL_REVIEW_SHA, model_sha256=sha(package / 'character.bin'), profile_sha256=sha(package / 'profile.json'), original60_actions_current59_native_reexports_and97_files_exact=True,source_Actions=62,protected_historical_unbound_RUN_native_exact=True, actual_native_faces=741, selected_diffuse_payloads=32,
            quarter_pose_count=482, hurtbox_rows=5302, maxima=maxima, minimum_ground_floor_native=minimum_floor,
            inherited_envelope='Exact qualified11-air-route regional exposure; no candidate-derived envelope or full-skin coverage claim', inherited_hurt_descriptor_sha256=hashlib.sha256(raw_hurt).hexdigest(),
            source_saved=False, source_gameplay_physics_or_native_entrance_screen_staging_not_claimed=True, live_gameplay_verified=False)
        save()
        if not result['pass_all']:
            raise ValueError('Strict entrance audit failed; complete violations retained')
        print(json.dumps(dict(pass_all=True, quarters=482, hurt_regions=5302, maxima=maxima)), flush=True)
    except BaseException as error:
        result['error'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
        save()
        raise


if __name__ == '__main__':
    main()
