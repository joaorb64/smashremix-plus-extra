"""V2 complete44 movies plus all100 changed recovery quarter boards.

Finite endpoints are separate plates, never extra paced ticks. Root alone runs
the four declared render calls and this small read-only media job under lease.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw
from scripts.boris import encode_ready_recovery_transition_v1 as M


def paired(source, decoded, label):
    frame = Image.new('RGB', (512, 284), (20, 27, 38))
    for x, row in ((0, source), (256, decoded)):
        with Image.open(row['path']) as im:
            M.need(im.size == (384, 384), 'Actual fixed384x384 view required')
            frame.paste(im.convert('RGB').resize((256, 256), Image.Resampling.LANCZOS), (x, 28))
    draw = ImageDraw.Draw(frame)
    draw.text((3, 2), 'SOURCE '+label, fill='white')
    draw.text((259, 2), 'DECODED '+label, fill=(255, 230, 150))
    return frame


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument('--readiness', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    M.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing Root sole lease required')
    ready = json.loads(args.readiness.read_bytes())
    M.need(ready['Root_render_authorized'] is True and
           ready['comparison_schema'] == 'boris-V5-union119-complete-and-quarter-review-preparation-v1',
           'Disabled or wrong exact complete-take preparation')
    out = args.output.resolve()
    candidate = Path(ready['candidate']).resolve()
    package = ROOT/'extra_characters/Boris'
    M.need(out == Path(ready['complete_media_output']).resolve() and not out.exists() and
           out.is_relative_to(ROOT/'artifacts/boris') and not out.is_relative_to(candidate) and
           not out.is_relative_to(package), 'Fresh disjoint declared media output required')
    M.need(M.inventory(candidate) == ready['actual_candidate_inputs_RAW'] and
           M.inventory(package) == ready['package129_RAW'], 'Actual subjects changed')
    protected = {str(args.readiness.resolve()): M.sha(args.readiness)}
    for relative, digest in {**ready['code_and_evidence_RAW'],
                             **ready['media_code_and_evidence_RAW'],
                             **ready['baseline_reference_RAW']}.items():
        M.need(M.sha(ROOT/relative) == digest, 'Consumed code/evidence differs: '+relative)
        protected[str(ROOT/relative)] = digest
    subjects = {}
    for job in ready['complete_jobs']:
        path = Path(job['output'])/'render.json'
        report = json.loads(path.read_bytes())
        key = job['representation'], job['view']
        M.need(key not in subjects and report['schema'] == 'boris-binding-aware-ready-recovery-render-v3'
               and report['passed'] and all(report['protections'].values()) and
               report['subject'] == 'candidate' and report['scope'] == 'complete_with_changed_quarters' and
               (report['representation'], report['view']) == key and
               report['actual_authoring_SHA256'] == ready['actual_authoring_SHA256'] and
               report['saved_source_SHA256'] == ready['saved_scene_SHA256'] and
               report['cases'] == ready['expected_cases'] and len(report['records']) == 119 and
               report['visual_coverage']==dict(unique_poses=119,integer_clip_states=44,changed_recovery_quarters=100,
                   added_fractional_states=75,inherited_prefix_fractions_rendered=False,fractional_states_diagnostic_only=True,finite_endpoints_excluded_from_nominal_movie=True),
               'Actual union119 complete/quarter matching subject required')
        protected[str(path.resolve())] = M.sha(path)
        for row, case in zip(report['records'], ready['expected_cases']):
            M.need(all(row[k] == v for k, v in case.items()) and
                   Path(row['path']).resolve().is_relative_to(path.parent.resolve()) and
                   M.sha(Path(row['path'])) == row['SHA256'], 'Complete RAW pose differs')
            protected[row['path']] = row['SHA256']
        subjects[key] = report
    M.need(set(subjects) == {(r, v) for r in ('source', 'decoded') for v in ('front', 'right')},
           'Four complete views required')
    receivers = {}
    for record in ready['receiver_input_manifests']:
        path = Path(record['path'])
        M.need(M.sha(path) == record['SHA256'], 'Reused actual receiver manifest differs')
        data = json.loads(path.read_bytes())
        key = data['representation'], data['view']
        M.need(key in subjects and key not in receivers and data['passed'] and
               all(data['protections'].values()) and data['subject'] == 'candidate' and
               data['scope'] == 'transition' and data['transition'] == 'JAB2-12' and
               data['actual_authoring_SHA256'] == ready['actual_authoring_SHA256'] and
               data['saved_source_SHA256'] == ready['saved_scene_SHA256'], 'Reused receiver role differs')
        rows = [r for r in data['records'] if r['slot'] == 'JAB3']
        M.need([r['packet_sample_tick'] for r in rows] == list(range(8)), 'Exact actual receiver0..7 required')
        protected[str(path.resolve())] = record['SHA256']
        for row in rows:
            M.need(M.sha(Path(row['path'])) == row['SHA256'], 'Reused receiver image differs')
            protected[row['path']] = row['SHA256']
        receivers[key] = rows
    M.need(set(receivers) == set(subjects), 'Four actual receiver views required')
    out.mkdir()
    result = dict(schema='boris-V5-union119-complete44-and-quarter100-review-media-v2', passed=False,
        actual_authoring_SHA256=ready['actual_authoring_SHA256'], actual_new_RAW_images=476,
        actual_reused_receiver_RAW_images=32, boards=[], movies=[], endpoints=[],
        scope='Complete44 integer clips +all100changed recovery quarters, union119 unique poses perview. Quarter boards diagnostic; actual review still required. Previously rendered receiver0..7 reused.',
        limits=['Saved source and idealnative16LIN DISPLAY; no new native/GPU/manual/public acceptance',
                'Inherited unchanged fractional prefix interpolation debt remains and its fractional images are unrendered; new100quarter boards require actual critical review',
                'GIF loop0 repeats preview container; finite endpoints are separate, not extra game ticks'])
    for view in ('front', 'right'):
        for slot, duration in (('JAB1', 22), ('JAB2', 20)):
            quarters={r:[x for x in subjects[r,view]['records']if x['slot']==slot and x['changed_recovery_quarter']]
                      for r in ('source','decoded')}
            expected_quarters=ready['expected_changed_quarters'][slot]
            M.need(all([x['packet_sample_tick']for x in quarters[r]]==expected_quarters for r in quarters),
                   'Complete100 changed-quarter census differs')
            quarter_frames=[paired(a,b,f'{slot} q{a["packet_sample_tick"]:g} {view} / diagnostic')
                            for a,b in zip(quarters['source'],quarters['decoded'])]
            for first in range(0,len(quarter_frames),12):
                path=out/f'{slot}-{view}-changed-quarter-RAW-page{first//12:02}.png'
                M.board(quarter_frames[first:first+12],path)
                result['boards'].append(dict(path=str(path),SHA256=M.sha(path),count=len(quarter_frames[first:first+12]),
                    domain='actual changed recovery quarters diagnostic',slot=slot,view=view,
                    ticks=expected_quarters[first:first+12]))
            rows = {r: [x for x in subjects[r, view]['records'] if x['slot'] == slot and float(x['packet_sample_tick']).is_integer()]
                    for r in ('source', 'decoded')}
            M.need([r['packet_sample_tick'] for r in rows['source']] == list(range(duration+1)), 'Finite take census differs')
            frames = [paired(a, b, f'{slot} t{a["packet_sample_tick"]:g} {view}')
                      for a, b in zip(rows['source'], rows['decoded'])]
            for first in range(0, len(frames), 12):
                path = out/f'{slot}-{view}-RAW-page{first//12:02}.png'
                M.board(frames[first:first+12], path)
                result['boards'].append(dict(path=str(path), SHA256=M.sha(path), count=len(frames[first:first+12]), domain='paired RAW'))
            endpoint = out/f'{slot}-{view}-finite-endpoint{duration}.png'
            frames[-1].save(endpoint)
            result['endpoints'].append(dict(path=str(endpoint), SHA256=M.sha(endpoint), native_tick=duration, paced=False))
            quantized = [im.quantize(colors=256, dither=Image.Dither.NONE) for im in frames[:-1]]
            original_sequence = None
            for label, times in [('nominal60Hz', [(round((i+1)*100/60)-round(i*100/60))*10 for i in range(duration)]),
                                 ('six-times-slower-review', [100]*duration)]:
                path = out/f'{slot}-{view}-{label}.gif'
                quantized[0].save(path, save_all=True, append_images=quantized[1:], duration=times,
                                  loop=0, optimize=False, disposal=2)
                actual, decoded = [], []
                with Image.open(path) as gif:
                    M.need(gif.n_frames == duration and gif.info.get('loop') == 0, 'Finite preview GIF census differs')
                    for i, reference in enumerate(quantized):
                        gif.seek(i)
                        im = gif.convert('RGB').copy()
                        M.need(im.tobytes() == reference.convert('RGB').tobytes(), 'Actual GIF image differs')
                        actual.append(gif.info['duration'])
                        decoded.append(im)
                M.need(actual == times, 'Actual GIF duration sequence differs')
                if original_sequence is None:
                    original_sequence = [im.tobytes() for im in decoded]
                    for first in range(0, len(decoded), 12):
                        page = out/f'{slot}-{view}-actual-GIFdecoded-page{first//12:02}.png'
                        M.board(decoded[first:first+12], page)
                        result['boards'].append(dict(path=str(page), SHA256=M.sha(page), count=len(decoded[first:first+12]), domain='actual GIF decoded'))
                else:
                    M.need([im.tobytes() for im in decoded] == original_sequence, 'Slow/nominal actual image sequence differs')
                result['movies'].append(dict(path=str(path), SHA256=M.sha(path), native_intervals=duration,
                    frames=duration, durations_ms=actual, total_ms=sum(actual), gif_container_loop=0, finite_endpoint_excluded=True))
        contacts = [paired(a, b, f'JAB3 receiver{a["packet_sample_tick"]:g} {view} / actual reuse')
                    for a, b in zip(receivers['source', view], receivers['decoded', view])]
        path = out/f'JAB3-{view}-reused-receiver0-7-RAW.png'
        M.board(contacts, path)
        result['boards'].append(dict(path=str(path), SHA256=M.sha(path), count=8, domain='actual reused receiver contacts; not paced'))
    M.need(all(M.sha(Path(p)) == h for p, h in protected.items()) and
           M.inventory(candidate) == ready['actual_candidate_inputs_RAW'] and
           M.inventory(package) == ready['package129_RAW'], 'Read-only media input changed')
    result.update(passed=True, all_readsets_unchanged=True, helper_SHA256=M.sha(Path(__file__)),
                  readiness_SHA256=M.sha(args.readiness), visible_acting_or_native_public_accepted=False)
    (out/'encoding.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, output=str(out/'encoding.json'), SHA256=M.sha(out/'encoding.json'))))


if __name__ == '__main__':
    main()
