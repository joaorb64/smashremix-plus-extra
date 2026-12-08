"""Actual aligned278 carrier plus saved54 tuck: derived CPU / host CF only.

No source plates are repeated. Both actual baseline and source counterfactual
use one fixed union camera per WORLD view. The 88-triangle surface test is
camera independent and does not qualify a future packet or native pose.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import render_captured_torso_tuck_v2 as V
from scripts.bomberman import analyze_capture_helmet_surfaces_v1 as S
from scripts.bomberman import capture_alignment_compiled_subject_v1 as SUBJECT

NATIVE_SHA = '28cf64ec0d6bb7269f489206504a57ea683415a48d8dab9562e6caf715f29942'
ROM_SHA = '0b613847e0c7a46e530323c7ede6cfe3361556372c1f6b87a0d539f1ccc8fa60'
SYMBOLS_SHA = '298a4ed0075698fa5a1300b3660000ae0077ebfa0d2f215d7f20a589c4a3f036'
BUILD_SHA = '7cc569ae2566abff24a3ffa4e3666a01994dc74020b11d800bb15560996715d7'
SAMPLES_SHA = '0911746040461b226b49aa90cc2b577d076a303b8720af8fcbe3abb719125c36'
RENDERER_SHA = '12a7e10f8211b17f737387c4861448bf55920fde5ece5c94f011b4b9b7333a4d'
SURFACE_SHA = 'dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5'
TICKS = (0, 5, 6, 7, 17, 18, 20)
CLOCKS = {6: 1, 7: 2, 17: 3, 18: 3, 20: 3}
HELPERS = ('scripts/bomberman/render_aligned_capture_tuck_v1.py',
    'scripts/bomberman/render_captured_torso_tuck_v2.py',
    'scripts/bomberman/analyze_capture_helmet_surfaces_v1.py',
    'scripts/bomberman/capture_alignment_compiled_subject_v1.py',
    *V.HELPERS)

sha, need, path, hashes = V.sha, V.need, V.path, V.hashes


def carrier_differences(old, new):
    """Compare indexed local words without assuming equal allocation addresses."""
    differences = []
    need([r['tick'] for r in old] == list(TICKS) == [r['tick'] for r in new],
         'Exactly seven coherent native carrier snapshots required')
    for a, b in zip(old, new):
        for role in ('owner', 'target'):
            x, y = a['actors'][role], b['actors'][role]
            for field in ('kind', 'playernum', 'status', 'motion', 'clock_word', 'model_file_id'):
                need(x[field] == y[field], 'Native actor field changed: '+field)
            for game, (p, q) in enumerate(zip(x['joint_slots32'], y['joint_slots32'])):
                need(bool(p) == bool(q), 'Native joint presence changed')
                if not p:
                    continue
                for field in ('translate', 'rotate', 'scale'):
                    before, after = x['dobjs'][str(p)][field], y['dobjs'][str(q)][field]
                    if before != after:
                        differences.append(dict(tick=a['tick'], actor=role, game=game,
                            field=field, before_RAW=before, after_RAW=after))
    need([(d['tick'], d['actor'], d['game'], d['field']) for d in differences]
         == [(18, 'target', 0, 'rotate')], 'Unexpected native carrier delta')
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package', 'study', 'samples', 'capture', 'lower-study',
                 'lower-packets', 'native-control', 'baseline-control', 'native-preview', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, study, samples_dir, capture, lower, packets, native_path, old_path, media, out = tuple(
        path(getattr(args, n)) for n in ('source_package', 'study', 'samples', 'capture',
            'lower_study', 'lower_packets', 'native_control', 'baseline_control', 'native_preview')) + (path(args.output, True),)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own output required')
    for protected in (source, study, samples_dir, capture, lower, packets, native_path.parent, old_path.parent, media):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Output overlaps protected inputs')
    need(sha(Path(V.__file__).read_bytes()) == RENDERER_SHA
         and sha(Path(S.__file__).read_bytes()) == SURFACE_SHA, 'Frozen reviewed math differs')
    author_path, sample_path = study/'capture-body-study.json', samples_dir/'source-samples.json'
    preview_path = media/'paired-preview.json'
    watched = {p: p.read_bytes() for p in (author_path, sample_path, native_path, old_path,
        preview_path, capture/'build.json', capture/'compiled-readback.json')}
    need(sha(watched[author_path]) == V.AUTHOR_RECEIPT_SHA and sha(watched[sample_path]) == SAMPLES_SHA
         and sha(watched[native_path]) == NATIVE_SHA and sha(watched[old_path]) == V.NATIVE_SHA
         and sha(watched[preview_path]) == V.BASE_PREVIEW_SHA
         and sha(watched[capture/'build.json']) == BUILD_SHA, 'Exact completed source/native subjects required')
    author, samples, native, old, preview = (json.loads(watched[p]) for p in
        (author_path, sample_path, native_path, old_path, preview_path))
    need(author['passed'] is True and author['source_saved'] is True and author['source_Actions'] == 54
         and author['candidate_sha256'] == 'f04228f878d9d1af6ea6dd1605312e97d3f689e7d4a5ea1c20d77da645f7ca95'
         and all(author['final_protection']['checks'].values()) and not author['final_protection']['errors'],
         'Reviewed saved54 must remain protected')
    need(samples['passed'] is True and samples['author_sha256'] == V.AUTHOR_RECEIPT_SHA
         and samples['scene_sha256'] == author['candidate_sha256'] and samples['all13_quarters_finite'] is True
         and samples['all4_integer_readbacks_exact'] is True and samples['held_suffix_exact'] is True
         and samples['final_protection']['all_exact'] is True, 'Original source samples differ')
    need(native['schema'] == 'bomberman-private278-capture-alignment-native-control-v1'
         and native['passed'] is True and native['alignment_transaction']['passed'] is True
         and len(native['alignment_transaction']['one_extra_alignment']) == 1
         and native['alignment_transaction']['all_ensure_once'] is True
         and native['isolated_guard_controls']['passed'] is True, 'Completed native alignment controls required')
    subject = SUBJECT.read_subject(capture, predecessor_source=source, study=lower, packets=packets,
        expected_rom_sha256=ROM_SHA, expected_symbols_sha256=SYMBOLS_SHA)
    need(dict(subject.report) == native['subject'] and subject.report['build_sha256'] == BUILD_SHA,
         'Native receipt and actual typed278 subject differ')
    need(subject.report['new_captured_posture_bound'] is False, 'This check requires the unchanged native body packet')
    actor_path = native_path.parent/'actor.json'; watched[actor_path] = actor_path.read_bytes()
    need(sha(watched[actor_path]) == native['actor_sha256'] and json.loads(watched[actor_path])['passed'] is True,
         'Actual complete native actor receipt differs')
    scene = path(author['candidate']); watched[scene] = scene.read_bytes()
    need(scene.is_relative_to(study) and sha(watched[scene]) == author['candidate_sha256'], 'Saved54 scene differs')
    before = V.V2.snapshot(source, 275)
    need({n: sha(b) for n, b in before.items()} == author['source275_RAW'], 'Original275 differs')
    package, decoded = path(capture/'package'), path(media/'compiled-model-decode')
    m, c = preview['Main_file'], preview['model_file']
    need(preview['passed'] is True and preview['final_protection']['all_exact'] is True
         and sha((package/'main.bin').read_bytes()) == m['sha256'] == subject.report['Main_sha256']
         and sha((package/'character.bin').read_bytes()) == c['sha256'] == subject.report['model_sha256'],
         'Old/new actual processed geometry identity is required')
    f = V.R.MF.load(package/'main.bin', package/'character.bin', m['internal_head'], m['external_head'], c['internal_head'])
    model, sprites = V.R.AnimatedModel(package, decoded, f, 0), V.R.AttachedSprites(package, f)
    tree, _ = V.ADAPTER.adapted_tree(V.ADAPTER.BASE.read_bytes(), V.ADAPTER.PRIMARY.read_bytes())
    context = dict(np=np, struct=struct, R=V.R)
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef)
        and n.name in {'need', 'vector', 'graph_pose', 'marker'}], type_ignores=[]), str(V.ADAPTER.BASE), 'exec'), context)
    head = [p for p in model.primitives if p.draw_joint == 8 and p.variant is None]
    need(sum(len(p.triangles) for p in head) == 88 and all(set(p.owners) == {8} for p in head),
         'Exact88-triangle rigid head/face/stem domain required')
    def helmet(pose):
        world = pose[0]; triangles = []
        for p in head:
            pts = np.einsum('nij,nj->ni', world[p.owners], np.c_[p.points, np.ones(len(p.points))])[:, :3]
            triangles.extend(pts[p.triangles])
        return np.asarray(triangles)
    protected = {str(p): hashes(p) for p in (capture/'inputs', package, decoded)}
    helpers = {n: sha(path(ROOT/n).read_bytes()) for n in set(HELPERS)}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-source54-tuck-on-actual-aligned278-carrier-paired-surface-v1', passed=False,
        installed=False, visual_review_accepted=False, packet_or_native_posture_or_GPU_accepted=False,
        native_control_sha256=NATIVE_SHA, native_ROM_sha256=ROM_SHA, native_symbols_sha256=SYMBOLS_SHA,
        source54_author_sha256=V.AUTHOR_RECEIPT_SHA, source_samples_sha256=SAMPLES_SHA, helpers=helpers,
        source_plates_repeated=0, paired_views={}, source_tick_mapping=[], helmet_surface_rows=[],
        native_carrier_modified=False, inherited_flip18_simulated=False,
        limits=['Actual new native carrier is read unchanged; only victim source pose is a HOST COUNTERFACTUAL.',
            'Triangle distances cover88rigid head/face/stem triangles per actor, excluding camera-facing knob.',
            'No closed-volume penetration-depth, packet precision, native new posture, GPU or gameplay claim.',
            'The actual TopN scale is composed once; no extra Main/source size scale is applied.'])
    try:
        report['actual_old_new_carrier_differences'] = carrier_differences(old['paired_pose_snapshots'], native['paired_pose_snapshots'])
        pairs = []
        for row in native['paired_pose_snapshots']:
            actors = row['actors']; observed = {role: context['graph_pose'](a, f) for role, a in actors.items()}
            candidate, matched = observed['target'][0], None
            if actors['target']['status'] in (171, 172):
                target = actors['target']; errors = []
                for reference in samples['native_four_clock_reference']:
                    error = 0.
                    for game, name in [(2, 'XRotN'), *[(i+4, f'joint_{i:02d}') for i in range(24)]]:
                        n = target['dobjs'][str(target['joint_slots32'][game])]
                        local = np.eye(4); local[:3, :3] = V.R.MF.rot_zyx(*V.P.vector(n['rotate']))*V.P.vector(n['scale'])
                        local[:3, 3] = V.P.vector(n['translate'])
                        error = max(error, float(np.max(np.abs(local-np.asarray(reference['native_local'][name])))))
                    errors.append((error, reference['clock']))
                error, matched = min(errors)
                need(error <= 2e-5 and CLOCKS[row['tick']] == matched, 'Strict original native four-clock match failed')
                top = observed['target'][1][target['TopN']]
                candidate = V.source_pose(author['saved_source_samples'][matched]['source_local'], f, top, float(np.linalg.norm(top[:3, 0])))
                report['source_tick_mapping'].append(dict(tick=row['tick'], source_clock=matched, strict_native_reference_error=error))
                own, baseline, changed = helmet(observed['owner'][0]), helmet(observed['target'][0]), helmet(candidate)
                report['helmet_surface_rows'].append(dict(tick=row['tick'], source_clock=matched,
                    actual_native_baseline=S.surfaces(own, baseline), source54_HOST_COUNTERFACTUAL=S.surfaces(own, changed)))
            pairs.append((row, observed['owner'][0], observed['target'][0], candidate, matched))
        need([r['tick'] for r in report['helmet_surface_rows']] == list(CLOCKS), 'Complete five native capture samples required')
        report['all5_host_counterfactual_helmets_surface_clear'] = all(
            r['source54_HOST_COUNTERFACTUAL']['transverse_surface_crossing_pairs'] == 0
            and r['source54_HOST_COUNTERFACTUAL']['touching_or_intersecting_surface_pairs_at1e6'] == 0
            for r in report['helmet_surface_rows'])
        origin = np.asarray(preview['fixed_origin_world'])
        old_keys = {'world-yaw0': 'front', 'world-yaw90': 'side', 'world-yaw45': 'three-quarter'}
        for view, yaw in V.VIEWS.items():
            prepared = []
            for row, owner, baseline, candidate, clock in pairs:
                owner_geo = model.geometry(owner, 0, {})+sprites.geometry(owner, yaw)
                for role, pose in (('baseline', baseline), ('counterfactual', candidate)):
                    geo = owner_geo+model.geometry(pose, 0, {})+sprites.geometry(pose, yaw)
                    prepared.append((role, row, clock, V.P.shifted(geo, origin)))
            bounds_all = [V.R.PV.bounds_of(g, yaw, 0.) for _, _, _, g in prepared]
            bounds = V.R.square_bounds(np.min([b[0] for b in bounds_all], axis=0), np.max([b[1] for b in bounds_all], axis=0))
            images = {k: [] for k in ('baseline', 'counterfactual')}; names = {k: [] for k in images}
            for role, row, clock, geo in prepared:
                lo, hi = V.R.PV.bounds_of(geo, yaw, 0.)
                need(np.all(lo[:2] >= bounds[0][:2]) and np.all(hi[:2] <= bounds[1][:2]), 'Fixed union camera clips geometry')
                filename = f'{role}-t{row["tick"]:02d}-{view}.png'
                text = f'{"CF" if role == "counterfactual" else "BASE"} t{row["tick"]} cap{clock} {view}'
                image = V.title(V.R.PV.render(geo, yaw, V.SIZE, bounds), text, role == 'counterfactual', role == 'baseline')
                image.save(out/filename); images[role].append(image); names[role].append(filename)
            boards = {role: f'paired-{role}-all7-{view}.png' for role in images}
            for role, frames in images.items():
                V.R.board(frames, columns=4, width=320).save(out/boards[role])
            report['paired_views'][view] = dict(boards=boards, frames=names,
                one_fixed_union_camera_for_all14_poses=True, no_per_pose_zoom=True,
                old_baseline_camera_bounds=preview['fixed_camera_bounds'][old_keys[view]], bounds=[b.tolist() for b in bounds])
        report['passed'] = True
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        checks = {'original275_RAW_exact': V.V2.snapshot(source, 275) == before,
            **{n: hashes(Path(n)) == h for n, h in protected.items()},
            **{str(p): p.read_bytes() == b for p, b in watched.items()},
            'declared_helpers_exact': helpers == {n: sha(path(ROOT/n).read_bytes()) for n in helpers}}
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        with (out/'aligned-capture-preview.json').open('x', encoding='utf-8') as f_out:
            json.dump(report, f_out, indent=2, allow_nan=False); f_out.write('\n')
        need(all(checks.values()), 'Protected source/native inputs changed')
    print(json.dumps(dict(passed=report['passed'], paired_plates=42, boards=6,
        all5_host_counterfactual_helmets_surface_clear=report['all5_host_counterfactual_helmets_surface_clear'])))


if __name__ == '__main__':
    main()
