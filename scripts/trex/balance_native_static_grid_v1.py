"""One constant signed16 grid, balanced against the unchanged866 source poses.

The witness phase examines only six retained quarters. The fit phase belongs
to the coordinator's existing sole lease. It emits a numerical candidate, not
a model, native result, source scene, animation or acceptance of physics/GPU.
"""
import argparse
import itertools
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.trex import native33_selected as S
from scripts.trex import probe_selected_native33_v3 as P
from scripts.trex import regrid_actual_native33_v2 as G
from scripts.dragonite.diagnose_native_bind_v1 import (
    PrimaryLookup, compose, local_from_snapshot, local_matrix)

OLD_GRID = ROOT/'artifacts/trex/measured-native-static-grid-v2'
GRID_SHA = 'd135239bc0a8c9894b429be2fdd22798158b7430ae159d9276e9f10e30646ba8'
GRID_REVIEW_SHA = 'e5ddbb652373401040e9821a956f27b5369b7286b2013ed16ef3a1f8a679988e'
OLD_NATIVE = ROOT/'artifacts/trex/native33-neutral-smoke-v3'
SOURCE_AUDIT = ROOT/'artifacts/trex/source-motion-audit-v3/full-source35-proposed31-surfaces-and-muzzles.npz'
SOURCE_AUDIT_RECEIPT = SOURCE_AUDIT.parent/'source-motion-audit.json'
QUARTERS = (('IDLE', 0.), ('IDLE', 29.75), ('IDLE', 30.),
            ('IDLE', 30.25), ('IDLE', 60.), ('FIVE_GUN', 5.))
BOUND = 2.
SIZE = .25
ACTUAL_BALANCED866_POSITIVE = None
ACTUAL_BALANCED_NATIVE_POSITIVE = None
ACTUAL_MODEL_CACHE_OR_FUNCTIONAL_POSITIVE = None


def protected(ready):
    values = {**ready['helper_sha256'], **ready['actual_input_RAW_sha256']}
    S.need(all(S.sha(ROOT/name) == h for name, h in values.items()),
           'Exact source/packet/grid/helper closure required')
    return values


def load(ready):
    frozen = protected(ready)
    old, review = S.read(OLD_GRID/'grid-study.json'), S.read(OLD_GRID/'root-negative-review-v2.json')
    S.need(S.sha(OLD_GRID/'grid-study.json') == GRID_SHA and
           S.sha(OLD_GRID/'root-negative-review-v2.json') == GRID_REVIEW_SHA and
           old['completed'] and not old['pass_primary866_prediction'] and len(old['rows']) == 866 and
           review['actual_receipt_sha256'] == GRID_SHA and review['actual_exit'] == 1,
           'Preserved complete866 V2 grid negative/root review required')
    proof, profile = S.read(P.BASE/'selected-native33-fit.json'), S.read(P.BASE/'profile.json')
    S.need(S.sha(P.BASE/'profile.json') == proof['profile_sha256'] and
           S.sha(P.BASE/'source-native33-quarters.npz') == proof['quarter_archive_sha256'] and
           S.sha(P.BASE/'selected-owner-ledger.json') == proof['new_owner_ledger_sha256'],
           'Exact selected33 source/owner/quarter archives required')
    archive = np.load(P.BASE/'source-native33-quarters.npz')
    grid = np.load(OLD_GRID/'static-grid-candidate.npz')
    owners, original = archive['owner_indices'], archive['int16_vertices']
    old_grid = grid['candidate_int16_vertices']
    S.need(owners.shape == (1388,) and len(set(owners)) == 31 and original.shape == old_grid.shape == (1388, 3)
           and len(profile['joints']) == 33 and profile['own_Size'] == SIZE and
           np.array_equal(grid['owner_indices'], owners) and np.array_equal(grid['original_int16_vertices'], original)
           and S.sha(OLD_GRID/'static-grid-candidate.npz') == old['candidate_sha256'],
           'Original1388/31/33/Size.25 and V2 static grid required')
    geometry = S.read(P.BASE/'source-model-geometry.json')
    S.need(len(geometry['vertices']) == 1388 and len(geometry['triangles']) == 2526,
           'Original complete1388 vertices/2526 triangles required')
    source_audit = S.read(SOURCE_AUDIT_RECEIPT)
    S.need(S.sha(SOURCE_AUDIT_RECEIPT) == S.AUDIT and
           S.sha(SOURCE_AUDIT) == source_audit['surface_archive_sha256'],
           'Original source866 physical guard and support rows required')
    native = S.read(OLD_NATIVE/'native33-neutral-smoke.json')
    S.need(S.sha(OLD_NATIVE/'native33-neutral-smoke.json') == G.NATIVE_SHA and native['completed'] and
           not native['pass_world2'] and len(native['cases']) == 4,
           'Actual completed four-case native negative required')
    graph = native['cases'][0]['actual_cached_graph']['nodes']
    matrices = {int(k): local_from_snapshot(row) for k, row in graph.items()}
    parity = [G.measured_case_parity(case, graph, matrices, owners, original) for case in native['cases']]
    S.need(all(r['same_actual_graph_topology'] and r['reciprocal_graph_validated'] and
               r['source_owner_vertex_old_grid_identity'] and r['old_point_Float32_words_BITEXACT'] and
               r['old_point_numeric_exact'] for r in parity),
           'Existing four native point clouds must stay bit-exact to primary arithmetic')
    offsets, cursor = {}, 0
    for slot in ('IDLE', 'FIVE_GUN'):
        offsets[slot] = cursor
        cursor += int(proof['clips'][slot]['frame_intervals'])*4+1
    S.need(cursor == 866 and archive['source_world'].shape == (866, 1388, 3) and
           archive['decoded_local_channels'].shape == archive['native_local_channels'].shape == (866, 33, 9),
           'All866 immutable source poses/channel identities required')
    return dict(frozen=frozen, proof=proof, profile=profile, archive=archive, old_grid=old_grid,
                owners=owners, original=original, graph=graph, matrices=matrices, parity=parity,
                lookup=PrimaryLookup(P.ROM.read_bytes()), offsets=offsets,
                support=source_audit['source_support_vertex_rows'])


def truth(c, index):
    source = c['archive']['source_world'][index]
    conversion = np.asarray(c['profile']['reference_authoring_to_model'])
    return (np.column_stack((source, np.ones(1388))) @ conversion.T)[:, :3]


def primary(c, values):
    return {0: c['matrices'][0], **{j+4: local_matrix(v, c['lookup']) for j, v in enumerate(values)}}


def witness(c):
    """Six quarters only, no whole-family selection or native execution."""
    archive, profile = c['archive'], c['profile']
    source35 = np.load(SOURCE_AUDIT)
    ledger = S.read(P.BASE/'selected-owner-ledger.json')
    rows, inverse988 = [], []
    for slot, tick in QUARTERS:
        index = c['offsets'][slot]+int(tick*4)
        source = truth(c, index)
        S.need(np.array_equal(source35['actual_source'][index], archive['source_world'][index]),
               'Independent source35 archive and selected source cloud differ')
        channels, decoded = archive['native_local_channels'][index], archive['decoded_local_channels'][index]
        local = primary(c, decoded)
        worlds = compose(c['graph'], local)
        predicted = G.cloud(c['graph'], local, c['owners'], c['old_grid'])
        selected_rigid = S.cloud(S.fk64(profile['joints'], channels), c['owners'], archive['local_vertices'], 1.)
        continuous_codec = S.cloud(S.fk(profile['joints'], decoded), c['owners'], c['original'], 1.)
        primary_original = G.cloud(c['graph'], local, c['owners'], c['original'])
        primary_unrounded = G.cloud(c['graph'], local, c['owners'], archive['local_vertices'])
        conversion = np.asarray(profile['reference_authoring_to_model'])
        original35 = (np.column_stack((source35['original35_rigid'][index], np.ones(1388))) @ conversion.T)[:, :3]
        metrics = {}
        for name, values in [('original35_rigid', original35), ('selected33_continuous_unrounded', selected_rigid),
                ('decoded_continuous_Float32_original_int16', continuous_codec),
                ('primary_original_int16', primary_original), ('primary_original_unrounded', primary_unrounded),
                ('primary_Idle0_grid', predicted)]:
            error = np.linalg.norm(values-source, axis=1)*SIZE
            metrics[name] = dict(maximum_world_error=float(error.max()), worst_vertex=int(error.argmax()),
                                 vertex988_world_error=float(error[988]))
        ideal = (np.linalg.inv(worlds[int(c['owners'][988])+4]) @ np.r_[source[988], 1.])[:3]
        inverse988.append(ideal)
        ancestry, game = [], int(c['owners'][988])+4
        while True:
            if game >= 4:
                values = decoded[game-4]
                analytic = local_matrix(values)
                ancestry.append(dict(game=game, name=profile['joints'][game-4]['name'],
                    local_primary_vs_continuous_max=float(np.abs(local[game]-analytic).max()),
                    angle_bins=[dict(angle=float(a), sin=c['lookup'].value(a)[1],
                                     cos=c['lookup'].value(a, True)[1]) for a in values[:3]]))
            parent = c['graph'][str(game)]['parent']
            if parent == 'GObj-root': break
            game = int(parent)
        rows.append(dict(slot=slot, tick=tick, index=index, measurements=metrics,
                         vertex988_ideal_local=ideal.tolist(), vertex988_ancestry=ancestry))
    inverse988 = np.asarray(inverse988)
    center = (inverse988.min(axis=0)+inverse988.max(axis=0))/2
    candidates = np.rint(center)+np.asarray(list(itertools.product((-1, 0, 1), repeat=3)))
    errors = []
    for row in rows:
        local = primary(c, archive['decoded_local_channels'][row['index']])
        predicted = G.points(c['graph'], local, int(c['owners'][988])+4, candidates)
        errors.append(np.linalg.norm(predicted-truth(c, row['index'])[988], axis=1)*SIZE)
    errors = np.asarray(errors)
    best = int(np.argmin(errors.max(axis=0)))
    return dict(schema='trex-static-grid-six-quarter-discrepancy-v1', completed=True,
        helper_sha256=S.sha(__file__), actual_grid_v2_negative_sha256=GRID_SHA,
        sampled_quarters=[list(q) for q in QUARTERS], full866_evaluated=False, native_executed=False,
        one_vertex_six_quarter_candidate_only=True, source_or_packet_or_model_modified=False,
        world_bound=BOUND, own_Size_once=SIZE, rows=rows, vertex988_original_ledger=ledger[988],
        vertex988_old_grid=c['old_grid'][988].tolist(), vertex988_inverse_local_span=np.ptp(inverse988, axis=0).tolist(),
        vertex988_six_quarter_constant_candidate=candidates[best].astype(int).tolist(),
        vertex988_six_quarter_candidate_max_world_error=float(errors[:, best].max()),
        actual_balanced866_positive=None, actual_native_candidate_positive=None,
        original_four_actual_native_point_parity=c['parity'],
        boundary='Six-quarter source/rigid/codec/LUT decomposition only; no full-family grid, model or native candidate proof.')


def point_batch(graph, matrices, game, candidates):
    """Float32 per-ancestor order, vectorized over poses/vertices/candidates."""
    value = np.asarray(candidates, np.float32)[None, ...]
    seen = set()
    while True:
        S.need(game not in seen, 'Cyclic actual graph')
        seen.add(game)
        m = np.asarray(matrices[game], np.float32)
        value = np.stack([((m[:, None, None, i, 0]*value[..., 0]+m[:, None, None, i, 1]*value[..., 1])
                          +m[:, None, None, i, 2]*value[..., 2])+m[:, None, None, i, 3]
                          for i in range(3)], axis=-1).astype(np.float32)
        parent = graph[str(game)]['parent']
        if parent == 'GObj-root': return value
        game = int(parent)


def seeds(ideal, original, old_grid):
    """Finite deterministic guides, not an optimal enclosing-ball claim."""
    vertices = np.arange(ideal.shape[1])
    first = np.argmax(np.linalg.norm(ideal-ideal[0], axis=2), axis=0)
    a = ideal[first, vertices]
    second = np.argmax(np.linalg.norm(ideal-a[None, ...], axis=2), axis=0)
    b = ideal[second, vertices]
    pair = (a+b)/2
    center = pair.copy()
    # Bounded farthest-point center refinement; source points are not moved.
    for step in range(32):
        furthest = np.argmax(np.linalg.norm(ideal-center[None, ...], axis=2), axis=0)
        p = ideal[furthest, vertices]
        center += (p-center)/(step+2)
    anchors = [ideal.mean(axis=0), (ideal.min(axis=0)+ideal.max(axis=0))/2, pair, center]
    offsets = np.asarray(list(itertools.product((-1, 0, 1), repeat=3)), dtype=int)
    candidates = np.concatenate([original[:, None, :], old_grid[:, None, :],
        *[np.rint(anchor)[:, None, :]+offsets[None, :, :] for anchor in anchors]], axis=1)
    S.need(np.isfinite(candidates).all() and np.abs(candidates).max() <= 32767,
           'Finite constant candidate grids exceed unchanged signed16 range')
    return candidates.astype(np.int16)


def fit(c, witness_path, witness_sha):
    w = S.read(witness_path)
    S.need(S.sha(witness_path) == witness_sha and w['schema'] == 'trex-static-grid-six-quarter-discrepancy-v1'
           and w['completed'] and w['helper_sha256'] == S.sha(__file__) and
           w['actual_grid_v2_negative_sha256'] == GRID_SHA and w['sampled_quarters'] == [list(q) for q in QUARTERS]
           and not w['full866_evaluated'] and not w['native_executed'],
           'Exact same-helper bounded diagnosis required before full-family candidate')
    archive, profile = c['archive'], c['profile']
    rest = np.asarray([[r['bind_local_values'][k] for k in S.JA.EDITABLE] for r in profile['joints']])
    decoded = []
    for slot in ('IDLE', 'FIVE_GUN'):
        row = c['proof']['clips'][slot]
        path = P.BASE/'animations'/(slot+'.bin')
        S.need(S.sha(path) == row['sha256'], 'Original two native packets changed')
        decoded.extend(S.decoded_clip(path.read_bytes(), row['internal_head'], rest, row['frame_intervals']*4+1))
    decoded = np.asarray(decoded)
    S.need(decoded.shape == (866, 33, 9) and np.array_equal(decoded, archive['decoded_local_channels']),
           'Every original native packet quarter must match the original saved decoder exactly')
    local = {0: np.repeat(c['matrices'][0][None, ...], 866, axis=0)}
    for j in range(33): local[j+4] = np.asarray([local_matrix(v, c['lookup']) for v in decoded[:, j]])
    # Guard the new batching arithmetic against the old scalar-vector path.
    test_points = np.stack([c['original'], c['old_grid']], axis=1)
    for row in w['rows']:
        q = row['index']; one = {game: matrix[q:q+1] for game, matrix in local.items()}
        single = {game: matrix[q] for game, matrix in local.items()}
        for owner in sorted(set(map(int, c['owners']))):
            selected = np.flatnonzero(c['owners'] == owner)
            actual = point_batch(c['graph'], one, owner+4, test_points[selected])[0]
            for k in (0, 1):
                old = G.points(c['graph'], single, owner+4, test_points[selected, k])
                S.need(np.array_equal(actual[:, k].view(np.uint32), old.astype(np.float32).view(np.uint32)),
                       'Batched primary arithmetic differs from unchanged scalar-vector Float32 words')
    worlds = {}
    for key, row in c['graph'].items():
        game, parent = int(key), row['parent']
        worlds[game] = local[game].astype(float) if parent == 'GObj-root' else worlds[int(parent)] @ local[game]
    sources = np.asarray([truth(c, q) for q in range(866)])
    chosen = c['old_grid'].copy()
    vertex_max = np.empty(1388)
    baseline_vertex_max = np.empty(1388)
    owner_rows = []
    support = set(i for rows in c['support'].values() for i in rows)
    scale = float(profile['model_units_per_source_unit'])
    no_feasible = []
    nonregression = True
    ideal_archive = np.empty((866, 1388, 3))
    for owner in sorted(set(map(int, c['owners']))):
        selected = np.flatnonzero(c['owners'] == owner)
        inverse = np.linalg.inv(worlds[owner+4])
        ideal = np.einsum('qij,qvj->qvi', inverse, np.concatenate(
            [sources[:, selected], np.ones((866, len(selected), 1))], axis=2))[..., :3]
        ideal_archive[:, selected] = ideal
        candidates = seeds(ideal, c['original'][selected], c['old_grid'][selected])
        # At most32 vertices per chunk bounds pose/candidate temporary memory.
        for start in range(0, len(selected), 32):
            indices = selected[start:start+32]
            candidate = candidates[start:start+32]
            values = point_batch(c['graph'], local, owner+4, candidate)
            error = np.linalg.norm(values.astype(float)-sources[:, indices, None, :], axis=3)*SIZE
            maximum = error.max(axis=0)
            floor = values[..., 1].min(axis=0)*SIZE
            valid = floor >= -.02
            for n, vertex in enumerate(indices):
                if int(vertex) not in support: continue
                drift = 0.
                for slot in ('IDLE', 'FIVE_GUN'):
                    first = c['offsets'][slot]
                    count = c['proof']['clips'][slot]['frame_intervals']*4+1
                    d = np.linalg.norm(values[first:first+count, n].astype(float)-values[first, n], axis=2).max(axis=0)/scale
                    drift = np.maximum(drift, d)
                valid[n] &= drift <= 2e-5
            # Keep the original floor/source-support bounds. If this finite
            # set has no feasible entry, retain a diagnostic rather than retune.
            feasible = valid.any(axis=1)
            constrained = np.where(valid, maximum, np.inf).argmin(axis=1)
            choice = np.where(feasible, constrained, maximum.argmin(axis=1))
            no_feasible.extend(int(v) for v in indices[~feasible])
            chosen[indices] = candidate[np.arange(len(indices)), choice]
            vertex_max[indices] = maximum[np.arange(len(indices)), choice]
            baseline_vertex_max[indices] = maximum[:, 1]
            S.need(np.all(vertex_max[indices][valid[:, 1]] <= baseline_vertex_max[indices][valid[:, 1]]),
                   'A physically valid V2 grid may not regress in full866 minimax')
            nonregression &= bool(np.all(vertex_max[indices] <= baseline_vertex_max[indices]))
        owner_rows.append(dict(owner=owner, name=profile['joints'][owner]['name'], vertices=len(selected),
            maximum_world_error=float(vertex_max[selected].max()),
            previous_Idle0_grid_maximum=float(baseline_vertex_max[selected].max()),
            inverse_target_span_max=float(np.ptp(ideal, axis=0).max())))
    # Independent final forward scan uses the unchanged nonbatched G.cloud.
    rows, full_max, floor_min, support_max = [], 0., float('inf'), 0.
    for slot in ('IDLE', 'FIVE_GUN'):
        count = c['proof']['clips'][slot]['frame_intervals']*4+1
        first_support = None
        for q in range(count):
            index = c['offsets'][slot]+q
            one = {game: matrix[index] for game, matrix in local.items()}
            points = G.cloud(c['graph'], one, c['owners'], chosen)
            error = np.linalg.norm(points-sources[index], axis=1)*SIZE
            largest = float(error.max()); full_max = max(full_max, largest)
            if first_support is None: first_support = points.copy()
            drift = max(float(np.linalg.norm(points[ids]-first_support[ids], axis=1).max())/scale
                        for ids in c['support'].values())
            floor = float(points[:, 1].min())*SIZE
            support_max = max(support_max, drift); floor_min = min(floor_min, floor)
            rows.append(dict(slot=slot, tick=q/4, primary_predicted_world_error=largest,
                             worst_vertex=int(error.argmax()), minimum_world_floor=floor,
                             foot_drift_source_units=drift))
    S.need(len(rows) == 866 and abs(full_max-float(vertex_max.max())) <= 1e-12,
           'Full866 independent forward objective differs from candidate scoring')
    return chosen, ideal_archive, dict(completed=True, pass_primary866_prediction=full_max <= BOUND,
        maximum_primary_predicted_world_error=full_max, previous_Idle0_grid_maximum=float(baseline_vertex_max.max()),
        minimum_world_floor=floor_min, maximum_foot_drift_source_units=support_max,
        original_floor_lower_bound=-.02, original_source_support_bound=2e-5,
        vertices_without_feasible_finite_candidate=no_feasible,
        pass_existing_floor_and_source_support=not no_feasible and floor_min >= -.02 and support_max <= 2e-5,
        rows=rows, owner_rows=owner_rows, changed_vertices_vs_original=int(np.any(chosen != c['original'], axis=1).sum()),
        changed_vertices_vs_Idle0_grid=int(np.any(chosen != c['old_grid'], axis=1).sum()),
        maximum_coordinate_change_vs_original=int(np.abs(chosen.astype(int)-c['original']).max()),
        candidate_guides=['mean', 'bounding_box_midpoint', 'farthest_pair_midpoint', '32_step_farthest_center'],
        candidate_count_per_vertex=110, candidate_neighborhood_offsets=27,
        original_and_Idle0_grids_also_scored=True, every_vertex_minimax_nonregression=nonregression,
        any_physically_valid_prior_grid_cannot_regress=True,
        one_constant_int16_grid_for_both_clips_all866_and_both_details=True,
        no_optimal_or_minimal_claim=True, original_two_packet_quarters_exact=True,
        batched_primary_word_parity_at_six_quarters_all31_owners=True,
        final_full866_unchanged_forward_scan=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=('witness', 'fit'), required=True)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--witness', type=Path)
    p.add_argument('--witness-sha256')
    a = p.parse_args()
    if a.phase == 'fit':
        S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole coordinator heavy lease required')
        S.need(a.witness is not None and a.witness_sha256 is not None, 'Actual bounded witness required')
    a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-balanced-constant-grid866-study-v1', completed=False,
                  pass_primary866_prediction=False, actual_balanced_native_positive=None,
                  model_emitted=False, source_scene_or_animation_changed=False,
                  world_bound=BOUND, own_Size_once=SIZE)
    try:
        ready = S.read(a.readiness); c = load(ready)
        if a.phase == 'witness':
            result = witness(c)
        else:
            S.need(ready['helper_sha256'].get('scripts/trex/balance_native_static_grid_v1.py') == S.sha(__file__),
                   'Final current helper must be in the frozen launch closure')
            chosen, ideal, measured = fit(c, a.witness, a.witness_sha256)
            result.update(measured)
            target = a.output/'balanced-static-grid-candidate.npz'
            np.savez_compressed(target, owner_indices=c['owners'], original_int16_vertices=c['original'],
                                old_Idle0_grid=c['old_grid'], candidate_int16_vertices=chosen,
                                diagnostic_inverse_targets_not_per_pose_mesh=ideal)
            result.update(candidate_sha256=S.sha(target), helper_sha256=S.sha(__file__),
                actual_grid_v2_negative_sha256=GRID_SHA, actual_bounded_witness_sha256=a.witness_sha256,
                actual_native_candidate_positive=None, actual_full866_native_positive=None,
                source_geometry_owners_UV_pixels_rig_scale_Size_packets_unchanged=True,
                physics_or_rig_retuning_performed=False,
                boundary='Finite numerical constant-grid search plus primary866 prediction only. Actual native33 player/points, model/cache/File/visual/physics and functional acceptance remain pending.')
        S.need(all(S.sha(ROOT/name) == h for name, h in c['frozen'].items()), 'Protected inputs changed')
        S.write(a.output/('six-quarter-witness.json' if a.phase == 'witness' else 'grid-study.json'), result)
        if a.phase == 'fit':
            S.need(result['pass_primary866_prediction'] and result['pass_existing_floor_and_source_support'],
                   'Balanced fixed grid fails unchanged world2 or floor/source-support guard; preserve separate metrics')
    except BaseException:
        result['exception'] = traceback.format_exc()
        S.write(a.output/('six-quarter-witness.json' if a.phase == 'witness' else 'grid-study.json'), result)
        raise


if __name__ == '__main__':
    main()
