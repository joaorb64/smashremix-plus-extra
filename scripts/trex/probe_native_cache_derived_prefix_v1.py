"""Bounded native playback/cache prefix with explicitly derived mesh points."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex import probe_normalized_native_endpoint_v2 as N
from scripts.trex import point_kernel_f32_v1 as K
from scripts.trex.study_point_kernel_saved_calls_v1 import frozen, read, sha

S, P, F, L, C, D = N.S, N.P, N.F, N.L, N.C, N.D
OLD = ROOT/'artifacts/trex/original-clock-native-prefix-f32-v2'
END = ROOT/'artifacts/trex/normalized-native-endpoint-whole-prefix-v3'
REPLAY = ROOT/'artifacts/trex/native-point-kernel-study-v1/saved-comparison-v1/saved-call-comparison.json'
REPLAY_SHA = '9593965e51370828ff6c78aad6251bf01de81c2f0f8e80f9e49c9bb20356e632'
CONTROLS = ROOT/'artifacts/trex/native-point-kernel-study-v1/native-controls-v1/native-kernel-controls.json'
CONTROLS_SHA = '68803845af95116098491bc78de4e74fb4978f1231cc6a520469386e75abc905'
SCOPES = (('baseline', 'cold', 'IDLE', 0), ('baseline', 'cold', 'FIVE_GUN', 0),
          ('baseline', 'sequential', 'IDLE', 120), ('baseline', 'sequential', 'FIVE_GUN', 4),
          ('normalized', 'sequential', 'IDLE', 4), ('normalized', 'sequential', 'FIVE_GUN', 4))


def strings(graph):
    return {**graph, 'nodes': {str(k): v for k, v in graph['nodes'].items()}}


def prerequisite():
    replay, controls = read(REPLAY), read(CONTROLS)
    K.need(sha(REPLAY) == REPLAY_SHA and replay['completed'] and
           replay['all_available_saved_call_words_match'] and
           replay['derived_vectors_compared'] == 41280 and
           replay['coordinate_words_compared'] == 123840 and
           replay['differing_coordinate_words'] == 0 and
           replay['actual_native_CPU_calls_executed_by_this_study'] == 0,
           'Actual independent replay agreement, no borrowed native-call count')
    K.need(sha(CONTROLS) == CONTROLS_SHA and controls['completed'] and
           controls['pass_native_arithmetic_controls_only'] and
           controls['actual_native_kernel_calls'] == 42 and
           controls['actual_native_negative_zero_outputs'] == 6 and
           controls['actual_native_positive_zero_outputs'] == 46 and
           all(c['actual_words'] == c['derived_words'] for c in controls['cases']),
           'Actual genuine native signed-zero/cancellation controls required')


def subject(ready):
    s = F.subject(ready)
    proof = read(F.NEUTRAL/'native33-neutral-smoke.json')['descriptor_only_seed']
    K.need(sha(F.NEUTRAL/'main.bin') == proof['main_sha256'] and
           sha(F.NEUTRAL/'character.bin') == proof['character_sha256'], 'Exact own descriptor-only seed')
    fighter = N.N.MF.load(F.NEUTRAL/'main.bin', F.NEUTRAL/'character.bin',
                         *proof['main_heads'], proof['character_head'])
    attributes = N.N.JAT.joint_attrs(fighter)
    K.need(attributes['joints'] == 33 and attributes['animlock'] == [0, 0] and
           N.N.MF.f32(fighter.main, fighter.attr) == .25 and
           attributes['setup'] == s['profile']['proposed_setup'] and
           attributes['hidden'] == s['profile']['proposed_hidden_controls_only'],
           'Original actual Main8/33 graph/Size.25, no runtime overrides')
    requests = (F.NEUTRAL/'main_reqlist.txt').read_text().splitlines()
    K.need(requests.pop() == 'END OF REQ LIST', 'Original ordered58 dependency identities')
    with np.load(P.BASE/'source-native33-quarters.npz', allow_pickle=False) as z:
        source = z['source_world'].copy()
    s['source_truth'] = (np.concatenate([source, np.ones((866, 1388, 1))], axis=2) @
                         np.asarray(s['profile']['reference_authoring_to_model']).T)[:, :, :3]
    return s, fighter, requests, attributes


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing shared helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ready = read(a.readiness)
    frozen(ready)
    prerequisite()
    K.need(ready['actual_fresh_cache_derived_prefix'] is None and
           not a.output.exists() and a.output.resolve().is_relative_to(ROOT/'artifacts/trex'),
           'Fresh bounded comparison, no full866 qualification')
    a.output.mkdir(parents=True)
    output = a.output/'native-cache-derived-prefix.json'
    result = dict(schema='trex-bounded-native-cache-derived-mesh-prefix-v1', completed=False,
                  rows=[], cold_entries=[], actual_native_origin_calls=0,
                  actual_native_mesh_point_calls=0, ordinary_updates=0, derived_mesh_vectors=0,
                  compared_saved_real_whole_geometry_rows=0, seconds=None,
                  full866_or_derived_geometry_qualification=False, full866_native_budget=None,
                  native_loop_END_Wait_File_GPU_or_installation_accepted=False)
    arrays, anchors, timings = {}, {}, []
    cpu = None
    started = time.perf_counter()

    def save():
        output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')

    try:
        s, fighter, requests, attributes = subject(ready)
        result['attributes'] = attributes
        result['descriptor_only_seed_not_GBI_File_or_fighter_qualification'] = True
        normalized, new_reference = N.actual_normalized_candidate(ready)
        baseline = read(N.N.ENC/'original-clock-encoded866.json')
        baseline_reference = N.REF.closed_reference()
        old, endpoint = read(OLD/'native-prefix.json'), read(END/'native-end-angles.json')
        rom = L.LoaderRom(P.ROM)
        result['native_format32_dependency'] = L.literal_proof(rom)
        result['native_zero_lock_contract'] = P.zero_lock_native_contract(rom)
        K.code_guard(rom)
        lookup = F.PrimaryLookup(rom.data)
        weighted = sorted(set(map(int, s['owners'])))
        K.need(len(weighted) == 31, 'Actual31 weighted source owners')
        with np.load(OLD/'prefix-clouds.npz', allow_pickle=False) as old_clouds, \
             np.load(END/'selected-endpoint-points.npz', allow_pickle=False) as end_clouds:
            for role, scope, slot, last_quarter in SCOPES:
                info = baseline['clips'][slot] if role == 'baseline' else normalized['clips'][slot]
                path = Path(info['path'])
                K.need(sha(path) == info['sha256'], 'Exact selected complete source-derived packet')
                binary, head = path.read_bytes(), info['internal_head']
                duration, loop = (120, True) if slot == 'IDLE' else (96, False)
                unused, domain = N.N.program_domain(binary, head, duration, loop)
                reference, programs, ends = N.B.clip(binary, head, s['rest'], last_quarter+1)
                expected = (baseline_reference['candidate_'+slot+'_second_cycle_or_finite_hold']
                            if role == 'baseline' else new_reference[slot])
                K.need(np.array_equal(reference.view(np.uint32), expected[:last_quarter+1].view(np.uint32)),
                       'Exact independently qualified byte-F32 reference and actual program domain')
                result['active_phase'] = dict(role=role, scope=scope, slot=slot, phase='real cold constructor/loader/player')
                save()
                clock = time.perf_counter()
                factory = P.C.ConstructorMips
                try:
                    P.C.ConstructorMips = N.EndpointMips
                    cpu, pools, anims, entry = P.install(rom, fighter, requests, 1, binary, head, 8)
                finally:
                    P.C.ConstructorMips = factory
                cpu.map(P.POINT, bytes(16))
                K.need(type(cpu) is N.EndpointMips and not any(pc in cpu.traps for pc in (
                    N.N.PLAYER, 0x800E766C, 0x800EDF24, 0x800ECDE4, 0x800ED3C0,
                    0x800C7840, 0x800C78B8, 0x8000BFE8, 0x8000BB04)),
                    'Native constructor/parser/player/cache/point/math paths remain real and untrapped')
                result['cold_entries'].append(dict(role=role, scope=scope, slot=slot,
                                                   seconds=time.perf_counter()-clock, actual_entry=entry))
                for q in range(last_quarter+1):
                    result['active_phase'] = dict(role=role, scope=scope, slot=slot, quarter=q,
                                                 phase='ordinary native quarter' if q else 'loaded native first state')
                    player_seconds = 0.
                    if q:
                        clock = time.perf_counter()
                        cpu.run(N.N.PLAYER, a0=C.O, limit=700000)
                        player_seconds = time.perf_counter()-clock
                        result['ordinary_updates'] += 1
                    before, check = N.state_check(cpu, pools, anims, entry, domain, reference, programs, q)
                    K.need(check['all_scalar_AObj_cursor_clock_words_exact'] and check['original1e_minus4_comparison'],
                           'All scalar/AObj/cursor/clock/trueNULL state words remain strict')
                    pointers = L.pointers(cpu, pools)
                    origins = []
                    for owner in weighted:
                        game = owner+4
                        result['active_phase'].update(phase='real origin query/cache construction', game=game)
                        clock = time.perf_counter()
                        value = P.native_point(cpu, pointers[game], (0, 0, 0))
                        timings.append((len(result['rows']), 'actual_native_origin', time.perf_counter()-clock))
                        origins.append(value)
                        result['actual_native_origin_calls'] += 1
                    after_origins = L.state(cpu, pools, anims)
                    graph = strings(after_origins['graph'])
                    K.graph_contract(graph)  # Fails on actual mode/cache/domain gaps; never writes them.
                    for game, node in after_origins['graph']['nodes'].items():
                        actual = F.local_from_snapshot(node)
                        primary = F.local_matrix(D.words(node['local_TRS_words']), lookup)
                        K.need(np.array_equal(np.asarray(actual, np.float32).view(np.uint32),
                                              np.asarray(primary, np.float32).view(np.uint32)),
                               'Actual native cached affine words must match unchanged independent primary')
                        K.need(all(node[k] == before['graph']['nodes'][game][k] for k in N.N.STATE_KEYS),
                               'Origin/cache calls may not mutate graph/TRS/program/AObj/clock')
                    derived_origins = K.replay(graph, np.asarray(weighted, np.int32)+4,
                                               np.zeros((31, 3), np.float32))
                    actual_origins = np.asarray(origins, np.float32)
                    K.need(np.array_equal(derived_origins.view(np.uint32), actual_origins.view(np.uint32)),
                           'Every frame31 real origin results must match derived words, including signedzero')
                    clock = time.perf_counter()
                    clouds = {kind: K.replay(graph, s['owners']+4, values).astype(np.float64)
                              for kind, values in (('packed', s['packed']), ('float_local', s['floating']))}
                    derived_seconds = time.perf_counter()-clock
                    # Float64 promotion preserves original native-output arithmetic in D.metrics.
                    source_index = (0 if slot == 'IDLE' else 481)+q
                    target = s['source_truth'][source_index]
                    metrics = D.metrics(clouds['packed'], clouds['float_local'], target, s['owners'], s['support'])
                    if role not in anchors:
                        K.need(slot == 'IDLE' and q == 0, 'Actual role Idle0 support anchor first')
                        anchors[role] = {side: clouds['packed'][ids].copy() for side, ids in s['support'].items()}
                    sole = {side: float(np.abs(clouds['packed'][ids, 1]-target[ids, 1]).max())*.25
                            for side, ids in s['support'].items()}
                    drift = {side: float(np.linalg.norm(clouds['packed'][ids]-anchors[role][side], axis=1).max())*.25/
                             s['profile']['world_units_per_source_unit'] for side, ids in s['support'].items()}
                    K.need(metrics['predicted_row_world2_only'] and metrics['body_floor_world'] >= -.02 and
                           max(sole.values()) <= 2. and max(drift.values()) <= 2e-5,
                           'Derived full1388 prefix violates unchanged source/geometry/floor/sole/support bounds')
                    compared = None
                    if role == 'baseline':
                        matches = [(i, r) for i, r in enumerate(old['rows'])
                                   if (r['scope'], r['slot'], r['tick']) == (scope, slot, q/4)]
                        if matches:
                            K.need(len(matches) == 1, 'Unique exact historical row identity')
                            i, saved = matches[0]
                            compared = saved['actual_after_bases']['graph']
                            for kind in clouds:
                                K.need(np.array_equal(clouds[kind].astype(np.float32).view(np.uint32),
                                                      old_clouds[f'row{i}_{kind}'].astype(np.float32).view(np.uint32)),
                                       'Fresh native-cache-derived cloud must match real saved whole1388 words')
                    elif q == 0:
                        saved = next(r for r in endpoint['rows'] if r['role'] == 'normalized' and
                                     r['slot'] == slot and r['requested_tick'] == 0.)
                        compared = saved['after_bases']['graph']
                        for kind in clouds:
                            K.need(np.array_equal(clouds[kind].astype(np.float32).view(np.uint32),
                                                  end_clouds[f'normalized_{slot}_0_{kind}'].astype(np.float32).view(np.uint32)),
                                   'New-packet cold anchor must match actual saved complete geometry words')
                    if compared is not None:
                        for game, node in graph['nodes'].items():
                            K.need(node['native_local_matrix_words'] == compared['nodes'][game]['native_local_matrix_words'] and
                                   node['parent'] == compared['nodes'][game]['parent'],
                                   'Actual native local-cache/parent words at defined same clock must match saved authority')
                        result['compared_saved_real_whole_geometry_rows'] += 1
                    after = L.state(cpu, pools, anims)
                    K.need(after == after_origins, 'Derived calculations must not mutate any native state or cache')
                    index = len(result['rows'])
                    for kind, cloud in clouds.items():
                        arrays[f'row{index}_{kind}'] = cloud.astype(np.float32)
                    arrays[f'row{index}_actual_origin_words'] = actual_origins.view(np.uint32).copy()
                    result['rows'].append(dict(role=role, scope=scope, slot=slot, quarter=q, tick=q/4,
                        scalar_state=check, before=before, actual_after_origin_queries=after_origins,
                        actual_native_origin_calls=31, actual_native_mesh_calls=0, derived_mesh_vectors=2776,
                        derived_metrics=metrics, source_sole_absolute_Y_world_delta=sole,
                        source_support_drift_source_units=drift, exact_saved_real_whole_geometry_comparison=compared is not None,
                        player_seconds=player_seconds, derived_seconds=derived_seconds,
                        all_actual_origin_words_match=True, all_native_state_unchanged_by_derived_calculation=True))
                    result['derived_mesh_vectors'] += 2776
                    save()
        K.need((len(result['rows']), len(result['cold_entries']), result['ordinary_updates'],
                result['actual_native_origin_calls'], result['derived_mesh_vectors'],
                result['compared_saved_real_whole_geometry_rows']) == (138, 6, 132, 4278, 383088, 11),
               'Exact bounded prefix counts, not full866 or old-row union')
        np.savez_compressed(a.output/'derived-prefix-clouds.npz', **arrays)
        np.savez_compressed(a.output/'actual-origin-query-timings.npz',
                            row=np.asarray([x[0] for x in timings]), seconds=np.asarray([x[2] for x in timings]))
        frozen(ready)
        result.update(completed=True, pass_bounded_method_comparison_only=True, seconds=time.perf_counter()-started,
                      actual_replay_sha256=REPLAY_SHA, actual_native_edge_controls_sha256=CONTROLS_SHA,
                      actual_cloud_archive_sha256=sha(a.output/'derived-prefix-clouds.npz'),
                      actual_origin_timing_archive_sha256=sha(a.output/'actual-origin-query-timings.npz'),
                      helper_sha256=sha(__file__), actual_readiness_sha256=sha(a.readiness),
                      no_matrix_cache_type_result_or_pose_forcing=True)
        save()
    except BaseException as error:
        actual = getattr(error, 'actual_constructor_cpu', None) or cpu
        if actual is not None:
            result['fault_context_before_any_cleanup'] = (getattr(error, 'actual_pre_restore_fault_context', None) or
                getattr(actual, 'actual_fault_context', None) or N.N.fault_context(actual, 'native-cache prefix before cleanup'))
        result['exception'] = traceback.format_exc()
        result['seconds'] = time.perf_counter()-started
        try:
            save()
        except BaseException:
            error.add_note('Secondary diagnostic-save failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
