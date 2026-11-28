"""Bounded, uninstalled UpTilt7->8 CUBIC packet/source study at five poses.

Keeps the original native endpoint channels bit exact and the original source
and physical27 package unchanged. This does not qualify the failed whole879 or
387 studies. Ordinary native CPU playback is a separate required followup.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
from scripts.mises.source_contract import PACKAGE, sha
from scripts.mises.cubic_interval import BITS, fit_rates, encode_interval, sample_interval
from scripts.mises.audit_packed_motion import matrix
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose, serialize_tracks
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.godzilla.motion_samples import sample16

SOURCE = '4f10f05c041e603cbb59e67f77998270b10445de1298b89ee05330731e25e1b2'
TIMES = (0., .25, .5, .75, 1.)


def world(values, profile):
    out = []
    for joint, pose in zip(profile['joints'], values):
        local = matrix(pose)
        out.append(local if joint['parent'] is None else out[joint['parent']] @ local)
    return np.asarray(out)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='mises-UTILT7-8-cubic-five-pose-study-v1',
                  pass_codec_geometry=False, whole879_qualified=False,
                  native_CPU_playback_pass=False, installed=False)
    def save():
        (output / 'witness.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    try:
        author = json.loads((study / 'authoring.json').read_text())
        source = Path(author['candidate'])
        if sha(source) != SOURCE or author['candidate_sha256'] != SOURCE:
            raise ValueError('Actual failed879 unchanged source required')
        before = author['complete_package_RAW_before']
        if len(before) != 27 or any(sha(PACKAGE / n) != h for n, h in before.items()):
            raise ValueError('Actual physical27 baseline changed')
        old_path = study / 'animations/UTILT.bin'
        if sha(old_path) != author['animation_reports']['UTILT']['sha256']:
            raise ValueError('Actual failed879 UpTilt packet changed')
        old = decode_tracks(old_path.read_bytes(), 26)
        profile = load_profile(PACKAGE / 'profile.json')
        size = struct.unpack_from('>f', (PACKAGE / 'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
        conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
        inverse, bind = conversion.inverted(), runtime_world_matrices(profile)
        rest_inverse = [rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
        owners = {j['name']: j['index'] for j in profile['joints']}
        mapping = []
        for obj in scene.objects:
            if obj.type != 'MESH':
                continue
            for vertex in obj.data.vertices:
                weights = [(obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups if g.weight > 1e-6]
                if len(weights) != 1 or weights[0][1] != 1.:
                    raise ValueError('Actual rigid source ownership changed')
                owner = owners[weights[0][0]]
                point = np.array(bind[owner].inverted() @ conversion @ obj.matrix_world @ vertex.co)
                mapping.append((obj.name, vertex.index, owner, point))
        if len(mapping) != 723:
            raise ValueError('All actual723 source vertices required')
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions['MISES_UTILT']
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        desired, source_points, true_worlds = [], [], []
        for t in TIMES:
            frame = 7 + t
            scene.frame_set(math.floor(frame), subframe=frame % 1)
            graph = bpy.context.evaluated_depsgraph_get()
            evaluated_rig = rig.evaluated_get(graph)
            actual_world = [conversion @ evaluated_rig.pose.bones[j['name']].matrix @ rest_inverse[j['index']] @ inverse @ bind[j['index']]
                            for j in profile['joints']]
            values = []
            for j in profile['joints']:
                i, parent = j['index'], j['parent']
                local = actual_world[i] if parent is None else actual_world[parent].inverted() @ actual_world[i]
                ref = unpack_pose(old[i].sample(frame))
                r = local.to_euler('XYZ', Euler(ref[:3], 'XYZ'))
                values.append([*r, *local.translation, *local.to_scale()])
            evaluated = {}
            for name in {row[0] for row in mapping}:
                obj = bpy.data.objects[name].evaluated_get(graph)
                mesh = obj.to_mesh()
                try:
                    evaluated[name] = np.array([tuple(size * (conversion @ obj.matrix_world @ v.co)) for v in mesh.vertices])
                finally:
                    obj.to_mesh_clear()
            source_points.append([evaluated[name][index] for name, index, owner, point in mapping])
            desired.append(values)
            true_worlds.append(np.asarray(actual_world))
        desired, source_points, true_worlds = map(np.asarray, (desired, source_points, true_worlds))
        endpoints = np.array([[old[j].sample(f) for j in range(26)] for f in (7, 8)])
        if not np.equal(endpoints, np.rint(endpoints)).all():
            raise ValueError('Actual integer endpoint channels must remain bit exact')
        rates, scripts = {}, {}
        for j in range(26):
            rates[j] = fit_rates(desired[:, j], endpoints[:, j])
            scripts[j] = encode_interval(endpoints[:, j], rates[j])
        binary = serialize_tracks(scripts, 26)
        packet = output / 'UTILT7-8-CUBIC-DIAGNOSTIC.bin'
        packet.write_bytes(binary)
        # Independent existing reader executes emitted integer STEP/RATE/CUBIC.
        native_values = np.empty((5, 26, 9))
        maximum_reader_difference = 0.
        for j in range(26):
            pointer = (struct.unpack_from('>I', binary, j*4)[0] & 65535)*4
            integer, end = FT.simulate16(binary, pointer, 2)
            quarter, quarter_end = sample16(binary, pointer, 5, step=.25)
            if end != 1 or quarter_end != 4:
                raise ValueError('Actual finite native END clock differs')
            for k, t in enumerate(TIMES):
                value = sample_interval(scripts[j], t)
                independent = np.array([quarter[k][bit] for bit in BITS])
                maximum_reader_difference = max(maximum_reader_difference, float(np.abs(value - independent).max()))
                if not np.allclose(value, independent, rtol=0, atol=1e-10):
                    raise ValueError('Independent native-semantic fractional reader differs')
                native_values[k, j] = independent
            for k, endpoint in enumerate(endpoints[:, j]):
                actual = np.array([integer[k][bit] for bit in BITS])
                if not np.array_equal(actual, np.asarray(unpack_pose(endpoint))):
                    raise ValueError('Existing native reader does not preserve actual integer7/8 channels')
        owner_ids = np.array([row[2] for row in mapping])
        points = np.array([row[3] for row in mapping])
        rounded = np.rint(points)
        rows, packed_clouds = [], []
        def transform(points, worlds):
            m = worlds[owner_ids]
            return size * (np.einsum('nij,nj->ni', m[:, :3, :3], points) + m[:, :3, 3])
        for k, t in enumerate(TIMES):
            new_world = world(native_values[k], profile)
            old_world = world([unpack_pose(old[j].sample(7+t)) for j in range(26)], profile)
            true_fk = transform(points, true_worlds[k])
            codec = transform(points, new_world)
            packed = transform(rounded, new_world)
            packed_clouds.append(packed)
            components = dict(rigid_skin=source_points[k]-true_fk, codec=true_fk-codec,
                              vertex_rounding=codec-packed, full=source_points[k]-packed)
            if not np.allclose(sum(components[n] for n in ('rigid_skin', 'codec', 'vertex_rounding')), components['full'], atol=1e-8):
                raise ValueError('Actual vector decomposition does not close')
            worst = int(np.linalg.norm(components['full'], axis=1).argmax())
            rows.append(dict(source_frame=7+t, packet_time=t,
                maximum_component_errors_native={n:float(np.linalg.norm(v, axis=1).max()) for n,v in components.items()},
                actual_old_linear_full_error_native=float(np.linalg.norm(source_points[k]-transform(rounded, old_world), axis=1).max()),
                worst_full_vertex=dict(object=mapping[worst][0], vertex=mapping[worst][1], owner=mapping[worst][2])))
        np.savez(output / 'actual-five-pose-surface.npz', source_points=source_points,
                 local_native_values=native_values, packed_clouds=np.asarray(packed_clouds),
                 owners=owner_ids, bind_local_points=points, packed_local_points=rounded,
                 source_frames=np.array(TIMES)+7, actual_Size=np.array(size))
        if sha(source) != SOURCE or any(sha(PACKAGE/n) != h for n,h in before.items()):
            raise ValueError('Read-only witness changed source/canonical27')
        geometry_ok = all(row['maximum_component_errors_native']['full'] <= 2. and row['maximum_component_errors_native']['codec'] <= 2. for row in rows)
        report.update(pass_codec_geometry=geometry_ok, actual_source_sha256=SOURCE,
            actual_old_UTILT_sha256=sha(old_path), canonical27_RAW=before,
            canonical_profile_sha256=sha(PACKAGE/'profile.json'),
            actual_vertices=723, actual_sample_count=5, actual_Size=size,
            actual_native_integer7_8_channels_bit_exact=True,
            independent_existing_integer_reader='figatree.simulate16',
            independent_fractional_reader='frozen Godzilla motion_samples.sample16',
            maximum_independent_reader_difference=maximum_reader_difference,
            packet_sha256=sha(packet), surface_npz_sha256=sha(output/'actual-five-pose-surface.npz'),
            packed_endpoint_channels=endpoints.astype(int).tolist(),
            packed_native_rates={str(j):rates[j].tolist() for j in range(26)}, rows=rows,
            primary_semantics={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'artifacts/achilles/research/native/ftanim.c',
                ROOT/'artifacts/subzero/presentation-next-20261127/entrance-reference-source-v1/objanim.c']},
            helper_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__), ROOT/'scripts/mises/cubic_interval.py', ROOT/'scripts/godzilla/motion_samples.py']},
            boundaries=['One finite diagnostic interval; not a complete resource or installed animation',
                'Native ordinary body-player fractional followup is mandatory before accepting the codec witness',
                'Original failed879/387, source feet and existing hurtbox coverage remain unresolved and unchanged'])
        save()
        print(json.dumps(dict(pass_codec_geometry=geometry_ok, actual_vertices=723, poses=5,
            maximum_full=max(r['maximum_component_errors_native']['full'] for r in rows))))
        if not geometry_ok:
            raise ValueError('Actual source/native CUBIC quarter surface exceeds unchanged2 bound')
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
