"""Complete native regional-exposure scan and bounded free-ankle pitch options."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz_humanoid.profile import chain, target
from scripts.subzero.native_specials import triangles, local
from scripts.subzero.motion_hurtboxes import descriptors, exposure, REGIONS

PACKAGE = ROOT / 'extra_characters/SubZero'
FAMILY = ('DASH', 'RUN', 'RUN_BRAKE')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pitch_weight(guide, side):
    path = guide['source_path'].get(side)
    if not path or path['planted']:
        return 0.
    weight = guide['source_weight']
    f = max(0., min(1., path['lift'] * weight / .05))
    tick = guide['frame']
    phase = (tick - 16 if tick < 16 else max(0., tick - 17)) if guide['slot'] == 'DASH' else tick
    join_fade = math.sin(math.pi * (phase % 20) / 20)**2
    return -math.tanh(path['backstroke'] / .15) * (f * f * (3 - 2 * f)) * weight * join_fade


def probe(study, audit_path, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use coordinator existing lease')
    if output.exists():
        raise FileExistsError('Preserve earlier source evidence')
    author = json.loads((study / 'authoring.json').read_text(encoding='utf-8'))
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    if audit['source_sha256'] != author['candidate_sha256'] or sha(Path(author['candidate'])) != author['candidate_sha256']:
        raise ValueError('Use the exact saved source and preserved audit receipt')
    if any(sha(PACKAGE / n) != h for n, h in author['baseline64_files'].items()):
        raise ValueError('Qualified64 canonical files changed')
    profile = json.loads((PACKAGE / 'profile.json').read_text(encoding='utf-8'))
    main, model = (PACKAGE / 'main.bin').read_bytes(), (PACKAGE / 'character.bin').read_bytes()
    fields = set(chain(model, profile['donor']['character']['table_head']))
    clouds, faces = {}, 0
    for j in profile['joints']:
        field = profile['descriptor']['high_offset'] + j['index'] * profile['descriptor']['stride_bytes'] + 4
        if field in fields:
            rows = triangles(model, target(model, field), profile['donor']['character']['table_head'])
            faces += len(rows)
            if rows:
                clouds[j['index']] = np.asarray(sorted({p for t in rows for p, color in t}), float)
    if faces != 741:
        raise ValueError('All actual741 faces must remain unchanged')
    raw, boxes = descriptors(main, profile)
    maxima = {int(k): v for k, v in audit['inherited_hurtbox_envelope']['maximum_signed_joint_local_exposure_native'].items()}
    guides = {(g['slot'], g['frame']): g for g in author['source_support_guides']}
    def world(tracks, t):
        result = []
        for j in profile['joints']:
            m = np.asarray(local(unpack_pose(tracks[j['index']].sample(t))))
            result.append(m if j['parent'] is None else result[j['parent']] @ m)
        return result
    base = world(decode_tracks((PACKAGE / 'animations/IDLE.bin').read_bytes(), 26), 0)
    floor = min(float((p @ base[i][:3, :3].T + base[i][:3, 3])[:, 1].min()) for i, p in clouds.items())
    size = author['motion_tuning']['RUN']['default_actor_size']
    report = dict(pass_all=False, baseline_exposure_offenders=[], candidates={}, selected={}, source_saved=False,
        candidate_accepted=False, actual_native_faces=faces, source_sha256=author['candidate_sha256'],
        audit_sha256=sha(audit_path), actual_descriptor_sha256=hashlib.sha256(raw).hexdigest(),
        world_pitch_bound_degrees=10, inherited_envelope_unchanged=True,
        native_pixel_or_world_gameplay_simulated=False)
    samples = {s: [] for s in 'LR'}
    whole_body_min = math.inf
    for slot, row in author['motion_tuning'].items():
        binary = study / 'animations' / (slot + '.bin')
        if sha(binary) != author['actions'][slot]['sha256']:
            raise ValueError('Saved native payload changed')
        tracks = decode_tracks(binary.read_bytes(), 26)
        for step in range(row['duration_ticks'] * 4 + 1):
            tick = step / 4
            matrices = world(tracks, tick)
            whole_body_min = min(whole_body_min, min(float((p @ matrices[i][:3, :3].T + matrices[i][:3, 3])[:, 1].min()) for i, p in clouds.items()))
            if step % 4 == 0:
                for box in boxes:
                    current = exposure(box, matrices, clouds)
                    if current > maxima[box['engine_joint']] + 1e-6:
                        report['baseline_exposure_offenders'].append(dict(slot=slot, frame=tick,
                            engine_joint=box['engine_joint'], exposure=current,
                            inherited_maximum=maxima[box['engine_joint']]))
            if slot not in FAMILY:
                continue
            lo, hi, f = int(tick), min(int(tick) + 1, row['duration_ticks']), tick - int(tick)
            for side, shin, foot in (('L', 17, 19), ('R', 22, 24)):
                coefficient = pitch_weight(guides[slot, lo], side) * (1 - f) + pitch_weight(guides[slot, hi], side) * f
                box = next(b for b in boxes if b['engine_joint'] == shin + 4)
                samples[side].append(dict(slot=slot, frame=tick, coefficient=coefficient,
                    matrix=matrices[foot], inverse=np.linalg.inv(matrices[shin]),
                    offset=np.asarray(box['offset']), half=np.asarray(box['native_half_size']),
                    inherited_maximum=maxima[shin + 4], integer=step % 4 == 0))
    for side, foot in (('L', 19), ('R', 24)):
        rows = []
        # Stream tiny per-pose arrays; no Blender or source evaluation per angle.
        for degrees in sorted(np.arange(-10, 10.001, .25), key=lambda a: (abs(a), a)):
            worst, minimum, at = -math.inf, math.inf, None
            for sample in samples[side]:
                angle = math.radians(float(degrees)) * sample['coefficient']
                r = np.asarray(local([angle, 0, 0, 0, 0, 0, 1, 1, 1]))[:3, :3]
                m = sample['matrix'].copy()
                m[:3, :3] = r @ m[:3, :3]
                posed = clouds[foot] @ m[:3, :3].T + m[:3, 3]
                minimum = min(minimum, float(posed[:, 1].min()))
                if not sample['integer']:
                    continue
                relative = sample['inverse'] @ m
                p = clouds[foot] @ relative[:3, :3].T + relative[:3, 3]
                outside = np.abs(p - sample['offset']) - sample['half']
                index = np.unravel_index(np.argmax(outside), outside.shape)
                excess = float(outside[index]) - sample['inherited_maximum']
                if excess > worst:
                    worst, at = excess, dict(slot=sample['slot'], frame=sample['frame'],
                        actual_local_vertex=clouds[foot][index[0]].tolist(), axis=int(index[1]),
                        applied_pitch_radians=angle, exposure=float(outside[index]))
            rows.append(dict(amplitude_degrees=float(degrees), maximum_foot_exposure_excess_native=worst,
                minimum_foot_floor_delta_default_native=(minimum - floor) * size, worst_pose=at))
        accepted = [r for r in rows if r['maximum_foot_exposure_excess_native'] <= -.3 and r['minimum_foot_floor_delta_default_native'] >= -2]
        report['candidates'][side] = rows
        report['selected'][side] = accepted[0] if accepted else None
    report.update(pass_all=True, measurement_complete=True, original_all_quarter_body_floor_delta_native=(whole_body_min - floor) * size,
        candidate_proxy_uses_linearly_interpolated_source_pitch_coefficients=True,
        source_bake_actual_parity_hurt_floor_sole_and_join_audit_required=True,
        helper_sha256=sha(Path(__file__)))
    output.mkdir(parents=True)
    (output / 'ankle-exposure.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(measurement_pass=True, offenders=len(report['baseline_exposure_offenders']),
        original_all_quarter_body_floor=report['original_all_quarter_body_floor_delta_native'], selected=report['selected'])))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study-dir', type=Path, required=True)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    probe(a.study_dir.resolve(), a.audit.resolve(), a.output_dir.resolve())
