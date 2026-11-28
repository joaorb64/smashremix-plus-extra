"""Extract original Hangtime body references without changing the fighter package.

The photographed body is shared player art, colored with Rodman's actual flesh
and Chicago palettes. Heads remain separate, as in the source containers. This
does not extract a 3D mesh or claim to reproduce the N64 port's asset layout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import urllib.request

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).with_name('visual-source-lock.json')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_sources(destination, fetch):
    lock = json.loads(LOCK.read_text())
    destination.mkdir(parents=True, exist_ok=True)
    sources = {}
    for entry in lock['files']:
        path = destination / entry['local']
        if not path.exists() and fetch:
            with urllib.request.urlopen(entry['url'], timeout=25) as response:
                data = response.read(entry['bytes'] + 1)
            if len(data) != entry['bytes'] or digest(data) != entry['sha256']:
                raise ValueError(f'Download differs: {entry["path"]}')
            path.write_bytes(data)
        data = path.read_bytes()
        if len(data) != entry['bytes'] or digest(data) != entry['sha256']:
            raise ValueError(f'Source differs; preserve it: {path}')
        sources[entry['path']] = data
    return sources


def header(data, version):
    count, palettes, table, actual = struct.unpack_from('<HHIH', data)
    if actual != version or struct.unpack_from('<H', data, 16)[0] != 0xabcd:
        raise ValueError('Unexpected pinned IMG layout')
    if table + count * 50 > len(data):
        raise ValueError('Image table outside container')
    return count, palettes, table


def palette(data, name, version):
    count, palettes, table = header(data, version)
    base = table + count * 50
    # ANEWP declares 245 palette slots, but the final three slots are incomplete.
    # Only named, fully bounded source records are read; none is synthesized.
    for index in range(min(palettes, (len(data) - base) // 26)):
        offset = base + index * 26
        if data[offset:offset + 10].split(b'\0', 1)[0] != name.encode('ascii'):
            continue
        colors, payload = struct.unpack_from('<hI', data, offset + 12)
        if not 0 < colors <= 256 or payload + colors * 2 > len(data):
            raise ValueError(f'Palette outside container: {name}')
        return list(struct.unpack_from('<' + 'H' * colors, data, payload))
    raise ValueError(f'Missing source palette: {name}')


def chicago_palette(sources, suffix):
    head = sources['IMG/HDS9.IMG']
    uniform = sources['IMG/ANEWP.IMG']
    assembly = sources['SRC/PLYR.ASM'].decode('ascii').replace('\r\n', '\n')
    block = assembly.split('\nltshoepal_t\n', 1)[1].split(';dkshoepal_t', 1)[0]
    block = '\n'.join(line.split(';', 1)[0] for line in block.splitlines())
    shoes = [int(value, 16) for value in re.findall(r'\b([0-9a-f]+)h\b', block)]
    if len(shoes) != 13:
        raise ValueError('Expected the actual 13-entry light shoe palette')
    # Exact source order from PLYR.ASM: flesh (including index zero), followed
    # by trim/uniform, 13 shoe colors, swipe and vertical panel colors. The
    # first color in each trim/uniform/swipe/panel record is skipped natively.
    result = palette(head, 'RODMAN_F', 0x634)
    if len(result) != 53:
        raise ValueError('Expected 53 original Rodman flesh colors')
    for prefix, expected in [('TR', 17), ('UN', 25)]:
        part = palette(uniform, f'{prefix}_CHI{suffix}_P', 0x654)
        if len(part) != expected:
            raise ValueError('Unexpected Chicago palette length')
        result += part[1:]
    result += shoes
    for prefix in ['SW', 'VP']:
        part = palette(uniform, f'{prefix}_CHI{suffix}_P', 0x654)
        if len(part) != 12:
            raise ValueError('Unexpected Chicago panel palette length')
        result += part[1:]
    if len(result) != 128:
        raise ValueError('Native player palette must contain 128 colors')
    return result


def decode(data, record, colors):
    flags, x, y, width, height, _, payload = struct.unpack_from('<hhhHHhI', data, record + 16)
    stride = (width + 3) & ~3
    if not 0 < width <= 512 or not 0 < height <= 512 or payload + stride * height > len(data):
        raise ValueError('Pixel record outside container')
    pixels = bytearray()
    for row in range(height):
        for column in range(width):
            index = data[payload + row * stride + column]
            if index >= len(colors):
                raise ValueError('Pixel index outside selected palette')
            color = colors[index]
            pixels.extend((8 * ((color >> 10) & 31), 8 * ((color >> 5) & 31),
                           8 * (color & 31), 255 if index else 0))
    return Image.frombytes('RGBA', (width, height), bytes(pixels)), dict(
        width=width, height=height, anchor=[x, y], flags=flags,
        payload_offset=payload, rgba_sha256=digest(pixels))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'artifacts/rodman/source-visual-20261127')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    sources = load_sources(args.source, args.fetch)
    args.output.mkdir(parents=True, exist_ok=True)
    kits = {'white-red': chicago_palette(sources, 'S'), 'red-white': chicago_palette(sources, 'P')}
    selected = {f'w{view}{pose}' for view in range(1, 6) for pose in ['stand1', 'dst1', 'drcr1']}
    records, previews = [], {}
    for source in ['IMG/NBA_STN1.IMG', 'IMG/NBA_RUN2.IMG']:
        data = sources[source]
        count, _, table = header(data, 0x634)
        for index in range(count):
            offset = table + index * 50
            name = data[offset:offset + 16].split(b'\0', 1)[0].decode('ascii')
            for kit, colors in kits.items():
                decoded, metadata = decode(data, offset, colors)
                filename = f'{kit}/{Path(source).stem}/{name}.png'
                path = args.output / filename
                path.parent.mkdir(parents=True, exist_ok=True)
                decoded.save(path)
                records.append(dict(source=source, index=index, name=name, kit=kit,
                                    file=filename, **metadata))
                if source.endswith('NBA_STN1.IMG') and name in selected:
                    previews[kit, name] = decoded
    if len(records) != 476 or len(previews) != 30:
        raise ValueError('Expected 238 source body records, two kits and 30 selected views')
    sheet = Image.new('RGB', (1100, 1320), (25, 30, 36))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 12), 'NBA HANGTIME - ORIGINAL ARCHIVED 2D PLAYER ART', fill='white')
    draw.text((20, 32), 'Rodman flesh + Chicago alternate white/red (photo reference) and primary red/white.', fill=(215, 220, 225))
    draw.text((20, 52), 'Bodies and heads are separate source sprites. No 3D model or in-game capture is shown.', fill=(215, 220, 225))
    head = sources['IMG/HDS9.IMG']
    count, _, table = header(head, 0x634)
    for column, name in enumerate(['RODMAN1', 'RODMAN2', 'RODMAN3', 'RODMAN4', 'RODMAN5']):
        offset = next(table + i * 50 for i in range(count)
                      if head[table + i * 50:table + i * 50 + 16].split(b'\0', 1)[0].decode('ascii') == name)
        decoded, _ = decode(head, offset, palette(head, 'RODMANGP', 0x634))
        decoded = decoded.resize((decoded.width * 3, decoded.height * 3), Image.Resampling.NEAREST)
        sheet.paste(decoded, (column * 220 + 60, 95), decoded)
        draw.text((column * 220 + 20, 75), name, fill='white')
    rows = [('white-red', 'stand1'), ('white-red', 'dst1'),
            ('white-red', 'drcr1'), ('red-white', 'stand1')]
    for row, (kit, pose) in enumerate(rows):
        for column in range(5):
            name = f'w{column + 1}{pose}'
            decoded = previews[kit, name]
            decoded = decoded.resize((decoded.width * 2, decoded.height * 2), Image.Resampling.NEAREST)
            left = column * 220 + (220 - decoded.width) // 2
            top = 255 + row * 260
            sheet.paste(decoded, (left, top + 20), decoded)
            draw.text((column * 220 + 12, top), f'{kit} / {name}', fill='white')
    sheet.save(args.output / 'hangtime-visual-reference.png')
    report = dict(schema='rodman-original-visual-reference-v1',
                  provenance=json.loads(LOCK.read_text()),
                  palette_assembly='SRC/PLYR.ASM lines 1024-1082 and 3476-3485',
                  body='Original shared photographed 2D player frames; not Rodman-exclusive geometry',
                  heads='Separate original Rodman head views; not composited onto bodies',
                  kits={'white-red': 'Chicago S palettes; matches supplied white/red direction',
                        'red-white': 'Chicago P palettes'},
                  rom_assets_extracted=False, model_changed=False,
                  native_animation_imported=False, gameplay_evidence=False,
                  source_record_count=238, png_count=len(records), records=records)
    (args.output / 'extraction.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Extracted {len(records)} original body PNGs; 30 selected views; both Chicago kits.')


if __name__ == '__main__':
    main()
