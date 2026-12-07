"""All18 live fireball ages from a matched compiled callback receipt; CPU only."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime.preview_hero_fireball_v2 import geometry, background_renderer, MF


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metrics(images):
    # Fixed full-frame ROI includes the maximum242 radius at identical framing.
    a = np.asarray(images, dtype=np.int16)
    if a.shape[0] != 19 or not np.all(a[18] == a[18, 0, 0]):
        raise ValueError('Eighteen ages and one uniform retirement illustration required')
    residual = np.abs(a[:18] - a[18])
    sums = residual.sum(axis=(1, 2, 3), dtype=np.float64)
    if sums.max() <= 0:
        raise ValueError('No fireball contrast in fixed ROI')
    step = np.abs(a[1:] - a[:-1])
    return dict(scope='CPU display-RGB diagnostic; not GPU opacity',
        residual_fraction_at17=float(sums[17] / sums.max()),
        residuals=[dict(age=i, mean_abs_RGB=float(residual[i].mean()), relative_to_peak=float(v / sums.max())) for i, v in enumerate(sums)],
        differences=[dict(from_age=i, to_age=i+1, mean_abs_RGB=float(step[i].mean()), max_channel=int(step[i].max())) for i in (2, 7, 12, 15, 16, 17)],
        age18='Empty retirement REQUEST illustration; genuine native destruction unproved')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'resource', 'baseline-resource', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    build = json.loads((a.capture / 'build.json').read_bytes())
    callback_path = a.capture / 'qualification-v1/callbacks.json'
    callbacks = json.loads(callback_path.read_bytes())
    resource_path = a.resource / 'resource.json'
    resource = json.loads(resource_path.read_bytes())
    raw = (a.resource / 'bomb.bin').read_bytes()
    if not callbacks['passed'] or callbacks['rom_sha256'] != sha(a.capture / 'ssb64asm_extra.z64') or callbacks['symbols_sha256'] != sha(a.capture / 'symbols.log'):
        raise ValueError('Actual same-ROM successful compiled callback receipt required')
    if sha(resource_path) != build['resource_report_sha256'] or hashlib.sha256(raw).hexdigest() != resource['sha256'] or raw != (a.capture / 'inputs/bomb.bin').read_bytes():
        raise ValueError('Actual matched immutable effect resource required')
    phases = resource['phases']
    trace = callbacks['phase_trace']
    if len(trace) != 18 or len(phases) != 6:
        raise ValueError('Exact current18-update/six-phase contract required')
    timeline = []
    for age, row in enumerate(trace):
        remaining = 18 - age
        phase = next(i for i,(first,last) in enumerate(((0,2),(3,7),(8,12),(13,15),(16,16),(17,17))) if first <= age <= last)
        if row['remaining'] != remaining or row['phase'] != phase or bool(row['attack_state']) != (age < 3):
            raise ValueError('Native callback age/phase/attack trace differs')
        timeline.append(dict(age=age, **row, display_list_offset=phases[phase]['display_list_offset']))
    if Counter(row['phase'] for row in timeline) != Counter({0: 3, 1: 5, 2: 5, 3: 3, 4: 1, 5: 1}):
        raise ValueError('Native age coverage differs')
    baseline = json.loads((a.baseline_resource/'resource.json').read_bytes())
    baseline_raw = (a.baseline_resource/'bomb.bin').read_bytes()
    if hashlib.sha256(baseline_raw).hexdigest()!=baseline['sha256'] or baseline['sha256']!='b22d0855492d10e5c250117a1c5daed73b6bba9a3f909f1f472c1612c1638b11':
        raise ValueError('Exact qualified R6 baseline required')
    baseline_pointers=MF.chain(baseline_raw,0x40)
    baseline_geo=[geometry(baseline_raw,baseline_pointers,phase['display_list_offset'],True,216)[0] for phase in baseline['phases']]
    pointers = MF.chain(raw, 0x40)
    geo, checks, alpha = [], [], []
    for phase in phases:
        tris, check = geometry(raw, pointers, phase['display_list_offset'], True, phase['core_triangles'] + phase['outer_triangles'])
        geo.append(tris)
        checks.append(check)
        decoded, _ = MF.decode_model(SimpleNamespace(char=raw, char_int=pointers), [], {}, [(0, phase['display_list_offset'])])
        alphas = sorted(set(d['prim'][3] for d in decoded.materials.values()))
        alpha.append(dict(phase=phase['index'], decoded_primitive_alpha_bytes=alphas,
            ideal_two_layer_source_over_opacity=float(1 - np.prod([1 - v/255 for v in alphas])),
            scope='Ideal two-layer scalar model, not RDP coverage or GPU output'))
    prop, _ = geometry(raw, pointers, pointers[pointers[0x40] + 4])
    a.output.mkdir(parents=True)
    bounds = (np.array([-280.] * 3), np.array([280.] * 3))
    rows = []
    for bg in (24, 210):
        render = background_renderer(bg)
        for view, yaw in (('front', 0.), ('side', math.pi/2)):
            phase_images = [render(g, yaw, 240, bounds) for g in geo]
            if not np.array_equal(np.asarray(phase_images[-1]), np.asarray(render(geo[-1], yaw, 240, bounds))):
                raise ValueError('Identical-input CPU render pixel parity failed')
            if any(not np.array_equal(np.asarray(phase_images[i]),np.asarray(render(baseline_geo[i],yaw,240,bounds))) for i in range(4)):
                raise ValueError('Earlier R6 ages0..15 changed rendered pixels')
            empty = Image.new('RGB', phase_images[0].size, (bg,) * 3)
            live = [phase_images[row['phase']] for row in timeline]
            labels = []
            for age, im in enumerate(live + [empty]):
                canvas = Image.new('RGB', (240, 274), (20, 20, 20))
                canvas.paste(im, (0, 34))
                text = f'CPU age {age:02d} / phase {timeline[age]["phase"]}' if age < 18 else 'CPU retirement REQUEST illustration'
                ImageDraw.Draw(canvas).text((4, 4), text, fill='white')
                ImageDraw.Draw(canvas).text((4, 18), 'No native dispatcher / GPU acceptance', fill=(190, 200, 200))
                labels.append(canvas)
            prefix = f'fireball-{view}-bg{bg}'
            board = Image.new('RGB', (6*240, 3*274), (20, 20, 20))
            for age in range(18):
                board.paste(labels[age], ((age % 6)*240, (age // 6)*274))
            board.save(a.output / (prefix + '-all18.png'))
            tail = Image.new('RGB', (4*240, 274), (20, 20, 20))
            for k, age in enumerate((15, 16, 17, 18)):
                tail.paste(labels[age], (k*240, 0))
            tail.save(a.output / (prefix + '-retirement.png'))
            prop_image = render(prop, yaw, 240, bounds)
            prelude = labels[0].copy()
            prelude.paste(prop_image, (0, 34))
            ImageDraw.Draw(prelude).rectangle((0, 0, 239, 32), fill=(20, 20, 20))
            ImageDraw.Draw(prelude).text((4, 4), 'CPU bomb prop before detonation', fill='white')
            movie = [prelude]*5 + labels[:18] + [labels[18]]*8
            # Half-speed review at30fps; native lifetime remains18 updates.
            duration = [(round((i+1)*100/30)-round(i*100/30))*10 for i in range(len(movie))]
            path = a.output / (prefix + '.gif')
            movie[0].save(path, save_all=True, append_images=movie[1:], duration=duration, loop=0, optimize=False, disposal=2)
            normal = a.output / (prefix+'-normal-speed.gif')
            normal_duration=[(round((i+1)*100/60)-round(i*100/60))*10 for i in range(len(movie))]
            movie[0].save(normal, save_all=True, append_images=movie[1:], duration=normal_duration, loop=0, optimize=False, disposal=2)
            rows.append(dict(view=view, background=bg, metrics=metrics([np.array(im) for im in live+[empty]]),
                earlier_ages0_to15_RGBA_pixel_exact_against_R6=True,
                normal_speed_gif=normal.name, native_update_rate=60, normal_requested_durations_ms=normal_duration,
                repeat_last_phase_pixel_parity=True, gif=path.name, gif_sha256=sha(path),
                requested_review_frame_durations_ms=duration))
    report = dict(passed=True, rom_sha256=build['rom_sha256'], resource_sha256=resource['sha256'],
        callback_receipt_sha256=sha(callback_path), resource_receipt_sha256=sha(resource_path),
        timeline=timeline, decoded_phase_alpha=alpha, geometry_checks=checks, rows=rows,
        runtime_and_resource_unchanged=True, native_dispatcher_or_GPU_or_gameplay_accepted=False,
        limits=['Actual immutable DL geometry/material decode; callback phase assertion receipt supplies timeline.',
            'Fixed model-space framing, no actor/stage/fog. CPU translucent sorting differs from native ordering.',
            'GIF is30fps half-speed; age18 empty is intended retirement illustration, not destruction proof.'])
    (a.output / 'review.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, rows=len(rows), final_phase_alpha=alpha[-1],
        retirement=[dict(view=r['view'],background=r['background'],residual_fraction=r['metrics']['residual_fraction_at17']) for r in rows])), flush=True)


if __name__ == '__main__':
    main()
