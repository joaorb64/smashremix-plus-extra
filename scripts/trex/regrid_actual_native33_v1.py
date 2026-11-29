"""Separate static vertex-grid candidate from measured native neutral matrices.

This runs no native CPU and emits no model, scene or animation. Full866 primary
predictions remain distinct from actual native point/clock/display acceptance.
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
from scripts.dragonite.diagnose_native_bind_v1 import compose, local_from_snapshot, local_matrix, PrimaryLookup

NATIVE_SHA = '4749546f042fcb8570dfa751b091d01477bd8935b6cdf1e4059ccf5e694c1461'
REVIEW_SHA = 'c9746e196a3fc7b55960e5e4c6006864e0d8df26e2a9c4c8f713ddfbe31c614e'


def points(graph, matrices, game, source):
    """Same explicit per-ancestor Float32 operation order as sequential_point."""
    value = np.asarray(source, dtype=np.float32)
    seen = set()
    while True:
        S.need(game not in seen, 'Actual native graph became cyclic')
        seen.add(game)
        m = np.asarray(matrices[game], dtype=np.float32)
        value = np.column_stack([((m[i, 0]*value[:, 0] + m[i, 1]*value[:, 1])
                                 + m[i, 2]*value[:, 2]) + m[i, 3] for i in range(3)]).astype(np.float32)
        parent = graph[str(game)]['parent']
        if parent == 'GObj-root':
            return value.astype(float)
        game = int(parent)


def cloud(graph, matrices, owners, vertices):
    output = np.empty((len(owners), 3), float)
    for owner in sorted(set(map(int, owners))):
        selected = np.flatnonzero(owners == owner)
        output[selected] = points(graph, matrices, owner + 4, vertices[selected])
    return output


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole coordinator lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('readiness', 'native-smoke', 'root-review', 'output'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-actual-neutral-basis-static-grid-study-v1', completed=False,
                  pass_primary866_prediction=False, actual_new_grid_native_positive=None,
                  model_emitted=False, source_scene_or_animation_changed=False, rows=[])
    def save():
        S.write(args.output/'grid-study.json', result)
    try:
        ready = S.read(args.readiness)
        protected = {**ready['helper_sha256'], **ready['actual_input_RAW_sha256']}
        S.need(all(S.sha(ROOT/n) == h for n, h in protected.items()), 'Exact grid-study closure required')
        native, review = S.read(args.native_smoke), S.read(args.root_review)
        S.need(S.sha(args.native_smoke) == NATIVE_SHA and S.sha(args.root_review) == REVIEW_SHA
               and native['completed'] and not native['pass_world2'] and len(native['cases']) == 4
               and review['actual_receipt_sha256'] == NATIVE_SHA
               and review['all_direct_primary_point_parity_zero'], 'Actual completed native negative/root review required')
        proof, profile = S.read(P.BASE/'selected-native33-fit.json'), S.read(P.BASE/'profile.json')
        archive = np.load(P.BASE/'source-native33-quarters.npz')
        owners, old = archive['owner_indices'], archive['int16_vertices']
        S.need(owners.shape == (1388,) and old.shape == (1388, 3) and len(set(owners)) == 31
               and len(profile['joints']) == 33 and profile['own_Size'] == .25,
               'Original1388/31/33/Size.25 contract required')
        case = native['cases'][0]
        graph = case['actual_cached_graph']['nodes']
        matrices = {int(k): local_from_snapshot(row) for k, row in graph.items()}
        worlds = compose(graph, matrices)
        truth = np.asarray([row['source_native'] for row in case['actual_direct_point_rows']])
        for actual in native['cases']:
            g = actual['actual_cached_graph']['nodes']
            m = {int(k): local_from_snapshot(row) for k, row in g.items()}
            direct = np.asarray([row['actual_native_point'] for row in actual['actual_direct_point_rows']])
            S.need(g.keys() == graph.keys() and all(np.array_equal(m[k], matrices[k]) for k in m)
                   and np.array_equal(cloud(g, m, owners, old), direct),
                   'All four actual native bases/direct points must establish exact Float32 vector parity')
        continuous = np.asarray([(np.linalg.inv(worlds[int(owner)+4]) @ np.r_[v, 1.])[:3]
                                 for owner, v in zip(owners, truth)])
        rounded = np.rint(continuous)
        S.need(np.isfinite(continuous).all() and np.abs(rounded).max() < 32767,
               'Actual inverse basis exceeds the original signed16 coordinate contract')
        chosen = rounded.copy()
        best = np.linalg.norm(cloud(graph, matrices, owners, chosen)-truth, axis=1)
        for offset in itertools.product((-1, 0, 1), repeat=3):
            candidate = rounded + np.asarray(offset)
            error = np.linalg.norm(cloud(graph, matrices, owners, candidate)-truth, axis=1)
            better = error < best
            chosen[better], best[better] = candidate[better], error[better]
        S.need(np.abs(chosen).max() <= 32767 and np.array_equal(chosen, np.rint(chosen)),
               'Static grid candidate must be exact signed16 integers')
        target = args.output/'static-grid-candidate.npz'
        np.savez_compressed(target, owner_indices=owners, original_int16_vertices=old,
                            candidate_int16_vertices=chosen.astype(np.int16), inverse_native_local=continuous)
        lookup = PrimaryLookup(P.ROM.read_bytes())
        rest = np.asarray([[row['bind_local_values'][k] for k in S.JA.EDITABLE] for row in profile['joints']])
        conversion = np.asarray(profile['reference_authoring_to_model'])
        cursor = 0
        maximum = 0.
        for slot in ('IDLE', 'FIVE_GUN'):
            clip = proof['clips'][slot]
            count = int(clip['frame_intervals'])*4 + 1
            binary = (P.BASE/'animations'/(slot+'.bin')).read_bytes()
            S.need(S.sha(P.BASE/'animations'/(slot+'.bin')) == clip['sha256'], 'Original animation changed')
            decoded = S.decoded_clip(binary, clip['internal_head'], rest, count)
            for q, values in enumerate(decoded):
                local = {0: matrices[0], **{i+4: local_matrix(value, lookup) for i, value in enumerate(values)}}
                source = archive['source_world'][cursor+q]
                source = (np.column_stack((source, np.ones(1388))) @ conversion.T)[:, :3]
                error = np.linalg.norm(cloud(graph, local, owners, chosen)-source, axis=1)*.25
                largest = float(error.max())
                maximum = max(maximum, largest)
                result['rows'].append(dict(slot=slot, tick=q/4, primary_predicted_world_error=largest,
                                           worst_vertex=int(error.argmax())))
            cursor += count
            save()
        S.need(cursor == len(result['rows']) == 866, 'Full866 source quarters required, no sample reduction')
        S.need(all(S.sha(ROOT/n) == h for n, h in protected.items()), 'Read-only source/reference closure changed')
        result.update(completed=True, pass_primary866_prediction=maximum <= 2., world_bound=2.,
                      explicit_Size_once=.25, maximum_primary_predicted_world_error=maximum,
                      candidate_neutral_error_from_measured_matrices_primary_arithmetic=float(best.max())*.25,
                      changed_local_vertices=int(np.count_nonzero(np.any(chosen != old, axis=1))),
                      maximum_local_coordinate_change=float(np.abs(chosen-old).max()),
                      candidate_sha256=S.sha(target), actual_native_negative_sha256=NATIVE_SHA,
                      actual_native_root_review_sha256=REVIEW_SHA, all_four_old_point_clouds_vector_bit_exact=True,
                      original_helpers_inputs_scene_source_weights_pixels_and_packets_RAW_unchanged=True,
                      actual_new_grid_native_positive=None, actual_full866_native_positive=None,
                      boundary='Static model-local grid only. Primary full866 predictions use the unchanged scalar reader; actual player matrices/clock/points, model/GBI/cache/File and visual acceptance remain required.')
        save()
        S.need(result['pass_primary866_prediction'], 'Static inverse/grid candidate fails unchanged full866 primary world2; preserve negative')
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
