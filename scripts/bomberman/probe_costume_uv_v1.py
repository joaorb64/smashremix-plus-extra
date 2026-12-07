"""Read-only native costume split feasibility from the exact saved Hero scene."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh read-only output required')
    before = {p.relative_to(a.package).as_posix(): sha(p) for p in a.package.rglob('*') if p.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str((a.package / 'bomberman.blend').resolve()), load_ui=False)
    rows = []
    for obj in bpy.data.collections['Costume 0'].objects:
        if obj.type != 'MESH' or not obj.get('bomberman_source_object'):
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        uv = mesh.uv_layers.active
        rows.append(dict(name=obj.name, source=obj['bomberman_source_object'],
            materials=[m.name if m else None for m in mesh.materials],
            vertices=[list(v.co) for v in mesh.vertices],
            triangles=[dict(material=t.material_index, vertices=list(t.vertices),
                            uv=[list(uv.data[i].uv) for i in t.loops]) for t in mesh.loop_triangles]))
    if before != {p.relative_to(a.package).as_posix(): sha(p) for p in a.package.rglob('*') if p.is_file()}:
        raise ValueError('Read-only UV observer changed package')
    result = dict(schema='bomberman-source53-UV-material-inventory-v1',
                  source_sha256=before['bomberman.blend'], objects=rows,
                  actions=len(bpy.data.actions), package_RAW_unchanged=True)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(objects=len(rows), actions=len(bpy.data.actions), package_RAW_unchanged=True)), flush=True)


if __name__ == '__main__':
    main()
