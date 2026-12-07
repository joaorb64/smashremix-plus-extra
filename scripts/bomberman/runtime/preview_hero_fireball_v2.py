"""Decode actual owned DL bytes and preview the round fireball; CPU diagnostic."""
import argparse
import ast
from collections import Counter
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import preview as PV


def geometry(raw, pointers, offset, sphere_check=False, expected_triangles=None):
    f = SimpleNamespace(char=raw, char_int=pointers)
    geo, _ = MF.decode_model(f, [], {}, [(0, offset)])
    triangles, signs, edges = [], [], Counter()
    for tri in geo.tris:
        p = np.array([c[1] for c in tri.corners], dtype=float)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if sphere_check:
            signs.append(float(n @ p.mean(0)))
            for a, b in ((0, 1), (1, 2), (2, 0)):
                edges[tuple(sorted((tuple(p[a]), tuple(p[b]))))] += 1
        state = geo.materials[tri.material]
        commands = state['state']
        mode = commands[(0xE2, 0)][1]
        cc = commands[(0xFC, 0)]
        prim = np.array(state['prim']) / 255.
        shading = (cc, prim, np.ones(4), False, PV.LIGHT_COLOR, PV.AMBIENT)
        colors = np.array([c[4] for c in tri.corners], dtype=float) / 255.
        normals = np.tile((0., 0., 1.), (3, 1))
        triangles.append((p, np.zeros((3, 2)), None, np.full(3, 255.), None,
                          bool(mode & 0x4000), (normals, colors), state['geom'] & 0x600,
                          shading, mode & 0x30, None))
    if sphere_check and (len(triangles) != expected_triangles or min(signs) <= 0 or set(edges.values()) != {2}):
        raise ValueError('Decoded phase must have declared outward, closed, nondegenerate triangles')
    return triangles, dict(triangles=len(triangles), min_outward_dot=min(signs) if signs else None,
                           closed_edges=all(v == 2 for v in edges.values()) if signs else None)


def background_renderer(background):
    # Preserve all established raster math; change only its initial clear color.
    tree = ast.parse(inspect.getsource(PV.render))
    changed = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and node.value == 58.0:
            node.value = float(background)
            changed += 1
    if changed != 1:
        raise ValueError('Unexpected CPU raster background contract')
    env = dict(PV.__dict__)
    exec(compile(ast.fix_missing_locations(tree), '<CPU diagnostic clear color>', 'exec'), env)
    return env['render']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resource', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh output required')
    report = json.loads((a.resource / 'resource.json').read_bytes())
    raw = (a.resource / 'bomb.bin').read_bytes()
    if hashlib.sha256(raw).hexdigest() != report['sha256']:
        raise ValueError('Exact generated resource required')
    pointers = MF.chain(raw, 0x40)
    phases, checks = [], []
    for phase in report['phases']:
        tris, check = geometry(raw, pointers, phase['display_list_offset'], True, phase['core_triangles'] + phase['outer_triangles'])
        phases.append(tris)
        checks.append(check)
    descriptor = pointers[0x40]
    prop, _ = geometry(raw, pointers, pointers[descriptor + 4])
    a.output.mkdir(parents=True)
    files = []
    bounds = (np.array([-280., -280., -280.]), np.array([280., 280., 280.]))
    for background in (24, 210):
        render = background_renderer(background)
        for view, yaw in (('front', 0.), ('side', math.pi / 2)):
            images = []
            for tick in range(31):
                age = tick - 5
                phase = 0 if age < 3 else 1 if age < 8 else 2 if age < 13 else 3
                tris = prop if age < 0 else phases[phase] if age < 18 else []
                im = render(tris, yaw, 320, bounds) if tris else Image.new('RGB', (320, 320), (background,) * 3)
                canvas = Image.new('RGB', (320, 354), (20, 20, 20))
                canvas.paste(im, (0, 34))
                draw = ImageDraw.Draw(canvas)
                draw.text((5, 3), f'CPU Hero fireball {view} tick {tick:02d}', fill='white')
                draw.text((5, 17), 'prop R30 / active blast R220; not GPU', fill='white')
                images.append(canvas)
            path = a.output / f'Hero-fireball-{view}-background{background}.gif'
            durations = [round((i + 1) * 1000 / 30) - round(i * 1000 / 30) for i in range(len(images))]
            images[0].save(path, save_all=True, append_images=images[1:], duration=durations,
                           loop=0, optimize=False, disposal=2)
            sheet = Image.new('RGB', (4 * 320, 354), (20, 20, 20))
            for i, tick in enumerate((5, 8, 13, 18)):
                sheet.paste(images[tick], (i * 320, 0))
            sheet.save(a.output / f'Hero-fireball-{view}-background{background}-phases.png')
            files.append(dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    result = dict(schema='bomberman-decoded-Hero-fireball-CPU-preview-v2', resource_sha256=report['sha256'],
                  phase_checks=checks, files=files,
                  boundaries=['actual relocatable VTX/TRI/material bytes; orthographic CPU raster',
                              'CPU translucent sorting differs from native OPA item channel ordering',
                              'no actor/world/floor/fog/collision/native GPU or gameplay acceptance'])
    (a.output / 'preview.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
