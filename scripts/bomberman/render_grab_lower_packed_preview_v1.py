"""P5 packed motion on the preserved native mesh with the exact reviewed V6 source cameras.

Run in the locked ordinary venv after the separate Blender data-only sampler.
This is not a Blender source-material film or a native actor/GPU rendering.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
from scripts.bomberman import render_preview as R
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import load_folder
from scripts.bomberman.grab_fractional_decoder_v1 import quarter_values

AUTHOR_HELPER_PATH = 'scripts/bomberman/study_grab_lower_reach_v6.py'
AUTHOR_HELPER_SHA = 'bf0b4a092672e69ddf31584df36679973dcc7be5d4a2331ad0fe039a8dfe4515'
SLOTS = {'GRAB_LOWER_REACH_STUDY_V1': ('GRAB_NATIVE_V1', 28),
         'GRAB_PULL_LOWER_REACH_STUDY_V1': ('GRAB_PULL_NATIVE_V1', 12)}
VIEWS = {'front': 0., 'side': math.pi / 2}
FLAGS = 0x10000001
SIZE = 200
HELPERS = ('scripts/bomberman/render_grab_lower_packed_preview_v1.py', AUTHOR_HELPER_PATH,
           'scripts/bomberman/sample_grab_lower_source_preview_v2.py',
           'scripts/bomberman/render_preview.py', 'scripts/bomberman/prepare.py',
           'scripts/bomberman/grab_fractional_decoder_v1.py',
           'scripts/ssb64_model/preview.py', 'scripts/ssb64_model/export_model.py',
           'scripts/ssb64_model/model_files.py', 'scripts/ssb64_model/figatree.py',
           'scripts/ssb64_model/jointanim.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def path(value, missing=False):
    value = Path(value)
    return V2.chain(value if value.is_absolute() else Path.cwd() / value, missing=missing)


def inventory(folder):
    return {p.relative_to(folder).as_posix(): sha(path(p).read_bytes())
            for p in folder.rglob('*') if p.is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package', 'study', 'samples', 'model-export', 'packets', 'source-preview', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--sample-receipt-sha256', required=True)
    parser.add_argument('--author-receipt-sha256', required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, study, samples, decoded, packets, source_preview, out = (
        path(args.source_package), path(args.study), path(args.samples),
        path(args.model_export), path(args.packets), path(args.source_preview), path(args.output, True))
    need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own preview output required')
    for protected in (source, study, samples, decoded, packets, source_preview.parent, ROOT / 'extra_characters/Bomberman'):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Preview output overlaps a protected input')
    files = {'author': path(study / 'source-lunge-study.json'),
             'sample': path(samples / 'source-only-preview-poses.json'),
             'packet': path(packets/'paired-packets.json'), 'source_preview': source_preview}
    receipts_raw = {name: p.read_bytes() for name, p in files.items()}
    author_sha=args.author_receipt_sha256
    need(sha(receipts_raw['author']) == author_sha, 'Exact actual V6 author SHA required')
    need(sha(receipts_raw['sample']) == args.sample_receipt_sha256, 'Actual source sample SHA differs')
    author, sample = (json.loads(receipts_raw[n]) for n in ('author', 'sample'))
    need(author['passed'] is True and author['source_saved'] is True
         and author['schema'] == 'bomberman-source55-lower-visible-reach-study-v6', 'Actual saved55 pass required')
    need(sample['passed'] is True and sample['schema'] == 'bomberman-saved55-lower-source-only-preview-pose-samples-v2'
         and sample['author_receipt_sha256'] == author_sha, 'Matching actual saved55 source samples required')
    for receipt in (author, sample):
        need(not receipt['final_protection']['errors']
             and all(receipt['final_protection']['checks'].values()), 'Incomplete prior input protection')
    need(author['helpers'][AUTHOR_HELPER_PATH]==AUTHOR_HELPER_SHA
         and sha(path(ROOT/AUTHOR_HELPER_PATH).read_bytes())==AUTHOR_HELPER_SHA,
         'Exact lower-source V6 author helper required')
    packet=json.loads(receipts_raw['packet']); source_film=json.loads(receipts_raw['source_preview'])
    need(sha(receipts_raw['packet'])=='2620067484e406b561d4cbcf47ede4c6051ce703aedf71221222e932e93cd434'
         and packet['passed']is True and packet['schema']=='bomberman-private-lower-saved55-capture25-paired-packets-v5'
         and packet['author_receipt_sha256']==author_sha
         and packet['helpers']['scripts/bomberman/export_grab_lower_packets_v5.py']=='e5e97140c8142df671369a0629b2fc57e558b8b44a9e65340281f2ff9ea68b66',
         'Exact actual passed P5 paired subject required')
    need(sha(receipts_raw['source_preview'])=='5609b009dde5b058998fc2b4b5f47ad3445f77b8aa5879b439fd27acf132344a'
         and source_film['passed']is True and source_film['sample_receipt_sha256']==sha(receipts_raw['sample']),
         'Exact reviewed source camera/sample subject required')
    for receipt in(packet,source_film):
        need(not receipt['final_protection']['errors']and all(receipt['final_protection']['checks'].values()),
             'Incomplete paired/source preview protection')
    before = V2.snapshot(source, 276)
    need({n: sha(raw) for n, raw in before.items()} == author['source276_RAW']
         == sample['source276_RAW'] == packet['source276_RAW'], 'Private source276 differs')
    scene = path(author['candidate'])
    candidate_sha=author['candidate_sha256']
    need(scene.is_relative_to(study) and sha(scene.read_bytes()) == candidate_sha
         == sample['candidate_sha256'] == packet['candidate_sha256'], 'Actual saved55 scene differs')
    scene_sha = sha(scene.read_bytes())
    decode_before = inventory(decoded)
    helpers = {name: sha(path(ROOT / name).read_bytes()) for name in HELPERS}
    for name, digest in sample['helpers'].items():
        need(sha(path(ROOT / name).read_bytes()) == digest, 'Sample helper closure differs: ' + name)
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-lower-paired-packets-cpu-presentation-review-v1', passed=False,
        installed=False, visual_review_accepted=False, native_actor_or_GPU_or_gameplay_accepted=False,
        author_receipt_sha256=author_sha, packet_receipt_sha256=sha(receipts_raw['packet']),
        source_camera_receipt_sha256=sha(receipts_raw['source_preview']),native_actor_qualification=False,
        sample_receipt_sha256=sha(receipts_raw['sample']), candidate_sha256=candidate_sha,
        helpers=helpers, generic_decode_inputs=decode_before, source276_RAW=author['source276_RAW'],
        model_space_scale=1, native_tick_rate=60, GIF_review_fps=30,
        actual_native_Size_or_RootScale_not_applied=True,
        source_domain='Reference actual saved55 source matrices on preserved native presentation geometry/materials',
        rendered_domain='Actual P5 paired bytes decodedflags0x10000001, same geometry/source camera',
        appearance='Costume0 face0 default parts; no inherited visual events or opponent',
        limits=['Software orthographic review, not original Blender-material film or native GPU.',
                'Actual lower-source55 author passed; high-glove V5 and its failed linear packets remain held historical subjects.',
                'No source-fit export, fighter Size/world placement, native common-root extraction, physics or contact acceptance.',
                'Historical parent controls are retained source/old packets, not new acting acceptance.'],
        clips={}, raw_integer_frames=0, contact_quarter_frames=0)
    packet_bytes={}
    try:
        fighter = load_folder(source)
        need(FT.joint_order(fighter, FLAGS) == list(range(4, 29)), 'Actual capture25 traversal required')
        model = R.AnimatedModel(source, decoded, fighter, 0)
        sprites = R.AttachedSprites(source, fighter)
        src = {(r['slot'], r['tick']): (np.array(r['world']), np.array(r['cumulative_x_scale']))
               for r in sample['rows']}
        old_src = {(r['slot'], r['tick']): (np.array(r['world']), np.array(r['cumulative_x_scale']))
                   for r in sample['old_controls']}
        need(len(src) == 54 and len(old_src) == 6, 'Exact54 candidate/six historical pose samples required')
        source_poses=src
        packed_rows={}
        packet_bytes={}
        for slot,(_parent,duration)in SLOTS.items():
            raw=path(packets/'animations'/(slot+'.bin')).read_bytes();packet_bytes[slot]=raw
            need(sha(raw)==packet['animations'][slot]['sha256'],'Actual P5 packet bytes differ')
            values,_proof=quarter_values(fighter,raw,FLAGS,duration)
            poses=R.poses(fighter,dict(frames=duration*4+1,values=values))
            for key in source_poses:
                if key[0]==slot:packed_rows[key]=poses[round(key[1]*4)]
        src=packed_rows
        need(len(src)==54,'Complete source-aligned packed pose domain required')
        def geometry(pose, yaw):
            return model.geometry(pose, 0, {}) + sprites.geometry(pose, yaw)

        bounds={view:tuple(np.array(v)for v in source_film['fixed_view_bounds'][view])for view in VIEWS}
        report['fixed_view_bounds']=source_film['fixed_view_bounds']
        report['shared_model_units_span']=source_film['shared_model_units_span']
        report['source_camera_reused_without_reframing']=True
        for view,yaw in VIEWS.items():
            low,high=bounds[view]
            for pose in src.values():
                a,b=R.PV.bounds_of(geometry(pose,yaw),yaw,0.)
                need(np.all(a[:2]>=low[:2])and np.all(b[:2]<=high[:2]),'New pose escapes fixed reviewed source camera')

        def draw(pose, yaw, view, title):
            image = R.PV.render(geometry(pose, yaw), yaw, SIZE, bounds[view])
            need(image.height == SIZE and abs(image.width - SIZE) <= 1, 'Unexpected fixed viewport size')
            plate = Image.new('RGB', (SIZE, SIZE + 30), (20, 20, 20))
            plate.paste(image, ((SIZE - image.width) // 2, 30))
            ImageDraw.Draw(plate).text((3, 3), title, fill='white')
            ImageDraw.Draw(plate).text((3, 16), 'CPU model x1; Size/GPU unproved', fill=(180, 200, 200))
            return plate

        for slot, (_parent, duration) in SLOTS.items():
            report['clips'][slot] = {}
            for domain in ('decoded-packet',):
                for view, yaw in VIEWS.items():
                    directory = out / 'frames' / slot / domain / view
                    directory.mkdir(parents=True, exist_ok=False)
                    frames = []
                    for tick in range(duration + 1):
                        pose = src[slot, tick]
                        image = draw(pose, yaw, view, f'{"Grab" if duration==28 else "Pull"} t{tick} {view} packed')
                        image.save(directory / f'{tick:04d}.png')
                        frames.append(image)
                    name = f'{slot}-{domain}-{view}'
                    gif = out / (name + '.gif')
                    durations = [(round((i + 1) * 100 / 30) - round(i * 100 / 30)) * 10 for i in range(len(frames))]
                    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=durations,
                                   loop=0, optimize=False, disposal=2)
                    with Image.open(gif) as saved:
                        need(saved.n_frames == len(frames), 'GIF omitted a declared integer frame')
                    R.board(frames, columns=8, width=160).save(out / (name + '-allframes.png'))
                    report['clips'][slot][domain + '/' + view] = dict(frames=len(frames), gif=gif.name, sha256=sha(gif.read_bytes()))
                    report['raw_integer_frames'] += len(frames)

        for view, yaw in VIEWS.items():
            selected = []
            for slot, ticks in (('GRAB_LOWER_REACH_STUDY_V1', [0, 4, 6, 7, 8, 9, 10, 11, 12, 20, 28]),
                                ('GRAB_PULL_LOWER_REACH_STUDY_V1', [0, 1, 3, 6, 9, 12])):
                for tick in ticks:
                    for label, pose in (('source', source_poses[slot,tick]),('packed', src[slot, tick])):
                        selected.append(draw(pose, yaw, view, f'{"Grab" if slot=="GRAB_LOWER_REACH_STUDY_V1" else "Pull"} t{tick} {view} {label}'))
            R.board(selected, columns=4, width=160).save(out / f'contact-and-settle-{view}.png')
            quarters = []
            for tick in sample['contact_quarter_ticks']:
                slot = 'GRAB_LOWER_REACH_STUDY_V1'
                for label, pose in (('packed', src[slot, tick]),):
                    image = draw(pose, yaw, view, f'Grab t{tick} {view} packed')
                    quarters.append(image)
                    image.save(out / f'contact-quarter-{view}-{label}-{tick}.png')
                    report['contact_quarter_frames'] += 1
            R.board(quarters, columns=6, width=160).save(out / f'contact-quarters-{view}.png')
            controls = []
            for (parent, tick), old in old_src.items():
                slot = next(s for s, (p, _d) in SLOTS.items() if p == parent)
                for label, pose in (('OLD source control', old), ('NEW packed', src[slot, tick])):
                    controls.append(draw(pose, yaw, view, f'{"Grab" if parent=="GRAB_NATIVE_V1" else "Pull"} t{tick} {view} {"OLD" if label.startswith("OLD") else "NEW"}'))
            R.board(controls, columns=2, width=160).save(out / f'historical-parent-controls-{view}.png')
        need(report['raw_integer_frames'] == 84 and report['contact_quarter_frames'] == 24,
             'Declared full rendering domain changed')
        report['passed'] = True
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary, checks, errors = sys.exc_info()[1], {}, []
        for name, fn in (
            ('private276_RAW_exact', lambda: V2.snapshot(source, 276) == before),
            ('saved55_scene_RAW_exact', lambda: sha(scene.read_bytes()) == scene_sha),
            ('input_receipts_RAW_exact', lambda: receipts_raw == {n: p.read_bytes() for n, p in files.items()}),
            ('generic_decode_RAW_exact', lambda: inventory(decoded) == decode_before),
            ('packet_BIN_RAW_exact',lambda:all(path(packets/'animations'/(slot+'.bin')).read_bytes()==raw
                                             for slot,raw in packet_bytes.items())),
            ('helpers_RAW_exact', lambda: helpers == {n: sha(path(ROOT / n).read_bytes()) for n in HELPERS})):
            try:
                checks[name] = fn()
            except Exception as error:
                errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed'] = False
        report['media_files'] = inventory(out)
        with (out / 'packed-preview.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
        if primary is None and not report['passed']:
            raise ValueError('Preview input protection failed')
    print(json.dumps(dict(passed=True, integer_RAW=84, complete_movies=4, contact_quarter_RAW=24)))


if __name__ == '__main__':
    main()
