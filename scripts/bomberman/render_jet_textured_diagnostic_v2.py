"""Labelled original Jet source views: moving inspection cameras, not original scene composition."""
import argparse
import hashlib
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
from scripts.bomberman.inspect_jet_demo_hierarchies_v3 import local
from scripts.bomberman.render_preview import square_bounds


def source_tris(component, textures, frames, tick, images):
    worlds = []
    for node, value in zip(component['nodes'], frames[tick]):
        matrix = local(value, component['transform_program'])
        worlds.append(matrix if node['parent'] is None else worlds[node['parent']] @ matrix)
    result = []
    for mesh, textured in zip(component['meshes'], textures['meshes']):
        if (mesh['node'], mesh['section']) != (textured['node'], textured['section']):
            raise ValueError('Independent geometry/texture instance identity differs')
        for tri in textured['triangles']:
            vertices = np.asarray(tri['vertices'])
            points = (worlds[mesh['node']] @ np.column_stack([vertices[:, :3], np.ones(3)]).T).T[:, :3]
            tex, state = None, tri['texture']
            uv, wrap = np.zeros((3, 2)), {}
            if state:
                tile = state['tile']
                tex = images[state['name']]
                height, width = tex.shape[:2]
                # This diagnostic deliberately supports only the actual zero-
                # shift, zero-origin and whole-image mask states in this bank.
                if tile['shift_s'] or tile['shift_t'] or state['tile_bounds'][:2] != [0, 0]:
                    raise ValueError('Source needs unsupported shifted/offset texture coordinates')
                if state['tile_bounds'] != [0, 0, (width - 1) * 4, (height - 1) * 4] or tile['cms'] == 3 or tile['cmt'] == 3:
                    raise ValueError('Unsupported tile extent or combined clamp/mirror')
                if (1 << tile['mask_s'], 1 << tile['mask_t']) != (width, height):
                    raise ValueError('Source mask differs from image extent')
                uv = vertices[:, 4:6].astype(float) / 32 * np.asarray(state['scale']) / 65536 / [width, height]
                for axis, mode in [('s', tile['cms']), ('t', tile['cmt'])]:
                    wrap[axis] = 'clamp' if mode & 2 else 'mirror' if mode & 1 else 'repeat'
            # White vertex shade/env makes GAME_CC a direct RGBA texture view.
            # Untextured geometry is neutral gray, not a guessed source material.
            shading = (PV.GAME_CC, np.ones(4), np.ones(4), False, np.ones(3), np.ones(3))
            result.append((points, uv, tex, np.full(3, 180.), wrap, False,
                (np.zeros((3, 3)), np.ones((3, 4))), 0, shading, 0x30, None))
    return result


def controls():
    samples = np.array([[.1, .6, .9, 0.], [.8, .1, .3, 1.]])
    if not np.allclose(PV.combine(PV.GAME_CC, samples, np.ones((2, 3)), np.ones(4), np.ones(4)), samples):
        raise ValueError('Diagnostic white combiner does not reproduce input RGBA')
    shape = np.array([[-1., -1., 0.], [1., -1., 0.], [0., 1., 0.]])
    shading = (PV.GAME_CC, np.ones(4), np.ones(4), False, np.ones(3), np.ones(3))
    def tri(points, texture, color):
        return (points, np.zeros((3, 2)), texture, np.asarray(color, float), {}, False,
            (np.zeros((3, 3)), np.ones((3, 4))), 0, shading, 0x30, None)
    back = tri(shape, None, [0., 255., 0.])
    fore = tri(shape + [0, 0, 1], np.array([[[255., 0., 0., 0.]]]), [255., 0., 0.])
    bounds = (np.array([-1., -1., -1.]), np.array([1., 1., 2.]))
    expected_image = np.asarray(PV.render([back], 0., 32, bounds))
    for ordering in ([fore, back], [back, fore]):
        if not np.array_equal(np.asarray(PV.render(ordering, 0., 32, bounds)), expected_image):
            raise ValueError('Transparent source foreground changed color/depth')
    x = np.array([-5, -1, 0, 3, 4, 7, 8])
    expected = {'repeat': [3, 3, 0, 3, 0, 3, 0], 'mirror': [3, 0, 0, 3, 3, 0, 0], 'clamp': [0, 0, 0, 3, 3, 3, 3]}
    for mode, values in expected.items():
        if not np.array_equal(PV.wrap_coord(x, 4, mode), values):
            raise ValueError('Diagnostic negative/edge addressing control failed: ' + mode)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--geometry', type=Path, required=True)
    p.add_argument('--textures', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--stride', type=int, default=4)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists() or a.stride != 4:
        raise ValueError('Existing sole lease, fresh output and explicit four-tick diagnostic required')
    controls()
    geometry = json.loads((a.geometry / 'geometry.json').read_bytes())
    ledger = json.loads((a.textures / 'textures.json').read_bytes())
    if not geometry['passed'] or not ledger['passed'] or geometry['decoded_bank_sha256'] != ledger['decoded_bank_sha256']:
        raise ValueError('Matching qualified source recovery required')
    a.output.mkdir(parents=True)
    board = Image.new('RGB', (640, 3 * 350), (25, 25, 25))
    swatches = Image.new('RGB', (5 * 180, 3 * 180), (25, 25, 25))
    report = dict(schema='original-Jet-textured-source-diagnostic-v2', rows=[],
        geometry_sha256=hashlib.sha256((a.geometry / 'geometry.json').read_bytes()).hexdigest(),
        texture_ledger_sha256=hashlib.sha256((a.textures / 'textures.json').read_bytes()).hexdigest(),
        controls='direct RGBA combiner and independent signed-coordinate repeat/mirror/clamp edges pass',
        limits=['Source images and alpha; nearest sample, alpha cutout, no source lighting or original combiner.',
            'Untextured faces neutral gray; no backface culling; original billboards/camera/object placement not reconstructed.',
            '48 four-tick samples of192-tick source; no fighter fit/adoption; source zero scales retained.',
            'Each frame independently framed on noncollapsed triangles; moving inspection camera, not original scene travel.',
            'Mathematical ST*BB/32/65536 and floor sampling; no native fixed-rounding/texel-center equivalence claim.'],
        illustrative_playback_samples_per_second=15,
        original_source_update_rate_proven=False,
        original_composed_render_or_gameplay_Jet_identity_or_adoption=False)
    swatch_index = 0
    for row, (component, textures) in enumerate(zip(geometry['components'], ledger['components'])):
        if component['component'] != textures['component']:
            raise ValueError('Component identity differs')
        n = component['component']
        frames = np.load(a.geometry / f'component{n}-source-TRS.npy', allow_pickle=False)
        images = {}
        for record in textures['textures']:
            image = a.textures / f'component{n}' / (record['name'] + '.png')
            if hashlib.sha256(image.read_bytes()).hexdigest() != record['decoded_PNG_sha256']:
                raise ValueError('Source texture PNG changed')
            source = Image.open(image).convert('RGBA')
            images[record['name']] = np.asarray(source).astype(float)
            if not set(np.unique(images[record['name']][:, :, 3])).issubset({0., 255.}):
                raise ValueError('Nonbinary source alpha needs an explicit blend contract')
            plate = Image.new('RGBA', (180, 180), (65, 65, 65, 255))
            shown = source.copy()
            shown.thumbnail((160, 145), Image.Resampling.NEAREST)
            if max(shown.size) < 100:
                shown = source.resize((max(1, source.width * (140 // max(source.size))), max(1, source.height * (140 // max(source.size)))), Image.Resampling.NEAREST)
            plate.alpha_composite(shown, ((180 - shown.width) // 2, 25 + (145 - shown.height) // 2))
            ImageDraw.Draw(plate).text((4, 4), f'C{n} {record["name"]} {source.width}x{source.height}', fill='white')
            swatches.paste(plate.convert('RGB'), ((swatch_index % 5) * 180, (swatch_index // 5) * 180))
            swatch_index += 1
        selected = component['geometry_inspection_source_tick']
        tris = source_tris(component, textures, frames, selected, images)
        for col, (view, yaw) in enumerate([('front', 0.), ('side', math.pi / 2)]):
            bounds = square_bounds(*PV.bounds_of(tris, yaw, 0.))
            image = PV.render(tris, yaw, 320, bounds)
            plate = Image.new('RGB', (320, 350), (25, 25, 25))
            plate.paste(image, (0, 30))
            draw = ImageDraw.Draw(plate)
            draw.text((4, 3), f'Component{n}, source tick{selected}, {view}', fill='white')
            draw.text((4, 16), 'ORIGINAL TEXELS; UNLIT SOURCE DIAGNOSTIC', fill='white')
            plate.save(a.output / f'component{n}-{view}.png')
            board.paste(plate, (col * 320, row * 350))
        ticks = list(range(0, len(frames), a.stride))
        samples = [source_tris(component, textures, frames, tick, images) for tick in ticks]
        sample_board = Image.new('RGB', (8 * 128, 6 * 150), (25, 25, 25))
        framing = []
        for view, yaw in [('front', 0.), ('side', math.pi / 2)]:
            movies = []
            reference = R_bounds = square_bounds(*PV.bounds_of(tris, yaw, 0.))
            minimum_span = float(reference[1][0] - reference[0][0]) * .5
            for i, (tick, sample) in enumerate(zip(ticks, samples)):
                visible = [tri for tri in sample if np.linalg.norm(np.cross(tri[0][1] - tri[0][0], tri[0][2] - tri[0][0])) > 1e-8]
                if visible:
                    bounds = square_bounds(*PV.bounds_of(visible, yaw, 0.))
                    if bounds[1][0] - bounds[0][0] < minimum_span:
                        center = (bounds[0] + bounds[1]) / 2
                        bounds = (center - [minimum_span / 2, minimum_span / 2, 0.],
                                  center + [minimum_span / 2, minimum_span / 2, 0.])
                    image = PV.render(visible, yaw, 224, bounds)
                    span = float(bounds[1][0] - bounds[0][0])
                else:
                    image = Image.new('RGB', (224, 224), (58, 58, 58))
                    ImageDraw.Draw(image).text((6, 100), 'SOURCE GEOMETRY COLLAPSED', fill='white')
                    span = minimum_span
                plate = Image.new('RGB', (224, 252), (25, 25, 25))
                plate.paste(image, (0, 28))
                draw = ImageDraw.Draw(plate)
                draw.text((4, 3), f'C{n} tick{tick:03d} {view}; sampled /4', fill='white')
                draw.text((4, 15), f'INSPECTION span{span:.1f}; UNLIT', fill='white')
                movies.append(plate)
                framing.append(dict(view=view, source_tick=tick, viewport_span=span,
                    collapsed_triangles=len(sample) - len(visible)))
                small = plate.resize((128, 144), Image.Resampling.NEAREST)
                sample_board.paste(small, ((i % 8) * 128, (i // 8) * 150))
            durations = [70, 60, 70] * 16  # Illustrative15samples/s, not original game-clock evidence.
            movies[0].save(a.output / f'component{n}-{view}-sampled.gif', save_all=True,
                append_images=movies[1:], duration=durations, loop=0, disposal=2)
            sample_board.save(a.output / f'component{n}-{view}-samples.png')
        report['rows'].append(dict(component=n, selected_source_tick=selected, source_ticks=len(frames),
            sampled_ticks=ticks, source_triangles=len(tris), texture_count=len(images), framing=framing))
        (a.output / 'rendering.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    board.save(a.output / 'textured-source-components.png')
    swatches.save(a.output / 'original-textures.png')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
