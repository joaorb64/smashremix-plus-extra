"""Untextured source-shape diagnostic; no fit, native materials or demo placement."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import preview as PV
from scripts.bomberman.render_preview import square_bounds


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--geometry', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh output required')
    data = json.loads((a.geometry / 'geometry.json').read_bytes())
    a.output.mkdir(parents=True)
    board = Image.new('RGB', (2 * 320, len(data['components']) * 350), (25, 25, 25))
    rows = []
    for row, component in enumerate(data['components']):
        triangles = []
        collapsed = 0
        for mesh in component['meshes']:
            lines = (a.geometry / mesh['obj']).read_text(encoding='utf-8').splitlines()
            points = np.array([[float(x) for x in line.split()[1:]] for line in lines if line.startswith('v ')])
            for points in points.reshape(-1, 3, 3):
                normal = np.cross(points[1] - points[0], points[2] - points[0])
                length = np.linalg.norm(normal)
                if length < 1e-8:
                    collapsed += 1
                    continue
                normals = np.tile(normal / length, (3, 1))
                shading = (PV.GAME_CC, np.ones(4), np.ones(4), True, np.ones(3), np.full(3, .45))
                triangles.append((points, np.zeros((3, 2)), None, np.full(3, 190.), {}, False,
                    (normals, np.ones((3, 4))), 0, shading, 0x30, None))
        if not triangles:
            raise ValueError('Source sample remains fully collapsed; no invented scale')
        for col, (view, yaw) in enumerate([('front', 0.), ('side', math.pi / 2)]):
            bounds = square_bounds(*PV.bounds_of(triangles, yaw, 0.))
            image = PV.render(triangles, yaw, 320, bounds)
            label = Image.new('RGB', (320, 350), (25, 25, 25))
            label.paste(image, (0, 30))
            ImageDraw.Draw(label).text((4, 4), f'Component{component["component"]}, source tick{component["geometry_inspection_source_tick"]}, {view}', fill='white')
            ImageDraw.Draw(label).text((4, 17), 'UN-TEXTURED SHAPE DIAGNOSTIC; NOT FITTED', fill='white')
            label.save(a.output / f'component{component["component"]}-{view}.png')
            board.paste(label, (col * 320, row * 350))
        rows.append(dict(component=component['component'], drawn_triangles=len(triangles),
            naturally_collapsed_triangles=collapsed, source_tick=component['geometry_inspection_source_tick']))
    board.save(a.output / 'source-component-shapes.png')
    report = dict(schema='bomberman-Jet-demo-untextured-shape-diagnostic-v1', rows=rows,
        source_colors_textures_billboard_orientation_original_demo_placement_or_fighter_fit_accepted=False)
    (a.output / 'rendering.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
