"""Actual decoded RGBA16 costume/expression review; CPU, not submitted graphics."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R
import export_model as EX


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    start = time.monotonic()
    out = a.output.resolve()
    out.mkdir(parents=True)
    candidate, baseline = a.package.resolve(), a.baseline.resolve()
    for path in baseline.glob('animations/*.bin'):
        if path.read_bytes() != (candidate / 'animations' / path.name).read_bytes():
            raise ValueError('Motion packet changed: ' + path.name)
    if (candidate / 'bomb.bin').read_bytes() != (baseline / 'bomb.bin').read_bytes():
        raise ValueError('Qualified fireball changed')
    models = []
    records = []
    for name, package, count in [('original', baseline, 1), ('study', candidate, 5)]:
        decoded = out / (name + '-decode')
        EX.main([str(package), str(decoded), '--no-preview', '--no-animations', '--no-reference'])
        fighter = R.native_fighter(package)
        sprites = R.AttachedSprites(package, fighter)
        pose = R.clip_data(package, fighter, ['IDLE'])['IDLE'][1][0]
        for costume in range(count):
            model = R.AnimatedModel(package, decoded, fighter, costume)
            geometries = {face: model.geometry(pose, face, {}) for face in range(11)}
            models.append((name, costume, geometries, sprites, pose))
        records.append(dict(name=name, manifest_sha256=sha(decoded / 'manifest.json'),
            mobj_order=json.loads((decoded / 'manifest.json').read_bytes())['mobj_order'],
            textureparts=fighter.textureparts,
            materials=model.model.man['materials']))
    views = dict(front=0., threequarter=math.pi / 4, side=math.pi / 2, back=math.pi)
    images = {}
    parity = []
    for view, yaw in views.items():
        all_geo = [models[0][2][0] + models[0][3].geometry(models[0][4], yaw)]
        lo, hi = R.PV.bounds_of(all_geo[0], yaw, 0.)
        bounds = R.square_bounds(lo, hi)
        cells = []
        for name, costume, geometries, sprites, pose in models:
            row = []
            for face, geom in geometries.items():
                im = R.PV.render(geom + sprites.geometry(pose, yaw), yaw, 256, bounds)
                images[name, costume, face, view] = np.asarray(im)
                label = Image.new('RGB', (256, 280), (25, 25, 25))
                label.paste(im, (0, 24))
                ImageDraw.Draw(label).text((5, 5), f'{name} C{costume} expression {face}', fill='white')
                target = out / f'{name}-c{costume}-face{face}-{view}.png'
                label.save(target)
                row.append(label.resize((128, 140), Image.Resampling.LANCZOS))
            cells.append(row)
        board = Image.new('RGB', (11 * 128, len(cells) * 140), (25, 25, 25))
        for y, row in enumerate(cells):
            for x, im in enumerate(row):
                board.paste(im, (x * 128, y * 140))
        board.save(out / (view + '-all-expressions.png'))
        for face in range(11):
            old, new = images['original', 0, face, view], images['study', 0, face, view]
            parity.append(dict(view=view, expression=face,
                different_pixels=int(np.count_nonzero(np.any(old != new, axis=2))),
                max_channel_difference=int(np.max(np.abs(old.astype(int) - new.astype(int))))))
        print(json.dumps(dict(view=view, rendered=66)), flush=True)
    overview = Image.new('RGB', (6 * 256, 4 * 280), (25, 25, 25))
    for y, view in enumerate(views):
        for x, (name, costume, *_rest) in enumerate(models):
            im = Image.open(out / f'{name}-c{costume}-face0-{view}.png')
            overview.paste(im, (x * 256, y * 280))
    overview.save(out / 'costume-overview.png')
    if not all(x['different_pixels'] == 0 for x in parity):
        raise ValueError('Original C0 pixel fidelity failed')
    from scripts.bomberman.render_suit_contrast_v1 import render as render_contrast
    render_contrast(candidate, out / 'study-decode', out / 'contrast')
    report = dict(schema='bomberman-body-suit-CPU-review-v2', rendered=264,
        packet_count=sum(1 for _ in baseline.glob('animations/*.bin')),
        all_packets_and_fireball_RAW_exact=True, native_records=records,
        C0_CPU_pixel_comparisons=parity,
        all_C0_CPU_pixels_exact=all(x['different_pixels'] == 0 for x in parity),
        elapsed_seconds=time.monotonic() - start,
        visual_or_native_GPU_accepted=False)
    (out / 'rendering.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('native_records', 'C0_CPU_pixel_comparisons')}), flush=True)


if __name__ == '__main__':
    main()
