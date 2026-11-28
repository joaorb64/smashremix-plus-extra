"""Read-only full source/native quarter audit of the seven original book normals.

Checks every actual source vertex against independently matched packed faces,
support, real body hurtbox coverage and active book-sphere containment. The
source-only DTilt remains withheld pending an owned CrouchWait endpoint.
"""
import argparse
from collections import Counter
import json
import math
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
import model_files as MF
import gamedata as GD
from scripts.mises.source_contract import (PACKAGE, sha, scene_fingerprint,
    action_fingerprint, actual_book_contract)
from scripts.mises.attack_data import ATTACKS
from scripts.mises.audit_packed_motion import worlds
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices


def hurtbox_distance(points, pose, boxes, size):
    minimum = np.full(len(points), np.inf)
    for box in boxes:
        matrix = np.asarray(pose[box['joint']])
        inverse = np.linalg.inv(matrix)
        local = points / size @ inverse[:3, :3].T + inverse[:3, 3]
        center, half = np.array(box['offset']), np.array(box['size']) / 2
        nearest = np.clip(local, center - half, center + half)
        delta = (local - nearest) @ matrix[:3, :3].T * size
        minimum = np.minimum(minimum, np.linalg.norm(delta, axis=1))
    return minimum


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every actual strict source audit')
    author = json.loads((study / 'authoring.json').read_text())
    source = Path(author['candidate'])
    if sha(source) != author['candidate_sha256'] or set(author['animation_reports']) != set(ATTACKS):
        raise ValueError('Complete frozen actual seven-normal saved source required')
    before = author['complete_package_RAW_before']
    if any(sha(PACKAGE / p) != h for p, h in before.items()):
        raise ValueError('Protected canonical set changed')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    if scene_fingerprint() != author['preserved_assets'] or any(
            action_fingerprint(bpy.data.actions[name]) != h for name, h in author['preserved_actions'].items()):
        raise ValueError('Actual source body/book/rig/old7 Actions differ')
    profile = load_profile(PACKAGE / 'profile.json')
    if sha(PACKAGE / 'profile.json') != author['profile_sha256']:
        raise ValueError('Actual own profile changed')
    book = actual_book_contract(profile, (PACKAGE / 'character.bin').read_bytes())
    if json.loads(json.dumps(book)) != author['actual_book'] or book['native_actual_faces_matched'] != 48:
        raise ValueError('Actual owned48-face book contract changed')
    size = book['actual_default_size']
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    bind = runtime_world_matrices(profile)
    owners = {j['name']: j['index'] for j in profile['joints']}
    donor = profile['donor']
    fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
        donor['main']['table_head'], donor['main']['resource_head'], donor['character']['table_head'])
    detail = fighter.details['hi']
    geometry, _ = MF.decode_model(fighter, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
    actual = Counter(tuple(sorted((int(owner), *map(int, point), *map(int, rgba))
        for owner, point, normal, st, rgba in triangle.corners)) for triangle in geometry.tris)
    expected, mapping = Counter(), {}
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        rows = []
        for vertex in obj.data.vertices:
            weight = [(obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups if g.weight > 1e-6]
            if len(weight) != 1 or weight[0][1] != 1.:
                raise ValueError('Every actual source vertex must retain one rigid owner')
            joint = owners[weight[0][0]]
            local = bind[joint].inverted() @ conversion @ obj.matrix_world @ vertex.co
            rows.append((joint, Vector(tuple(round(v) for v in local))))
        mapping[obj.name] = rows
        for polygon in obj.data.polygons:
            color = obj.data.materials[polygon.material_index].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
            rgba = tuple(round(v * 255) for v in color)
            expected[tuple(sorted((rows[i][0], *map(int, rows[i][1]), *rgba) for i in polygon.vertices))] += 1
    if actual != expected:
        raise ValueError('Actual full source face/owner/color multiset differs from emitted packed cache')
    boxes = GD.read_hurtboxes(fighter.main, fighter.attr)
    if not boxes or any(not 0 <= b['joint'] < 26 or min(b['size']) <= 0 for b in boxes):
        raise ValueError('Actual native body hurtbox descriptors must be finite owned joints/positive extents')
    feet = {s: {name: [i for i, (owner, _) in enumerate(rows) if profile['joints'][owner]['name'] == 'foot.' + s]
                for name, rows in mapping.items()} for s in 'LR'}

    def source_points():
        graph, result = bpy.context.evaluated_depsgraph_get(), {}
        for name in mapping:
            obj = bpy.data.objects[name].evaluated_get(graph)
            mesh = obj.to_mesh()
            try:
                result[name] = np.array([tuple(size * (conversion @ obj.matrix_world @ v.co)) for v in mesh.vertices])
            finally:
                obj.to_mesh_clear()
        return result

    rig.animation_data.action = bpy.data.actions['MISES_IDLE']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    scene.frame_set(0)
    idle_source = source_points()
    idle_packed_pose = worlds(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0., profile)
    body_names = [n for n in mapping if n != book['source_object']]
    idle_body = np.concatenate([idle_source[n] for n in body_names])
    idle_hurtbox = float(hurtbox_distance(idle_body, idle_packed_pose, boxes, size).max())
    idle_floor = min(v[:, 1].min() for v in idle_source.values())
    output.mkdir(parents=True)
    result = dict(schema='mises-original7-full-source-packed-quarter-audit-v1', pass_all=False,
        registered_native_resources=2 + len(author['original7_native_clips']),
        physical_original_package_files=len(before),
        candidate_sha256=author['candidate_sha256'], all_actual_source_faces_in_packed_cache=len(geometry.tris),
        evaluated_source_vertices=sum(map(len, mapping.values())), quarter_poses=[], violations=[],
        actual_native_hurtboxes=boxes, original_idle_body_outside_hurtbox_max_native=idle_hurtbox,
        maximum=dict(source_packed=0., foot_drift=0., body_outside_hurtboxes=0.),
        minimum=dict(body_floor_delta=0., active_book_sphere_margin=float('inf')),
        original7_and_complete_canonical_set_unchanged=True, DTILT_native_binding_withheld=True,
        DTILT_source_Idle_to_owned_CrouchWait_endpoint_still_unresolved=True,
        source_visual_native_CPU_build_and_live_gameplay_pending=True)
    for slot, spec in ATTACKS.items():
        entry = author['animation_reports'][slot]
        path = study / 'animations' / (slot + '.bin')
        if sha(path) != entry['sha256']:
            raise ValueError('Actual seven-normal native reference changed: ' + slot)
        tracks = decode_tracks(path.read_bytes(), 26)
        rig.animation_data.action = bpy.data.actions['MISES_' + slot]
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        for quarter in range(spec['duration'] * 4 + 1):
            frame = quarter / 4
            scene.frame_set(math.floor(frame), subframe=frame % 1)
            bpy.context.view_layer.update()
            source_cloud = source_points()
            pose = worlds(tracks, frame, profile)
            packed = {name: np.array([size * (np.asarray(pose[j])[:3, :3] @ np.array(q) + np.asarray(pose[j])[:3, 3]) for j, q in rows])
                      for name, rows in mapping.items()}
            error = max(float(np.linalg.norm(source_cloud[n] - packed[n], axis=1).max()) for n in mapping)
            drift = max(float(np.linalg.norm(source_cloud[n][indices] - idle_source[n][indices], axis=1).max())
                        for side in feet.values() for n, indices in side.items() if indices)
            floor = min(v[:, 1].min() for v in source_cloud.values()) - idle_floor
            body = np.concatenate([source_cloud[n] for n in body_names])
            outside = float(hurtbox_distance(body, pose, boxes, size).max())
            margin = None
            if spec['on'] <= frame < spec['off']:
                hand = np.asarray(pose[book['joint_index']])
                center = size * (hand[:3, :3] @ np.array(book['hitbox_center']) + hand[:3, 3])
                margin = float(book['hitbox_radius'] - np.linalg.norm(source_cloud[book['source_object']] - center, axis=1).max())
                result['minimum']['active_book_sphere_margin'] = min(result['minimum']['active_book_sphere_margin'], margin)
            row = dict(slot=slot, frame=frame, full_source_packed_error=error, source_foot_drift=drift,
                body_floor_delta=float(floor), source_body_outside_actual_hurtboxes=outside, active_book_sphere_margin=margin)
            result['quarter_poses'].append(row)
            result['maximum']['source_packed'] = max(result['maximum']['source_packed'], error)
            result['maximum']['foot_drift'] = max(result['maximum']['foot_drift'], drift)
            result['maximum']['body_outside_hurtboxes'] = max(result['maximum']['body_outside_hurtboxes'], outside)
            result['minimum']['body_floor_delta'] = min(result['minimum']['body_floor_delta'], float(floor))
            if error > 2 or drift > 2 or floor < -2 or outside > 2 or (margin is not None and margin < 0):
                result['violations'].append(row)
    if len(result['quarter_poses']) != 879 or scene_fingerprint() != author['preserved_assets'] or \
            sha(source) != author['candidate_sha256'] or any(sha(PACKAGE / p) != h for p, h in before.items()):
        raise ValueError('Full879/source geometry/protected canonical preservation failed')
    result['pass_all'] = not result['violations']
    (output / 'source-packed-quarter.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('quarter_poses', 'violations', 'actual_native_hurtboxes')}))
    if not result['pass_all']:
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        error = ROOT / 'artifacts/mises/attacks-20261128/strict-quarter-error-v2.txt'
        error.parent.mkdir(parents=True, exist_ok=True)
        with error.open('x', encoding='utf-8') as stream:
            stream.write(traceback.format_exc())
        raise
