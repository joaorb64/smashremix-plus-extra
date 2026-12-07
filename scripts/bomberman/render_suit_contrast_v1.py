"""Decoded suit action/scale comparisons and sampled native idle movies."""
import hashlib
import inspect
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R


def render(package, decoded, out):
    out.mkdir(exist_ok=False)
    f = R.native_fighter(package)
    sprites = R.AttachedSprites(package, f)
    clips = R.clip_data(package, f, ['IDLE', 'THROW_F_NATIVE_V1', 'KICK_GROUND'])
    models = [R.AnimatedModel(package, decoded, f, i) for i in range(5)]
    poses = [('throw-release', clips['THROW_F_NATIVE_V1'][1][14], 9),
             ('kick-extension-study', clips['KICK_GROUND'][1][7], 9),
             ('kick-windup-study', clips['KICK_GROUND'][1][4], 9)]
    views = dict(front=0., threequarter=math.pi / 4, side=math.pi / 2)
    body = inspect.getsource(R.PV.render)
    needle = 'img = np.full((H, W, 3), 58.0)'
    if body.count(needle) != 1:
        raise ValueError('Background-only renderer copy contract changed')
    backgrounds = {}
    renderer_records = []
    for value in (24, 58, 230):
        copied = body.replace(needle, f'img = np.full((H, W, 3), {float(value)!r})')
        scope = dict(R.PV.__dict__, STUDY_BACKGROUND=value)
        exec(compile(copied, 'Bomberman-background-only-render-copy', 'exec'), scope)
        backgrounds[value] = scope['render']
        renderer_records.append(dict(background=value, source_sha256=hashlib.sha256(copied.encode()).hexdigest(),
            only_change='framebuffer initial fill; original texture blending/rasterization retained'))
    test_pose = poses[0][1]
    test_geom = models[0].geometry(test_pose, 9, {}) + sprites.geometry(test_pose, 0.)
    test_bounds = R.square_bounds(*R.PV.bounds_of(test_geom, 0., 0.))
    if not np.array_equal(np.asarray(backgrounds[58](test_geom, 0., 128, test_bounds)), np.asarray(R.PV.render(test_geom, 0., 128, test_bounds))):
        raise ValueError('Background58 clone differs from original renderer')
    for name, pose, face in poses:
        sheet = Image.new('RGB', (5 * 160, len(views) * 184), (25, 25, 25))
        for y, (view, yaw) in enumerate(views.items()):
            geometry = models[0].geometry(pose, face, {}) + sprites.geometry(pose, yaw)
            bounds = R.square_bounds(*R.PV.bounds_of(geometry, yaw, 0.))
            for costume, model in enumerate(models):
                geom = model.geometry(pose, face, {}) + sprites.geometry(pose, yaw)
                image = R.PV.render(geom, yaw, 256, bounds)
                tile = Image.new('RGB', (160, 184), (25, 25, 25))
                tile.paste(image.resize((160, 160), Image.Resampling.LANCZOS), (0, 24))
                ImageDraw.Draw(tile).text((5, 5), f'C{costume} {view} face{face}', fill='white')
                sheet.paste(tile, (costume * 160, y * 184))
        sheet.save(out / (name + '-action.png'))
    idle = clips['IDLE'][1]
    source_ticks = list(range(0, clips['IDLE'][0]['ticks'], 4))
    movies = []
    for view, yaw in [('front', 0.), ('side', math.pi / 2)]:
        all_geometry = [models[0].geometry(idle[t], 0, {}) + sprites.geometry(idle[t], yaw) for t in source_ticks]
        spans = [R.PV.bounds_of(g, yaw, 0.) for g in all_geometry]
        bounds = R.square_bounds(np.min([p[0] for p in spans], axis=0), np.max([p[1] for p in spans], axis=0))
        board = Image.new('RGB', (6 * 128, 5 * 152), (25, 25, 25))
        for costume, model in enumerate(models):
            frames = []
            for index, tick in enumerate(source_ticks):
                geom = model.geometry(idle[tick], 0, {}) + sprites.geometry(idle[tick], yaw)
                im = R.PV.render(geom, yaw, 128, bounds)
                label = Image.new('RGB', (128, 152), (25, 25, 25))
                label.paste(im, (0, 24))
                ImageDraw.Draw(label).text((4, 4), f'C{costume} idle tick{tick}', fill='white')
                frames.append(label)
                if index % 5 == 0:
                    board.paste(label, (index // 5 * 128, costume * 152))
            path = out / f'c{costume}-idle-{view}.gif'
            # Review playback at native60 ticks/s: four-tick samples sum to2s.
            durations = [70 if i % 3 != 1 else 60 for i in range(len(frames))]
            frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=False, disposal=2)
            with Image.open(path) as saved:
                actual_duration = 0
                for index in range(saved.n_frames):
                    saved.seek(index)
                    actual_duration += saved.info['duration']
                if saved.n_frames != len(frames) or actual_duration != sum(durations):
                    raise ValueError('GIF frame/duration readback differs')
            movies.append(dict(costume=costume, view=view, file=path.name, source_ticks=source_ticks,
                saved_duration_ms=actual_duration, note='Four-tick samples;70/60/70ms cadence sums to native2-second loop'))
        board.save(out / (view + '-idle-samples.png'))
    for bg in (24, 230):
        renderer = backgrounds[bg]
        sheet = Image.new('RGB', (5 * 176, len(poses) * 200), (bg, bg, bg))
        for y, (name, pose, face) in enumerate(poses):
            yaw = math.pi / 4
            geom = models[0].geometry(pose, face, {}) + sprites.geometry(pose, yaw)
            bounds = R.square_bounds(*R.PV.bounds_of(geom, yaw, 0.))
            for costume, model in enumerate(models):
                geom = model.geometry(pose, face, {}) + sprites.geometry(pose, yaw)
                image = renderer(geom, yaw, 256, bounds)
                x = costume * 176
                draw = ImageDraw.Draw(sheet)
                draw.text((x + 4, y * 200 + 4), f'C{costume} {name}', fill='white' if bg < 128 else 'black')
                sheet.paste(image.resize((96, 96), Image.Resampling.LANCZOS), (x + 4, y * 200 + 28))
                sheet.paste(image.resize((32, 32), Image.Resampling.LANCZOS), (x + 112, y * 200 + 60))
                draw.text((x + 4, y * 200 + 134), '96px approximation', fill='white' if bg < 128 else 'black')
                draw.text((x + 4, y * 200 + 150), '32px image stress', fill='white' if bg < 128 else 'black')
        sheet.save(out / f'scale-background{bg}.png')
    report = dict(schema='bomberman-decoded-suit-contrast-v1', backgrounds=renderer_records,
        action_expressions_are_deliberately_selected_visual_studies=True,
        kick_tick7_is_a_review_pose_not_a_measured_collision=True, movies=movies,
        actual_CSS_size_or_GPU_or_gameplay_claim=False)
    (out / 'contrast.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(suit_movies=len(movies), action_plates=len(poses), scale_plates=2)), flush=True)
