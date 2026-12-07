"""Observe image dependencies when the Hero scene is saved to its study folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--canonical', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if a.output.exists():
        raise ValueError('Fresh image dependency diagnosis required')
    a.output.mkdir(parents=True)
    rows = []
    for label, scene in [('canonical', a.canonical), ('candidate', a.candidate)]:
        bpy.ops.wm.open_mainfile(filepath=str(scene.resolve()), load_ui=False)
        images = []
        for i, im in enumerate(sorted(bpy.data.images, key=lambda x: x.name)):
            source = Path(bpy.path.abspath(im.filepath)) if im.filepath else None
            record = dict(index=i, name=im.name, image_source=im.source, size=list(im.size),
                          filepath=im.filepath, resolved=str(source) if source else None,
                          file_exists=bool(source and source.is_file()),
                          packed_sha256=hashlib.sha256(bytes(im.packed_file.data)).hexdigest() if im.packed_file else None)
            if source and source.is_file():
                record['external_file_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
            images.append(record)
        rows.append(dict(label=label, scene_sha256=hashlib.sha256(scene.read_bytes()).hexdigest(), images=images))
    (a.output / 'image-transport.json').write_text(json.dumps(dict(completed=True,
        source_or_images_saved=False, rows=rows), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
