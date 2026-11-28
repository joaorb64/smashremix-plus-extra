"""Fixed-camera movies of the actual four packed weapon studies.

Prop selection is the proposed finite source convention, not proof that a
compiled display callback, reflector, opponent contact or gameplay works.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import chain, target
from scripts.cu_chulainn.hurley_data import STUDY, HURLEY_SHOW, HURLEY_HIDE
from scripts.cu_chulainn.native_audit import display_triangles, worlds, transform
from scripts.cu_chulainn.preview_native_visuals import projection


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator sole outer heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--view', choices=('front', 'side'), required=True)
    parser.add_argument('--sequence', choices=('all', 'contacts'), default='all')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    study, output = args.study_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every actual packed preview attempt')
    output.mkdir(parents=True)
    report = dict(pass_all=False, records=[], live_gameplay_verified=False,
                  compiled_prop_or_reflector_verified=False)

    def save():
        (output / 'preview.json').write_text(json.dumps(report, indent=2) + '\n',
                                           encoding='utf-8', newline='\n')

    try:
        author = read(study / 'authoring.json')
        audit = read(args.audit)
        package = ROOT / 'extra_characters/CuChulainn'
        if (not author['pass_all'] or not audit['pass_all']
                or sha(author['candidate']) != author['candidate_sha256']
                or audit['source_sha256'] != author['candidate_sha256']
                or audit['authoring_sha256'] != sha(study / 'authoring.json')
                or (audit['quarter_rows'], audit['hurt_rows_count'], audit['join_rows']) != (524, 5764, 8)
                or audit['maximum_actual_source_native'] > 2
                or audit['maximum_motion_codec'] > 2):
            raise ValueError('Exact strict524/two unchanged geometry bounds required')
        protected = author['baseline35_RAW']
        if len(protected) != 35 or any(sha(package / name) != value for name, value in protected.items()):
            raise ValueError('All35 canonical inputs must remain exact')
        model_path = study / 'character-with-hurley.bin'
        if sha(model_path) != author['native_prop_model']['sha256']:
            raise ValueError('Actual appended native prop model differs')
        model = model_path.read_bytes()
        profile = read(package / 'profile.json')
        main = (package / 'main.bin').read_bytes()
        scale = struct.unpack_from('>f', main, profile['engine']['attribute_offset'])[0]
        if scale != audit['default_Size_applied_once']:
            raise ValueError('Packed actor Size must match actual native attributes/audit')
        head = profile['donor']['character']['table_head']
        fields = set(chain(model, head))
        ordinary = {}
        for joint in profile['joints']:
            field = profile['descriptor']['high_offset'] + joint['index'] * profile['descriptor']['stride_bytes'] + 4
            if field in fields:
                offset = target(model, field)
            elif struct.unpack_from('>I', model, field)[0] == 0:
                continue
            else:
                raise ValueError('Actual native display field lacks relocation')
            if model[offset] != 0xdf:
                ordinary[joint['index']] = display_triangles(model, offset, head=head)
        hand = [j['index'] for j in profile['joints'] if j['name'] == 'hand.R']
        if len(hand) != 1:
            raise ValueError('Expected own unique right-hand joint')
        hurley = dict(ordinary)
        hurley[hand[0]] = display_triangles(model, author['native_prop_model']['hand_hurley_display'], head=head)
        if sum(map(len, ordinary.values())) != 4174:
            raise ValueError('All actual4174 default actor/spear/shield faces required')
        animation_paths = {slot: study / 'animations' / (slot + '.bin') for slot in STUDY}
        animation_hashes = {slot: sha(path) for slot, path in animation_paths.items()}
        if animation_hashes != audit['all_native_animation_SHA256']:
            raise ValueError('Exact four native clips from strict524 audit required')
        posed_frames = []
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        for slot, row in STUDY.items():
            animation = animation_paths[slot].read_bytes()
            for tick in range(row['duration'] + 1):
                selected = hurley if slot.startswith('HURLEY') and HURLEY_SHOW <= tick < HURLEY_HIDE else ordinary
                matrices = worlds(profile, animation, tick)
                triangles = [[(tuple(scale * v for v in transform(matrices[index], p)), c) for p, c in tri]
                             for index, faces in selected.items() for tri in faces]
                cloud = np.array([p for tri in triangles for p, c in tri])
                low, high = np.minimum(low, cloud.min(axis=0)), np.maximum(high, cloud.max(axis=0))
                posed_frames.append((slot, tick, triangles, selected is hurley))
        span = high - low
        bounds = (low - span * .08, high + span * .08)
        axes = (0, 1, 2) if args.view == 'front' else (2, 1, 0)
        selected_frames = posed_frames if args.sequence == 'all' else [r for r in posed_frames if r[1] in (
            [0, 5, 9, 12, 14, 24, 30] if r[0].startswith('HURLEY') else [0, 7, 12, 18, 28, 36, 40])]
        for slot, tick, triangles, visible in selected_frames:
            path = output / f'{slot.lower()}-{tick:04d}.png'
            image = projection(triangles, path, axes, f'Cu packed {slot} / {tick} / {args.view}',
                               bounds=bounds, size=(384, 384))
            report['records'].append(dict(slot=slot, tick=tick, duration_ticks=STUDY[slot]['duration'],
                                           image=path.name, image_sha256=image['sha256'],
                                           actual_triangles=image['triangle_count'], hurley_visible=visible))
            save()
        expected = 134 if args.sequence == 'all' else 28
        if len(posed_frames) != 134 or len(selected_frames) != expected or any(sha(package / n) != h for n, h in protected.items()) or any(
                sha(animation_paths[s]) != h for s, h in animation_hashes.items()):
            raise ValueError('Full134 poses and read-only canonical/native clip identities required')
        report.update(pass_all=True, source_sha256=author['candidate_sha256'],
                      authoring_sha256=sha(study / 'authoring.json'), audit_sha256=sha(args.audit),
                      model_sha256=sha(model_path), animation_sha256=animation_hashes,
                      profile_sha256=sha(package / 'profile.json'), helper_sha256=sha(__file__),
                      projection_helper_sha256=sha(ROOT / 'scripts/cu_chulainn/preview_native_visuals.py'),
                      default_actor_scale=scale, source_fps=60, view=args.view,
                      fixed_bounds=[v.tolist() for v in bounds], frame_count=expected, sequence=args.sequence,
                      geometry='Actual relocated vertex-cache displays, native RGB and independently decoded FK',
                      prop_convention='Hurley visible [3,27) in three forward studies; spear retained throughout upward tilt',
                      boundaries=['Actor-local movie; no physics, opponents, input, VI, or live gameplay',
                                  'Prop convention has not yet been compiled into a native display callback'])
        save()
        print(json.dumps(dict(pass_all=True, frames=expected, view=args.view)))
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        (output / 'exception.txt').write_text(report['exception'], encoding='utf-8')
        raise


if __name__ == '__main__':
    main()
