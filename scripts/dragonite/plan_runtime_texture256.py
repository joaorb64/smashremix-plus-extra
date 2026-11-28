"""Source-derived256 runtime texture CANDIDATE; original512 remains preserved.

This explicitly changes the runtime image via a deterministic2x2 BOX average.
Each pass draws the original whole triangle. A one-pixel transparent clamp
border rejects samples outside that tile, avoiding new cross-joint vertices.
All passes use identical source-global ST; native tile origins supply offsets.
This proves texture coverage/TMEM and records an explicit file budget only.
The actual emitted cache/DLs and complete character-file cap remain pending.
"""
import argparse
from collections import Counter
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
import model_files as MF

NS = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
DAE_SHA = '909a8fde593c173b193e31844df8e1a8c1772e7f9a0f4f01618847c22e8df27e'
TEXTURE_SHA = '5fbb39322e63ebff4be26ea57b9d6ecb39e24e34c6f922b57165e83f9bcafb2b'
RESOLUTION = 256
TILE_W, TILE_H = 64, 32
INNER_W, INNER_H = TILE_W - 2, TILE_H - 2


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def native5551(rgba):
    rgba = np.asarray(rgba, np.uint16)
    return ((rgba[:, :, 0] >> 3) << 11) | ((rgba[:, :, 1] >> 3) << 6) | \
           ((rgba[:, :, 2] >> 3) << 1) | (rgba[:, :, 3] >= 128).astype(np.uint16)


def pixel_errors(original, candidate, mask):
    y, x = np.nonzero(mask)
    before, after = original[y, x], candidate[y // 2, x // 2]
    channels = lambda values: np.stack(((values >> 11) & 31, (values >> 6) & 31,
                                       (values >> 1) & 31, values & 1), axis=1).astype(np.int16)
    delta = np.abs(channels(after) - channels(before))
    return dict(compared_original512_texel_centers=len(x), changed_native5551_pixels=int(np.count_nonzero(before != after)),
        changed_alpha_pixels=int(np.count_nonzero(delta[:, 3])),
        maximum_absolute_error_RGBA5_5_5_1=delta.max(axis=0).tolist(),
        mean_absolute_error_RGBA5_5_5_1=delta.mean(axis=0).tolist(),
        RMSE_RGBA5_5_5_1=np.sqrt((delta.astype(float) ** 2).mean(axis=0)).tolist(),
        sample_rule='Original512 texel centers reconstructed by the candidate256 native point sample',
        rendered_ST_quantization_edges_native_GPU_and_visual_acceptance_pending=True)


def source_faces(dae):
    document = ET.parse(dae).getroot()
    by_id = {node.get('id'): node for node in document.iter() if node.get('id')}

    def array(reference):
        node = by_id[reference.lstrip('#')]
        values = list(map(float, node.find('c:float_array', NS).text.split()))
        stride = int(node.find('c:technique_common/c:accessor', NS).get('stride', '1'))
        return [values[i:i + stride] for i in range(0, len(values), stride)]

    triangles = document.find('c:library_geometries/c:geometry/c:mesh/c:triangles', NS)
    inputs = {node.get('semantic'): node for node in triangles.findall('c:input', NS)}
    uv = array(inputs['TEXCOORD'].get('source'))
    indices = list(map(int, triangles.find('c:p', NS).text.split()))
    width = max(int(node.get('offset')) for node in inputs.values()) + 1
    vo, uo = (int(inputs[key].get('offset')) for key in ('VERTEX', 'TEXCOORD'))
    weights = document.find('c:library_controllers/c:controller/c:skin/c:vertex_weights', NS)
    wi = {node.get('semantic'): node for node in weights.findall('c:input', NS)}
    counts = list(map(int, weights.find('c:vcount', NS).text.split()))
    if counts != [1] * 785:
        raise ValueError('Exact original rigid785-vertex source required')
    values = list(map(int, weights.find('c:v', NS).text.split()))
    ww = max(int(node.get('offset')) for node in wi.values()) + 1
    jo = int(wi['JOINT'].get('offset'))
    owners = [values[i + jo] for i in range(0, len(values), ww)]
    result = []
    for face, start in enumerate(range(0, len(indices), 3 * width)):
        corners = list(range(start, start + 3 * width, width))
        result.append(dict(face=face, vertices=[indices[i + vo] for i in corners],
            source_owner_ids=[owners[indices[i + vo]] for i in corners],
            source_uv=[uv[indices[i + uo]][:2] for i in corners]))
    if len(result) != 1554:
        raise ValueError('Exact original1554 faces required')
    return result


def reachable_cells(source_uv):
    triangle = np.array(source_uv, float)
    triangle[:, 1] = 1. - triangle[:, 1]
    triangle = np.round(triangle * RESOLUTION * 32) / 32
    source_triangle = triangle.copy()
    # The supplied source has whole UV islands in neighboring image repeats.
    # One common integer-period translation per WHOLE triangle preserves its
    # interpolation and texel selection. Never wrap vertices independently.
    period = np.floor(triangle.mean(axis=0) / RESOLUTION).astype(int) * RESOLUTION
    triangle -= period
    if not np.array_equal(source_triangle - triangle, np.broadcast_to(period, triangle.shape)) or \
            not np.array_equal(source_triangle[1:] - source_triangle[0], triangle[1:] - triangle[0]):
        raise ValueError('Common whole-triangle period translation changed its native ST interpolation')
    # This is the actual measured source-island bound, not arbitrary modulo
    # splitting of a triangle crossing a texture seam.
    if triangle.min() < 2 or triangle.max() > 254:
        raise ValueError('A source triangle crosses the measured normalized256 island bounds')
    lower = np.floor(triangle.min(axis=0)).astype(int) - 1
    upper = np.ceil(triangle.max(axis=0)).astype(int) + 1
    xx, yy = np.meshgrid(np.arange(lower[0], upper[0] + 1) + .5,
                         np.arange(lower[1], upper[1] + 1) + .5)
    points = np.stack((xx, yy), axis=-1)
    intersects = np.ones(xx.shape, bool)
    axes = [np.array([1., 0.]), np.array([0., 1.])]
    for i in range(3):
        edge = triangle[(i + 1) % 3] - triangle[i]
        axes.append(np.array([-edge[1], edge[0]]))
    # Separating axes for the closed triangle and each closed unit texel cell.
    # Boundary contact includes both neighbors, a conservative point-filter set.
    for axis in axes:
        extent = triangle @ axis
        center, radius = points @ axis, .5 * np.abs(axis).sum()
        intersects &= (center + radius >= extent.min()) & (center - radius <= extent.max())
    y, x = np.nonzero(intersects)
    return [(int(i + lower[0]), int(j + lower[1])) for i, j in zip(x, y)], \
        triangle.tolist(), source_triangle.tolist(), period.tolist()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing shared heavy-resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--exact-plan-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source_dir.resolve(), args.output_dir.resolve()
    exact_dir = args.exact_plan_dir.resolve()
    dae, texture = source / 'dragonite.DAE', source / 'model138.png'
    if sha(dae) != DAE_SHA or sha(texture) != TEXTURE_SHA or output.exists():
        raise ValueError('Exact original source and fresh texture-plan output required')
    exact_path = exact_dir / 'exact-texture-plan.json'
    lower_path = exact_dir / 'cap-lower-bound.json'
    if sha(exact_path) != '53e6a4261bda49c41fe1cc9b21f525bc92e952e09d5adc59ce50c6d06fbd6804' or \
            sha(lower_path) != '2d51d95eaced961fb95169151bc83e003411c46647af328bf397e2a0ef5e81c4':
        raise ValueError('Actual measured512 route and its complete dedup/ST lower bound required')
    exact = json.loads(exact_path.read_text())
    lower = json.loads(lower_path.read_text())
    if lower['lower_bound'] <= lower['existing_cap']:
        raise ValueError('Runtime256 study requires the actual measured512 route cap blocker')
    with Image.open(texture) as image:
        original_image = image.convert('RGBA')
        original_rgba = np.array(original_image, np.uint16)
        candidate_image = original_image.resize((RESOLUTION, RESOLUTION), Image.Resampling.BOX)
        rgba = np.array(candidate_image, np.uint16)
    if original_rgba.shape != (512, 512, 4) or not np.all(original_rgba[:, :, 3] == 255):
        raise ValueError('Actual original opaque512 diffuse required')
    if rgba.shape != (256, 256, 4) or not np.all(rgba[:, :, 3] == 255):
        raise ValueError('Derived256 BOX candidate must preserve the original opaque alpha')
    original512, original = native5551(original_rgba), native5551(rgba)
    reachable512 = np.zeros((512, 512), bool)
    for record in exact['tiles'].values():
        path = Path(record['image'])
        if sha(path) != record['image_sha256']:
            raise ValueError('Actual512 reachable-cell mask changed')
        with Image.open(path) as image:
            mask = np.array(image.convert('RGBA'))[:, :, 3] > 0
        y, x = np.nonzero(mask)
        ox, oy = record['source_virtual_origin']
        reachable512[(oy + y - 1) % 512, (ox + x - 1) % 512] = True
    if int(reachable512.sum()) != exact['exact_original_native_cell_comparisons']:
        raise ValueError('Complete actual177751 original reachable512 cells required')
    error_reachable = pixel_errors(original512, original, reachable512)
    error_full = pixel_errors(original512, original, np.ones((512, 512), bool))
    output.mkdir(parents=True)
    candidate_path = output / 'dragonite-runtime256-CANDIDATE.png'
    candidate_native_rgba = np.stack((((original >> 11) & 31) * 255 // 31,
        ((original >> 6) & 31) * 255 // 31, ((original >> 1) & 31) * 255 // 31,
        (original & 1) * 255), axis=2).astype(np.uint8)
    Image.fromarray(candidate_native_rgba).save(candidate_path)
    faces = source_faces(dae)
    used, all_cells, pass_count = {}, set(), 0
    for face in faces:
        cells, st, original_st, period = reachable_cells(face['source_uv'])
        face['quantized_source_ST_at_candidate256_scale_texels'] = original_st
        face['quantized_native_period_normalized_ST_texels'] = st
        face['source_to_native_subtracted_integer256_period_texels'] = period
        face['actual_reachable_cell_count'] = len(cells)
        tiles = sorted({(x // INNER_W, y // INNER_H) for x, y in cells})
        face['tile_passes'] = [list(tile) for tile in tiles]
        pass_count += len(tiles)
        all_cells.update(cells)
        for x, y in cells:
            tile = (x // INNER_W, y // INNER_H)
            used.setdefault(tile, set()).add((x, y))
    min_x = min(tx * INNER_W for tx, ty in used)
    min_y = min(ty * INNER_H for tx, ty in used)
    bias = [max(1, 1 - min_x), max(1, 1 - min_y)]
    for face in faces:
        packed = np.rint((np.asarray(face['quantized_native_period_normalized_ST_texels']) + bias) * 32)
        if packed.min() < -32768 or packed.max() > 32767:
            raise ValueError('Candidate256 source-global ST exceeds native signed16')
    (output / 'tiles').mkdir()
    MAT.FLIP_V = False
    records, formats, native_bytes, observations = {}, Counter(), 0, 0
    props = dict(n64_filter='point', n64_wrap_s='clamp', n64_wrap_t='clamp')
    for (tx, ty), cells in sorted(used.items()):
        origin = [tx * INNER_W, ty * INNER_H]
        values = sorted({0} | {int(original[y % RESOLUTION, x % RESOLUTION]) for x, y in cells})
        format_ = 'CI4' if len(values) <= 16 else 'CI8' if len(values) <= 256 else 'RGBA16'
        canvas = np.zeros((TILE_H, TILE_W, 4), np.uint8)
        for x, y in cells:
            ix, iy = x - origin[0] + 1, y - origin[1] + 1
            if not 1 <= ix < TILE_W - 1 or not 1 <= iy < TILE_H - 1:
                raise ValueError('An actual reachable source cell escaped the transparent border')
            canvas[iy, ix] = MF.rgba16(int(original[y % RESOLUTION, x % RESOLUTION]))
        path = output / 'tiles' / f'tile_{tx}_{ty}.png'
        if format_ in ('CI4', 'CI8'):
            capacity = 16 if format_ == 'CI4' else min(256, math.ceil(len(values) / 16) * 16)
            palette = [MF.rgba16(v) for v in values] + [(0, 0, 0, 0)] * (capacity - len(values))
            lookup = {tuple(color): i for i, color in enumerate(palette[:len(values)])}
            indices = np.array([lookup[tuple(pixel)] for pixel in canvas.reshape(-1, 4)], np.uint8).reshape(TILE_H, TILE_W)
            image = Image.fromarray(indices, mode='P')
            image.putpalette([v for color in palette for v in color[:3]])
            image.info['transparency'] = bytes(color[3] for color in palette)
            image.save(path, bits=4 if format_ == 'CI4' else 8)
        else:
            Image.fromarray(canvas, 'RGBA').save(path)
        material = MAT.Material(path.stem, None, b'', str(output / 'tiles'), [MAT.load_indexed(path)],
                                dict(props, n64_format=format_), 1)
        if material.warnings or material.uses_mobj() or not material.cutout:
            raise ValueError('Derived256 tile must use existing inline encoder and binary alpha compare')
        limit = 2048 if format_.startswith('CI') else 4096
        if len(material.images[0]) > limit:
            raise ValueError('Actual encoded source tile exceeds native TMEM')
        image_bytes, palette_bytes = material.images[0], material.palettes[0] if material.ci else b''
        (path.with_suffix('.texture.bin')).write_bytes(image_bytes)
        if palette_bytes:
            (path.with_suffix('.palette.bin')).write_bytes(palette_bytes)
            native = np.frombuffer(palette_bytes, '>u2')[MAT.unpack(image_bytes, 4 if format_ == 'CI4' else 8, TILE_W * TILE_H)].reshape(TILE_H, TILE_W)
        else:
            native = np.frombuffer(image_bytes, '>u2').reshape(TILE_H, TILE_W)
        if np.any(native[0]) or np.any(native[-1]) or np.any(native[:, 0]) or np.any(native[:, -1]):
            raise ValueError('Actual native clamp border is not fully transparent')
        for x, y in cells:
            local_x, local_y = x - origin[0] + 1, y - origin[1] + 1
            if native[local_y, local_x] != original[y % RESOLUTION, x % RESOLUTION]:
                raise ValueError('Actual existing encoder changed a DERIVED256 reachable5551 pixel')
            observations += 1
        render_ul = [origin[i] + bias[i] - 1 for i in range(2)]
        if any(not 0 <= v or v + size - 1 > 1023 for v, size in zip(render_ul, (TILE_W, TILE_H))):
            raise ValueError('Source-global native render tile origin exceeds unsigned10.2 range')
        key = f'{tx},{ty}'
        records[key] = dict(image=str(path), image_sha256=sha(path), format=format_, props=props,
            source_virtual_origin=origin, native_render_tile_UL_texels=render_ul,
            native_texel_bytes=len(image_bytes), native_palette_bytes=len(palette_bytes),
            native_total_bytes=len(image_bytes) + len(palette_bytes), derived_candidate_colors=len(values) - 1,
            source_cells=len(cells), storage_dimensions=[TILE_W, TILE_H], content_dimensions=[INNER_W, INNER_H],
            clamp_border_pixels=1, derived256_reachable_RGBA5551_exact=True,
            original512_pixels_changed_and_measured_separately=True)
        formats[format_] += 1
        native_bytes += records[key]['native_total_bytes']
    if observations != len(all_cells):
        raise ValueError('A reachable original source cell has duplicate or missing tile ownership')
    report = dict(pass_materials=True, installed=False, native_fighter=False,
        source_DAE_sha256=DAE_SHA, source_texture_sha256=TEXTURE_SHA,
        schema='dragonite-source-derived256-runtime-CANDIDATE-v1',
        original_resolution=[512, 512], runtime_candidate_resolution=[256, 256],
        no_texture_resampling=False,
        resampling='Pillow BOX2x2 average of original8-bit RGBA, then explicit native5551 quantization',
        candidate_PNG_depicts_actual_native5551_colors=True,
        palette_reduction=False, runtime_candidate_adopted=False,
        candidate_image=str(candidate_path), candidate_image_sha256=sha(candidate_path),
        actual_original512_plan_sha256=sha(exact_path), actual512_cap_lower_bound_sha256=sha(lower_path),
        reachable_original5551_reconstruction_error=error_reachable,
        full_original5551_reconstruction_error=error_full,
        original_source_geometry_and_skin_vertices_unchanged=True, original_faces=1554,
        actual_source_face_owner_counts=dict(Counter(len(set(face['source_owner_ids'])) for face in faces)),
        native_global_ST_scale_texels=RESOLUTION, native_global_ST_bias_texels=bias,
        native_global_ST_identical_across_every_tile_pass=True,
        per_face_common_integer256_period_subtraction_preserves_scaled_UV_interpolation=True,
        individual_source_vertices_not_modulo_wrapped=True,
        exact_original_UV_retained=True, candidate256_ST_quantization_changes_explicit=True,
        native_render_tile_origin_requires_explicit_F2_fields=True,
        masks_use_existing_binary_alpha_compare=True,
        conservative_triangle_unit_texel_intersection='closed-cell separating axis test after native ST1/32 quantization',
        exact_derived256_native_cell_comparisons=observations, tiles=records, formats=dict(formats),
        encoded_texel_and_palette_bytes=native_bytes, original_whole_triangle_passes=pass_count,
        minimum_triangle_command_bytes=8 * math.ceil(pass_count / 2),
        file_limit=262140, remaining_for_vertices_DLs_descriptors_and_retained_resources=262140 - native_bytes,
        actual_emitted_native_cache_and_complete_file_cap_pending=True,
        original512_source_reference_unchanged=True,
        original27_joints1554_faces_source_UV_and_skin_unchanged=True,
        front_side_and_full_motion_visual_review_required_before_adoption=True, faces=faces)
    if sha(dae) != DAE_SHA or sha(texture) != TEXTURE_SHA:
        raise ValueError('Original supplied source changed')
    (output / 'runtime-texture-candidate.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_materials=True, tiles=len(records), formats=dict(formats),
        native_texture_palette_bytes=native_bytes, original_triangle_passes=pass_count,
        actual_complete_file_cap_pending=True, installed=False)))


if __name__ == '__main__':
    main()
