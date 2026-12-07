"""Transport saved Float3 Jet normals across Blender's evaluated glTF conversion."""
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np


def key(points, uv):
    rows = [tuple(np.round(np.asarray(p, dtype=np.float64), 4)) + tuple(t) for p, t in zip(points, uv)]
    choices = [tuple(rows[i:] + rows[:i]) for i in range(3)]
    turn = min(range(3), key=choices.__getitem__)
    return choices[turn], turn


def capture():
    import bpy
    from mathutils import Matrix, Vector
    AI = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    records = {}
    for ob in bpy.data.objects:
        if not re.fullmatch(r'part[12]_(?:hi|lo)_j02\.00[12]', ob.name):
            continue
        mesh = ob.data
        attribute = mesh.attributes.get('custom_normal')
        if attribute is None or attribute.domain != 'CORNER' or attribute.data_type != 'FLOAT_VECTOR':
            raise ValueError('New Jet source requires actual saved Float3 corner normals')
        native = AI @ ob.matrix_world
        normal = native.to_3x3().inverted().transposed()
        mesh.calc_loop_triangles()
        triangles = []
        for tri in mesh.loop_triangles:
            material = mesh.materials[tri.material_index].name
            points = [list(native @ mesh.vertices[i].co) for i in tri.vertices]
            normals = [list((normal @ Vector(attribute.data[i].vector)).normalized()) for i in tri.loops]
            textured = material == 'BomberJetHeroTexture'
            uv = [[float(mesh.uv_layers.active.data[i].uv.x), 1 - float(mesh.uv_layers.active.data[i].uv.y)]
                  for i in tri.loops] if textured else [[0., 0.]] * 3
            triangles.append(dict(material=material, points=points, normals=normals, uv=uv))
        records[ob.name] = triangles
    if len(records) != 6 or sum(len(x) for x in records.values()) != 592:
        raise ValueError('Complete four-prop/two-flame editable source domain required')
    return records


def restore(work, records, source_sha):
    work = Path(work)
    gl = json.loads((work / 'parts.gltf').read_bytes())
    buffers = []
    for entry in gl['buffers']:
        path = (work / entry['uri']).resolve()
        if not path.is_relative_to(work.resolve()):
            raise ValueError('Escaping glTF buffer')
        buffers.append([path, bytearray(path.read_bytes())])
    before = [bytes(data) for _, data in buffers]
    def accessor(index, dtype, dimensions):
        a = gl['accessors'][index]
        if a.get('sparse') or a.get('normalized') or a['type'] != dimensions:
            raise ValueError('Unsupported glTF source accessor representation')
        view = gl['bufferViews'][a['bufferView']]
        dt = np.dtype(dtype)
        n = {'VEC2': 2, 'VEC3': 3, 'SCALAR': 1}[dimensions]
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = view.get('byteStride', n * dt.itemsize)
        data = buffers[view['buffer']][1]
        if start + (a['count'] - 1) * stride + n * dt.itemsize > len(data):
            raise ValueError('glTF accessor outside actual buffer')
        values = np.ndarray((a['count'], n), dtype=dt, buffer=data, offset=start, strides=(stride, dt.itemsize)).copy()
        return values, (view['buffer'], start, stride)
    def floats(index, dimensions):
        if gl['accessors'][index]['componentType'] != 5126:
            raise ValueError('Unquantized Float32 source data required')
        return accessor(index, '<f4', dimensions)
    protected = [set() for _ in buffers]
    for node in gl['nodes']:
        if node.get('name') in records or 'mesh' not in node:
            continue
        for primitive in gl['meshes'][node['mesh']]['primitives']:
            if 'NORMAL' not in primitive['attributes']:
                continue
            values, (buffer, start, stride) = floats(primitive['attributes']['NORMAL'], 'VEC3')
            for vertex in range(len(values)):
                protected[buffer].update(range(start + vertex * stride, start + vertex * stride + 12))
    writes, rows = {}, []
    for node in gl['nodes']:
        name = node.get('name')
        if name not in records:
            continue
        expected = {}
        for tri in records[name]:
            signature, turn = key(tri['points'], tri['uv'])
            k = tri['material'], signature
            if k in expected:
                raise ValueError('Ambiguous editable Jet triangle mapping')
            expected[k] = np.roll(np.asarray(tri['normals']), -turn, axis=0)
        used, corners = set(), 0
        maximum_before, maximum_after = 0., 0.
        for primitive in gl['meshes'][node['mesh']]['primitives']:
            material = gl['materials'][primitive['material']]['name']
            at = primitive['attributes']
            positions, _ = floats(at['POSITION'], 'VEC3')
            normals, location = floats(at['NORMAL'], 'VEC3')
            uv = floats(at['TEXCOORD_0'], 'VEC2')[0] if material == 'BomberJetHeroTexture' else np.zeros((len(positions), 2))
            ai = gl['accessors'][primitive['indices']]
            if ai['componentType'] not in (5123, 5125):
                raise ValueError('Unexpected source triangle index type')
            indices = accessor(primitive['indices'], {5123: '<u2', 5125: '<u4'}[ai['componentType']], 'SCALAR')[0].reshape(-1, 3)
            for triangle in indices:
                signature, turn = key(positions[triangle], uv[triangle])
                k = material, signature
                if k not in expected or k in used:
                    raise ValueError('Export changed/dropped/duplicated editable Jet geometry or UVs')
                used.add(k)
                wanted = np.roll(expected[k], turn, axis=0)
                old = normals[triangle].astype(float)
                old /= np.linalg.norm(old, axis=1)[:, None]
                maximum_before = max(maximum_before, float(np.linalg.norm(old - wanted, axis=1).max()))
                for vertex, value in zip(triangle, wanted):
                    buffer, start, stride = location
                    offset = start + int(vertex) * stride
                    target = np.asarray(value, dtype='<f4')
                    previous = writes.get((buffer, offset))
                    if previous is not None and np.linalg.norm(previous - target) > 2e-6:
                        raise ValueError('glTF merged corners with different saved normals')
                    writes[buffer, offset] = target
                    struct.pack_into('<3f', buffers[buffer][1], offset, *target)
                    maximum_after = max(maximum_after, float(np.linalg.norm(target - value)))
                corners += 3
        if len(used) != len(expected) or maximum_after > 2e-6:
            raise ValueError('Incomplete/incorrect saved-normal transport')
        rows.append(dict(object=name, triangles=len(used), corners=corners,
                         max_evaluated_export_vector_error=maximum_before,
                         max_saved_source_to_restored_Float32_error=maximum_after))
    if len(rows) != 6 or sum(r['corners'] for r in rows) != 1776:
        raise ValueError('Complete saved-normal instance domain was not consumed')
    allowed = [set() for _ in buffers]
    for (buffer, offset), value in writes.items():
        allowed[buffer].update(range(offset, offset + 12))
    changes = []
    for index, (path, data) in enumerate(buffers):
        changed = [i for i, (x, y) in enumerate(zip(before[index], data)) if x != y]
        if any(i not in allowed[index] or i in protected[index] for i in changed) or len(data) != len(before[index]):
            raise ValueError('Transport changed data outside new-mesh NORMAL accessors')
        path.write_bytes(data)
        changes.append(dict(buffer=path.name, changed_bytes=len(changed), sha256=hashlib.sha256(data).hexdigest()))
    report = dict(schema='Bomberman-saved-Jet-corner-normal-transport-v1', passed=True,
        source_scene_sha256=source_sha, rows=rows, buffers=changes,
        only_new_mesh_NORMAL_buffer_bytes_changed=True,
        shared_exporter_and_original_body_unchanged=True)
    (work / 'Jet-corner-normal-transport.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report
