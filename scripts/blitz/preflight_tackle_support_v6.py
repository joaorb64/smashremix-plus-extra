"""Cached V4 source/decoded support prediction for the unexecuted V6 lift.

No Blender, model decoder, rendering, native CPU, source or packet writes. This
does not replace the actual author/decoded/visual checks in the V6 study.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz.boot_envelope_v5 import solve
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose

SAMPLE_SHA = '65ebc28dc174c3e9d094839c697f591eb7ecaff892f19ea1f4bb61dedf7b1c90'
SCALE = 1.0499999523162842
HELPERS = ('boot_envelope_v5.py', 'author_tackle_joins_v6.py', 'prepare_tackle_joins_v6.py',
           'tackle_join_source_v6.py', 'export_tackle_join_scene_v6.py',
           'export_tackle_join_trial_v6.py', 'render_tackle_joins_v6.py',
           'preflight_tackle_support_v6.py')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--v4-study-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); source = a.v4_study_root.absolute() / 'study'
    out = a.output.absolute(); need(not out.exists(), 'Fresh preflight output required')
    protected = {}
    def read(path):
        raw = path.read_bytes(); protected[str(path)] = raw; return raw
    raw = read(source / 'pose-samples.json'); need(sha(raw) == SAMPLE_SHA, 'Exact retained V4 pose observations required')
    data = json.loads(raw); results = {}
    for slot in ('DSP_GROUND', 'DSP_AIR'):
        rows = {r['tick']: r for r in data['candidate'][slot]['rows']}
        binary = read(source / 'candidate-export/animations' / (slot + '.bin'))
        tracks = decode_tracks(binary, 26)
        lifts = {t: 0. for t in range(47)}; envelopes = {}
        for first, last in ((0, 9), (25, 45)):
            keys, observations = solve({n / 4: rows[n / 4]['lowest_boot_source']
                for n in range(first * 4, last * 4 + 1)}, first, last)
            lifts.update(keys); envelopes.update({r['tick']: r['envelope_Y'] for r in observations})
        need(all(lifts[t] == 0 for t in (0, *range(9, 26), 45, 46)), 'Pinned support lift changed')
        # These actual stored parent linear maps establish the local-TY axis.
        # The real author still checks its Blender parent/rest map independently.
        need(all(np.max(np.abs(np.asarray(r[k])[0, :3, :3] - np.eye(3))) <= 1e-6
            for r in rows.values() for k in ('source_worlds', 'decoded_worlds')),
            'Stored parent linear map is outside the declared identity domain')
        integer = {}
        for t in range(47):
            w = np.asarray(rows[t]['source_worlds']); local = np.linalg.inv(w[0]) @ w[1]
            integer[t] = round((local[1, 3] + lifts[t]) * 4) / 4
        predictions = []
        for t, target in envelopes.items():
            i = min(45, math.floor(t)); u = t - i
            lift = (1 - u) * lifts[i] + u * lifts[i + 1]
            new_ty = (1 - u) * integer[i] + u * integer[i + 1]
            old_ty = unpack_pose(tracks[1].sample(t))[4]
            decoded_lift = new_ty - old_ty
            source_bottom = rows[t]['lowest_boot_source'] + lift
            decoded_bottom = rows[t]['lowest_boot_decoded'] + decoded_lift
            # Two separate old/new translation rounding errors are each <=1/8
            # per axis. Their added-Y difference is <=1/4. The existing.01
            # source/FK mapping budget covers evaluated matrix transport.
            uncertainty = 0. if t in (0, *range(9, 26), 45, 46) else .25 + .01
            conservative_bottom = rows[t]['lowest_boot_decoded'] + lift - uncertainty
            predictions.append(dict(tick=t, envelope_model_Y=target, source_lift_model_Y=lift,
                nominal_decoded_lift_model_Y=decoded_lift, predicted_source_boot_model_Y=source_bottom,
                predicted_decoded_boot_model_Y=decoded_bottom,
                nominal_decoded_deficit_world=max(0., target - decoded_bottom) * SCALE,
                conservative_decoded_deficit_world=max(0., target - conservative_bottom) * SCALE,
                added_Y_transport_discrepancy_world=abs(decoded_lift - lift) * SCALE))
        need(min(r['predicted_source_boot_model_Y'] - r['envelope_model_Y'] for r in predictions) >= -1e-8,
             'Pure source support prediction failed')
        maximum = max(r['conservative_decoded_deficit_world'] for r in predictions)
        need(maximum <= 2, 'Conservative decoded support requires a source/native-minimum re-fit before launch')
        outside = [r for r in rows.values() if r['tick'] < 9 or r['tick'] > 25]
        worst_row = max(outside, key=lambda r: r['source_to_decoded_packed_vertex_error'])
        source_worlds, decoded_worlds = (np.asarray(worst_row[k]) for k in ('source_worlds', 'decoded_worlds'))
        worst = None; maximum_error = -1.
        for ti, tr in enumerate(data['geometry']):
            if tr.get('role'):
                continue
            j = tr['joint']
            s = np.column_stack([tr['vertices'], np.ones(3)]) @ source_worlds[j].T
            d = np.column_stack([tr['native_vertices'], np.ones(3)]) @ decoded_worlds[j].T
            errors = np.linalg.norm(d[:, :3] - s[:, :3], axis=1); k = int(errors.argmax())
            if errors[k] > maximum_error:
                maximum_error = float(errors[k]); worst = dict(tick=worst_row['tick'], triangle=ti,
                    joint_index=j, joint=data['profile']['joints'][j]['name'], corner=k,
                    source=s[k, :3].tolist(), decoded=d[k, :3].tolist(), vector=(d[k, :3]-s[k, :3]).tolist())
        results[slot] = dict(predicted_quarters=predictions, integer_lifts=lifts,
            maximum_nominal_decoded_deficit_world=max(r['nominal_decoded_deficit_world'] for r in predictions),
            maximum_conservative_decoded_deficit_world=maximum,
            maximum_added_Y_transport_discrepancy_world=max(r['added_Y_transport_discrepancy_world'] for r in predictions),
            support_within_requested_two_world_units=True, dual_minimum_refit_required=False,
            existing_outside_active_full_body_debt=dict(stored_model_error=worst_row['source_to_decoded_packed_vertex_error'],
                F64_reprojection_model_error=maximum_error, worst=worst, acceptance_claim=False))
    helpers = {str(ROOT / 'scripts/blitz' / n): sha(read(ROOT / 'scripts/blitz' / n)) for n in HELPERS}
    author = ast.parse(protected[str(ROOT / 'scripts/blitz/author_tackle_joins_v6.py')])
    adapter_class = next(n for n in author.body if isinstance(n, ast.ClassDef) and n.name == 'Supported')
    ns = dict(ast=ast, SCHEMA='blitz-private-owned92-plus-two-supported-tackle-join-Actions-study-v6')
    exec(compile(ast.Module(body=[adapter_class], type_ignores=[]), '<pure-author-AST-only>', 'exec'), ns)
    base = read(ROOT / 'scripts/blitz/author_tackle_joins_v4.py')
    need(sha(base) == 'd9a46f6f04eb28a7d8ac12f7dbafaf8307096ff5dac54d7de7f56dc4b816db1c', 'Frozen V4 author changed')
    adapter = ns['Supported'](); tree = adapter.visit(ast.parse(base))
    need(adapter.hits == dict(schema=1, prefix=1, support_call=1, samples_check=1, report=1), 'V6 author adapter shape differs')
    compile(ast.fix_missing_locations(tree), '<V6-private-author-syntax-only>', 'exec')
    for n in HELPERS:
        compile((ROOT / 'scripts/blitz' / n).read_bytes(), n, 'exec')
    need(all(Path(n).read_bytes() == raw for n, raw in protected.items()), 'Protected preflight input changed')
    report = dict(schema='blitz-supported-tackle-V6-source-and-decoded-preflight-v1', passed=True,
        Blender_native_render_or_source_write=False, helpers=helpers, author_AST_matches=adapter.hits,
        source_and_decoded_predictions=results,
        source_native_quantizer_proof=dict(translation_step=.25, old_plus_new_added_error_per_axis=.25,
            Euclidean_added_transport_bound_model=math.sqrt(3)/4, existing_source_FK_budget_model=.01),
        all_clip_two_unit_claim=False, original_active_two_unit_gates_retained=True,
        V5_unexecuted_readiness_superseded=True, inputs={n: sha(b) for n, b in protected.items()},
        required_targeted_preview='DSP_AIR3,3.25,3.5,3.75,4 source/decoded front+side under one fixed union camera',
        limits=['Nominal support prediction uses retained V4 source matrices and real normal-writer native integer data.',
            'Actual V6 source parent mapping, fresh reference packet regeneration, saved scene, packed support and added transport are still required.',
            'The existing18.52-model-unit AIR hand discrepancy remains explicit visual debt, not accepted by a support pass.'])
    out.mkdir(parents=True); (out / 'preflight.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, receipt_sha256=sha((out/'preflight.json').read_bytes()),
        support_deficit_maxima={s:r['maximum_conservative_decoded_deficit_world'] for s,r in results.items()})))


if __name__ == '__main__':
    main()
