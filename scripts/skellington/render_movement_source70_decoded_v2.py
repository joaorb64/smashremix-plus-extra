"""Actual private107 model/native16 five-motion CPU diagnostic previews.

Uses the matching source view's recorded Blender orthographic projection.
Actual packed geometry/UV/RGBA16/depth/cull are inspected, but this nearest
unlit software raster is not RSP/RDP, native effects, or gameplay footage.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington.inspect_movement_feedback_packets_v1 import worlds
from scripts.skellington.movement_rotation_cubic_v1 import decode_mixed


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def wrap(values, length, mode):
    if mode & 2:
        return np.clip(values, 0, length - 1)
    if mode & 1:
        values = values % (2 * length)
        return np.where(values < length, values, 2 * length - 1 - values)
    return values % length


def raster(triangles, camera, path, label):
    width, height = camera['width'], camera['height']
    pixels = np.full((height, width, 3), (28, 35, 47), np.uint8)
    depth = np.full((height, width), np.inf)
    affine = np.asarray(camera['world_to_normalized_columns'], float)
    origin = np.asarray(camera['world_to_normalized_origin'], float)
    minimum_margin = np.inf
    for points, st, texture, color, tile_modes, geometry in triangles:
        projected = points @ affine + origin
        C.need(np.isfinite(projected).all() and (projected[:, 2] > 0).all(), 'Invalid actual orthographic projection')
        xy = projected[:, :2] * (width, height)
        xy[:, 1] = height - xy[:, 1]
        minimum_margin = min(minimum_margin, float(min(xy[:, 0].min(), xy[:, 1].min(),
            width - xy[:, 0].max(), height - xy[:, 1].max())))
        x0, y0 = np.maximum(np.floor(xy.min(axis=0)).astype(int), (0, 0))
        x1, y1 = np.minimum(np.ceil(xy.max(axis=0)).astype(int), (width - 1, height - 1))
        if x1 < x0 or y1 < y0:
            continue
        a, b, c = xy
        den = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(den) < 1e-10:
            continue
        front = den < 0  # Camera right/up -> PNG right/down reverses winding.
        if geometry & 0x400 and not front or geometry & 0x200 and front:
            continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
        xx, yy = xx + .5, yy + .5
        u = ((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v = ((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
        w = 1-u-v
        z = u*projected[0, 2]+v*projected[1, 2]+w*projected[2, 2]
        region = depth[y0:y1+1, x0:x1+1]
        mask = (u >= -1e-8) & (v >= -1e-8) & (w >= -1e-8) & (z < region)
        rgba = np.broadcast_to(color, (*u.shape, 4)).copy()
        if texture is not None:
            uv = u[..., None]*st[0]+v[..., None]*st[1]+w[..., None]*st[2]
            tx = wrap(np.floor(uv[..., 0]).astype(int), texture.shape[1], tile_modes[0])
            ty = wrap(np.floor(uv[..., 1]).astype(int), texture.shape[0], tile_modes[1])
            rgba *= texture[ty, tx]/255
        mask &= rgba[..., 3] >= 128
        region[mask] = z[mask]
        pixels[y0:y1+1, x0:x1+1][mask] = np.clip(np.rint(rgba[..., :3]), 0, 255).astype(np.uint8)[mask]
    C.need(minimum_margin >= 1.5, 'Actual decoded model cropped by matching source camera')
    image = Image.fromarray(pixels)
    ImageDraw.Draw(image).text((4, 4), label, fill=(255, 240, 160))
    image.save(path)
    return float(minimum_margin)


def sheet(images, path):
    opened = [Image.open(p).convert('RGB') for p in images]
    width, height = opened[0].size
    result = Image.new('RGB', (width*6, height*math.ceil(len(opened)/6)), (28, 35, 47))
    for i, image in enumerate(opened):
        result.paste(image, ((i % 6)*width, (i//6)*height))
    result.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--author-sha256', required=True)
    parser.add_argument('--source-preview', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--view', choices=('front', 'right'), required=True)
    parser.add_argument('--sequence', choices=('contacts', 'all'), required=True)
    args = parser.parse_args()
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing single lease required')
    ctx = C.require_study(args.study_dir, args.author_sha256)
    out = C.fresh_output(ctx, args.output_dir)
    source_folder = C.safe(args.source_preview)
    source_report_path = source_folder / 'preview.json'
    source_report_sha = C.sha(source_report_path)
    source_report = json.loads(source_report_path.read_bytes())
    expected = [(s, t) for s in C.SLOTS for t in C.ticks(s, args.sequence)]
    C.need(source_report['schema'] == 'skellington-source70-source-preview-v2'
        and source_report['pass_all'] is True and source_report['mode'] == 'source'
        and source_report['source_sha256'] == ctx['RAW']['movement_feedback.blend']
        and source_report['authoring_sha256'] == args.author_sha256
        and source_report['package107_RAW'] == ctx['RAW']
        and source_report['view'] == args.view and source_report['sequence'] == args.sequence
        and [(r['slot'], r['tick']) for r in source_report['records']] == expected,
        'Actual complete matched source view required')
    C.need(all(C.sha(source_folder / r['image']) == r['image_sha256'] for r in source_report['records']),
        'Actual source frames changed')
    C.need(all(C.sha(ROOT/n) == h for n, h in source_report['helpers_RAW'].items()),
        'Consumed source preview helper changed')
    camera = source_report['camera']
    profile = json.loads((ctx['package'] / 'profile.json').read_bytes())
    fighter = MF.load(ctx['package'] / 'main.bin', ctx['package'] / 'character.bin',
        profile['donor']['main']['table_head'], profile['donor']['main']['resource_head'],
        profile['donor']['character']['table_head'])
    hi = fighter.details['hi']
    geometry, _ = MF.decode_model(fighter, hi['joints'], hi['mobjs'], [(j.index, j.dl) for j in hi['joints']])
    C.need(len(geometry.tris) == 3502, 'Complete current3502-face ordinary body required')
    materials = {}
    texture_readset = {}
    for key, data in geometry.materials.items():
        texture = None
        if data['tex_on']:
            fmt, bits = data['tile']
            width, height = MF.texture_dimensions(data['size'], data['wrap'])
            offset = data['img']
            C.need((fmt, bits) == (0, 2) and type(offset) is int
                   and offset >= 0 and width*height <= 2048
                   and offset+MF.row_bytes(width, bits)*height <= len(fighter.char),
                   'Actual bounded RGBA16 source material required')
            raw = fighter.char[offset:offset+MF.row_bytes(width, bits)*height]
            texture_readset[str(offset)] = dict(width=width, height=height,
                sha256=hashlib.sha256(raw).hexdigest())
            texture = MF.decode_texture(fighter.char, offset, fmt, bits, width, height, data['pal'])
        materials[key] = (texture, np.asarray(data['prim'], float), data['wrap'][:2], data['geom'])
    conversion_inverse = np.linalg.inv(np.asarray(profile['authoring_to_runtime'], float))
    tracks = {s: decode_mixed(s,(ctx['package'] / 'animations' / (s+'.bin')).read_bytes()) for s in C.SLOTS}
    C.need(all({t.duration for t in tracks[s].values()} == {C.DURATIONS[s]} for s in C.SLOTS),
           'Current actual five native clock domains changed')
    helpers = {str(Path(x).relative_to(ROOT)).replace('\\', '/'): C.sha(x)
               for x in (__file__, C.__file__, MF.__file__, sys.modules[worlds.__module__].__file__,
                         sys.modules[decode_mixed.__module__].__file__)}
    out.mkdir(parents=True)
    report = dict(schema='skellington-source70-decoded-preview-v2', pass_all=False, mode='decoded',
        view=args.view, sequence=args.sequence, source_sha256=ctx['RAW']['movement_feedback.blend'],
        authoring_sha256=args.author_sha256, package107_RAW=ctx['RAW'], helpers_RAW=helpers,
        source_preview_sha256=source_report_sha, source_fps=60, records=[], sheets=[],
        camera=camera, actual_ordinary_face_count=3502, RGBA16_texture_readset=texture_readset,
        source_saved=False, native_CPU_GPU_gameplay_or_visual_acceptance=False,
        boundaries=['Actual3502 packed ordinary body triangles and native16 decoded five motion packets',
            'Matching source Blender orthographic camera; no guessed projection or pixel-equality claim',
            'Host Float64 TRS/depth/cull and unlit nearest RGBA16; combiner/lighting/filter/RDP not executed',
            'Actor-local without Size, FP/world movement, terrain, particles or jump-height simulation'])
    def save():
        (out / 'preview.json').write_bytes(encode(report))
    try:
        for slot in C.SLOTS:
            group = []
            for tick in C.ticks(slot, args.sequence):
                frames = worlds(profile, tracks[slot], tick)
                triangles = []
                for tri in geometry.tris:
                    points = np.asarray([frames[c[0]][:3, :3] @ np.asarray(c[1], float)
                        + frames[c[0]][:3, 3] for c in tri.corners]) @ conversion_inverse.T
                    texture, color, tile_modes, geom = materials[tri.material]
                    st = np.asarray([c[3] for c in tri.corners], float)-np.asarray(tri.tile_ul)
                    triangles.append((points, st, texture, color, tile_modes, geom))
                image = out / f'{slot.lower()}-{args.view}-{tick:06.2f}.png'
                margin = raster(triangles, camera, image, f'DECODED {slot} {tick:g}')
                report['records'].append(dict(slot=slot, action=ctx['takes'][slot]['action'], tick=tick,
                    duration_ticks=C.DURATIONS[slot], image=image.name, image_sha256=C.sha(image),
                    actual_face_count=3502, margin_pixels=margin))
                group.append(image)
                save()
            for first in range(0, len(group), 24):
                path = out / f'{slot.lower()}-{args.view}-page{first//24:02}.png'
                sheet(group[first:first+24], path)
                report['sheets'].append(dict(image=path.name, image_sha256=C.sha(path),
                    slot=slot, first_record=first, records=min(24, len(group)-first)))
        C.unchanged(ctx)
        C.need(C.sha(source_report_path) == source_report_sha
               and all(C.sha(ROOT / n) == h for n, h in helpers.items())
               and all(C.sha(source_folder/r['image']) == r['image_sha256'] for r in source_report['records']),
               'Consumed preview readset changed')
        report.update(pass_all=True, frame_count=len(expected), input_readset_unchanged=True)
        save()
        print(json.dumps(dict(pass_all=True, mode='decoded', view=args.view,
            frames=len(expected), manifest_sha256=C.sha(out / 'preview.json'))))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
