"""Encode the four actual complete RUN studies; no pose, render or source edit.

Twenty GIF loop ticks0..19; source20 is a separate endpoint image and RAW-board
tile. Centisecond GIF timing is declared, with exact decoded timeline checking.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.preview_run_articulated_study_v2 import verify
from scripts.subzero.encode_air_previews import font, frame_sheet


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pixel_hash(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing sole heavy-resource lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists() or not output.is_relative_to((ROOT / 'artifacts/subzero').resolve()):
        raise ValueError('Fresh ignored Sub-Zero media output only')
    author = verify(study)
    inputs = []
    for subject in ('source', 'packed'):
        for view in ('front', 'side'):
            folder = study.parent / f'{subject}-{view}'
            path = folder / 'preview-manifest.json'
            report = json.loads(path.read_text(encoding='utf-8'))
            if (report['schema'], report['subject'], report['view']) != (
                    'subzero-private-run-articulated-complete-preview-v2', subject, view):
                raise ValueError('Wrong actual preview subject')
            if report['source_sha256'] != author['candidate_sha256'] or report['authoring_sha256'] != sha(study / 'authoring.json'):
                raise ValueError('Wrong saved author/source')
            if report['prefix_sha256'] != author['prefix_sha256'] or report['preview_helper_sha256'] != sha(ROOT / 'scripts/subzero/preview_run_articulated_study_v2.py'):
                raise ValueError('Wrong frozen prefix/preview helper')
            if report['frames'] != 21 or report['ticks'] != list(range(21)) or report['fps'] != 60 or report['complete_integer_cycle'] is not True:
                raise ValueError('Every complete21-frame timeline is required')
            if report['native_world_movement_omitted'] is not True or report['minimum_margin_pixels'] < 20:
                raise ValueError('Require actual bounded complete actor-only preview')
            records = report['records']
            if len(records) != 21 or [r['frame'] for r in records] != list(range(21)) or [r['source_frame'] for r in records] != list(range(21)):
                raise ValueError('Missing, reordered or duplicated actual frame')
            dimensions = set()
            for tick, record in enumerate(records):
                image_path = Path(record['image']).resolve()
                if image_path != (folder / f'frame-{tick:03}.png').resolve() or sha(image_path) != record['sha256']:
                    raise ValueError('Exact original PNG path/hash required')
                with Image.open(image_path) as image:
                    dimensions.add(image.size)
            if len(dimensions) != 1:
                raise ValueError('No per-frame crop or canvas changes allowed')
            inputs.append((subject, view, path, report))
    output.mkdir(parents=True)
    # Same cumulative-boundary rule as the existing air/media encoder.
    boundaries = [round(t * 100 / 60) * 10 for t in range(21)]
    durations = [b - a for a, b in zip(boundaries, boundaries[1:])]
    if len(durations) != 20 or any(d not in (10, 20) for d in durations) or sum(durations) != 330:
        raise ValueError('Nominal60Hz20-tick GIF rounding changed')
    outputs = []
    for subject, view, raw_path, report in inputs:
        cards = []
        for tick, record in enumerate(report['records']):
            with Image.open(record['image']) as image:
                picture = image.convert('RGB')
            card = Image.new('RGB', (picture.width, picture.height + 88), (17, 23, 36))
            card.paste(picture, (0, 38))
            draw = ImageDraw.Draw(card)
            draw.text((10, 8), f'Sub-Zero private RUN | {subject} | {view}', font=font(16), fill=(240, 245, 252))
            suffix = 'ENDPOINT ONLY: excluded from GIF loop' if tick == 20 else f'tick {tick}/20 | nominal60Hz loop'
            draw.text((8, picture.height + 42), suffix, font=font(12), fill=(210, 224, 242))
            draw.text((8, picture.height + 63), 'Complete actor frame; NOT native game/GPU footage', font=font(11), fill=(180, 198, 220))
            cards.append(card)
        # Palette is derived from every actual loop frame, never from a preview crop.
        palette_board = Image.new('RGB', (cards[0].width * 5, cards[0].height * 4))
        for i, card in enumerate(cards[:20]):
            palette_board.paste(card, ((i % 5) * card.width, (i // 5) * card.height))
        palette = palette_board.quantize(colors=224)
        indexed = [card.quantize(palette=palette, dither=Image.Dither.NONE) for card in cards[:20]]
        gif = output / f'run-articulated-{subject}-{view}.gif'
        indexed[0].save(gif, save_all=True, append_images=indexed[1:], duration=durations,
            loop=0, disposal=2, optimize=False)
        decoded, actual_durations = [], []
        with Image.open(gif) as image:
            for index in range(image.n_frames):
                image.seek(index)
                decoded.append(image.convert('RGB').copy())
                actual_durations.append(image.info.get('duration', 0))
        expected_timeline = [pixel_hash(frame) for frame, duration in zip(indexed, durations) for unused in range(duration // 10)]
        actual_timeline = [pixel_hash(frame) for frame, duration in zip(decoded, actual_durations) for unused in range(duration // 10)]
        if expected_timeline != actual_timeline or sum(actual_durations) != 330:
            raise ValueError('Decoded GIF palette/timing differs from exact derived timeline')
        raw_board = gif.with_suffix('.raw21.png')
        decoded_board = gif.with_suffix('.decoded20.png')
        frame_sheet(cards, [f'tick{t}' + (' ENDPOINT only' if t == 20 else '') for t in range(21)], raw_board)
        starts, elapsed = [], 0
        for duration in actual_durations:
            starts.append(elapsed)
            elapsed += duration
        frame_sheet(decoded, [f'{t}: {s}ms +{d}ms' for t, (s, d) in enumerate(zip(starts, actual_durations))], decoded_board)
        endpoint = output / f'run-articulated-{subject}-{view}-endpoint20.png'
        shutil.copyfile(report['records'][20]['image'], endpoint)
        outputs.append(dict(subject=subject, view=view, raw_manifest=str(raw_path),
            raw_manifest_sha256=sha(raw_path), source_sha256=author['candidate_sha256'],
            gif_path=str(gif), gif_sha256=sha(gif), raw_board=str(raw_board), raw_board_sha256=sha(raw_board),
            decoded_board=str(decoded_board), decoded_board_sha256=sha(decoded_board),
            endpoint20=str(endpoint), endpoint20_sha256=sha(endpoint),
            raw_records=report['records'], visible_source_ticks=list(range(20)), endpoint_tick_excluded=20,
            nominal_fps=60, intended_seconds=20 / 60, actual_duration_ms=330,
            GIF_centisecond_rounding_error_ms=330 - 1000 * 20 / 60,
            requested_durations_ms=durations, decoded_durations_ms=actual_durations,
            decoded_frame_start_ms=starts, decoded_frame_count=len(decoded),
            indexed_palette_timeline_exact_after_decode=True, raw_RGB_to_GIF_pixel_equivalence_claim=False,
            full_frame_no_crop=True))
    verify(study)
    for subject, view, path, report in inputs:
        if sha(path) != next(x['raw_manifest_sha256'] for x in outputs if (x['subject'], x['view']) == (subject, view)):
            raise ValueError('Input manifest changed during encoding')
        if any(sha(r['image']) != r['sha256'] for r in report['records']):
            raise ValueError('Original RAW image changed during encoding')
    result = dict(schema='subzero-run-articulated-complete-media-v2', source_sha256=author['candidate_sha256'],
        encoder_sha256=sha(Path(__file__)), board_helper_sha256=sha(ROOT / 'scripts/subzero/encode_air_previews.py'),
        font_sha256=sha(Path('C:/Windows/Fonts/segoeui.ttf')), outputs=outputs,
        actual_raw_images=84, complete_GIFs=4, whole_RAW_boards=4, whole_decoded_boards=4,
        separate_RAW_endpoint_images=4, native_RSP_GPU_gameplay_or_visual_approval=False)
    (output / 'encoding.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(GIFs=4, RAW_boards=4, decoded_boards=4, original_images=84, per_loop_ms=330)))


if __name__ == '__main__':
    main()
