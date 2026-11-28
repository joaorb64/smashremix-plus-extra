"""Four timed full source movies and complete RAW contact sheets; no game footage."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.source_motion import SPECS, SHOTS, sha, read, need, SOURCE_SHA, BENCHMARK


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('motion-dir', 'front-review', 'side-review', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--author-sha256', required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    from PIL import Image, ImageDraw, ImageFont
    author_path = args.motion_dir / 'authoring.json'
    author = read(author_path)
    need(sha(author_path) == args.author_sha256 and author['saved_readback_passed'] and
         sha(author['candidate']) == author['candidate_sha256'], 'Actual saved source43/two takes required')
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 15)
    small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 12)
    movies, sheets, total_raw, proofs = [], [], 0, []
    for view, folder in (('front', args.front_review), ('side', args.side_review)):
        path = folder / 'source-motion-preview.json'
        preview = read(path)
        need(preview['pass_all'] and preview['source_fps'] == 60 and preview['view'] == view and
             preview['candidate_sha256'] == author['candidate_sha256'] and preview['source_author_sha256'] == args.author_sha256 and
             len(preview['records']) == 218 and not preview['game_footage'], 'Complete actual source front/side218 manifests required')
        proofs.append(dict(view=view, manifest_sha256=sha(path), source_audit_sha256=preview['source_audit_sha256']))
        for slot, spec in SPECS.items():
            rows = sorted((r for r in preview['records'] if r['slot'] == slot), key=lambda r: r['tick'])
            need([r['tick'] for r in rows] == list(range(spec['duration'] + 1)), 'A full source take is missing frames')
            frames, raw = [], []
            for row in rows:
                path = Path(row['path'])
                need(sha(path) == row['sha256'] and row['source_visible_triangles'] == 2526, 'Actual source RAW frame changed')
                with Image.open(path) as opened:
                    image = opened.convert('RGB')
                canvas = Image.new('RGB', (image.width, image.height + 70), (16, 23, 33))
                canvas.paste(image, (0, 40))
                draw = ImageDraw.Draw(canvas)
                draw.text((8, 3), 'T. rex | ' + slot.replace('_', ' ') + ' | ' + view + ' | tick ' + str(row['tick']), font=font, fill='white')
                draw.text((8, 23), 'Original source animation | Neutral B unbound' if slot == 'FIVE_GUN' else 'Original source animation | Idle loop', font=small, fill=(178, 203, 224))
                active = [label for label, times in SHOTS.items() if any(t <= row['tick'] < t + 2 for t in times)] if slot == 'FIVE_GUN' else []
                for label in active:
                    x, y = row['actual_five_muzzles'][label]['preview_pixel']
                    draw.ellipse((x - 4, y + 36, x + 4, y + 44), outline=(255, 212, 60), width=2)
                draw.text((8, image.height + 46), 'Shots: ' + (', '.join(active) if active else 'none') + ' | preview markers only', font=small, fill=(255, 210, 132))
                raw.append(dict(tick=row['tick'], path=str(path), sha256=row['sha256']))
                frames.append(canvas)
            total_raw += len(raw)
            encoded = frames[:-1] if spec['loop'] else frames
            durations = [(round((i + 1) * 100 / 60) - round(i * 100 / 60)) * 10 for i in range(len(encoded))]
            gif = output / (slot.lower() + '-' + view + '.gif')
            encoded[0].save(gif, save_all=True, append_images=encoded[1:], duration=durations, loop=0, disposal=2, optimize=False)
            decoded, timing = 0, []
            with Image.open(gif) as playback:
                while True:
                    timing.append(playback.info.get('duration', 0))
                    decoded += 1
                    try:
                        playback.seek(playback.tell() + 1)
                    except EOFError:
                        break
            need(decoded == len(encoded) and sum(timing) == sum(durations), 'Actual encoded full frame count/timing changed')
            movies.append(dict(slot=slot, view=view, path=str(gif), sha256=sha(gif), RAW=raw,
                actual_encoded_frames=decoded, actual_total_milliseconds=sum(timing), source_fps=60,
                actual_source_loop=spec['loop'], finite_GIF_replays_for_review=not spec['loop'],
                terminal_loop_duplicate_excluded_only_from_Idle_encoding=spec['loop'], preview_markers_not_projectiles=True))
            for start in range(0, len(frames), 36):
                board = Image.new('RGB', (6 * 136, 6 * 164 + 30), (16, 23, 33))
                draw = ImageDraw.Draw(board)
                draw.text((8, 5), 'T. rex source | ' + slot + ' | ' + view + ' | RAW ' + str(start) + '..' + str(min(start + 35, len(frames) - 1)), font=small, fill='white')
                for i, frame in enumerate(frames[start:start + 36]):
                    small_frame = frame.copy()
                    small_frame.thumbnail((132, 158))
                    board.paste(small_frame, ((i % 6) * 136, 30 + (i // 6) * 164))
                path = output / (slot.lower() + '-' + view + '-board-' + str(start // 36).zfill(2) + '.png')
                board.save(path)
                sheets.append(dict(path=str(path), sha256=sha(path), slot=slot, view=view, first_RAW=start, last_RAW=min(start + 35, len(frames) - 1)))
    need(total_raw == 436 and len(movies) == 4 and len(sheets) == 14 and len({p['source_audit_sha256'] for p in proofs}) == 1,
         'All436 RAW/four full movies/fourteen complete contact sheets/same audit required')
    result = dict(schema='trex-full-source-two-takes-four-movies-v1', pass_encoding=True, author_sha256=args.author_sha256,
        candidate_sha256=author['candidate_sha256'], original_source43_sha256=SOURCE_SHA, original_negative139_sha256=BENCHMARK,
        actual_RAW_frames=436, movies=movies, sheets=sheets, source_preview_manifests=proofs,
        helper_sha256=sha(__file__), visually_accepted=False, native_fit_or_projectiles_or_gameplay=False,
        boundaries=['Every source RAW retained; Idle sample120 join proof stays on boards while GIF uses one120-tick loop',
            'Finite96 take includes its original97 samples with no additional pause; GIF repeats solely for review',
            'Yellow physical-muzzle markers show original shot timing only; no projectile/native effect is installed',
            'All fourteen full boards and all four timed GIFs need actual visual review before source animation acceptance'])
    (output / 'source-motion-movies.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
