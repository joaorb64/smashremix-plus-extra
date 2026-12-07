"""Derive proposed suit colors from the untouched Hero atlas; no quantization."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

COLORS = [('Black', (56, 64, 80)), ('Blue', (55, 120, 225)),
          ('Red', (220, 50, 58)), ('Green', (50, 160, 78))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise ValueError('Fresh asset study required')
    (a.output / 'palettes').mkdir(parents=True)
    raw = np.array(Image.open(a.source).convert('RGBA'))
    mask = (np.ptp(raw[:, :, :3].astype(int), axis=2) == 0) & (raw[:, :, :3].min(axis=2) >= 128) & (raw[:, :, 3] == 255)
    rows = []
    for costume, (name, rgb) in enumerate(COLORS, 1):
        derived = raw.copy()
        derived[mask, :3] = np.rint(raw[mask, 0, None].astype(float) * np.array(rgb)[None, :] / 255).astype(np.uint8)
        if not np.array_equal(derived[~mask], raw[~mask]):
            raise ValueError('Protected atlas texels changed')
        output = a.output / 'palettes' / f'suit-c{costume}.png'
        Image.fromarray(derived).save(output)
        rows.append(dict(costume=costume, name=name, target_rgb=rgb,
            sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    report = dict(schema='bomberman-source-preserving-suit-images-v1',
        source_sha256=hashlib.sha256(a.source.read_bytes()).hexdigest(),
        original_file_unchanged=True, changed_xy=[[int(x), int(y)] for y, x in zip(*np.where(mask))],
        usage='Only existing Body material; original head/Face/stem/accessories unchanged',
        variants=rows, official_Hero_costume_claim=False)
    (a.output / 'assets.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
