"""Unexecuted complete classic menu source/native geometry and held-pose audit.

Mundo retains motion2 plus independently bounded integer packing and measured
skin. Evaluated error is recorded separately; it is not mislabeled TOTAL2.
"""
import argparse
from collections import Counter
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

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.source_contract import snapshot, compare
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.audit_taunt import worlds, transform
from scripts.drmundo.native_recovery import local
from scripts.drmundo.entrance_study_data_v1 import MENU, CHANGED
from scripts.drmundo.taunt_pose import channels
from scripts.drmundo.entrance_study_v2 import baseline265
PACKAGE = ROOT / 'extra_characters/DrMundo'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder, output = args.study_dir.resolve(), args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(pass_all=False, quarters=[], hurtbox_coverage=[], joins=[], violations=[])

    def save():
        (output / 'source-native-entrance-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        author = read(folder / 'authoring.json')
        source = Path(author['candidate'])
        baseline = author['baseline265_RAW']
        if baseline!=baseline265():raise ValueError('Exact current265 baseline differs')
        if author['author_helper_sha256']!=sha(ROOT/'scripts/drmundo/author_entrance_study_v2.py') or not author['pass_all'] or not author['saved_reload_passed'] or len(baseline) != 265 or sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / name) != value for name, value in baseline.items()):
            raise ValueError('Actual saved candidate and unchanged canonical265 required')
        profile = read(PACKAGE / 'profile.json')
        main = (PACKAGE / 'main.bin').read_bytes()
        size = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
        fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin', main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'], char_int_head=profile['donor']['character']['table_head'])
        detail = fighter.details['hi']
        geometry, unused = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(joint.index, joint.dl) for joint in detail['joints']])
        if len(geometry.tris) != 5295:
            raise ValueError('Actual selected5295-face classic body required')
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']

        def original_guard():
            contract = snapshot()
            actual = fingerprints(contract)
            original = json.loads(scene['drmundo_entrance_original_source_contract'])
            if fingerprints(original) != author['preserved59_fingerprints'] or compare(original, contract):
                raise ValueError('Original complete persistent source contract differs')
            for kind, rows in author['saved59_fingerprints'].items():
                if any(actual[kind].get(name) != value for name, value in rows.items()):
                    raise ValueError('An original source record changed: ' + kind)
            if len(bpy.data.actions) != 61 or author['old59_markers'] != {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers] for name in author['old59_markers']}:
                raise ValueError('Exact59 old/61 total Actions and old marker sets required')

        original_guard()
        obj = bpy.data.objects['DrMundo_Riot_import']
        mesh = obj.data
        used = sorted({index for face in mesh.polygons for index in face.vertices})
        positions = {index: at for at, index in enumerate(used)}
        names = {joint['name']: joint['index'] for joint in profile['joints']}
        bind = runtime_world_matrices(profile)
        conversion = np.eye(4)
        conversion[:3, :3] = profile['authoring_to_runtime']
        inverse = np.linalg.inv(conversion)
        rest_inverse = [np.linalg.inv(np.asarray(rig.data.bones[joint['name']].matrix_local)) for joint in profile['joints']]
        owners, floats, integers = {}, {}, {}
        native_clouds = {}
        for triangle in geometry.tris:
            native_clouds.setdefault(triangle.corners[0][0], set()).update(tuple(corner[1]) for corner in triangle.corners)
        for index in used:
            vertex = mesh.vertices[index]
            groups = [group for group in vertex.groups if group.weight > 1e-6]
            if len(groups) != 1 or abs(groups[0].weight - 1) > 1e-6:
                raise ValueError('Actual classic rigid single-bone skin required')
            owner = names[obj.vertex_groups[groups[0].group].name]
            point = tuple(bind[owner].inverted() @ Matrix(profile['authoring_to_runtime']).to_4x4() @ obj.matrix_world @ vertex.co)
            rounded = tuple(round(value) for value in point)
            if rounded not in native_clouds.get(owner, set()):
                raise ValueError('Source vertex lacks an actual native counterpart')
            owners[index], floats[index], integers[index] = owner, point, rounded
        source_faces = Counter()
        held_faces = Counter()
        attribute = mesh.attributes['ClassicSourceWeapon']
        for face in mesh.polygons:
            if len(face.vertices) != 3 or len({owners[index] for index in face.vertices}) != 1:
                raise ValueError('Actual source topology or rigid face owner differs')
            key = (owners[face.vertices[0]], tuple(sorted(integers[index] for index in face.vertices)))
            source_faces[key] += 1
            if attribute.data[face.index].value:
                held_faces[key] += 1
        actual_faces = Counter((triangle.corners[0][0], tuple(sorted(tuple(corner[1]) for corner in triangle.corners))) for triangle in geometry.tris)
        if source_faces != actual_faces or sum(held_faces.values()) != 104:
            raise ValueError('All5295 source/native faces and104 held faces must match')
        body_clouds = {}
        remaining = held_faces.copy()
        for triangle in geometry.tris:
            owner = triangle.corners[0][0]
            points = [tuple(corner[1]) for corner in triangle.corners]
            key = (owner, tuple(sorted(points)))
            if remaining[key]:
                remaining[key] -= 1
            else:
                body_clouds.setdefault(owner, set()).update(points)
        body_clouds = {owner: np.asarray(sorted(points), float) for owner, points in body_clouds.items()}
        groups = {owner: np.asarray([positions[index] for index in used if owners[index] == owner], int) for owner in set(owners.values())}
        float_groups = {owner: np.asarray([floats[index] for index in used if owners[index] == owner], float) for owner in groups}
        integer_groups = {owner: np.asarray([integers[index] for index in used if owners[index] == owner], float) for owner in groups}

        def rigid(matrices, rounded):
            points = np.empty((len(used), 3))
            for owner, indices in groups.items():
                points[indices] = transform((integer_groups if rounded else float_groups)[owner], matrices[owner])
            return points

        def skin():
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            data = evaluated.to_mesh()
            try:
                if len(data.vertices) != len(mesh.vertices) or len(data.polygons) != len(mesh.polygons):
                    raise ValueError('Actual evaluated topology differs')
                world = conversion @ np.asarray(evaluated.matrix_world)
                return np.asarray([(world @ np.asarray((*data.vertices[index].co, 1.)))[:3] for index in used])
            finally:
                evaluated.to_mesh_clear()

        def sample(name, tick):
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis = Matrix.Identity(4)
            action = bpy.data.actions[name]
            rig.animation_data.action, rig.animation_data.action_slot = action, action.slots[0]
            whole = math.floor(tick)
            scene.frame_set(whole, subframe=tick - whole)
            bpy.context.view_layer.update()
            return [conversion @ np.asarray(rig.matrix_world) @ np.asarray(rig.pose.bones[joint['name']].matrix) @ rest_inverse[joint['index']] @ inverse @ np.asarray(bind[joint['index']]) for joint in profile['joints']]

        idle_name = read(PACKAGE / 'animation_sources.json')['bindings']['IDLE']['action']
        idle = sample(idle_name, 0)
        idle_channels, idle_skin = channels(rig), skin()
        idle_tracks = decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26)
        idle_native = worlds(idle_tracks, 0, profile)
        idle_unused = idle_tracks[25].sample(0)
        idle_packed = rigid(idle_native, True)
        source_floor, packed_floor = idle_skin[:, 1].min(), idle_packed[:, 1].min()
        boxes = []
        hurt_raw = main[profile['engine']['attribute_offset'] + 0x104:profile['engine']['attribute_offset'] + 0x104 + 11 * 36]
        for at, declared in enumerate(read(PACKAGE / 'classic-integration.json')['body_hurtboxes']):
            joint, placement, grabbable, *values = struct.unpack_from('>3i6f', hurt_raw, at * 36)
            if joint != declared['engine_joint']:
                raise ValueError('Actual eleven hurtbox joint attribution differs')
            boxes.append((joint, np.asarray(values[:3]), np.asarray(values[3:]) / 2, declared['source_body_joints']))
        maxima = dict(motion=0., evaluated=0., skin=0., grid=0., fixed=0., carry=0., lower_world=0., quarter_angle=0., local_rotation=0., local_translation=0.)
        grid_bound = math.sqrt(3) / 2 * size
        for slot, spec in MENU.items():
            binary = (folder / 'animations' / (slot + '.bin')).read_bytes()
            again, report = export_action(profile, rig, bpy.data.actions[spec['action']], loop=spec['loop'])
            decoded = FT.load(fighter, binary, 0, 1)
            if again != binary or report != author['new_animation_reports'][slot]['report'] or (decoded['frames'], decoded['loop'], decoded['entries']) != (spec['duration_ticks'] + 1, spec['loop'], 26) or FT.joint_order(fighter, 1) != list(range(4, 29)):
                raise ValueError('Actual source export/ordinary25 layout differs: ' + slot)
            tracks = decode_tracks(binary, 26)
            for tick in range(spec['duration_ticks'] + 1):
                for index in range(25):
                    actual = [decoded['values'][f'joint_{index:02d}'][key][tick] for key in ('rx', 'ry', 'rz', 'tx', 'ty', 'tz', 'sx', 'sy', 'sz')]
                    if max(abs(a - b) for a, b in zip(actual, unpack_pose(tracks[index].sample(tick)))) > 1e-5:
                        raise ValueError('Independent native integer decoder differs')
            reference_tick = 0 if spec['loop'] else spec.get('held_from', spec['duration_ticks'])
            reference_source = sample(spec['action'], reference_tick)
            reference_skin = skin()
            reference_packed = rigid(worlds(tracks, reference_tick, profile), True)
            previous = None
            for step in range(spec['duration_ticks'] * 4 + 1):
                tick = step / 4
                native, src = worlds(tracks, tick, profile), sample(spec['action'], tick)
                source_skin, source_float, source_rounded, packed = skin(), rigid(src, False), rigid(src, True), rigid(native, True)
                errors = {name: np.linalg.norm(a - b, axis=1) * size for name, a, b in (('skin', source_skin, source_float), ('grid', source_float, source_rounded), ('motion', source_rounded, packed), ('evaluated', source_skin, packed))}
                current = channels(rig)
                if any(current[name] != value for name, value in idle_channels.items() if name not in CHANGED) or any(current[name]['location'] != value['location'] or current[name]['scale'] != value['scale'] for name, value in idle_channels.items()):
                    raise ValueError('Unchanged lower/hand/link/scale channels differ')
                lower = max(float(np.abs(src[joint['index']] - idle[joint['index']]).max()) for joint in profile['joints'] if joint['name'] in ('pelvis', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'))
                carry = max(float(np.abs(native[index][[0, 2], 3] - idle_native[index][[0, 2], 3]).max()) for index in (0, 1))
                fixed = max(float(np.abs(np.asarray(unpack_pose(tracks[joint['index']].sample(tick))[3:6]) - joint['bind_local']['translation']).max()) for joint in profile['joints'] if joint['index'] not in profile['authoring']['translation_joints'])
                angle = 0. if previous is None else max(math.acos(float(np.clip((np.trace(previous[index][:3, :3].T @ src[index][:3, :3]) - 1) / 2, -1, 1))) for index in range(26))
                previous = src
                floor = min(float(source_skin[:, 1].min() - source_floor), float(packed[:, 1].min() - packed_floor)) * size
                feet = max(float(np.abs(source_skin[groups[index], 1] - idle_skin[groups[index], 1]).max()) * size for index in (19, 24))
                if max(errors['motion']) > 2 or max(errors['skin']) > .003 or max(errors['grid']) > grid_bound + 1e-5 or np.any(errors['evaluated'] > errors['motion'] + errors['grid'] + errors['skin'] + 1e-5) or lower > 2e-6 or carry > .25 or fixed > .1251 or floor < -2 or feet > 2 or angle >= .5:
                    result['violations'].append(dict(slot=slot, tick=tick, kind='source_native_motion_grid_skin_plant_continuity'))
                local_rotation = local_translation = 0.
                if tracks[25].sample(tick) != idle_unused:
                    raise ValueError('Unused compatibility29 track changed')
                for index in range(26):
                    values = unpack_pose(tracks[index].sample(tick))
                    if any(abs(value - 1) > 1e-6 for value in values[6:]):
                        raise ValueError('Joint scale changed')
                    parent = profile['joints'][index]['parent']
                    source_local = src[index] if parent is None else np.linalg.inv(src[parent]) @ src[index]
                    native_local = np.asarray(local(values))
                    local_rotation = max(local_rotation, math.acos(float(np.clip((np.trace(source_local[:3, :3].T @ native_local[:3, :3]) - 1) / 2, -1, 1))))
                    local_translation = max(local_translation, float(np.abs(source_local[:3, 3] - native_local[:3, 3]).max()))
                if local_rotation > .01201 or local_translation > .1252:
                    result['violations'].append(dict(slot=slot, tick=tick, kind='unchanged_local_packing', rotation=local_rotation, translation=local_translation))
                for joint, center, half, children in boxes:
                    ni, si = np.linalg.inv(native[joint - 4]), np.linalg.inv(src[joint - 4])
                    outside = max(float((np.abs(transform(body_clouds[child - 4], ni @ native[child - 4]) - center) - half).max()) for child in children if child - 4 in body_clouds)
                    source_outside = max(float((np.abs(transform(body_clouds[child - 4], si @ src[child - 4]) - center) - half).max()) for child in children if child - 4 in body_clouds)
                    result['hurtbox_coverage'].append(dict(slot=slot, tick=tick, engine_joint=joint, native_outside=outside, source_outside=source_outside))
                    if max(outside, source_outside) > 0:
                        result['violations'].append(dict(slot=slot, tick=tick, kind='unchanged_body_hurtbox', engine_joint=joint))
                row = dict(slot=slot, tick=tick, **{name: float(value.max()) for name, value in errors.items()}, fixed=fixed, carry=carry, lower_world=lower, quarter_angle=angle, floor=floor, feet=feet, local_rotation=local_rotation, local_translation=local_translation)
                result['quarters'].append(row)
                for key in maxima:
                    maxima[key] = max(maxima[key], row[key])
                join = (spec['loop'] and tick in (0, spec['duration_ticks'])) or ('neutral_from' in spec and tick >= spec['neutral_from']) or ('held_from' in spec and tick >= spec['held_from'])
                if join:
                    target_skin = idle_skin if 'neutral_from' in spec else reference_skin
                    target_packed = idle_packed if 'neutral_from' in spec else reference_packed
                    se = float(np.linalg.norm(source_skin - target_skin, axis=1).max()) * size
                    ne = float(np.linalg.norm(packed - target_packed, axis=1).max()) * size
                    result['joins'].append(dict(slot=slot, tick=tick, source_mesh_error=se, native_mesh_error=ne))
                    if se > .003 or ne > 2:
                        result['violations'].append(dict(slot=slot, tick=tick, kind='actual_mesh_loop_neutral_or_terminal_hold', source=se, native=ne))
        original_guard()
        if sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / name) != value for name, value in baseline.items()):
            raise ValueError('Read-only source audit changed canonical/source inputs')
        result.update(pass_all=not result['violations'], source_sha256=sha(source), authoring_sha256=sha(folder / 'authoring.json'), maxima=maxima, model_sha256=sha(PACKAGE / 'character.bin'), profile_sha256=sha(PACKAGE / 'profile.json'), actual_faces=5295, actual_held_faces=104, default_size_applied_once=size, independent_integer_grid_bound_native=grid_bound, quarter_count=len(result['quarters']), hurtbox_rows=len(result['hurtbox_coverage']), joint_order=list(range(4, 29)), all59_old_source_records_and265_RAW_exact=True, source_saved=False, native_compiled_visual_and_install_pending=True)
        if result['quarter_count']!=482 or result['hurtbox_rows']!=5302:raise ValueError('Complete482 quarters/all11 hurt regions required')
        save()
        if not result['pass_all']:
            raise ValueError('Classic source menu geometry failed; preserve actual complete violations')
        print(json.dumps(dict(pass_all=True, quarters=result['quarter_count'], maxima=maxima)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        (output/'exception.txt').write_text(result['exception'],encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()

