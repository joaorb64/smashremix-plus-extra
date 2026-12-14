"""Compare exact R6 and doubled live-bomb geometry at one fixed camera scale."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime.preview_hero_fireball_v2 import geometry, background_renderer, MF


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--r6', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh output required')
    args.output.mkdir(parents=True)
    render = background_renderer(35)
    rows = []
    for label, path in [('R6', args.r6), ('Candidate', args.candidate)]:
        raw = path.read_bytes()
        pointers = MF.chain(raw, 0x40)
        prop = geometry(raw, pointers, 8576)[0]
        images = []
        for scale in (1.45, 1.60, 1.75):
            triangles = [(triangle[0]*scale, *triangle[1:]) for triangle in prop]
            image = render(triangles, 0., 320,
                (np.full(3, -240.), np.full(3, 240.)))
            canvas = Image.new('RGB', (320, 354), (20, 20, 20))
            canvas.paste(image, (0, 34))
            draw = ImageDraw.Draw(canvas)
            draw.text((5, 3), f'{label} live bomb, fuse scale {scale:.2f}', fill='white')
            draw.text((5, 18), 'Same camera; exact resource; CPU preview', fill='white')
            images.append(canvas)
        rows.append(images)
    sheet = Image.new('RGB', (960, 708))
    for y, images in enumerate(rows):
        for x, image in enumerate(images):
            sheet.paste(image, (x*320, y*354))
    sheet.save(args.output/'same-camera.png')
    report = dict(passed=True, R6_sha256=hashlib.sha256(args.r6.read_bytes()).hexdigest(),
        candidate_sha256=hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
        R6_radius=30, candidate_radius=60, diameter_multiplier=2,
        fuse_scales=[1.45, 1.60, 1.75], fixed_camera_radius=240,
        GPU_or_gameplay=False)
    (args.output/'preview.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
