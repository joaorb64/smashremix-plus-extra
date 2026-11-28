"""Compare actual evaluated source vertices to packed Idle/salute quarter poses."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.achilles.identity_data import IDENTITY
from scripts.achilles.native_audit import worlds
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices

PACKAGE = ROOT / 'extra_characters/Achilles'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    study = args.study_dir.resolve()
    report = json.loads((study / 'authoring.json').read_text())
    source = study / 'achilles-identity.blend'
    output = study / 'source-packed-audit.json'
    if output.exists() or sha(source) != report['candidate_sha256']:
        raise ValueError('Fresh audit of the actual saved/read-back study required')
    source_before = sha(source)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    size = struct.unpack_from('>f', (PACKAGE / 'main.bin').read_bytes(),
                              profile['engine']['attribute_offset'])[0]
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    rest = runtime_world_matrices(profile)
    inverse_rest = [m.inverted() for m in rest]
    owners = {j['name']: j['index'] for j in profile['joints']}
    mapping = {}
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        rows = []
        for vertex in obj.data.vertices:
            weights = [(obj.vertex_groups[g.group].name, g.weight)
                       for g in vertex.groups if g.weight > 1e-6]
            if len(weights) != 1 or abs(weights[0][1] - 1) > 1e-6:
                raise ValueError('Actual source vertex must retain one native rigid owner')
            owner = owners[weights[0][0]]
            local = inverse_rest[owner] @ conversion @ obj.matrix_world @ vertex.co
            rows.append((owner, Vector(tuple(round(v) for v in local))))
        mapping[obj.name] = rows
    feet = {side: {name: [i for i, (owner, _) in enumerate(rows)
                         if profile['joints'][owner]['name'] == 'foot.' + side]
                   for name, rows in mapping.items()} for side in 'LR'}
    samples, maxima = [], dict(source_native_error=0., source_foot_delta=0., packed_foot_delta=0.)
    floor_delta = 0.
    for slot, row in IDENTITY.items():
        data = (study / 'animations' / (slot + '.bin')).read_bytes()
        if hashlib.sha256(data).hexdigest() != report['actions'][slot]['sha256']:
            raise ValueError('Actual saved new native resource differs: ' + slot)
        action = bpy.data.actions['ACHILLES_' + slot]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        original_floor, original_source_feet, original_packed_feet = None, {}, {}
        for quarter in range(row['duration'] * 4 + 1):
            tick = quarter / 4
            scene.frame_set(math.floor(tick), subframe=tick % 1)
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            native = worlds(profile, data, tick)
            source_points, packed_points = {}, {}
            error = 0.
            for name, vertices in mapping.items():
                obj = bpy.data.objects[name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    source_points[name] = [size * (conversion @ obj.matrix_world @ v.co)
                                           for v in mesh.vertices]
                finally:
                    obj.to_mesh_clear()
                packed_points[name] = [size * (Matrix(native[owner]) @ local)
                                       for owner, local in vertices]
                error = max(error, max((a - b).length for a, b in
                                       zip(source_points[name], packed_points[name])))
            low = [min(p.y for points in subject.values() for p in points)
                   for subject in (source_points, packed_points)]
            source_foot = {side: [source_points[name][i] for name, indices in group.items()
                                  for i in indices] for side, group in feet.items()}
            packed_foot = {side: [packed_points[name][i] for name, indices in group.items()
                                  for i in indices] for side, group in feet.items()}
            if quarter == 0:
                original_floor = low
                original_source_feet, original_packed_feet = source_foot, packed_foot
            source_drift = max((a - b).length for side in 'LR'
                               for a, b in zip(source_foot[side], original_source_feet[side]))
            packed_drift = max((a - b).length for side in 'LR'
                               for a, b in zip(packed_foot[side], original_packed_feet[side]))
            floor = min(a - b for a, b in zip(low, original_floor))
            if error > 2 or source_drift > 2 or packed_drift > 2 or floor < -2:
                raise ValueError('Actual source/packed whole body or support exceeds unchanged2 native bound: '
                                 + str((slot, tick, error, source_drift, packed_drift, floor)))
            maxima['source_native_error'] = max(maxima['source_native_error'], error)
            maxima['source_foot_delta'] = max(maxima['source_foot_delta'], source_drift)
            maxima['packed_foot_delta'] = max(maxima['packed_foot_delta'], packed_drift)
            floor_delta = min(floor_delta, floor)
            samples.append(dict(slot=slot, tick=tick, total_error_native=error,
                                source_foot_delta_native=source_drift,
                                packed_foot_delta_native=packed_drift, floor_delta_native=floor))
    if sha(source) != source_before or any(sha(PACKAGE / name) != value
                                          for name, value in report['complete_package_RAW_before'].items()):
        raise ValueError('Read-only audit changed canonical package or study')
    result = dict(pass_all=True, candidate_sha256=source_before, quarter_poses=len(samples),
                  actual_evaluated_vertices=sum(map(len, mapping.values())),
                  maximum_native_errors=maxima, minimum_body_floor_delta_native=floor_delta,
                  samples=samples, fixed_camera_visual_review_pending=True,
                  original_source_and_canonical_package_unchanged=True,
                  live_gameplay_verified=False)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'samples'}))


if __name__ == '__main__':
    main()
