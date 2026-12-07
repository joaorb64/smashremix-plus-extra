"""Original Jet candidate using supported Float3 corner normals for new meshes."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import author_original_jet_v1 as previous

old_mesh_object = previous.mesh_object


def mesh_object(name, points, normals, uv, material_ids, materials, collection, rig):
    ob = old_mesh_object(name, points, normals, uv, material_ids, materials, collection, rig)
    # Exact installed build fbe6228777e7 supports free Float3 custom_normal
    # attributes in Mesh::corner_normals(). Avoid the separate short2 codec.
    mesh = ob.data
    mesh.attributes.remove(mesh.attributes['custom_normal'])
    attribute = mesh.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER')
    values = np.asarray(normals, dtype=np.float32)
    attribute.data.foreach_set('vector', values.ravel())
    mesh.update()
    actual = np.asarray([n.vector[:] for n in mesh.corner_normals])
    if not np.isfinite(actual).all() or np.linalg.norm(actual - values, axis=1).max() > 2e-6:
        raise ValueError('Float3 source corner-normal transport failed')
    return ob


def main():
    previous.mesh_object = mesh_object
    previous.main()
    # previous.main has saved and reopened the scene. Verify actual saved data,
    # then retain its complete source-preservation receipt with this extra scope.
    rows = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not ob.name.startswith(('part1_', 'part2_')) or '.' not in ob.name:
            continue
        attribute = ob.data.attributes.get('custom_normal')
        if attribute is None or attribute.domain != 'CORNER' or attribute.data_type != 'FLOAT_VECTOR':
            raise ValueError('Saved new Jet mesh lost Float3 corner normals')
        expected = np.asarray([x.vector[:] for x in attribute.data])
        actual = np.asarray([x.vector[:] for x in ob.data.corner_normals])
        maximum = float(np.linalg.norm(actual - expected, axis=1).max())
        if maximum > 2e-6:
            raise ValueError('Saved corner-normal accessor differs from stored Float3 values')
        rows.append(dict(object=ob.name, corners=len(actual), max_vector_error=maximum))
    if len(rows) != 6:
        raise ValueError('Expected four original-prop and two flame mesh instances')
    package = Path(bpy.data.filepath).parent
    path = package.parents[1] / 'authoring.json'
    report = json.loads(path.read_bytes())
    report.update(schema='Bomberman-uninstalled-original-Jet-source-v2',
        new_mesh_normal_storage='Float3 custom_normal CORNER; original Body untouched',
        saved_Float3_normal_rows=rows,
        normal_API_primary='https://github.com/blender/blender/blob/fbe6228777e7/source/blender/blenkernel/intern/mesh_normals.cc')
    for target in [path, package / 'jet_source/provenance.json']:
        target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(Float3_saved=True, rows=rows)), flush=True)


if __name__ == '__main__':
    main()
