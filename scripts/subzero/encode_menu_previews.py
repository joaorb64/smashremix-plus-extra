"""UNEXECUTED completed menu PNG encoding; finite holds and loops distinct.

Five full resources per mode plus an eight-cycle36-tick loss study. Duplicate
loop endpoints are proof PNGs, not an extra GAME tick. Finite120 uses one final
GAME tick, then preview replay; no automatic native Idle/loop is implied.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero.menu_data import MENU, REFERENCE_SHA256, reference_guard
from scripts.subzero.taunt_source.subzero_encode_taunt import sha, read, font, sheet

PACKAGE = ROOT / 'extra_characters/SubZero'
SOURCE = '07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e'
AUTHOR = 'd2d727e36876342d60c6dde5781e08ce1a2f9be4fd1a16631288be70c30ab6a5'
AUDIT = '70b4a766a5ab6de9e88efc9de87b0471b47e7baaf4e9ce80c510f240943c3657'


def pages(frames, labels, prefix):
    result = []
    for start in range(0, len(frames), 64):
        path = prefix.parent / (prefix.name + '-' + str(start // 64 + 1) + '.png')
        sheet(frames[start:start + 64], labels[start:start + 64], path)
        result.append(dict(path=str(path), sha256=sha(path), first_observation=start, observations=min(64, len(frames) - start)))
    return result


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease for encoding')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--native-reference', type=Path, required=True)
    parser.add_argument('--mode', choices=('source', 'packed', 'both'), required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every actual encoding attempt')
    author_path, audit_path = study / 'authoring.json', study / 'audit-v1/source-native-menu-audit.json'
    author, audit = read(author_path), read(audit_path)
    if sha(author_path) != AUTHOR or sha(author['candidate']) != SOURCE or sha(audit_path) != AUDIT or not audit['pass_all'] or audit['violations'] or audit['maxima']['motion'] > 2 or audit['maxima']['evaluated'] > 2 or (audit['quarter_pose_count'], audit['hurtbox_rows']) != (2689, 29579):
        raise ValueError('Exact saved07b/d2/strict70b, BOTH2 bounds required')
    if sha(args.native_reference) != REFERENCE_SHA256:
        raise ValueError('Measured own-menu lifecycle required')
    reference_guard(read(args.native_reference))
    binaries = {slot: sha(study / 'animations' / (slot + '.bin')) for slot in MENU}
    if any(binaries[slot] != author['actions'][slot]['sha256'] for slot in MENU) or any(sha(PACKAGE / name) != value for name, value in author['baseline87_files'].items()):
        raise ValueError('Every saved native five/current87 RAW must remain exact')
    output.mkdir(parents=True)
    records_out, manifest_pins, all_RAW = [], {}, {}
    modes = ('source', 'packed') if args.mode == 'both' else (args.mode,)
    for mode in modes:
        manifest_path = study / (mode + '-full-side-v1/preview-manifest.json')
        raw = read(manifest_path)
        manifest_pins[str(manifest_path)] = sha(manifest_path)
        if not raw['pass_all'] or raw['source_sha256'] != SOURCE or raw['view'] != 'side' or raw['sequence'] != 'all' or raw['source_fps'] != 60 or raw['full_family_camera_pose_count'] != 676 or raw['native_menu_screen_staging_claimed'] or raw['minimum_margin_pixels'] < 40:
            raise ValueError('Actual complete676 fixed comparison-camera render required')
        if raw['native_reference_sha256'] != REFERENCE_SHA256 or raw['audit_sha256' if mode == 'source' else 'source_audit_sha256'] != AUDIT:
            raise ValueError('Actual render proof identity differs')
        if mode == 'source' and (raw['actual_source_faces'] != 741 or raw['repeat_order_max_vertex_delta_source_m'] > 1e-6 or raw['native_clip_hashes'] != binaries):
            raise ValueError('Actual source741/native five/repeat proof incomplete')
        if mode == 'packed' and (raw['actual_native_faces'] != 741 or not raw['repeated_pose_clouds_exact'] or not raw['conservative_early_z_matches_full_first_frame'] or raw['native_payload_sha256'] != binaries):
            raise ValueError('Actual packed741/32/native/repeat/early-Z proof incomplete')
        rows = raw['records']
        expected = {(slot, tick) for slot, spec in MENU.items() for tick in range(spec['duration'] + 1)}
        if len(rows) != 676 or {(row['slot'], row['source_frame']) for row in rows} != expected:
            raise ValueError('Every676 integer source resource pose required')
        for row in rows:
            if sha(row['image']) != row['sha256'] or (mode == 'source' and row['actual_evaluated_prefix_once_error_native'] > .003):
                raise ValueError('Actual RAW/hash/evaluated prefix-once differs')
            all_RAW[row['image']] = row['sha256']
        for slot, spec in MENU.items():
            samples = sorted((row for row in rows if row['slot'] == slot), key=lambda row: row['source_frame'])
            if [row['source_frame'] for row in samples] != list(range(spec['duration'] + 1)):
                raise ValueError('Complete actual per-resource integer poses required')
            studies = [(1, 'full-resource')]
            if slot == 'MENU_LOSE':
                studies.append((8, 'eight-cycle-study'))
            for cycles, purpose in studies:
                shown = samples[:-1] * cycles if spec['loop'] else samples
                boundaries = [round(tick * 100 / 60) for tick in range(len(shown) + 1)]
                durations = [(b - a) * 10 for a, b in zip(boundaries, boundaries[1:])]
                if any(duration < 10 for duration in durations):
                    raise ValueError('Every60Hz observation needs a positive centisecond interval')
                frames, timing = [], []
                for game_tick, (row, duration) in enumerate(zip(shown, durations)):
                    tick = row['source_frame']
                    with Image.open(row['image']) as image:
                        picture = image.convert('RGB')
                    canvas = Image.new('RGB', (picture.width, picture.height + 90), (17, 23, 36))
                    canvas.paste(picture, (0, 32))
                    draw = ImageDraw.Draw(canvas)
                    draw.text((10, 7), 'Sub-Zero ' + slot + ' | ' + mode + ' | ' + purpose, font=font(14), fill=(238, 244, 252))
                    draw.text((8, picture.height + 36), f'resource tick{tick}/{spec["duration"]} | game observation{game_tick} |60Hz', font=font(11), fill=(196, 214, 234))
                    lifecycle = 'native loop; duplicate endpoint omitted' if spec['loop'] else 'finite resource replay; final body held natively, NOT Idle/loop'
                    draw.text((8, picture.height + 53), lifecycle, font=font(10), fill=(196, 214, 234))
                    draw.text((8, picture.height + 70), 'Comparison staging only; native screen/events/audio/VI/GPU omitted', font=font(10), fill=(183, 201, 223))
                    frames.append(canvas)
                    timing.append(dict(resource_tick=tick, game_observation=game_tick, cycle=game_tick // spec['duration'] if spec['loop'] else 0,
                        duration_ms=duration, raw_image=row['image'], raw_sha256=row['sha256'], finite_terminal_GAME_tick=not spec['loop'] and tick == spec['duration']))
                palette_source = Image.new('RGB', (frames[0].width * 8, frames[0].height))
                for index in range(8):
                    palette_source.paste(frames[round(index * (len(frames) - 1) / 7)], (index * frames[0].width, 0))
                palette = palette_source.quantize(colors=224)
                indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
                path = output / (slot.lower() + '-' + mode + '-' + purpose + '.gif')
                indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=durations, loop=0, disposal=2, optimize=False)
                decoded, actual_durations = [], []
                with Image.open(path) as image:
                    for index in range(image.n_frames):
                        image.seek(index)
                        decoded.append(image.convert('RGB').copy())
                        actual_durations.append(image.info.get('duration', 0))
                expected_timeline = [hashlib.sha256(frame.convert('RGB').tobytes()).hexdigest() for frame, duration in zip(indexed, durations) for unused in range(duration // 10)]
                actual_timeline = [hashlib.sha256(frame.tobytes()).hexdigest() for frame, duration in zip(decoded, actual_durations) for unused in range(duration // 10)]
                if expected_timeline != actual_timeline or sum(actual_durations) != round(len(shown) * 100 / 60) * 10:
                    raise ValueError('Actual decoded indexed pixel/time timeline differs')
                raw_pages = pages(frames, [f'{slot} t{row["resource_tick"]} +{row["duration_ms"]}ms' for row in timing], output / (path.stem + '.raw'))
                starts, elapsed = [], 0
                for duration in actual_durations:
                    starts.append(elapsed)
                    elapsed += duration
                decoded_pages = pages(decoded, [f'{index}: {start}ms +{duration}ms' for index, (start, duration) in enumerate(zip(starts, actual_durations))], output / (path.stem + '.decoded'))
                record = dict(slot=slot, mode=mode, purpose=purpose, resource_duration=spec['duration'], native_loop=spec['loop'], cycles=cycles,
                    actual_raw_resource_poses=len(samples), loop_duplicate_endpoint_proof_image=samples[-1]['image'] if spec['loop'] else None,
                    visible_observations=len(shown), total_game_ticks=len(shown), finite_terminal_GAME_ticks=0 if spec['loop'] else 1,
                    expected_duration_ms=sum(durations), actual_encoded_frames=len(decoded), actual_encoded_duration_ms=sum(actual_durations),
                    actual_decoded_durations_ms=actual_durations, frames=timing, actual_decoded_starts_ms=starts,
                    gif=str(path), gif_sha256=sha(path), raw_pages=raw_pages, actual_decoded_pages=decoded_pages,
                    indexed_timeline_exact_after_decode=True, raw_PNG_to_GIF_pixel_equivalence_claimed=False,
                    native_null_terminal_is_not_initial_pose_or_Idle=True, actual_menu_screen_or_native_scheduler_claimed=False)
                path.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
                records_out.append(record)
    if sha(author['candidate']) != SOURCE or sha(author_path) != AUTHOR or sha(audit_path) != AUDIT or any(sha(path) != value for path, value in manifest_pins.items()) or any(sha(path) != value for path, value in all_RAW.items()) or any(sha(PACKAGE / name) != value for name, value in author['baseline87_files'].items()):
        raise ValueError('Read-only encoding changed RAW/proof/source/current87 inputs')
    report = dict(pass_all=True, helper_sha256=sha(__file__), source_sha256=SOURCE,
        audit_sha256=AUDIT, authoring_sha256=AUTHOR, records=records_out,
        actual_RAW_images_unchanged=len(all_RAW), actual_movies=len(records_out),
        actual_native_rate=1, raw_manifests_sha256=manifest_pins, current87_RAW_unchanged=True,
        full_body_render_or_native_replay_performed=False, source_packed_pixel_equivalence_claimed=False)
    (output / 'timed-menu-preview-review.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, movies=len(records_out), actual_RAW_images=len(all_RAW))), flush=True)


if __name__ == '__main__':
    main()
