"""Immutable acquired Dragonite32/indexed-tile model study prerequisites."""
import hashlib
import json
from pathlib import Path

FIT = '31e2ece6b9d962ed3930f54cda898f7d24e7aef4ff7c7afa191b4159b6a75b7d'
SOURCE = 'ba11537ef5798fbb8aa794a5b396ce2b6a8e5484074b1cbc24e286c55d3f25f9'
REVIEW = '6870176e847b2d268638bb727774620d767476e3406f1734aa123dc7d592a5a6'
TILES = 'ea0bb2e7e917a0621907befc07837caa22e83d84420c725ab6c3b63a80cef9ee'
EMISSION_POSITIVE = None
CACHE_POSITIVE = None
VISUAL_POSITIVE = None
CAP, CACHE, MIN_FREE, SIZE, BOUND = 0x3FFFC, 32, 9, 2.5, 2.0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def prerequisites(fit_dir, tile_dir):
    fit_dir, tile_dir = Path(fit_dir), Path(tile_dir)
    fit, plan = read(fit_dir / 'native-fit-study.json'), read(tile_dir / 'runtime-texture-candidate.json')
    need(sha(fit_dir / 'native-fit-study.json') == FIT and fit['pass_neutral_fit'] and
        sha(fit['candidate']) == fit['candidate_sha256'] == SOURCE and
        sha(fit_dir / 'root-neutral-visual-review-v1.json') == REVIEW,
        'Actual accepted source785/1554/original27/24owners/native32 fit required')
    need(sha(tile_dir / 'runtime-texture-candidate.json') == TILES and plan['pass_materials'] and
        len(plan['tiles']) == 44 and plan['formats'] == {'CI8': 33, 'CI4': 11} and
        plan['encoded_texel_and_palette_bytes'] == 83168 and plan['original_whole_triangle_passes'] == 2343 and
        not plan['palette_reduction'] and sha(plan['candidate_image']) == plan['candidate_image_sha256'],
        'Actual reviewed256 mixed11CI4/33CI8 tile pixels/formats/budget required')
    inputs = {str(fit_dir / 'native-fit-study.json'): FIT, str(fit['candidate']): SOURCE,
        str(fit_dir / 'root-neutral-visual-review-v1.json'): REVIEW,
        str(tile_dir / 'runtime-texture-candidate.json'): TILES,
        str(plan['candidate_image']): plan['candidate_image_sha256'],
        **fit['original_supplied_files'], **fit['donor_pair_sha256']}
    for row in plan['tiles'].values():
        need(sha(row['image']) == row['image_sha256'] and row['format'] in ('CI4', 'CI8') and
            row['native_texel_bytes'] <= 2048 and row['storage_dimensions'] == [64, 32] and
            row['props'] == {'n64_filter': 'point', 'n64_wrap_s': 'clamp', 'n64_wrap_t': 'clamp'},
            'Actual native indexed tile/filter/TMEM contract changed')
        inputs[row['image']] = row['image_sha256']
        for suffix in ('.texture.bin', '.palette.bin'):
            path = Path(row['image']).with_suffix(suffix)
            inputs[str(path)] = sha(path)
    need(all(sha(p) == s for p, s in inputs.items()), 'Immutable Dragonite source or tile input changed')
    return fit, plan, inputs
