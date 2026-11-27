"""Relate every saved rigid source face/vertex to its actual native triangle."""
from collections import Counter
import numpy as np
from mathutils import Matrix
from scripts.blitz_humanoid.rig import runtime_world_matrices


def correspondence(scene, rig, profile, conversion, bind, packed):
    by_name = {j['name']: j['index'] for j in profile['joints']}
    actual_faces = Counter((t.corners[0][0], tuple(sorted(tuple(c[1]) for c in t.corners))) for t in packed.tris)
    source_faces, result = Counter(), {}
    inverse_bind = [m.inverted() for m in runtime_world_matrices(profile)]
    runtime = Matrix(profile['authoring_to_runtime']).to_4x4()
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        if max(abs(obj.matrix_world[r][c] - float(r == c)) for r in range(4) for c in range(4)) > 1e-6:
            raise ValueError('The accepted native exporter requires applied source mesh transforms')
        owners, local, quantized = [], [], []
        for vertex in obj.data.vertices:
            groups = [(obj.vertex_groups[g.group].name, g.weight) for g in vertex.groups]
            if len(groups) != 1 or abs(groups[0][1] - 1) > 1e-6 or groups[0][0] not in by_name:
                raise ValueError('Actual MK4 source must retain its original single rigid owner')
            i = by_name[groups[0][0]]
            # Match the existing native exporter float operation order and
            # integer rounding, including vertices on a half-cell boundary.
            point = tuple(inverse_bind[i] @ runtime @ vertex.co)
            owners.append(i)
            local.append(point)
            quantized.append(tuple(round(v) for v in point))
        owners, local, quantized = np.asarray(owners), np.asarray(local), np.asarray(quantized)
        for face in obj.data.polygons:
            if len(face.vertices) != 3 or len({owners[v] for v in face.vertices}) != 1:
                raise ValueError('Saved source face is not an exact rigid native triangle')
            source_faces[(int(owners[face.vertices[0]]), tuple(sorted(tuple(quantized[v]) for v in face.vertices)))] += 1
        result[obj.name] = dict(owners=owners, source_local=local, packed_local=quantized)
    if source_faces != actual_faces or sum(actual_faces.values()) != 741:
        raise ValueError('All741 saved source faces must match actual packed ownership/coordinates')
    return result


def actual_parity(records, actual_meshes, source_world, native_world, size):
    if set(records) != set(actual_meshes):
        raise ValueError('Source mesh inventory changed during pose evaluation')
    rigid_error = vertex_error = 0.
    for name, row in records.items():
        actual = actual_meshes[name]
        if len(actual) != len(row['owners']):
            raise ValueError('Actual evaluated vertex count differs from saved source')
        for i in sorted(set(row['owners'])):
            indices = row['owners'] == i
            source, native = source_world[i], native_world[i]
            expected = row['source_local'][indices] @ source[:3, :3].T + source[:3, 3]
            packed = row['packed_local'][indices] @ native[:3, :3].T + native[:3, 3]
            rigid_error = max(rigid_error, float(np.linalg.norm(actual[indices] - expected, axis=1).max()))
            vertex_error = max(vertex_error, float(np.linalg.norm(actual[indices] - packed, axis=1).max()) * size)
    if rigid_error > .002:
        raise ValueError('Actual saved evaluated skin does not match native rigid ownership: ' + str(rigid_error))
    return dict(actual_evaluated_source_rigid_error_native=rigid_error,
                actual_evaluated_source_packed_vertex_default=vertex_error,
                actual_source_vertices=sum(len(r['owners']) for r in records.values()), actual_source_faces=741)
