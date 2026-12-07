"""Uninstalled RGBA16 suit/static-hood color study; preserve Hero expressions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.author_grabs_v8 import record, digest, plain


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def geometry():
    rows = []
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        row = dict(name=o.name, type=o.type, matrix=[list(v) for v in o.matrix_world],
                   props={k: plain(o[k]) for k in o.keys()},
                   modifiers=[(m.name, m.type, getattr(m, 'object', None).name
                       if getattr(m, 'object', None) else None) for m in o.modifiers])
        if o.type == 'MESH':
            row['mesh'] = dict(vertices=[list(v.co) for v in o.data.vertices],
                polygons=[list(p.vertices) for p in o.data.polygons],
                uv={u.name: [list(x.uv) for x in u.data] for u in o.data.uv_layers},
                weights=[[(o.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in o.data.vertices])
        if o.type == 'ARMATURE':
            row['bones'] = [(b.name, b.parent.name if b.parent else None,
                            [list(v) for v in b.matrix_local]) for b in o.data.bones]
            row['modes'] = [(b.name, b.rotation_mode) for b in o.pose.bones]
            row['constraints'] = [(b.name, c.name, c.type, c.mute) for b in o.pose.bones for c in b.constraints]
        rows.append(row)
    return digest(rows)


def face_record():
    m = bpy.data.materials['BombermanFace']
    return digest(dict(props={k: plain(m[k]) for k in m.keys()},
        nodes=[(n.name, n.bl_idname, n.image.name if n.type == 'TEX_IMAGE' and n.image else None,
                n.interpolation if n.type == 'TEX_IMAGE' else None) for n in m.node_tree.nodes],
        links=[(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in m.node_tree.links]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--prepared', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh study required')
    source = a.package.resolve()
    before = {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}
    plan = json.loads(a.plan.read_bytes())
    study = a.output.resolve()
    package = study / 'extra_characters/Bomberman'
    shutil.copytree(source, package)
    shutil.copytree(a.prepared / 'palettes', package / 'palettes')
    bpy.ops.wm.open_mainfile(filepath=str(source / 'bomberman.blend'), load_ui=False)
    old_actions = {a.name: digest(record(a)) for a in bpy.data.actions}
    old_geometry, old_face = geometry(), face_record()
    old_images = {i.name: (i.filepath, sha_bytes(i.packed_file.data) if i.packed_file else None)
                  for i in bpy.data.images}
    if len(old_actions) != 53:
        raise ValueError('Exact source53 required')
    transports = []
    for im in bpy.data.images:
        if im.source != 'FILE' or im.packed_file or not im.filepath.startswith('//'):
            continue
        original = Path(bpy.path.abspath(im.filepath)).resolve()
        target = (package / im.filepath[2:]).resolve()
        if not original.is_file() or not target.is_relative_to(study):
            raise ValueError('Missing/escaping preserved relative image ' + im.filepath)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(original, target)
        if sha(original) != sha(target):
            raise ValueError('Relative dependency mismatch')
        transports.append(dict(filepath=im.filepath, sha256=sha(target)))
    body = bpy.data.materials['BombermanBody']
    hood = body.copy()
    hood.name = 'BombermanHood'
    for mat in (body, hood):
        mat['n64_costume_files'] = {str(i): '//palettes/suit-c%d.png' % i for i in range(1, 5)}
    assignments = []
    for row in plan['rows']:
        candidates = [o for o in bpy.data.collections['Costume 0'].objects
                      if o.get('bomberman_source_object') == row['source']]
        if len(candidates) != 1:
            raise ValueError('Exact source object required')
        ob = candidates[0]
        ob.data.calc_loop_triangles()
        if len(ob.data.loop_triangles) != row['triangles'] or [m.name for m in ob.data.materials] != ['BombermanFace']:
            raise ValueError('Head source topology/material differs')
        selected = set(row['conservative_cloth_triangles'])
        by_polygon = {}
        for i, tri in enumerate(ob.data.loop_triangles):
            by_polygon.setdefault(tri.polygon_index, []).append(i)
        polys = [p for p, ts in by_polygon.items() if set(ts) <= selected]
        if not polys:
            continue
        ob.data.materials.append(hood)
        for index in polys:
            ob.data.polygons[index].material_index = 1
        assignments.append(dict(source=row['source'], polygons=polys,
            triangles=[i for p in polys for i in by_polygon[p]], new_material='BombermanHood'))
    if not assignments or geometry() != old_geometry or face_record() != old_face:
        raise ValueError('Study changed protected structure/face or assigned no verified polygons')
    def preserved():
        if geometry() != old_geometry or face_record() != old_face or old_actions != {a.name: digest(record(a)) for a in bpy.data.actions}:
            raise ValueError('Geometry, rig,53Actions or original Face nodes changed')
        current = {i.name: (i.filepath, sha_bytes(i.packed_file.data) if i.packed_file else None)
                   for i in bpy.data.images}
        if any(current.get(n) != v for n, v in old_images.items()):
            raise ValueError('Original image path/packed bytes changed')
    preserved()
    candidate = package / 'bomberman.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), check_existing=False, relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    preserved()
    if before != {p.relative_to(source).as_posix(): sha(p) for p in source.rglob('*') if p.is_file()}:
        raise ValueError('Canonical package changed')
    report = dict(schema='bomberman-uninstalled-static-hood-suit-study-v2', passed=True,
        installed=False, source_sha256=before['bomberman.blend'], study_sha256=sha(candidate),
        geometry_rig_and53Actions_exact=True, original_face_nodes_and_images_exact=True,
        assignments=assignments, transports=transports,
        limitations=['Partial hood recoloring; visual acceptance pending',
                     'Proposed Smash readability variants, not official Hero costume claims',
                     'Native MObj ordering/costume/expression controls pending'])
    (study / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


def sha_bytes(value):
    return hashlib.sha256(bytes(value)).hexdigest()


if __name__ == '__main__':
    main()
