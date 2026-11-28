"""Derive exact native CI4/CI8 material inputs without subdividing source faces.

Uses the established material encoder. Every potentially sampled body texel
and all detail texels are compared at native RGBA5551 precision; no palette
reduction, new vertices, guessed skin weights or texture painting is used.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import materials as MAT

NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
DAE = '8e42dd6db213df294277944054cf264b0f4e0fd68b8418a31831793fff46ae8a'
TEXTURE = '95ecd6b37a7de721f1b209387bd69bf906cba989b4453affe02174f4a381dacc'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def face_uvs(path):
    document = ET.parse(path).getroot()
    nodes = {n.get('id'): n for n in document.iter() if n.get('id')}
    tri = document.find('c:library_geometries/c:geometry/c:mesh/c:triangles', NS)
    inputs = {n.get('semantic'): n for n in tri.findall('c:input', NS)}
    source = nodes[inputs['TEXCOORD'].get('source')[1:]]
    values = list(map(float, source.find('c:float_array', NS).text.split()))
    stride = int(source.find('c:technique_common/c:accessor', NS).get('stride'))
    uv = [values[i:i + stride][:2] for i in range(0, len(values), stride)]
    indices = list(map(int, tri.find('c:p', NS).text.split()))
    width = max(int(n.get('offset')) for n in inputs.values()) + 1
    offset = int(inputs['TEXCOORD'].get('offset'))
    result = [[uv[indices[k + offset]] for k in range(i, i + width * 3, width)]
              for i in range(0, len(indices), width * 3)]
    if len(result) != 600:
        raise ValueError('The selected complete600 original faces are required')
    return result


def box(coords, margin=0):
    # Native ST is rounded to1/32 texel before interpolation. A conservative
    # rectangle contains every reachable nearest-sampled source texel.
    x = [round(u * 64 * 32) / 32 for u, v in coords]
    y = [round((1 - v) * 64 * 32) / 32 for u, v in coords]
    return (math.floor(min(x)) - margin, math.floor(min(y)) - margin,
            math.floor(max(x)) + margin, math.floor(max(y)) + margin)


def indexed(path, rgba, colors, capacity):
    palette = sorted(colors)
    if len(palette) > capacity:
        raise ValueError('No source palette reduction is allowed')
    lookup = {color: i for i, color in enumerate(palette)}
    height, width = rgba.shape[:2]
    indices = np.array([lookup.get(tuple(pixel), 0) for pixel in rgba.reshape(-1, 4)], np.uint8).reshape(height, width)
    padded = palette + [palette[0]] * (capacity - len(palette))
    image = Image.fromarray(indices, mode='P')
    image.putpalette([v for color in padded for v in color[:3]])
    image.info['transparency'] = bytes(color[3] for color in padded)
    image.save(path, bits=4 if capacity == 16 else 8)
    return palette


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source_dir.resolve(), args.output_dir.resolve()
    dae, texture = source / 'Godzilla.dae', source / 'godzilla_64.png'
    if sha(dae) != DAE or sha(texture) != TEXTURE or output.exists():
        raise ValueError('Exact original input/fresh material output required')
    uv = face_uvs(dae)
    with Image.open(texture) as image:
        original = np.asarray(image.convert('RGBA')).copy()
    if original.shape != (64, 64, 4):
        raise ValueError('Original64px diffuse required')
    body, detail, body_colors = [], [], set()
    for index, coords in enumerate(uv):
        x0, y0, x1, y1 = box(coords, margin=1)
        colors = {tuple(original[y % 64, x % 64]) for y in range(y0, y1 + 1)
                  for x in range(x0, x1 + 1)}
        if len(colors) > 16:
            if not all(0 <= u <= 1 and 0 <= v < .5 for u, v in coords):
                raise ValueError('Detail face does not fit the exact original lower32px crop')
            detail.append(index)
        else:
            body.append(index)
            body_colors |= colors
    if (len(body), len(detail), len(body_colors)) != (524, 76, 6):
        raise ValueError('Actual complete original-source texture coverage changed')
    output.mkdir(parents=True)
    body_png, detail_png = output / 'godzilla-body-ci4.png', output / 'godzilla-detail-ci8.png'
    body_palette = indexed(body_png, original, body_colors, 16)
    cropped = original[32:64].copy()
    detail_palette = indexed(detail_png, cropped, {tuple(p) for p in cropped.reshape(-1, 4)}, 32)
    props = dict(n64_filter='point', n64_wrap_s='repeat', n64_wrap_t='repeat')
    MAT.FLIP_V = False
    encoded = {}
    for name, path, format_ in (('body', body_png, 'CI4'), ('detail', detail_png, 'CI8')):
        material = MAT.Material('Godzilla_' + name, None, b'', str(output),
                                [MAT.load_indexed(path)], dict(props, n64_format=format_), 1)
        if material.warnings or len(material.images) != 1 or len(material.palettes) != 1 or len(material.images[0]) != 2048:
            raise ValueError('Existing encoder must preserve exact source indices within2KiB')
        (output / (name + '-texture.bin')).write_bytes(material.images[0])
        (output / (name + '-palette.bin')).write_bytes(material.palettes[0])
        indices = MAT.unpack(material.images[0], 4 if name == 'body' else 8, material.w * material.h)
        palette = np.frombuffer(material.palettes[0], dtype='>u2')
        native = palette[indices].reshape(material.h, material.w)
        encoded[name] = dict(material=material, native=native)
    observations, corner_checks = 0, []
    for index, coords in enumerate(uv):
        is_detail = index in detail
        x0, y0, x1, y1 = box(coords, margin=0 if is_detail else 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                expected = MAT.rgba5551(original[y % 64, x % 64])
                if is_detail:
                    if not 32 <= y < 64:
                        raise ValueError('Actual quantized detail UV reaches outside the exact crop: ' +
                            str(dict(face=index, x=x, y=y, box=[x0, y0, x1, y1], original_uv=coords)))
                    actual = encoded['detail']['native'][y - 32, x % 64]
                else:
                    actual = encoded['body']['native'][y % 64, x % 64]
                if actual != expected:
                    raise ValueError('Potentially sampled native texel changed: ' +
                        str(dict(face=index, material='detail' if is_detail else 'body', x=x, y=y,
                                 expected_RGBA5551=int(expected), actual_RGBA5551=int(actual),
                                 box=[x0, y0, x1, y1], original_uv=coords)))
                observations += 1
        if is_detail:
            offsets = [round((1 - v) * 64 * 32) - round((1 - 2 * v) * 32 * 32)
                       for u, v in coords]
            if offsets != [1024, 1024, 1024]:
                raise ValueError('The detail crop must be an exact constant32-row ST offset')
            corner_checks.append(dict(face=index, original_vs_detail_native_ST_offset=offsets))
    materials = {}
    for name in encoded:
        material = encoded[name]['material']
        materials[name] = dict(image=str(body_png if name == 'body' else detail_png),
            image_sha256=sha(body_png if name == 'body' else detail_png),
            props=dict(props, n64_format=material.format), dimensions=[material.w, material.h],
            native_texture_bytes=len(material.images[0]), native_palette_bytes=len(material.palettes[0]),
            palette_entries=material.n_pal,
            source_palette_colors=[list(map(int, color)) for color in (body_palette if name == 'body' else detail_palette)],
            faces=body if name == 'body' else detail,
            source_Blender_UV_transform=dict(u_scale=1, v_scale=1 if name == 'body' else 2),
            original_UV_layer_must_be_retained=True)
    report = dict(pass_all=True, source_DAE_sha256=DAE, source_texture_sha256=TEXTURE,
        all600_faces_represented=True, source_face_count=600, new_vertices=0,
        original_skin_weights_and_positions_unchanged=True, palette_reduction=False,
        actual_existing_material_encoder=str(Path(MAT.__file__).relative_to(ROOT)),
        material_encoder_sha256=sha(MAT.__file__), materials=materials,
        actual_native_source_texel_comparisons=observations, detail_ST_identity_checks=corner_checks,
        native_precision='Existing RGBA5551 conversion; transparent RGB becomes0 as in the existing encoder',
        unused_body_atlas_texels_replaced=True,
        replaced_texels_are_outside_every_body_face_conservative_repeating_UV_box=True,
        source_reference_PNG_and_UVs_unchanged=True,
        export_and_full_native_visual_qualification_pending=True)
    if sha(dae) != DAE or sha(texture) != TEXTURE:
        raise ValueError('Original source input changed')
    (output / 'texture-plan.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, faces=600, materials=2, texel_comparisons=observations,
                          body_faces=524, detail_faces=76, no_new_vertices=True,
                          native_texture_bytes=[2048, 2048], palette_reduction=False)))


if __name__ == '__main__':
    main()
