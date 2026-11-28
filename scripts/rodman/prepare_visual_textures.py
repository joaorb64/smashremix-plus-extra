"""Derive opaque, bounded study textures from the original Hangtime sprites.

No recoloring or new lettering: every output color comes from its declared
source rectangle. Transparent margins receive the nearest original pixel.
The photographed sprites guide a new 3D adaptation, not a source-game 3D rip.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman.decode_heads import decode
from scripts.rodman.extract_visual_reference import load_sources, header


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def opaque(image):
    image = image.convert('RGBA')
    points = [(x, y, image.getpixel((x, y))) for y in range(image.height)
              for x in range(image.width) if image.getpixel((x, y))[3]]
    if not points:
        raise ValueError('Source rectangle has no photographed pixels')
    for y in range(image.height):
        for x in range(image.width):
            if not image.getpixel((x, y))[3]:
                image.putpixel((x, y), min(points, key=lambda p: (x-p[0])**2+(y-p[1])**2)[2])
    return image


def prepare(output):
    if output.exists():
        raise FileExistsError('Fresh study textures required; preserve prior attempts')
    output.mkdir(parents=True)
    decoded = ROOT / 'artifacts/rodman/source-visual-20261127/decoded'
    extraction = json.loads((decoded/'extraction.json').read_text())
    rows = {r['file']: r for r in extraction['records']}
    sources = {}
    original = load_sources(ROOT/'artifacts/rodman/source-visual-20261127', False)
    container = original['IMG/NBA_STN1.IMG']
    count, _, table = header(container, 0x634)
    skin_sources = {}
    for view in (1, 3, 5):
        name = f'white-red/NBA_STN1/w{view}stand1.png'
        path = decoded/name
        image = Image.open(path).convert('RGBA')
        if hashlib.sha256(image.tobytes()).hexdigest() != rows[name]['rgba_sha256']:
            raise ValueError('Pinned decoded original sprite changed: '+name)
        sources[view] = image
        record = next(table+i*50 for i in range(count)
                      if container[table+i*50:table+i*50+16].split(b'\0', 1)[0] == f'w{view}stand1'.encode())
        _, _, _, width, height, _, payload = struct.unpack_from('<hhhHHhI', container, record+16)
        stride = (width+3)&~3
        skin = image.copy()
        for y in range(height):
            for x in range(width):
                # Source PLYR.ASM assembles the53-entry Rodman flesh palette
                # first. Retain exactly these source pixels, excluding trim,
                # cloth/shoe colors rather than painting arbitrary skin.
                if not 0 < container[payload+y*stride+x] < 53:
                    skin.putpixel((x, y), (0, 0, 0, 0))
        skin_sources[view] = skin
    # Explicit photographed regions, kept in original pixel coordinates.
    specs = {
        'torso_front': (5, (10, 0, 36, 38), (32, 64)),
        'torso_back': (1, (10, 0, 40, 38), (32, 64)),
        'torso_side': (3, (6, 0, 28, 39), (32, 64)),
        'shorts_front': (5, (7, 36, 41, 68), (32, 32)),
        'shorts_back': (1, (7, 35, 42, 67), (32, 32)),
        'shorts_side': (3, (6, 36, 26, 67), (32, 32)),
        'upper_arm': (5, (3, 7, 9, 28), (16, 32)),
        'shoulder': (5, (3, 2, 14, 20), (16, 32)),
        'neck': (5, (18, 0, 29, 9), (16, 16)),
        'forearm': (5, (1, 28, 7, 51), (16, 32)),
        'thigh': (5, (11, 66, 21, 78), (16, 32)),
        'calf': (5, (12, 78, 21, 94), (16, 32)),
        'shoe_front': (5, (11, 94, 24, 110), (16, 32)),
        'shoe_side': (3, (3, 94, 29, 110), (32, 16)),
    }
    records = {}
    for label, (view, box, size) in specs.items():
        skin_only = label in ('upper_arm', 'shoulder', 'neck', 'forearm', 'thigh', 'calf')
        original_image = skin_sources[view] if skin_only else sources[view]
        image = opaque(original_image.crop(box)).resize(size, Image.Resampling.NEAREST)
        destination = output/(label+'.png'); image.save(destination)
        records[label] = dict(source=f'w{view}stand1', original_rectangle=box,
                              derivative_size=size, source_flesh_indices_only_1_through_52=skin_only,
                              sha256=sha(destination))
    source = ROOT/'artifacts/rodman/source-visual-20261127/IMG_HDS9.IMG'
    if not source.is_file():
        source = ROOT/'artifacts/rodman/source/IMG_HDS9.IMG'
    heads = decode(source.read_bytes())
    for label, name in [('head_front', 'RODMAN5'), ('head_side', 'RODMAN3'), ('head_back', 'RODMAN1')]:
        image, metadata = heads[name]
        if metadata['palette'] != 'RODMANGP':
            raise ValueError('Explicit original green Rodman palette required')
        box = image.getbbox()
        destination = output/(label+'.png')
        opaque(image.crop(box)).resize((32, 32), Image.Resampling.NEAREST).save(destination)
        records[label] = dict(source=name, original_rectangle=box, derivative_size=[32, 32],
                              palette=metadata['palette'], sha256=sha(destination))
    manifest = dict(schema='rodman-original-photo-region-textures-v1',
                    source_lock_sha256=sha(ROOT/'scripts/rodman/visual-source-lock.json'),
                    extraction_sha256=sha(decoded/'extraction.json'),
                    operation='Original rectangles, nearest opaque extension, nearest resize; no recoloring',
                    original_game_3d_model=False, records=records)
    (output/'textures.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); result = prepare(args.output)
    print(json.dumps(dict(pass_all=True, textures=len(result['records']), output=str(args.output))))
