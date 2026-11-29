"""Encode all finite weapon poses and verify the actual decoded GIF timelines."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.cu_chulainn.shield_body_words_preview_data_v1 import (STUDY, INTEGER_FRAMES, CODEC_SHA, AUDIT_SHA, SOURCE_SHA, AUTHOR_SHA, CODEC, AUDIT, verify_matched)
from scripts.cu_chulainn.shield_body_word_codec_v1 import STUDY as SOURCE_STUDY


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pixels(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def board(images, labels, path, title):
    width, height = 960, 56 + math.ceil(len(images) / 6) * 184
    result = Image.new('RGB', (width, height), (24, 31, 43))
    draw = ImageDraw.Draw(result)
    draw.text((10, 8), title, fill='white')
    draw.text((10, 28), 'Actual saved actor / finite motion / no physics, opponent, VI or gameplay claim', fill=(190, 205, 220))
    for i, (image, label) in enumerate(zip(images, labels)):
        thumbnail = image.convert('RGB').copy()
        thumbnail.thumbnail((160, 160), Image.Resampling.LANCZOS)
        x, y = (i % 6) * 160, 56 + (i // 6) * 184
        result.paste(thumbnail, (x + (160 - thumbnail.width) // 2, y))
        draw.text((x + 4, y + 162), label, fill='white')
    result.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every actual encoding attempt')
    folders = dict(source=args.source_dir.resolve(), native=args.native_dir.resolve())
    manifests = {k: json.loads((v / 'preview.json').read_text()) for k, v in folders.items()}
    source, native = manifests['source'], manifests['native']
    author, actual_audit, codec = verify_matched(SOURCE_STUDY, AUDIT)
    if any(m['source_sha256'] != SOURCE_SHA or m['authoring_sha256'] != AUTHOR_SHA or m['audit_sha256'] != AUDIT_SHA or m['derived_export_metadata_sha256'] != CODEC_SHA or m['animation_sha256'] != actual_audit['all_native_animation_SHA256'] for m in manifests.values()):
        raise ValueError('Exact actual source29/derived two packets/strict642 required')
    if any(not m['pass_all'] or m['frame_count'] != INTEGER_FRAMES or m['source_fps'] != 60 for m in manifests.values()) or any(
            source[k] != native[k] for k in ('source_sha256', 'authoring_sha256', 'audit_sha256', 'view', 'derived_export_metadata_sha256', 'animation_sha256')):
        raise ValueError('Matched actual full162 source/native render manifests required')
    if source['sequence'] != 'all':
        raise ValueError('Contact-only snapshots cannot substitute for complete finite movies')
    for mode, manifest in manifests.items():
        if any(sha(folders[mode] / r['image']) != r['image_sha256'] for r in manifest['records']):
            raise ValueError('Actual RAW image hash differs from its render report')
    output.mkdir(parents=True)
    proof = dict(pass_all=False, derived_export_metadata_sha256=CODEC_SHA, audit_sha256=AUDIT_SHA, animation_sha256=actual_audit['all_native_animation_SHA256'], helper_sha256=sha(__file__), source_sha256=source['source_sha256'],
                 source_manifest_sha256=sha(folders['source'] / 'preview.json'),
                 native_manifest_sha256=sha(folders['native'] / 'preview.json'),
                 RAW_RGB_quantization_is_lossy=True, live_gameplay_verified=False, movies=[])
    for mode, manifest in manifests.items():
        for slot, definition in STUDY.items():
            records = [r for r in manifest['records'] if r['slot'] == slot]
            if [r['tick'] for r in records] != list(range(definition['duration'] + 1)):
                raise ValueError('Every integer pose including terminal sample required exactly once')
            frames = []
            for row in records:
                with Image.open(folders[mode] / row['image']) as image:
                    frames.append(image.convert('RGB'))
            if len({f.size for f in frames}) != 1:
                raise ValueError('Fixed complete frame dimensions required')
            width, height = frames[0].size
            strip = Image.new('RGB', (width, height * len(frames)))
            for i, frame in enumerate(frames):
                strip.paste(frame, (0, height * i))
            palette = strip.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
            starts = [round(i * 1000 / 60 / 10) * 10 for i in range(len(frames) + 1)]
            durations = [b - a for a, b in zip(starts, starts[1:])]
            stem = 'cu-' + slot.lower().replace('_', '-') + '-' + mode
            gif = output / (stem + '.gif')
            indexed[0].save(gif, save_all=True, append_images=indexed[1:], loop=0,
                            duration=durations, disposal=1, optimize=False)
            expected = [pixels(frame) for frame, duration in zip(indexed, durations) for _ in range(duration // 10)]
            actual, decoded, decoded_rows = [], [], []
            elapsed = 0
            with Image.open(gif) as image:
                for i in range(image.n_frames):
                    image.seek(i)
                    duration = image.info.get('duration')
                    if not isinstance(duration, int) or duration < 10 or duration % 10:
                        raise ValueError('Actual decoded GIF lost its10ms presentation grid')
                    frame = image.convert('RGB').copy()
                    digest = pixels(frame)
                    decoded.append(frame)
                    actual.extend([digest] * (duration // 10))
                    decoded_rows.append(dict(frame=i, start_ms=elapsed, duration_ms=duration, RGB_sha256=digest))
                    elapsed += duration
            if expected != actual or elapsed != starts[-1]:
                raise ValueError('Actual decoded pixels/timeline differ from quantized input')
            raw_board, decoded_board = output / (stem + '-RAW.png'), output / (stem + '-decoded.png')
            board(frames, ['tick' + str(r['tick']) for r in records], raw_board, slot + ' / ' + mode + ' / ALL RAW RGB')
            board(decoded, [str(r['start_ms']) + 'ms +' + str(r['duration_ms']) + 'ms' for r in decoded_rows],
                  decoded_board, slot + ' / ' + mode + ' / ALL ACTUAL GIF DECODE')
            proof['movies'].append(dict(slot=slot, mode=mode, GIF=str(gif), GIF_sha256=sha(gif),
                source_integer_samples=len(records), actual_decoded_frames=len(decoded), duration_ms=elapsed,
                raw_board=str(raw_board), raw_board_sha256=sha(raw_board), decoded_board=str(decoded_board),
                decoded_board_sha256=sha(decoded_board), actual_decoded_rows=decoded_rows,
                indexed_to_decoded_timeline_sha256=hashlib.sha256(''.join(expected).encode()).hexdigest(),
                native_clip_loops=False, presentation_GIF_repeats=True,
                endpoint_policy='One ordinary60Hz sample per integer pose; no additional terminal hold'))
    if len(proof['movies']) != 4:
        raise ValueError('Exactly two source and two packed unbound-study movies required per view')
    proof.update(pass_all=True, movie_count=4, raw_frame_count=324)
    (output / 'encoding.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(dict(pass_all=True, movies=4, output=str(output))))


if __name__ == '__main__':
    main()
