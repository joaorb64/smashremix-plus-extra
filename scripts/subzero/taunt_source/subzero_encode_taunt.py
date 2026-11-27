"""Encode completed quiet-taunt renders; no posing/rendering/source changes.

Finite60 resource at60 Hz, plus ONE terminal GAME tick. GIF palette indexing is
explicitly lossy relative to PNG; the indexed timeline is checked after decode.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path.cwd().resolve()
PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)


def sheet(frames, labels, path):
    width, height, cols = 168, 236, 8
    canvas = Image.new('RGB', (width * cols, height * math.ceil(len(frames) / cols)), (17, 23, 36))
    draw = ImageDraw.Draw(canvas)
    for i, (frame, label) in enumerate(zip(frames, labels)):
        item = frame.copy()
        item.thumbnail((width, height - 24))
        x, y = i % cols * width, i // cols * height
        canvas.paste(item, (x, y))
        draw.text((x + 3, y + height - 21), label, font=font(10), fill=(222, 231, 244))
    canvas.save(path)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease for encoding')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--native-reference', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--mode', choices=('source', 'packed', 'both'), default='both')
    parser.add_argument('--source-manifest', type=Path)
    parser.add_argument('--packed-manifest', type=Path)
    args = parser.parse_args()
    if args.output_dir.exists():
        raise FileExistsError('Preserve previous encodings/decoded sheets')
    author_path = args.study_dir / 'authoring.json'
    author, audit, reference = read(author_path), read(args.audit), read(args.native_reference)
    source = Path(author['candidate'])
    source_hash = sha(source)
    before = author['baseline84_files']
    if source_hash != author['candidate_sha256'] or not author['saved_readback_passed'] or not audit['pass_all'] or audit['candidate_sha256'] != source_hash or audit['authoring_sha256'] != sha(author_path) or audit['quarter_pose_count'] != 241 or audit['hurtbox_rows'] != 2651 or audit['violations'] or not reference['pass_all'] or sha(args.native_reference) != author['native_reference_sha256'] or reference['natural_end_update'] != 60 or len(reference['clock_rows']) != 61:
        raise ValueError('Same actual first source/full strict audit/measured native60 required')
    binary = args.study_dir / 'animations/TAUNT.bin'
    binary_hash = sha(binary)
    if binary_hash != author['actions']['TAUNT']['report']['sha256'] or any(sha(PACKAGE / n) != h for n, h in before.items()):
        raise ValueError('Actual taunt and protected canonical84 changed')
    audit_hash, reference_hash = sha(args.audit), sha(args.native_reference)
    args.output_dir.mkdir(parents=True)
    modes = ('source', 'packed') if args.mode == 'both' else (args.mode,)
    outputs, manifests = [], []
    boundaries = [round(tick * 100 / 60) for tick in range(62)]
    durations = [(b - a) * 10 for a, b in zip(boundaries, boundaries[1:])]
    if len(durations) != 61 or sum(durations) != 1020 or any(d < 10 for d in durations):
        raise ValueError('Finite60 plus one terminal GAME tick must quantize to1020ms')
    for mode in modes:
        override = args.source_manifest if mode == 'source' else args.packed_manifest
        manifest_path = override or args.study_dir / (mode + '-side-full-v1') / 'preview-manifest.json'
        manifest_hash, raw = sha(manifest_path), read(manifest_path)
        manifests.append((manifest_path, manifest_hash))
        if not raw['pass_all'] or raw['source_sha256'] != source_hash or raw.get('mode', 'source') != mode or raw['view'] != 'side' or raw['sequence'] == 'contacts' or raw['source_fps'] != 60 or raw['full_family_camera_pose_count'] != 61 or not raw['native_world_motion_omitted'] or raw['minimum_margin_pixels'] < 40:
            raise ValueError('Complete fixed/framed side render for this source required')
        if raw['native_reference_sha256'] != reference_hash or raw['audit_sha256' if mode == 'source' else 'source_audit_sha256'] != audit_hash:
            raise ValueError('Raw render must pin the same native60 and strict geometry proofs')
        if mode == 'packed' and (raw['actual_native_faces'] != 741 or not raw['repeated_pose_clouds_exact'] or not raw['conservative_early_z_matches_full_first_frame'] or raw['native_payload_sha256']['TAUNT'] != binary_hash):
            raise ValueError('Actual741/RGBA16/nativebytes/repeat/raster controls required')
        if mode == 'source' and (raw['actual_source_faces'] != 741 or raw['repeat_order_max_vertex_delta_source_m'] > 1e-6 or raw['native_clip_hashes']['TAUNT'] != binary_hash):
            raise ValueError('Actual741 source/pose repeat/nativebytes required')
        records = sorted(raw['records'], key=lambda row: row['source_frame'])
        if [row['source_frame'] for row in records] != list(range(61)) or any(row['slot'] != 'TAUNT' or row['action'] != 'TAUNT' or sha(row['image']) != row['sha256'] for row in records):
            raise ValueError('Every actual source tick0..60 PNG must remain exact')
        frames, timing = [], []
        for tick, (row, duration) in enumerate(zip(records, durations)):
            if mode == 'source' and row['actual_evaluated_prefix_once_error_native'] > .003:
                raise ValueError('Actual evaluated source prefix-once guard failed')
            with Image.open(row['image']) as image:
                picture = image.convert('RGB')
            canvas = Image.new('RGB', (picture.width, picture.height + 100), (17, 23, 36))
            canvas.paste(picture, (0, 42))
            draw = ImageDraw.Draw(canvas)
            draw.text((12, 8), 'Sub-Zero | original quiet cold challenge', font=font(17), fill=(240, 245, 252))
            draw.text((10, picture.height + 46), f'{mode} | tick{tick}/60 | finite resource replay | NOT game footage', font=font(12), fill=(187, 204, 222))
            draw.text((10, picture.height + 66), 'Fixed feet/closed hands | neutral54..60 | events/audio/VI omitted', font=font(11), fill=(187, 204, 222))
            draw.text((10, picture.height + 82), 'No ice effect, recording, finger articulation or recovered MK4-motion claim', font=font(10), fill=(175, 191, 211))
            frames.append(canvas)
            timing.append(dict(animation_tick=tick, game_tick=tick, duration_ms=duration,
                raw_image=row['image'], raw_sha256=row['sha256'], terminal_GAME_tick=tick == 60))
        palette_board = Image.new('RGB', (frames[0].width * 8, frames[0].height))
        for i in range(8):
            palette_board.paste(frames[round(i * 60 / 7)], (i * frames[0].width, 0))
        palette = palette_board.quantize(colors=224)
        indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
        path = args.output_dir / ('subzero-taunt-' + mode + '.gif')
        indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=durations, loop=0, disposal=2, optimize=False)
        decoded, actual_durations = [], []
        with Image.open(path) as image:
            for i in range(image.n_frames):
                image.seek(i)
                decoded.append(image.convert('RGB').copy())
                actual_durations.append(image.info.get('duration', 0))
        expected_timeline = [hashlib.sha256(frame.convert('RGB').tobytes()).hexdigest() for frame, duration in zip(indexed, durations) for unused in range(duration // 10)]
        actual_timeline = [hashlib.sha256(frame.tobytes()).hexdigest() for frame, duration in zip(decoded, actual_durations) for unused in range(duration // 10)]
        if expected_timeline != actual_timeline or sum(actual_durations) != 1020:
            raise ValueError('Actual decoded indexed pixel/time timeline differs')
        raw_sheet, decoded_sheet = path.with_suffix('.raw-all-frames.png'), path.with_suffix('.decoded-all-frames.png')
        sheet(frames, [f'tick{row["animation_tick"]} +{row["duration_ms"]}ms' for row in timing], raw_sheet)
        starts, elapsed = [], 0
        for duration in actual_durations:
            starts.append(elapsed)
            elapsed += duration
        sheet(decoded, [f'{i}: {start}ms +{duration}ms' for i, (start, duration) in enumerate(zip(starts, actual_durations))], decoded_sheet)
        result = dict(mode=mode, source_sha256=source_hash, native_taunt_sha256=binary_hash,
            authoring_sha256=sha(author_path), geometry_audit_sha256=audit_hash,
            native_reference_sha256=reference_hash, raw_manifest=str(manifest_path), raw_manifest_sha256=manifest_hash,
            raw_frame_count=61, frames=timing, total_game_ticks=61, native_rate=1,
            finite_terminal_GAME_ticks=1, actual_encoded_frame_count=len(decoded),
            actual_encoded_duration_ms=sum(actual_durations), actual_encoded_durations_ms=actual_durations,
            actual_decoded_frame_start_ms=starts, gif_path=str(path), gif_sha256=sha(path),
            raw_all_frames_sheet=str(raw_sheet), raw_all_frames_sheet_sha256=sha(raw_sheet),
            decoded_all_frames_sheet=str(decoded_sheet), decoded_all_frames_sheet_sha256=sha(decoded_sheet),
            indexed_palette_timeline_exact_after_decoding=True,
            raw_png_color_quantization_to224_palette=True, no_raw_png_to_GIF_pixel_equivalence_claim=True,
            finite_resource_replayed_for_preview=True, actor_only_events_audio_VI_omitted=True,
            source_saved=False, live_gameplay_verified=False)
        path.with_suffix('.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        outputs.append(result)
    if sha(source) != source_hash or sha(args.audit) != audit_hash or sha(args.native_reference) != reference_hash or sha(binary) != binary_hash or any(sha(PACKAGE / n) != h for n, h in before.items()) or any(sha(path) != value for path, value in manifests) or any(sha(row['raw_image']) != row['raw_sha256'] for output in outputs for row in output['frames']):
        raise ValueError('Read-only encoding changed source/proofs/raws/canonical84')
    summary = dict(pass_all=True, helper_sha256=sha(__file__), source_sha256=source_hash,
        outputs=outputs, raw_PNGs_and_manifests_unchanged=True, no_source_packed_pixel_equivalence_claim=True)
    (args.output_dir / 'timed-taunt-preview-review.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, movies=len(outputs), total_ms_each=1020)), flush=True)


if __name__ == '__main__':
    main()
