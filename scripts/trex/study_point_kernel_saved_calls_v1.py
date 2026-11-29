"""Read-only word comparison of derived replay with saved real native calls."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex import point_kernel_f32_v1 as K

OLD = ROOT/'artifacts/trex/original-clock-native-prefix-f32-v2'
NEW = ROOT/'artifacts/trex/normalized-native-endpoint-whole-prefix-v3'
FIT = ROOT/'artifacts/trex/native33-selected-world100_size025-v2'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def frozen(ready):
    for key in ('helper_sha256', 'actual_input_RAW_sha256'):
        K.need(all(sha(ROOT/p) == h for p, h in ready[key].items()),
               'Exact saved-native / kernel / current context closure')
    for p, a in ready['helper_archives'].items():
        K.need(sha(ROOT/a['path']) == a['sha256'] == ready['helper_sha256'][p],
               'Exact archived helper bytes')


def captured_f32(values):
    a = np.asarray(values, dtype=np.float64)
    b = a.astype(np.float32)
    K.need(np.isfinite(a).all() and np.array_equal(a, b.astype(np.float64)),
           'Saved native outputs must be exact finite Float32 values')
    return b


def recovered_unit_outputs(basis):
    """Recover stored unit-query outputs, not a matrix used for prediction.

    Observer stored Float64(unit_result-origin).  For these records every
    recovered coordinate is nonzero and exactly Float32.  Exact rational
    subtraction plus the spacing bound proves unique Float32 recovery; no
    signed-zero output is silently inferred from a zero difference.
    """
    origin = captured_f32(basis['origin']).astype(np.float64)
    delta = np.asarray(basis['basis'], dtype=np.float64)
    result = origin[:, None] + delta
    f = captured_f32(result)
    K.need(np.all(f != 0), 'Zero basis-unit output needs an original raw-word capture')
    minimum_spacing_ratio = math.inf
    for c in range(3):
        for axis in range(3):
            value, o, d = float(f[c, axis]), float(origin[c]), float(delta[c, axis])
            K.need(Fraction.from_float(value)-Fraction.from_float(o) == Fraction.from_float(d),
                   'Stored unit subtraction must be exactly invertible')
            lo = float(np.nextafter(f[c, axis], np.float32(-np.inf)))
            hi = float(np.nextafter(f[c, axis], np.float32(np.inf)))
            gap = min(value-lo, hi-value)
            K.need(gap > math.ulp(d), 'Unique Float32 unit-result reconstruction required')
            if d != 0:
                minimum_spacing_ratio = min(minimum_spacing_ratio, gap/math.ulp(d))
    return f.T.copy(), minimum_spacing_ratio


def compare(graph, games, inputs, actual):
    expected = captured_f32(actual)
    derived = K.replay(graph, np.asarray(games, dtype=np.int32), inputs)
    bad = np.argwhere(derived.view(np.uint32) != expected.view(np.uint32))
    first = None
    if len(bad):
        row, channel = map(int, bad[0])
        first = dict(point=row, channel=channel, game=int(games[row]),
                     actual_word=int(expected.view(np.uint32)[row, channel]),
                     derived_word=int(derived.view(np.uint32)[row, channel]))
    return dict(derived_vectors=len(derived), differing_coordinate_words=len(bad),
                actual_zero_coordinates=int((expected == 0).sum()),
                actual_negative_zero_coordinates=int((expected.view(np.uint32) == 0x80000000).sum()),
                first_difference=first)


def basis_compare(row, graph):
    games, inputs, actual = [], [], []
    ratios = []
    for b in row['actual_bases31']:
        games += [b['game']]*4
        inputs += [[0., 0., 0.], *np.eye(3).tolist()]
        unit, ratio = recovered_unit_outputs(b)
        ratios.append(ratio)
        actual += [b['origin'], *unit.tolist()]
    K.need(len(games) == 124, 'All31 genuine origin and three unit calls')
    result = compare(graph, games, inputs, actual)
    result['uniquely_reconstructed_original_unit_calls'] = 93
    result['minimum_Float32_neighbor_gap_to_stored_Float64_ulp_ratio'] = min(ratios)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ready = read(a.readiness)
    frozen(ready)
    K.need(not a.output.exists() and a.output.resolve().is_relative_to(ROOT/'artifacts/trex'),
           'Fresh read-only study output')
    a.output.mkdir(parents=True)
    started = time.perf_counter()
    old, new = read(OLD/'native-prefix.json'), read(NEW/'native-end-angles.json')
    K.need(old['completed'] and old['pass_prefix_only'] and old['actual_point_queries'] == 26100 and
           len(old['rows']) == 9 and new['diagnostic_completed'] and
           new['pass_new_stream_resource_geometry_prefix_only'] and len(new['rows']) == 10 and
           new['actual_point_queries'] == 15180, 'Actual complete native subjects, not predictions')
    with np.load(FIT/'source-native33-quarters.npz', allow_pickle=False) as z:
        owners, packed, floating = [z[k].copy() for k in ('owner_indices', 'int16_vertices', 'local_vertices')]
    K.need(owners.shape == (1388,) and packed.shape == floating.shape == (1388, 3),
           'Original1388 point inputs and actual owners')
    records = []
    with np.load(OLD/'prefix-clouds.npz', allow_pickle=False) as clouds:
        for i, row in enumerate(old['rows']):
            graph = row['actual_after_bases']['graph']
            record = dict(subject='earlier9', row=i, slot=row['slot'], tick=row['tick'],
                          basis=basis_compare(row, graph), point_sets=[])
            for kind, points in (('packed', packed), ('float_local', floating)):
                record['point_sets'].append(dict(kind=kind, **compare(graph, owners+4, points, clouds[f'row{i}_{kind}'])))
            records.append(record)
    with np.load(NEW/'selected-endpoint-points.npz', allow_pickle=False) as clouds:
        for i, row in enumerate(new['rows']):
            graph = row['after_bases']['graph']
            record = dict(subject='new10', row=i, role=row['role'], slot=row['slot'],
                          tick=row['requested_tick'], basis=basis_compare(row, graph), point_sets=[])
            games = np.asarray([v['game'] for v in row['points']], dtype=np.int32)
            for kind in ('packed', 'float_local'):
                inputs = [v[kind+'_local'] if kind == 'packed' else v['float_local'] for v in row['points']]
                key = row['role']+'_'+row['slot']+'_'+str(round(row['requested_tick']*4))+'_'+kind
                actual = clouds[key]
                K.need(np.array_equal(actual.view(np.uint64), np.asarray([v['actual_'+kind] for v in row['points']]).view(np.uint64)),
                       'Saved actual point JSON/NPZ must retain exactly the same words')
                record['point_sets'].append(dict(kind=kind, **compare(graph, games, inputs, actual)))
            records.append(record)
    checks = [x for r in records for x in (r['basis'], *r['point_sets'])]
    actual_count = sum(x['derived_vectors'] for x in checks)
    bad_words = sum(x['differing_coordinate_words'] for x in checks)
    # Fail-closed domain controls.  These do not execute native code.
    import copy
    graph = new['rows'][-1]['after_bases']['graph']
    rejects = []
    for name, mutate in (
        ('mode0', lambda g: g['nodes']['4'].__setitem__('native_transform_mode', 0)),
        ('animlocks', lambda g: g.__setitem__('is_use_animlocks_bit', True)),
        ('aux_nonzero', lambda g: g['nodes']['4'].__setitem__('native_transform_aux_word', 1)),
        ('missing_node', lambda g: g['nodes'].pop('4')),
        ('parent_cycle', lambda g: g['nodes']['4'].__setitem__('parent', 4)),
        ('bool_cache_word', lambda g: g['nodes']['4']['native_local_matrix_words'].__setitem__(0, True))):
        changed = copy.deepcopy(graph)
        mutate(changed)
        try:
            K.graph_contract(changed)
        except (ValueError, KeyError):
            rejects.append(name)
    K.need(len(rejects) == 6, 'All bounded graph/cache/type negative controls reject')
    result = dict(schema='trex-read-only-derived-point-kernel-saved-native-comparison-v1',
                  completed=True, all_available_saved_call_words_match=bad_words == 0,
                  source_subject_actual_calls=26100+15180, derived_vectors_compared=actual_count,
                  coordinate_words_compared=3*actual_count, differing_coordinate_words=bad_words,
                  records=records, rejected_wrong_graph_or_cache_controls=rejects,
                  actual_zero_output_coordinates=sum(x['actual_zero_coordinates'] for x in checks),
                  actual_negative_zero_output_coordinates=sum(x['actual_negative_zero_coordinates'] for x in checks),
                  basis_unit_original_calls_uniquely_reconstructed=19*93,
                  actual_native_CPU_calls_executed_by_this_study=0,
                  genuine_native_signed_zero_controls=None,
                  native_parser_player_cache_or_geometry_qualification_changed=False,
                  collapsed_world_matrix_or_basis_fitted_prediction_used=False,
                  source_packets_Main_profile_and_all_old_helpers_unchanged=True,
                  derived_full866_qualification_or_budget_approved=False,
                  full866_native_budget=None, seconds=time.perf_counter()-started)
    frozen(ready)
    (a.output/'saved-call-comparison.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')
    K.need(actual_count == 41280 and bad_words == 0, 'Every available real-call comparison remains word exact')
    print(json.dumps({k: v for k, v in result.items() if k != 'records'}))


if __name__ == '__main__':
    main()
