"""Read-only costume/material/image inventory from the installed authored scene."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plain(value):
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, dict) or hasattr(value, 'to_dict'):
        return {str(k): plain(v) for k, v in dict(value).items()}
    try:
        return [plain(v) for v in value]
    except TypeError:
        return str(value)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh observer output required')
    source = a.package / 'bomberman.blend'
    before = {p.relative_to(a.package).as_posix(): sha(p) for p in a.package.rglob('*') if p.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()), load_ui=False)
    materials, collections, images = {}, {}, {}
    for collection in bpy.data.collections:
        if not collection.name.startswith('Costume '):
            continue
        rows = []
        for obj in collection.objects:
            if obj.type != 'MESH' or not obj.get('bomberman_source_object'):
                continue
            rows.append(dict(name=obj.name, source=obj.get('bomberman_source_object'),
                             joints=[g.name for g in obj.vertex_groups],
                             materials=[m.name if m else None for m in obj.data.materials],
                             source_sprite=bool(obj.get('bomberman_sprite'))))
            for material in obj.data.materials:
                if material is None or material.name in materials:
                    continue
                nodes = []
                if material.use_nodes:
                    for node in material.node_tree.nodes:
                        row = dict(name=node.name, type=node.bl_idname)
                        if node.type == 'TEX_IMAGE' and node.image:
                            image = node.image
                            row.update(image=image.name, filepath=image.filepath)
                            if image.name not in images:
                                pixels = np.array(image.pixels[:], dtype=float).reshape(-1, 4)
                                visible = pixels[pixels[:, 3] > .5]
                                images[image.name] = dict(filepath=image.filepath, size=list(image.size),
                                    colorspace=image.colorspace_settings.name, packed=bool(image.packed_file),
                                    visible_pixels=len(visible),
                                    gray_fraction=float(np.mean(np.ptp(visible[:, :3], axis=1) <= 4 / 255)) if len(visible) else None,
                                    white_gray_fraction=float(np.mean((np.ptp(visible[:, :3], axis=1) <= 4 / 255) & (np.min(visible[:, :3], axis=1) >= .5))) if len(visible) else None)
                        nodes.append(row)
                materials[material.name] = dict(diffuse_color=list(material.diffuse_color),
                    properties={k: plain(material[k]) for k in material.keys()}, nodes=nodes)
        collections[collection.name] = rows
    after = {p.relative_to(a.package).as_posix(): sha(p) for p in a.package.rglob('*') if p.is_file()}
    if before != after:
        raise ValueError('Read-only palette observer changed package')
    result = dict(schema='bomberman-source53-readonly-palette-inventory-v1',
                  source_sha256=sha(source), actions=len(bpy.data.actions), collections=collections,
                  materials=materials, images=images, package_RAW_unchanged=True,
                  pixel_statistics_are_Blender_float_classification_not_native_texel_acceptance=True)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(costume_collections=len(collections), materials=len(materials), images=len(images), actions=len(bpy.data.actions))), flush=True)


if __name__ == '__main__':
    main()
