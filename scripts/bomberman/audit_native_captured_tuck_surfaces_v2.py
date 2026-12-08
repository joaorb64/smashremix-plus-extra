"""Direct88-head surfaces from actual281 native postGC local words.

No Action sampling, source counterfactual, cache update, render or CPU run.
Root executes after the matching genuine281 native control has completed.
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
from scripts.bomberman import captured_tuck_compiled_subject_v2 as SUBJECT
from scripts.bomberman import render_native_capture_pair_v3 as GRAPH
from scripts.bomberman import analyze_capture_helmet_surfaces_v1 as SURFACE
from scripts.bomberman import render_preview as R

SURFACE_SHA = 'dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5'
TICKS = (0, 5, 6, 7, 17, 18, 20)
CONTACT_TICKS = (6, 7, 17, 18, 20)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value, text):
    if not value:
        raise ValueError(text)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for n in ('capture', 'predecessor-source', 'study', 'packets', 'merged-study', 'cubic-study', 'native-control', 'output'):
        p.add_argument('--'+n, type=Path, required=True)
    for n in ('expected-rom-sha256', 'expected-symbols-sha256', 'native-control-sha256'):
        p.add_argument('--'+n, required=True)
    a = p.parse_args(); own = SUBJECT.OWN
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    out = own.chain(a.output, True)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own artifact output required')
    cap, control = own.chain(a.capture), own.chain(a.native_control)
    source = own.chain(a.predecessor_source)
    for protected in (cap, source, control.parent, own.chain(a.study), own.chain(a.packets),
                      own.chain(a.merged_study), own.chain(a.cubic_study)):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)), 'Output overlaps an input')
    raw = control.read_bytes(); need(len(raw) <= 128*1024*1024 and sha(raw) == a.native_control_sha256, 'Exact bounded native receipt required')
    native = json.loads(raw)
    need(native['schema'] == 'bomberman-private281-cubic-captured-tuck-native-control-v1'
        and native['passed'] is True and native['status'] == 'POSITIVE_NATIVE_R30_CAPTURE_HOLD_ABORT'
        and native['actual_captured_tuck_consumer']['passed'] is True,
        'Completed actual281 native control is required; partial/failing receipts are not accepted')
    subject = SUBJECT.read_subject(cap, predecessor_source=source, study=a.study, packets=a.packets,
        merged_study=a.merged_study, cubic_study=a.cubic_study,
        expected_rom_sha256=a.expected_rom_sha256, expected_symbols_sha256=a.expected_symbols_sha256)
    need(native['subject'] == dict(subject.report), 'Actual native and typed281 subjects differ')
    actor_path = control.parent/'actor.json'; actor_raw = actor_path.read_bytes()
    need(sha(actor_raw) == native['actor_sha256'] and json.loads(actor_raw)['passed'] is True, 'Complete matching actor receipt required')
    rows = native['paired_pose_snapshots']; need(tuple(r['tick'] for r in rows) == TICKS, 'Exactly seven coherent postGC snapshots required')
    helpers = {str(Path(m.__file__).absolute()): sha(Path(m.__file__).read_bytes()) for m in (SUBJECT, GRAPH, SURFACE, R)}
    helpers[str(Path(__file__).absolute())] = sha(Path(__file__).read_bytes())
    need(sha(Path(SURFACE.__file__).read_bytes()) == SURFACE_SHA, 'Frozen reviewed surface math changed')
    tree, corrections = GRAPH.adapted_tree(GRAPH.BASE.read_bytes(), GRAPH.PRIMARY.read_bytes())
    ns = dict(np=np, struct=struct, R=R)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {'need', 'vector', 'graph_pose'}]
    need(len(funcs) == 3, 'Exact frozen graph helpers required')
    exec(compile(ast.Module(body=funcs, type_ignores=[]), str(GRAPH.BASE), 'exec'), ns)
    package = own.chain(cap/'package'); f = R.native_fighter(package)
    geo, _ = R.MF.decode_model(f, f.details['hi']['joints'], f.details['hi']['mobjs'],
        [(j.index, j.dl) for j in f.details['hi']['joints'] if j.dl is not None])
    need(len(geo.tris) == 286, 'Exact actual default286-body domain required')
    heads = [t for t in geo.tris if all(c[0] == 8 for c in t.corners)]
    need(len(heads) == 88, 'Exact actual88 head/face/stem triangles required')
    local = np.asarray([[tuple(float(v) for v in c[1]) for c in t.corners] for t in heads])
    need(local.shape == (88, 3, 3) and np.isfinite(local).all(), 'Invalid actual packed head geometry')
    before = {str(cap/'inputs'): own.SAFE.snapshot(cap/'inputs', 281),
              str(package): own.SAFE.snapshot(package, 2048), str(source): own.SAFE.snapshot(source, 275)}
    watched = {control: raw, actor_path: actor_raw, cap/'build.json': (cap/'build.json').read_bytes(),
               GRAPH.BASE: GRAPH.BASE.read_bytes(), GRAPH.PRIMARY: GRAPH.PRIMARY.read_bytes()}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-actual281-native88-head-surfaces-v1', passed=False,
        native_control_sha256=sha(raw), actual_ROM_sha256=a.expected_rom_sha256,
        actual_symbols_sha256=a.expected_symbols_sha256, source56_scene_sha256=own.SCENE_SHA,
        packet_sha256=own.PACKET_SHA, helpers=helpers, graph_primary_corrections=corrections,
        static_body_triangles=286, head_triangles_each=88, rows=[],
        source_counterfactual=False, extra_native_call_or_RAM_write=False,
        GPU_or_draw_publication_or_closed_volume_or_gameplay_accepted=False,
        limitations=['Direct actual native postGC local TRS and parent graph, reconstructed with the reviewed affine convention.',
            'TopN scale is composed once. Native draw callback/GPU submission is not executed.',
            'Camera-facing antenna ornament is excluded from camera-independent rigid head surfaces.',
            'Only five integer native capture/held samples are tested; no fractional/swept-contact or whole-match claim.'])
    try:
        for row in rows:
            poses = {role: ns['graph_pose'](actor, f) for role, actor in row['actors'].items()}
            if row['tick'] not in CONTACT_TICKS:
                continue
            need(row['actors']['target']['status'] in (171, 172), 'Actual victim is not captured/held')
            triangles = {role: np.einsum('ij,tkj->tki', pose[0][0][8],
                np.concatenate((local, np.ones((88, 3, 1))), axis=2))[:, :, :3]
                for role, pose in poses.items()}
            metric = SURFACE.surfaces(triangles['owner'], triangles['target'])
            report['rows'].append(dict(tick=row['tick'], target_status=row['actors']['target']['status'],
                target_motion=row['actors']['target']['motion'], target_clock_word=row['actors']['target']['clock_word'],
                actual_native_helmet_surfaces=metric, graph_info={k:v[2] for k,v in poses.items()}))
        need(tuple(r['tick'] for r in report['rows']) == CONTACT_TICKS, 'Complete five-sample native contact domain required')
        report['all5_native_surfaces_clear'] = all(r['actual_native_helmet_surfaces']['transverse_surface_crossing_pairs'] == 0
            and r['actual_native_helmet_surfaces']['touching_or_intersecting_surface_pairs_at1e6'] == 0 for r in report['rows'])
        report['minimum_native_surface_distance'] = min(r['actual_native_helmet_surfaces']['minimum_triangle_surface_distance'] for r in report['rows'])
        report['passed'] = report['all5_native_surfaces_clear']
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        checks = dict(receipts_and_primary_RAW_exact=all(p.read_bytes() == b for p,b in watched.items()),
            all_source_package_RAW_exact=all(own.SAFE.snapshot(Path(p), 2048) == b for p,b in before.items()),
            declared_helpers_RAW_exact=all(sha(Path(p).read_bytes()) == h for p,h in helpers.items()))
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        (out/'native-head-surfaces.json').write_bytes(own.encode(report))
    need(report['passed'], 'Actual native head surfaces intersect or input protection failed; preserve the negative')
    print(json.dumps(dict(passed=True, min_native_distance=report['minimum_native_surface_distance'])))


if __name__ == '__main__':
    main()
