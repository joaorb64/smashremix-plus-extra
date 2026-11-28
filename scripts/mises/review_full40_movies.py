"""Verify every decoded movie-body pixel/timeline and page all40 full movies.

Original timing/render/GIF artifacts are immutable. Normal GIF labels are
cropped only for exact body-pixel comparison; all RAW samples and actual
decoded bodies are presented on paged source/packed review boards.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pixels(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def original_canvas(image, movie, tick):
    if movie['slot'] in ('CROUCH_START', 'CROUCH_WAIT', 'CROUCH_END'):
        return image.copy()
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 17)
    small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 13)
    canvas = Image.new('RGB', (image.width, image.height + 82), (17, 23, 36))
    canvas.paste(image, (0, 42))
    draw = ImageDraw.Draw(canvas)
    draw.text((9, 5), 'Mises | ' + movie['slot'].replace('_', ' '), font=font, fill='white')
    draw.text((9, 25), movie['mode'] + ' | ' + movie['view'] + ' | tick ' + str(tick),
              font=small, fill=(183, 201, 223))
    draw.text((9, image.height + 47), 'Finite packet; GIF replays | no extra pause',
              font=small, fill=(183, 201, 223))
    draw.text((9, image.height + 63), 'Offline unlit preview | NOT game footage',
              font=small, fill=(183, 201, 223))
    return canvas


def panel(images, labels, title, offset, canvas, page, font):
    x0, y0 = offset
    draw = ImageDraw.Draw(canvas)
    draw.text((x0 + 8, y0 + 5), title, font=font, fill='white')
    for index in range(page * 24, min(len(images), (page + 1) * 24)):
        local = index - page * 24
        x, y = x0 + (local % 6) * 144, y0 + 32 + (local // 6) * 202
        thumbnail = images[index].copy()
        thumbnail.thumbnail((140, 172))
        canvas.paste(thumbnail, (x + (144 - thumbnail.width) // 2, y))
        draw.text((x + 3, y + 174), labels[index], font=font, fill=(190, 210, 230))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('normal-timing', 'crouch-timing', 'output-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('normal-sha256', 'crouch-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    for path, expected in ((args.normal_timing, args.normal_sha256),
                           (args.crouch_timing, args.crouch_sha256)):
        if sha(path) != expected:
            raise ValueError('Explicit actual timing hash required')
    normal, crouch = read(args.normal_timing), read(args.crouch_timing)
    if not normal['pass_encode'] or not crouch['pass_encode'] or len(normal['movies']) != 28 or len(crouch['movies']) != 12:
        raise ValueError('Complete actual28+12 movies required')
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-full40-actual-decoded-pixel-timeline-and-RAW-review-v2',
        pass_all=False, normal_timing_sha256=args.normal_sha256,
        crouch_timing_sha256=args.crouch_sha256, helper_sha256=sha(__file__),
        RGB_quantization_is_lossy=True, captions_included_in_exact_pixel_comparison=True,
        caption_crop_only_for_review_boards=True,
        visual_acceptance=False, movies=[], boards=[])
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 12)
    groups = {}
    for movie in [*normal['movies'], *crouch['movies']]:
        key = (movie['slot'], movie['mode'], movie['view'])
        if key in groups or movie['mode'] not in ('source', 'packed') or movie['view'] not in ('front', 'side'):
            raise ValueError('Duplicate or unknown full movie identity')
        if sha(movie['gif']) != movie['sha256'] or movie['extra_terminal_hold_ms'] != 0:
            raise ValueError('Original encoded movie changed')
        raw, raw_labels = [], []
        for row in movie['actual_source_frames']:
            if sha(row['image']) != row['sha256']:
                raise ValueError('Original RAW frame changed')
            with Image.open(row['image']) as source:
                raw.append(source.convert('RGB'))
            raw_labels.append('tick ' + str(row['frame']))
        if [row['frame'] for row in movie['actual_source_frames']] != list(range(len(raw))):
            raise ValueError('Complete chronological RAW frame inventory required')
        loop = movie['slot'] == 'CROUCH_WAIT'
        timed = raw[:-1] if loop else raw
        boundaries = [round(i * 100 / 60) * 10 for i in range(len(timed) + 1)]
        durations = [b - a for a, b in zip(boundaries, boundaries[1:])]
        expected, actual, decoded, decoded_labels, actual_rows = [], [], [], [], []
        width, height = raw[0].size
        normal_caption = movie['slot'] not in ('CROUCH_START', 'CROUCH_WAIT', 'CROUCH_END')
        with Image.open(movie['gif']) as gif:
            palette = gif.getpalette()
            if palette is None or gif.size != (width, height + (82 if normal_caption else 0)):
                raise ValueError('Actual GIF palette/geometry differs')
            canvases = [original_canvas(image, movie, index) for index, image in enumerate(timed)]
            strip = Image.new('RGB', (canvases[0].width * 6, canvases[0].height))
            for index in range(6):
                strip.paste(canvases[round(index * (len(canvases) - 1) / 5)], (canvases[0].width * index, 0))
            reference_palette = strip.quantize(colors=224)
            rebuilt_palette = reference_palette.getpalette()
            if palette[:len(rebuilt_palette)] != rebuilt_palette:
                raise ValueError('Actual palette differs from original RAW/caption palette construction')
            for image, duration in zip(canvases, durations):
                quantized = image.quantize(palette=reference_palette, dither=Image.Dither.NONE).convert('RGB')
                expected.extend([pixels(quantized)] * (duration // 10))
            elapsed = 0
            for index in range(gif.n_frames):
                gif.seek(index)
                duration = gif.info['duration']
                if not isinstance(duration, int) or duration < 10 or duration % 10:
                    raise ValueError('Actual decoded duration off10ms grid')
                full_frame = gif.convert('RGB')
                h = pixels(full_frame)
                body = full_frame
                if normal_caption:
                    body = body.crop((0, 42, width, 42 + height))
                decoded.append(body)
                decoded_labels.append(str(elapsed) + 'ms +' + str(duration))
                actual.extend([h] * (duration // 10))
                actual_rows.append(dict(frame=index, start_ms=elapsed, duration_ms=duration, RGB_sha256=h))
                elapsed += duration
        if expected != actual or elapsed != boundaries[-1] or elapsed != movie['actual_duration_ms']:
            raise ValueError('Actual decoded full pixels/timeline differ: ' + str(key))
        if loop:
            raw_labels[-1] += ' / untimed EOF'
        groups[key] = (raw, raw_labels, decoded, decoded_labels)
        result['movies'].append(dict(slot=movie['slot'], mode=movie['mode'], view=movie['view'],
            GIF_sha256=movie['sha256'], all_RAW_rows=movie['actual_source_frames'],
            actual_decoded_rows=actual_rows, actual_RAW_count=len(raw),
            actual_decoded_count=len(decoded), actual_duration_ms=elapsed,
            indexed_full_pixels_to_actual_decoded_10ms_timeline_exact=True,
            normal_captions_included=normal_caption, duplicate_loop_EOF_untimed=loop,
            timeline_sha256=hashlib.sha256(''.join(actual).encode('ascii')).hexdigest()))
    identities = sorted({(slot, view) for slot, mode, view in groups})
    if len(identities) != 20 or len(groups) != 40:
        raise ValueError('Complete ten-motion/front-side/source-packed inventory required')
    for slot, view in identities:
        source, packed = groups[(slot, 'source', view)], groups[(slot, 'packed', view)]
        count = max(len(source[0]), len(source[2]), len(packed[0]), len(packed[2]))
        for page in range(math.ceil(count / 24)):
            canvas = Image.new('RGB', (1728, 1700), (17, 23, 36))
            panel(source[0], source[1], slot + ' ' + view + ' SOURCE / ALL RAW', (0, 0), canvas, page, font)
            panel(source[2], source[3], 'SOURCE / ACTUAL GIF BODY DECODE', (864, 0), canvas, page, font)
            panel(packed[0], packed[1], 'PACKED / ALL RAW', (0, 850), canvas, page, font)
            panel(packed[2], packed[3], 'PACKED / ACTUAL GIF BODY DECODE', (864, 850), canvas, page, font)
            path = out / (slot.lower() + '-' + view + '-page' + str(page + 1) + '.png')
            canvas.save(path)
            result['boards'].append(dict(slot=slot, view=view, page=page + 1, image=str(path), sha256=sha(path)))
    result.update(pass_all=True, actual_movie_count=40,
        actual_RAW_frames=sum(row['actual_RAW_count'] for row in result['movies']),
        actual_decoded_frames=sum(row['actual_decoded_count'] for row in result['movies']),
        all_original_timing_GIF_and_RAW_files_unchanged=True)
    if result['actual_RAW_frames'] != 1296:
        raise ValueError('All1296 original RAW frames required')
    (out / 'full40-review.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('pass_all', 'actual_movie_count', 'actual_RAW_frames', 'actual_decoded_frames')}))


if __name__ == '__main__':
    main()
