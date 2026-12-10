"""Paired saved-source/decoded boards and nominal60Hz diagnostic GIFs.

Inputs must be complete matching private70 views. GIF loop=0 repeats the
container; it never means that a finite game Action loops. Final endpoint is
shown once, so preview period includes D+1 samples for a D-interval resource.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import movement_source70_preview_context_v1 as C


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def board(images, path):
    w, h = images[0].size
    out = Image.new('RGB', (4*w, math.ceil(len(images)/4)*h), (20, 27, 38))
    for i, image in enumerate(images):
        out.paste(image, ((i % 4)*w, (i//4)*h))
    out.save(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--author-sha256', required=True)
    p.add_argument('--source-front', type=Path, required=True)
    p.add_argument('--source-right', type=Path, required=True)
    p.add_argument('--decoded-front', type=Path, required=True)
    p.add_argument('--decoded-right', type=Path, required=True)
    p.add_argument('--sequence', choices=('contacts', 'all'), required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing single lease required')
    ctx = C.require_study(a.study_dir, a.author_sha256)
    out = C.fresh_output(ctx, a.output_dir)
    subjects, manifests = {}, {}
    expected = [(s, t) for s in C.SLOTS for t in C.ticks(s, a.sequence)]
    for mode in ('source', 'decoded'):
        for view in ('front', 'right'):
            folder = C.safe(getattr(a, mode+'_'+view))
            path = folder / 'preview.json'
            report = json.loads(path.read_bytes())
            C.need(report['pass_all'] is True and report['mode'] == mode
                and report['schema'] == f'skellington-source70-{mode}-preview-v1'
                and report['view'] == view and report['sequence'] == a.sequence
                and report['source_sha256'] == ctx['RAW']['movement_feedback.blend']
                and report['authoring_sha256'] == a.author_sha256
                and report['package107_RAW'] == ctx['RAW']
                and [(r['slot'], r['tick']) for r in report['records']] == expected,
                'Actual complete matched source/decoded sequence required')
            C.need(all(C.sha(folder/r['image']) == r['image_sha256'] for r in report['records']),
                   'Actual RAW view frames changed')
            C.need(all(C.sha(ROOT/n) == h for n, h in report['helpers_RAW'].items()),
                   'Actual consumed view helper changed')
            C.need(out != folder and folder not in out.parents and out not in folder.parents,
                   'Fresh encoder output must be disjoint from frames')
            subjects[mode, view] = (folder, report)
            manifests[mode+'-'+view] = dict(path=str(path), sha256=C.sha(path))
    for view in ('front', 'right'):
        C.need(subjects['decoded', view][1]['source_preview_sha256'] == manifests['source-'+view]['sha256']
            and subjects['source', view][1]['camera'] == subjects['decoded', view][1]['camera'],
            'Decoded view must consume the actual matching source camera')
    out.mkdir(parents=True)
    report = dict(schema='skellington-source70-paired-review-media-v1', pass_all=False,
        authoring_sha256=a.author_sha256, source_sha256=ctx['RAW']['movement_feedback.blend'],
        sequence=a.sequence, source_fps=60, subject_manifests=manifests,
        actual_input_RAW_frames=len(expected)*4, paired_pose_frames=len(expected)*2,
        boards=[], movies=[], visual_or_native_or_install_accepted=False,
        boundaries=['Actual saved-source and matching decoded body views, actor-local only',
            'No flames, native world physics/terrain/height, collision, RSP/RDP/GPU or live acceptance',
            'GIFs use nominal60Hz quantized to10ms; finite resource endpoint shown once; loop0 repeats preview container'])
    def save():
        (out/'encoding.json').write_bytes(encode(report))
    for view in ('front', 'right'):
        for slot in C.SLOTS:
            rows = {mode: [r for r in subjects[mode, view][1]['records'] if r['slot'] == slot]
                    for mode in ('source', 'decoded')}
            frames = []
            for source, decoded in zip(rows['source'], rows['decoded']):
                C.need(source['tick'] == decoded['tick'], 'Paired tick identity differs')
                image = Image.new('RGB', (512, 344), (20, 27, 38))
                for x, mode, row in ((0, 'source', source), (256, 'decoded', decoded)):
                    with Image.open(subjects[mode, view][0]/row['image']) as im:
                        C.need(im.size == (256, 320), 'Fixed256x320 view required')
                        image.paste(im.convert('RGB'), (x, 24))
                draw = ImageDraw.Draw(image)
                draw.text((4, 3), f'SOURCE {slot} t{source["tick"]:g} {view}', fill='white')
                draw.text((260, 3), 'DECODED CPU / native effects omitted', fill=(255, 240, 160))
                frames.append(image)
            for first in range(0, len(frames), 24):
                path = out/f'{slot.lower()}-{view}-RAW-page{first//24:02}.png'
                board(frames[first:first+24], path)
                report['boards'].append(dict(image=path.name, sha256=C.sha(path), domain='paired RAW',
                    slot=slot, view=view, first=first, count=min(24, len(frames)-first)))
            if a.sequence == 'all':
                durations = [(round((i+1)*100/60)-round(i*100/60))*10 for i in range(len(frames))]
                quantized = [im.quantize(colors=256, dither=Image.Dither.NONE) for im in frames]
                path = out/f'{slot.lower()}-{view}.gif'
                quantized[0].save(path, save_all=True, append_images=quantized[1:], duration=durations,
                    loop=0, optimize=False, disposal=2)
                decoded_frames = []
                actual_durations = []
                with Image.open(path) as gif:
                    C.need(gif.n_frames == len(frames) and gif.info.get('loop') == 0,
                           'Container must preserve every labeled preview tick and explicit loop0')
                    for i, original in enumerate(quantized):
                        gif.seek(i)
                        image = gif.convert('RGB').copy()
                        C.need(np.array_equal(np.asarray(image), np.asarray(original.convert('RGB'))),
                               'Decoded GIF changed the actual quantized pose image')
                        decoded_frames.append(image)
                        actual_durations.append(gif.info['duration'])
                C.need(actual_durations == durations, 'Decoded nominal60Hz GIF timeline differs')
                for first in range(0, len(frames), 24):
                    page = out/f'{slot.lower()}-{view}-GIFdecoded-page{first//24:02}.png'
                    board(decoded_frames[first:first+24], page)
                    report['boards'].append(dict(image=page.name, sha256=C.sha(page), domain='actual GIF decoded',
                        slot=slot, view=view, first=first, count=min(24, len(frames)-first)))
                report['movies'].append(dict(image=path.name, sha256=C.sha(path), slot=slot, view=view,
                    resource_duration_ticks=C.DURATIONS[slot], resource_loop=False,
                    preview_samples=len(frames), preview_duration_ms=sum(durations),
                    actual_frame_durations_ms=actual_durations, gif_container_loop=0,
                    final_endpoint_shown_once=True, actual_decoded_images_and_timing_exact=True))
            save()
    C.unchanged(ctx)
    C.need(all(C.sha(Path(row['path'])) == row['sha256'] for row in manifests.values()),
           'Read-only media changed a consumed manifest')
    C.need(all(C.sha(folder/row['image']) == row['image_sha256']
               for folder, subject in subjects.values() for row in subject['records']),
           'Read-only media changed a consumed RAW image')
    report.update(pass_all=True, all_input_readsets_unchanged=True,
        helper_sha256=C.sha(__file__), context_sha256=C.sha(C.__file__))
    save()
    print(json.dumps(dict(pass_all=True, actual_input_frames=report['actual_input_RAW_frames'],
        movies=len(report['movies']), boards=len(report['boards']), encoding_sha256=C.sha(out/'encoding.json'))))


if __name__ == '__main__':
    main()
