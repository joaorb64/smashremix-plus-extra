"""Render actual packed Idle/salute resources with one fixed camera per view."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.achilles import ground_reach_data_v4 as D
from scripts.achilles import ground_word_export_contract_v3 as C
IDENTITY=D.MOTIONS
from scripts.achilles.native_audit import display_triangles, worlds, transform
from scripts.achilles.preview_native_recovery import render

PACKAGE = ROOT / 'extra_characters/Achilles'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--derived-dir', type=Path, required=True);parser.add_argument('--derived-sha256',required=True)
    parser.add_argument('--audit',type=Path,required=True);parser.add_argument('--audit-sha256',required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--size', type=int, default=384)
    args = parser.parse_args()
    study, output = args.derived_dir.resolve(), args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve prior packed previews')
    author,derived,audit=C.require_audit(study,args.derived_sha256,args.audit,args.audit_sha256)
    profile = json.loads((PACKAGE / 'profile.json').read_text())
    fighter = MF.load(PACKAGE / 'main.bin', PACKAGE / 'character.bin',
                      main_int_head=profile['donor']['main']['table_head'],
                      main_ext_head=profile['donor']['main']['resource_head'],
                      char_int_head=profile['donor']['character']['table_head'])
    detail = fighter.details['hi']
    geo, _ = MF.decode_model(fighter, detail['joints'], detail['mobjs'],
                            [(j.index, j.dl) for j in detail['joints']])
    expected, actual = Counter(), Counter()
    for joint in detail['joints']:
        if joint.dl is not None and fighter.char[joint.dl] != 0xDF:
            expected.update((joint.index, tuple((tuple(p), tuple(c)) for p, c in tri))
                            for tri in display_triangles(fighter.char, joint.dl,
                                                        profile['donor']['character']['table_head']))
    for tri in geo.tris:
        actual[(tri.joint, tuple((tuple(c[1]), tuple(c[4])) for c in tri.corners))] += 1
    if expected != actual or len(geo.tris) != 2383:
        raise ValueError('Actual packed2383 faces and ownership differ from strict reader')
    materials, textures = {}, {}
    for key, desc in geo.materials.items():
        if not desc['tex_on']:
            materials[key] = None
            continue
        width, height = MF.texture_dimensions(desc['size'], desc['wrap'])
        fmt, siz = desc['tile']
        if (fmt, siz, width, height) != (0, 2, 32, 32):
            raise ValueError('Actual original native diffuse format changed')
        offset = desc['img']
        materials[key] = MF.decode_texture(fighter.char, offset, fmt, siz, width, height, desc['pal'])
        textures[offset] = hashlib.sha256(fighter.char[offset:offset + width * height * 2]).hexdigest()
    if len(textures) != 16:
        raise ValueError('All16 acquired-source diffuse tiles are required')
    size = struct.unpack_from('>f', (PACKAGE / 'main.bin').read_bytes(),
                              profile['engine']['attribute_offset'])[0]
    binaries = {slot: (study / 'animations' / (slot + '.bin')).read_bytes() for slot in IDENTITY}
    for slot, data in binaries.items():
        if hashlib.sha256(data).hexdigest() != derived['active50'][slot]['sha256']:
            raise ValueError('Saved native resource changed: ' + slot)

    def frame_rows(slot, tick):
        matrices = worlds(profile, binaries[slot], tick)
        return [([tuple(size * v for v in transform(matrices[src], p))
                  for src, p, n, st, rgba in tri.corners],
                 [c[4] for c in tri.corners],
                 [(c[3][0] - tri.tile_ul[0], c[3][1] - tri.tile_ul[1]) for c in tri.corners],
                 materials[tri.material]) for tri in geo.tris]

    # All source resource labels define one common frame, including spear tips.
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    for slot, row in IDENTITY.items():
        for tick in range(row['duration'] + 1):
            cloud = np.array([p for points, *_ in frame_rows(slot, tick) for p in points])
            low, high = np.minimum(low, cloud.min(0)), np.maximum(high, cloud.max(0))
    output.mkdir(parents=True)
    records, movies = [], []
    for slot, row in IDENTITY.items():
        for view, axes in (('front', (0, 1, 2)), ('side', (2, 1, 0))):
            folder = output / (slot.lower() + '-' + view)
            folder.mkdir()
            frames = []
            for tick in range(row['duration'] + 1):
                path = folder / ('frame-' + str(tick).zfill(3) + '.png')
                rendered = render(frame_rows(slot, tick), path, axes,
                                  'Achilles ' + slot + ' ' + str(tick) + ' / ' + view,
                                  size=args.size, bounds=(low, high))
                records.append(dict(slot=slot, tick=tick, view=view, **rendered))
                with Image.open(path) as image:
                    frames.append(image.convert('RGB'))
            # Loop EOF duplicates0 and is untimed. A finite EOF gets one normal
            # sample, with no artificial450ms endpoint pause from older tooling.
            timed = frames[:-1] if row['loop'] else frames
            boundaries = [round(t * 100 / 60) * 10 for t in range(len(timed) + 1)]
            durations = [b - a for a, b in zip(boundaries, boundaries[1:])]
            palette_sheet = Image.new('RGB', (args.size * 6, args.size))
            for i in range(6):
                palette_sheet.paste(timed[round(i * (len(timed) - 1) / 5)], (args.size * i, 0))
            palette = palette_sheet.quantize(colors=224)
            indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in timed]
            movie = output / ('achilles-' + slot.lower() + '-native-' + view + '.gif')
            indexed[0].save(movie, save_all=True, append_images=indexed[1:], duration=durations,
                            loop=0, disposal=2, optimize=False)
            with Image.open(movie) as decoded:
                actual_duration = 0
                for index in range(decoded.n_frames):
                    decoded.seek(index)
                    actual_duration += decoded.info['duration']
                if actual_duration != sum(durations):
                    raise ValueError('Actual encoded GIF timing differs')
            sheet = Image.new('RGB', (args.size * 6, args.size))
            for i in range(6):
                sheet.paste(frames[round(i * (len(frames) - 1) / 5)], (args.size * i, 0))
            sheet.save(movie.with_suffix('.sheet.png'))
            movies.append(dict(slot=slot, view=view, gif=str(movie), sha256=sha(movie),
                               source_resource_poses=len(frames), timed_samples=len(timed),
                               actual_duration_ms=actual_duration, extra_terminal_hold_ms=0))
    if any(sha(PACKAGE / name) != value for name, value in author['complete_package_RAW_before'].items()):
        raise ValueError('Read-only packed preview changed canonical package')
    D.need(len(records)==2*D.EXPECTED_INTEGER_LABELS,'All670 complete packed integer frames required')
    report = dict(schema='achilles-ground-word-packed-movie-v1',pass_all=True, candidate_sha256=author['candidate_sha256'],
                  actual_author_sha256=C.P.AUTHOR,actual_audit_sha256=args.audit_sha256,actual_derived_export_sha256=args.derived_sha256,helper_sha256=sha(__file__),
                  actual_source_native_faces=2383, original_native_texture_sha256=textures,
                  fixed_native_camera_bounds=[low.tolist(), high.tolist()], records=records, movies=movies,
                  body_visual_review_pending=True, native_GPU_and_gameplay_acceptance=False)
    (output / 'packed-preview.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, poses=len(records), movies=len(movies), native_faces=2383)))


if __name__ == '__main__':
    main()
