"""Deterministic authored-data fingerprints for preserving accepted Boris assets.

Run in Blender with -- --output PATH, or --baseline PATH --output PATH.
The comparison allows additional assets but requires every original block intact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def plain(value):
    if hasattr(value, 'to_list'):
        return value.to_list()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    try:
        return [plain(item) for item in value]
    except TypeError:
        return str(value)


def snapshot():
    result = {'meshes': {}, 'materials': {}, 'images': {}, 'actions': {}, 'rigs': {}}
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            result['meshes'][obj.name] = digest(dict(
                transform=plain(obj.matrix_world),
                vertices=[list(v.co) for v in obj.data.vertices],
                faces=[(list(p.vertices), p.material_index, p.use_smooth) for p in obj.data.polygons],
                uvs={uv.name: [list(item.uv) for item in uv.data] for uv in obj.data.uv_layers},
                weights=[[(obj.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in obj.data.vertices],
                materials=[m.name for m in obj.data.materials], properties={k: plain(obj[k]) for k in obj.keys()},
                modifiers=[(m.name, m.type, m.object.name if m.type == 'ARMATURE' else None) for m in obj.modifiers]))
        elif obj.type == 'ARMATURE':
            result['rigs'][obj.name] = digest(dict(transform=plain(obj.matrix_world), bones=[
                (b.name, b.parent.name if b.parent else None, plain(b.matrix_local), b.use_deform)
                for b in obj.data.bones]))
    for mat in bpy.data.materials:
        result['materials'][mat.name] = digest(dict(diffuse=plain(mat.diffuse_color),
            nodes=[(n.name, n.type, [(s.name, plain(s.default_value)) for s in n.inputs if hasattr(s, 'default_value')],
                    n.image.name if n.type == 'TEX_IMAGE' and n.image else None,
                    (n.interpolation, n.extension, n.projection) if n.type == 'TEX_IMAGE' else None)
                   for n in mat.node_tree.nodes] if mat.node_tree else [],
            links=[(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                   for l in mat.node_tree.links] if mat.node_tree else []))
    for im in bpy.data.images:
        if im.type != 'IMAGE' or not im.packed_file:
            continue
        result['images'][im.name] = digest((list(im.size), im.colorspace_settings.name,
            hashlib.sha256(im.packed_file.data).hexdigest()))
    for action in bpy.data.actions:
        curves = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend((c.data_path, c.array_index, [(list(k.co), list(k.handle_left), list(k.handle_right),
                        k.interpolation, k.handle_left_type, k.handle_right_type) for k in c.keyframe_points]) for c in bag.fcurves)
        result['actions'][action.name] = digest((curves, [(m.name, m.frame) for m in action.pose_markers],
            {k: plain(action[k]) for k in action.keys()}))
    return result


def compare(before, after):
    differences = [(kind, name) for kind, blocks in before.items() for name, value in blocks.items()
                   if after.get(kind, {}).get(name) != value]
    if differences:
        raise AssertionError(f'Existing authored blocks changed: {differences}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    result = snapshot()
    if args.baseline:
        compare(json.loads(args.baseline.read_text()), result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'unchanged_baseline': bool(args.baseline), 'counts': {k: len(v) for k, v in result.items()}}))
