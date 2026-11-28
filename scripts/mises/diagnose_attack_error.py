"""Read-only finite decomposition of the actual failed879 skin/hurtbox witnesses.

Separates evaluated rigid-skin FK, native codec interpolation, and vertex
rounding. Verifies native attribute/joint/axis/Size mapping before interpreting
the preexisting Idle hurtbox gap. No poses, curves, weights or bounds change.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import gamedata as GD
from scripts.mises.source_contract import PACKAGE, sha
from scripts.mises.audit_packed_motion import worlds
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices

CASES = [('IDLE', 0.), ('UTILT', 7.), ('UTILT', 7.25), ('UTILT', 7.5),
         ('UTILT', 7.75), ('UTILT', 8.), ('DTILT', 9.)]


def transform(points, matrix, size):
    return size * (points @ matrix[:3, :3].T + matrix[:3, 3])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve actual finite diagnosis attempts')
    author = json.loads((study / 'authoring.json').read_text())
    source = Path(author['candidate'])
    if sha(source) != '4f10f05c041e603cbb59e67f77998270b10445de1298b89ee05330731e25e1b2' or \
            sha(source) != author['candidate_sha256']:
        raise ValueError('Actual unchanged seven-normal source study required')
    before = author['complete_package_RAW_before']
    if any(sha(PACKAGE / n) != h for n, h in before.items()):
        raise ValueError('Actual registered9/full27 physical baseline changed')
    profile = load_profile(PACKAGE / 'profile.json')
    donor = profile['donor']
    fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
        donor['main']['table_head'], donor['main']['resource_head'], donor['character']['table_head'])
    if fighter.attr != profile['engine']['attribute_offset']:
        raise ValueError('Automatic native attribute offset disagrees with the actual own profile')
    size = struct.unpack_from('>f', fighter.main, fighter.attr)[0]
    if size != author['actual_book']['actual_default_size']:
        raise ValueError('Actual native Size differs from the protected own contract')
    boxes = GD.read_hurtboxes(fighter.main, fighter.attr)
    raw_boxes = []
    for order in range(11):
        field = fighter.attr + GD.HURTBOX_OFF + GD.HURTBOX_SIZE * order
        engine, placement, grabbable = struct.unpack_from('>iii', fighter.main, field)
        if engine == -1:
            continue
        body = engine - 4
        if profile['joints'][body]['engine_id'] != engine:
            raise ValueError('Native engine hurtbox index disagrees with the profile mapping')
        raw_boxes.append(dict(order=order, raw_native_engine_joint=engine,
            mapped_profile_joint=body, mapped_name=profile['joints'][body]['name'],
            offset=list(struct.unpack_from('>3f', fighter.main, field + 12)),
            full_width_size=list(struct.unpack_from('>3f', fighter.main, field + 24))))
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse = conversion.inverted()
    bind = runtime_world_matrices(profile)
    rest_inverse = [rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
    owners = {j['name']: j['index'] for j in profile['joints']}
    mapping = []
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        for vertex in obj.data.vertices:
            weights = [(obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups if g.weight > 1e-6]
            if len(weights) != 1 or weights[0][1] != 1.:
                raise ValueError('Actual native/source rigidity differs from the failed879 case')
            owner = owners[weights[0][0]]
            point = np.array(bind[owner].inverted() @ conversion @ obj.matrix_world @ vertex.co)
            mapping.append((obj.name, vertex.index, owner, point))
    body_indices = [i for i, row in enumerate(mapping) if row[0] != author['actual_book']['source_object']]
    cases, idle_per_vertex_gaps = [], None
    for slot, frame in CASES:
        path = PACKAGE / 'animations/IDLE.bin' if slot == 'IDLE' else study / 'animations' / (slot + '.bin')
        if slot != 'IDLE' and sha(path) != author['animation_reports'][slot]['sha256']:
            raise ValueError('Actual failed879 native reference changed')
        tracks = decode_tracks(path.read_bytes(), 26)
        action = bpy.data.actions['MISES_' + slot]
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(math.floor(frame), subframe=frame % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated_rig = rig.evaluated_get(graph)
        true_world = [conversion @ evaluated_rig.pose.bones[j['name']].matrix @ rest_inverse[j['index']] @ inverse @ bind[j['index']]
                      for j in profile['joints']]
        encoded_world = worlds(tracks, frame, profile)
        evaluated = {}
        for name in {row[0] for row in mapping}:
            obj = bpy.data.objects[name].evaluated_get(graph)
            mesh = obj.to_mesh()
            try:
                evaluated[name] = np.array([tuple(size * (conversion @ obj.matrix_world @ v.co)) for v in mesh.vertices])
            finally:
                obj.to_mesh_clear()
        source_points = np.array([evaluated[name][index] for name, index, owner, point in mapping])
        true_fk = np.array([transform(point, np.array(true_world[owner]), size) for name, index, owner, point in mapping])
        codec = np.array([transform(point, np.array(encoded_world[owner]), size) for name, index, owner, point in mapping])
        rounded = np.array([transform(np.rint(point), np.array(encoded_world[owner]), size) for name, index, owner, point in mapping])
        components = dict(rigid_skin=source_points - true_fk, codec=true_fk - codec,
                          vertex_rounding=codec - rounded, full=source_points - rounded)
        if not np.allclose(components['rigid_skin'] + components['codec'] + components['vertex_rounding'], components['full'], atol=1e-8):
            raise ValueError('Actual vector error decomposition does not close')
        worst = int(np.linalg.norm(components['full'], axis=1).argmax())
        name, index, owner, point = mapping[worst]
        joint_errors = []
        for joint in profile['joints']:
            i, parent = joint['index'], joint['parent']
            local = true_world[i] if parent is None else true_world[parent].inverted() @ true_world[i]
            packed = unpack_pose(tracks[i].sample(frame))
            source_euler = local.to_euler('XYZ', Euler(packed[:3], 'XYZ'))
            encoded_rotation = Euler(packed[:3], 'XYZ').to_matrix()
            rotation_error = max(abs(local[r][c] - encoded_rotation[r][c]) for r in range(3) for c in range(3))
            joint_errors.append(dict(joint=i, name=joint['name'], source_compatible_native_Euler=list(source_euler),
                encoded_native_Euler=list(packed[:3]), source_local_translation=list(local.translation),
                encoded_native_translation=list(packed[3:6]), local_rotation_matrix_error=rotation_error))
        gaps = {label: hurtbox_distance(cloud[body_indices], encoded_world, boxes, size)
                for label, cloud in [('source', source_points), ('codec_unrounded', codec), ('actual_packed', rounded)]}
        if idle_per_vertex_gaps is None:
            idle_per_vertex_gaps = gaps['source'].copy()
        increase = gaps['source'] - idle_per_vertex_gaps
        increase_index = int(increase.argmax())
        increase_name, increase_vertex, increase_owner, _ = mapping[body_indices[increase_index]]
        gap_index = int(gaps['source'].argmax())
        original_index = body_indices[gap_index]
        gap_name, gap_vertex, gap_owner, _ = mapping[original_index]
        gap_point = source_points[original_index]
        box_witness = []
        for box, raw in zip(boxes, raw_boxes):
            matrix = np.asarray(encoded_world[box['joint']])
            inv = np.linalg.inv(matrix)
            p = inv[:3, :3] @ (gap_point / size) + inv[:3, 3]
            center, half = np.array(box['offset']), np.array(box['size']) / 2
            nearest = np.clip(p, center - half, center + half)
            distance = float(np.linalg.norm(matrix[:3, :3] @ (p - nearest)) * size)
            box_witness.append(dict(**raw, actual_local_point=p.tolist(), actual_half_extents=half.tolist(),
                distance_to_box_after_Size_once=distance, distance_before_Size=distance / size))
        cases.append(dict(slot=slot, frame=frame, actual_native_BIN_sha256=sha(path),
            maximum_component_errors_native={k: float(np.linalg.norm(v, axis=1).max()) for k, v in components.items()},
            worst_full_vertex=dict(object=name, vertex=index, owner=owner, owner_name=profile['joints'][owner]['name'],
                source_position=source_points[worst].tolist(), true_FK_position=true_fk[worst].tolist(),
                encoded_unrounded_position=codec[worst].tolist(), actual_packed_position=rounded[worst].tolist(),
                component_vectors_native={k: v[worst].tolist() for k, v in components.items()}),
            local_joint_rotation_witnesses=sorted(joint_errors, key=lambda r: r['local_rotation_matrix_error'], reverse=True)[:6],
            body_hurtbox_maximum_gaps_native={k: float(v.max()) for k, v in gaps.items()},
            maximum_same_body_vertex_hurtbox_gap_increase_over_actual_Idle=float(increase.max()),
            hurtbox_gap_increase_witness=dict(object=increase_name, vertex=increase_vertex,
                owner=increase_owner, name=profile['joints'][increase_owner]['name'],
                original_Idle_gap_native=float(idle_per_vertex_gaps[increase_index]),
                current_gap_native=float(gaps['source'][increase_index])),
            worst_source_hurtbox_vertex=dict(object=gap_name, vertex=gap_vertex, owner=gap_owner,
                owner_name=profile['joints'][gap_owner]['name'], actor_native_point=gap_point.tolist(),
                nearest_and_all_actual_box_witnesses=sorted(box_witness, key=lambda r: r['distance_to_box_after_Size_once']))))
    if sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / n) != h for n, h in before.items()):
        raise ValueError('Read-only diagnosis changed actual source/physical27 baseline')
    primary = ROOT / 'artifacts/cu_chulainn/research/native/ftmanager.c'
    report = dict(schema='mises-actual879-finite-rigid-codec-rounding-hurtbox-diagnosis-v1',
        diagnostic_completed=True, actual_source_sha256=author['candidate_sha256'], registered_resources=9,
        physical_package_files=27, actual_rigid_vertices=len(mapping), actual_attribute_offset=fighter.attr,
        profile_attribute_offset=profile['engine']['attribute_offset'], actual_default_Size=size,
        authoring_to_native=profile['authoring_to_runtime'], raw_engine_joints_match_profile_after_minus4=True,
        primary_half_size_source=str(primary), primary_half_size_source_sha256=sha(primary),
        primary_half_size_lines=[829, 843], actual_raw_hurtboxes=raw_boxes, cases=cases,
        failed879_not_qualified=True, poses_weights_codec_and_hurtbox_descriptors_not_changed=True)
    output.mkdir(parents=True)
    (output / 'diagnosis.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(diagnostic_completed=True, cases=len(cases), vertices=len(mapping),
                         attribute_offset=fighter.attr, actual_Size=size)))


if __name__ == '__main__':
    main()
