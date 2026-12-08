"""Render actual native .25 tree-API operands, not scheduled capture or GPU.

The immutable paired decoder supplies only the same compiled model/materials.
The new native receipt supplies every local channel and the actual TopN once.
The GIF repeats a finite diagnostic preview; it does not assert native looping.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_preview as R
from scripts.bomberman import render_captured_torso_tuck_v2 as POSE

PAIR_SHA = '678698c291778bb3e64bd9e207cceb21a4754e24f30ac2edc548a08038663291'
ROM_SHA = '922e11ab57b45d564744f44a1245b463a024c35edfcd5b812cafbe909a080a0e'
HELPERS = {
    'scripts/bomberman/render_preview.py': '0c451701732c7a8b7160b269d163e402284c067d90a39e6bff0dd46c74ac8d92',
    'scripts/bomberman/render_captured_torso_tuck_v2.py': '12a7e10f8211b17f737387c4861448bf55920fde5ece5c94f011b4b9b7333a4d',
    'scripts/ssb64_model/model_files.py': 'cb5017922806412845cf193afff9bfcc1e73509a66805e4669dbd94fcd38b05d',
    'scripts/ssb64_model/preview.py': 'd256e444fe3722a3306675159f80a021eaea9263338b0faabac1dabc8e2149d9',
}
VIEWS = {'world-yaw0': 0., 'world-yaw90': math.pi / 2, 'world-yaw45': math.pi / 4}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    files = sorted(p for p in folder.rglob('*') if p.is_file())
    need(len(files) < 4096 and not any(p.is_symlink() for p in files), 'Bounded regular model/material inputs required')
    return {p.relative_to(folder).as_posix(): sha(p) for p in files}


def pixels(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('capture', 'native-quarter', 'paired-preview', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--native-quarter-sha256', required=True)
    a = p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root resource lease required')
    capture, native_path, paired, out = [getattr(a, n).resolve() for n in ('capture', 'native_quarter', 'paired_preview', 'output')]
    need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own ignored media output required')
    for path in (capture, native_path.parent, paired):
        need(not out.is_relative_to(path) and not path.is_relative_to(out), 'Media output overlaps protected evidence')
    receipt_path = paired / 'paired-preview.json'
    need(sha(receipt_path) == PAIR_SHA and sha(native_path) == a.native_quarter_sha256, 'Exact actual native and compiled-model receipts required')
    old, native = [json.loads(q.read_bytes()) for q in (receipt_path, native_path)]
    need(old['passed'] is True and old['rom_sha256'] == ROM_SHA and old['final_protection']['all_exact'] is True,
         'Qualified actual compiled281 paired decode required')
    need(native['schema'] == 'bomberman-actual281-native16-quarter-tree-API-v1' and native['passed'] is True
         and native['subject_ROM_sha256'] == ROM_SHA and native['all13_native_quarters_and_held4_5_8'] is True
         and native['native_endpoint_and_held_words_exact'] is True and native['source_to_native_maximum'] <= 2.
         and native['host_pose_or_clock_or_speed_field_write'] is False,
         'Only complete unchanged native-quarter evidence is eligible')
    rows = native['rows']
    need([r['declared_animation_time'] for r in rows] == [i / 4 for i in range(13)] + [4, 5, 8], 'Full native13+held domain required')
    package, decode = capture / 'package', paired / 'compiled-model-decode'
    protected = {q: inventory(q) for q in (package, decode)}
    need(protected[decode] == old['decode_payloads'], 'Original actual compiled decode changed')
    for key, filename in (('Main_file', 'main.bin'), ('model_file', 'character.bin')):
        need(sha(package / filename) == old[key]['sha256'], 'Compiled Main/model identity differs')
    watched = {ROOT / k: v for k, v in HELPERS.items()}
    watched.update({native_path: a.native_quarter_sha256, receipt_path: PAIR_SHA, Path(__file__): sha(__file__)})
    need(all(sha(q) == h for q, h in watched.items()), 'Frozen render/composition helpers changed')
    fighter = R.native_fighter(package)
    model, sprites = R.AnimatedModel(package, decode, fighter, 0), R.AttachedSprites(package, fighter)
    origin = np.asarray(rows[0]['native_TopN'], dtype=float)[:3, 3].copy()
    geometry = []
    for row in rows:
        top = np.asarray(row['native_TopN'], dtype=float)
        pose = POSE.source_pose(row['actual_native_local'], fighter, top, float(np.linalg.norm(top[:3, 0])))
        body = model.geometry(pose, 0, {})
        need(len(body) == 286, 'Complete actual default286-body route required')
        geometry.append((pose, body))
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-actual281-native-quarter-CPU-media-v1', passed=False,
                  native_quarter_sha256=a.native_quarter_sha256, compiled_decode_receipt_sha256=PAIR_SHA,
                  source_or_pose_or_facing_modified=False, actual_TopN_composed_once=True,
                  neutral_C0_face0=True, sprite_orientation_is_diagnostic_camera=True,
                  scheduled_gameplay_or_native_GPU_or_visual_accepted=False, views={})
    try:
        for name, yaw in VIEWS.items():
            triangles = [[(t[0] - origin, *t[1:]) for t in body + sprites.geometry(pose, yaw)] for pose, body in geometry]
            limits = [R.PV.bounds_of(t, yaw, 0.) for t in triangles]
            bounds = R.square_bounds(np.min([b[0] for b in limits], axis=0), np.max([b[1] for b in limits], axis=0))
            cards = []
            for i, (row, tris) in enumerate(zip(rows, triangles)):
                im = R.PV.render(tris, yaw, 512, bounds).convert('RGB')
                card = Image.new('RGB', (512, 562), (20, 20, 20)); card.paste(im, (0, 50))
                draw = ImageDraw.Draw(card)
                draw.text((8, 4), f'Bomberman native API tick {row["declared_animation_time"]:g} / {name}', fill='white')
                draw.text((8, 20), 'Actual .25 tree API / CPU view / NOT GPU', fill=(255, 210, 80))
                draw.text((8, 35), 'Finite animation; slow repeating preview + display hold', fill=(210, 210, 210))
                filename = f'{name}-pose-{i:02}.png'; card.save(out / filename); cards.append(card)
            raw_board = out / f'{name}-all16.png'; R.board(cards, columns=4, width=320).save(raw_board)
            palette_board = R.board(cards[:13], columns=4, width=512).quantize(colors=224)
            indexed = [im.quantize(palette=palette_board, dither=Image.Dither.NONE) for im in cards[:13]]
            durations = [100] * 12 + [400]
            gif = out / f'{name}-native-quarter-slow.gif'
            indexed[0].save(gif, save_all=True, append_images=indexed[1:], duration=durations, loop=0, disposal=2, optimize=False)
            decoded, actual = [], []
            with Image.open(gif) as im:
                need(im.info.get('loop') == 0, 'Preview container must repeat')
                for i in range(im.n_frames):
                    im.seek(i); decoded.append(im.convert('RGB').copy()); actual.append(im.info['duration'])
            expected = [pixels(f) for f, d in zip(indexed, durations) for _ in range(d // 100)]
            observed = [pixels(f) for f, d in zip(decoded, actual) for _ in range(d // 100)]
            need(expected == observed and sum(actual) == 1600, 'Decoded indexed preview timeline differs')
            decoded_board = out / f'{name}-decoded.png'; R.board(decoded, columns=4, width=320).save(decoded_board)
            report['views'][name] = dict(raw_board=str(raw_board), raw_board_sha256=sha(raw_board),
                gif=str(gif), gif_sha256=sha(gif), decoded_board=str(decoded_board), decoded_board_sha256=sha(decoded_board),
                loop=0, actual_duration_ms=actual, GIF_period_ms=1600, source_sample_interval_ticks=.25,
                display_interval_ms=100, final_display_hold_ms=400, nominal_slow_factor=24,
                held4_5_8_are_separate_RAW_poses=True, indexed_timeline_exact_after_decode=True,
                fixed_bounds=[v.tolist() for v in bounds])
        report['passed'] = True
    finally:
        checks = {str(q): inventory(q) == before for q, before in protected.items()}
        checks.update({str(q): sha(q) == h for q, h in watched.items()})
        report['final_protection'] = dict(all_exact=all(checks.values()), checks=checks)
        report['passed'] = report['passed'] and all(checks.values())
        (out / 'media.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        need(all(checks.values()), 'Native evidence/model/helpers changed')
    print(json.dumps(dict(passed=report['passed'], views=list(report['views']), output=str(out))))


if __name__ == '__main__':
    main()
