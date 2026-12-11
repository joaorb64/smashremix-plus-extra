"""Read-only JAB2-12 source/decoded baseline/V5 transition review media.

Nine completed-GC source illustrations are paced; the two API instants remain
on the RAW boards only. This is neither native display nor new actor playback.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(path):
    return {p.relative_to(path).as_posix(): sha(p)
            for p in sorted(path.rglob('*')) if p.is_file()}


def board(frames, path):
    w, h = frames[0].size
    result = Image.new('RGB', (2*w, math.ceil(len(frames)/2)*h), (20, 27, 38))
    for i, frame in enumerate(frames):
        result.paste(frame, ((i % 2)*w, (i//2)*h))
    result.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument('--readiness', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing Root sole lease required')
    ready = json.loads(args.readiness.read_bytes())
    need(ready['Root_render_authorized'] is True and
         ready['transition'] == 'JAB2-12' and len(ready['render_jobs']) == 8,
         'Disabled or incomplete exact eight-view transition preparation')
    out = args.output.resolve()
    need(out == Path(ready['media_output']).resolve() and not out.exists() and
         out.is_relative_to(ROOT/'artifacts/boris'), 'Fresh declared media output required')
    candidate = Path(ready['candidate']).resolve()
    package = ROOT/'extra_characters/Boris'
    need(not out.is_relative_to(candidate) and not out.is_relative_to(package),
         'Media output overlaps an immutable subject')
    need(inventory(candidate) == ready['actual_candidate_inputs_RAW'] and
         inventory(package) == ready['package129_RAW'], 'Actual saved subjects changed')
    protected = {str(args.readiness.resolve()): sha(args.readiness)}
    for relative, digest in {**ready['code_and_evidence_RAW'],
                             **ready['media_code_and_evidence_RAW']}.items():
        path = ROOT/relative
        need(sha(path) == digest, 'Consumed helper/evidence differs: '+relative)
        protected[str(path)] = digest
    manifests = {}
    expected = ready['expected_cases']
    need(len(expected) == 11 and [r['nominal_movie_tick'] for r in expected]
         == [0, 1, None, None, 2, 3, 4, 5, 6, 7, 8], 'Wrong paced/API domain')
    for job in ready['render_jobs']:
        folder = Path(job['output']).resolve()
        path = folder/'render.json'
        data = json.loads(path.read_bytes())
        key = (job['subject'], job['representation'], job['view'])
        need(key not in manifests and data['schema'] == 'boris-binding-aware-ready-recovery-render-v2'
             and data['passed'] is True and all(data['protections'].values())
             and (data['subject'], data['representation'], data['view']) == key
             and data['scope'] == 'transition' and data['transition'] == 'JAB2-12'
             and data['actual_authoring_SHA256'] == ready['actual_authoring_SHA256']
             and data['saved_source_SHA256'] == ready['saved_scene_SHA256']
             and data['source_Action_count'] == 82 and data['accepted_takes'] == ['JAB1', 'JAB2']
             and data['cases'] == expected and len(data['records']) == 11,
             'Incomplete or mismatched actual transition render: '+str(path))
        protected[str(path)] = sha(path)
        for row, case in zip(data['records'], expected):
            need(all(row[k] == v for k, v in case.items()), 'Actual transition frame order differs')
            image = Path(row['path']).resolve()
            need(image.is_relative_to(folder) and sha(image) == row['SHA256'],
                 'Actual RAW image differs or escapes its subject')
            protected[str(image)] = row['SHA256']
        manifests[key] = data
    need(set(manifests) == {(s, r, v) for s in ('baseline', 'candidate')
         for r in ('source', 'decoded') for v in ('front', 'right')}, 'Eight-view census differs')
    out.mkdir()
    report = dict(schema='boris-JAB2-12-eight-view-readonly-review-media-v1', passed=False,
        actual_authoring_SHA256=ready['actual_authoring_SHA256'], source_SHA256=ready['saved_scene_SHA256'],
        actual_RAW_input_images=88, API_instants_untimed_per_view=2, paced_states_per_view=9,
        timing='Completed predecessor10/11 then receiver1..7; incoming12/loaded0 are untimed API plates.',
        limits=['Actual saved-source and ideal native16 LIN reconstruction; no new native controller replay',
                'No native RSP/RDP/GPU or live attack/acting/public acceptance',
                'GIF loop0 repeats this diagnostic excerpt, not the finite game Action'], boards=[], movies=[])
    columns = [('baseline', 'source'), ('baseline', 'decoded'),
               ('candidate', 'source'), ('candidate', 'decoded')]
    for view in ('front', 'right'):
        frames = []
        for i, case in enumerate(expected):
            frame = Image.new('RGB', (768, 228), (20, 27, 38))
            draw = ImageDraw.Draw(frame)
            for col, key in enumerate(columns):
                row = manifests[*key, view]['records'][i]
                with Image.open(row['path']) as im:
                    need(im.size == (384, 384), 'Actual fixed384x384 source view required')
                    frame.paste(im.convert('RGB').resize((192, 192), Image.Resampling.LANCZOS), (192*col, 36))
                draw.text((192*col+3, 2), f'{key[0]} {key[1]} {view}', fill='white')
                draw.text((192*col+3, 16), f'{case["slot"]} t{case["packet_sample_tick"]:g} / '
                          + ('API ONLY' if case['nominal_movie_tick'] is None else f'GC {case["nominal_movie_tick"]}'),
                          fill=(255, 230, 150))
            frames.append(frame)
        page = out/f'{view}-all11-RAW.png'
        board(frames, page)
        report['boards'].append(dict(path=str(page), SHA256=sha(page), view=view, domain='all11 RAW including API'))
        paced = [frame for frame, case in zip(frames, expected) if case['nominal_movie_tick'] is not None]
        quantized = [im.quantize(colors=256, dither=Image.Dither.NONE) for im in paced]
        for label, durations in [('nominal60Hz', [(round((i+1)*100/60)-round(i*100/60))*10 for i in range(9)]),
                                 ('six-times-slower-review', [100]*9)]:
            path = out/f'{view}-{label}.gif'
            quantized[0].save(path, save_all=True, append_images=quantized[1:], duration=durations,
                              loop=0, optimize=False, disposal=2)
            decoded, actual = [], []
            with Image.open(path) as gif:
                need(gif.n_frames == 9 and gif.info.get('loop') == 0, 'GIF frame/loop domain differs')
                for i, reference in enumerate(quantized):
                    gif.seek(i)
                    image = gif.convert('RGB').copy()
                    need(image.tobytes() == reference.convert('RGB').tobytes(), 'Actual GIF image differs')
                    decoded.append(image)
                    actual.append(gif.info['duration'])
            need(actual == durations, 'Actual GIF pacing differs')
            page = out/f'{view}-{label}-actual-GIFdecoded.png'
            board(decoded, page)
            report['boards'].append(dict(path=str(page), SHA256=sha(page), view=view, domain=label+' actual GIF decode'))
            report['movies'].append(dict(path=str(path), SHA256=sha(path), view=view, label=label,
                durations_ms=actual, total_ms=sum(actual), gif_container_loop=0, API_instants_excluded=True))
    need(all(sha(Path(p)) == h for p, h in protected.items()), 'A consumed readonly input changed')
    need(inventory(candidate) == ready['actual_candidate_inputs_RAW'] and
         inventory(package) == ready['package129_RAW'], 'Media modified subject inputs')
    report.update(passed=True, all_input_readsets_unchanged=True, helper_SHA256=sha(Path(__file__)),
                  readiness_SHA256=sha(args.readiness), visual_or_native_or_public_accepted=False)
    (out/'encoding.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, report=str(out/'encoding.json'), SHA256=sha(out/'encoding.json'))))


if __name__ == '__main__':
    main()
