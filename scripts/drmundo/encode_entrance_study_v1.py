"""Unexecuted exact10ms arrival study movies: finite poses hold; loops omit duplicate EOF.

All RAW images, including the loop's endpoint audit image, receive review
boards. RAW palette quantization is lossy. Only indexed-to-decoded pixels and
the actual GIF timeline are asserted exact. This does not render new pixels.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
sys.path.insert(0, str(ROOT))
from scripts.drmundo.assemble_taunt import board, pixels, edge, sha
from scripts.drmundo.entrance_study_data_v1 import MENU


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def assemble(path, output, slot, mode, view, source, audit):
    manifest, spec = read(path), MENU[slot]
    records, duration = manifest['records'], spec['duration_ticks']
    if not manifest['pass_all'] or manifest['source_sha256'] != source or manifest['source_audit_sha256'] != audit or manifest['slot'] != slot or manifest['view'] != view or manifest['sequence'] != 'all' or manifest['source_fps'] != 60 or manifest['loop'] != spec['loop'] or len(records) != duration + 1 or [row['source_frame'] for row in records] != list(range(duration + 1)):
        raise ValueError('Complete actual same-source fixed-camera side sequence required')
    originals = []
    for row in records:
        if sha(row['image']) != row['sha256']:
            raise ValueError('A sealed actual RAW image changed')
        with Image.open(row['image']) as image:
            originals.append(image.convert('RGB').copy())
    if len({image.size for image in originals}) != 1:
        raise ValueError('One actual fixed canvas required')
    encoded = originals[:-1] if spec['loop'] else originals
    count = len(encoded)
    sample = np.concatenate([np.asarray(image)[::4, ::4].reshape((-1, 3)) for image in encoded], axis=0)
    palette = Image.fromarray(sample.reshape((-1, 1, 3))).quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    indexed = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in encoded]
    expected = [image.convert('RGB') for image in indexed]
    durations = [edge(index + 1) - edge(index) for index in range(count)]
    name = slot.lower().replace('_', '-')+'-'+view
    gif = output / f'mundo-{name}-{mode}.gif'
    settings = dict(save_all=True, append_images=indexed[1:], duration=durations, disposal=2, optimize=False)
    if spec['loop']:
        settings['loop'] = 0
    indexed[0].save(gif, **settings)
    decoded, clock = [], 0
    with Image.open(gif) as image:
        if (image.info.get('loop') == 0) != spec['loop']:
            raise ValueError('Finite held versus looping GIF policy differs')
        for index in range(image.n_frames):
            image.seek(index)
            milliseconds = image.info.get('duration')
            if type(milliseconds) is not int or milliseconds <= 0 or milliseconds % 10:
                raise ValueError('Actual GIF duration must be a positive10ms multiple')
            decoded.append(dict(index=index, start_ms=clock, duration_ms=milliseconds,
                end_ms=clock + milliseconds, image=image.convert('RGB').copy()))
            clock += milliseconds
    if clock != edge(count) or clock != sum(durations):
        raise ValueError('Actual decoded movie timeline differs')
    expected_ticks, actual_ticks = [], []
    for image, milliseconds in zip(expected, durations):
        expected_ticks.extend([pixels(image)] * (milliseconds // 10))
    for row in decoded:
        actual_ticks.extend([pixels(row['image'])] * (row['duration_ms'] // 10))
    if expected_ticks != actual_ticks:
        raise ValueError('Every10ms indexed/actual-decoded pixel interval must agree')
    raw_board = output / f'{name}-{mode}-RAW-all-frames.png'
    decoded_board = output / f'{name}-{mode}-ACTUAL-decoded-all-frames.png'
    frames = []
    for index, image in enumerate(originals):
        caption = f'tick{index} | start_ms={edge(index)}'
        caption += '\nloop endpoint audit; not encoded' if spec['loop'] and index == duration else f'\nduration_ms={durations[index]}'
        frames.append((image, caption))
    board(frames, raw_board, f'Classic Mundo {slot} / RAW {mode} / finite held or exact loop endpoint')
    board([(row['image'], f"decoded{row['index']} | start_ms={row['start_ms']}\nduration_ms={row['duration_ms']}") for row in decoded], decoded_board,
        f'Classic Mundo {slot} / ACTUAL decoded {mode} / measured10ms timeline')
    maximum, means = 0, []
    for raw, quantized in zip(encoded, expected):
        difference = np.abs(np.asarray(raw, dtype=np.int16) - np.asarray(quantized, dtype=np.int16))
        maximum = max(maximum, int(difference.max()))
        means.append(float(difference.mean()))
    return dict(slot=slot, mode=mode, source_sha256=source, manifest=str(path), manifest_sha256=sha(path),
        raw_frames=len(originals), encoded_reference_samples=count, actual_decoded_frames=len(decoded), actual_duration_ms=clock,
        loop=spec['loop'], loop_duplicate_EOF_audit_image_excluded=spec['loop'],
        finite_viewer_holds_terminal_without_encoded_extra_hold=not spec['loop'], extra_terminal_hold_ms=0,
        gif=str(gif), gif_sha256=sha(gif), raw_board=dict(path=str(raw_board), sha256=sha(raw_board)),
        actual_decoded_board=dict(path=str(decoded_board), sha256=sha(decoded_board)),
        indexed_actual_decoded10ms_pixels_exact=True, RAW_quantization_lossy=True,
        max_channel_error=maximum, mean_channel_error=float(np.mean(means)),
        expected_timeline=[dict(tick=index, start_ms=edge(index), duration_ms=durations[index], indexed_RGB_sha256=pixels(image)) for index, image in enumerate(expected)],
        actual_timeline=[{key: value for key, value in row.items() if key != 'image'} | dict(actual_RGB_sha256=pixels(row['image'])) for row in decoded],
        all_RAW_PNGs_unchanged=all(sha(row['image']) == row['sha256'] for row in records))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--render-receipt', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every encoded preview attempt')
    author, renders = read(study / 'authoring.json'), read(args.render_receipt)
    audit = study / 'audit-v1/source-native-entrance-audit.json'
    if not renders['pass_all'] or renders['actual_RAW_total'] != 488 or renders['actual_RAW_counts'] != dict(source_side=122, packed_side=122, source_front=122, packed_front=122) or renders['source_sha256'] != author['candidate_sha256'] or sha(author['candidate']) != author['candidate_sha256'] or renders['strict_audit_sha256'] != sha(audit):
        raise ValueError('Same actual source and complete488 RAW render proof required')
    output.mkdir(parents=True)
    movies = []
    for slot in MENU:
        for mode, label in (('source', 'source'), ('packed', 'native')):
            for view in ('front','side'):
                path = study / (slot.lower() + '-' + mode + '-'+view+'-full-v1') / 'preview-manifest.json'
                movies.append(assemble(path, output, slot, label, view, author['candidate_sha256'], sha(audit)))
    if len(movies) != 8 or not all(row['all_RAW_PNGs_unchanged'] for row in movies):
        raise ValueError('Every actual RAW input must stay intact')
    proof = dict(pass_all=True, source_sha256=author['candidate_sha256'], authoring_sha256=sha(study / 'authoring.json'),
        strict_audit_sha256=sha(audit), render_receipt_sha256=sha(args.render_receipt), encoder_sha256=sha(__file__),
        movies=movies, all488_RAW_front_and_side_images_preserved=True, actual_native_rate=1, native_fps=60,
        finite90_and30_resources_show91_and31_ordinary_samples=True, source_only_unbound_arrival_and_settle=True,
        all_loop_EOF_images_still_in_RAW_review_boards=True, RAW_lossless_claimed=False,
        source_and_native_horizontal_side_conventions_differ=True, VI_GPU_audio_or_live_gameplay_claimed=False)
    (output / 'encoding.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, movies=8, actual_decoded_frames=[row['actual_decoded_frames'] for row in movies], durations_ms=[row['actual_duration_ms'] for row in movies])))


if __name__ == '__main__':
    main()

