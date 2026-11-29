"""Held full native playback/cache study; mesh points are explicitly derived."""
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
from scripts.trex import probe_native_cache_derived_prefix_v1 as V
from scripts.trex.study_point_kernel_saved_calls_v1 import frozen, read, sha
K, N, S, P, F, L, C, D = V.K, V.N, V.S, V.P, V.F, V.L, V.C, V.D
PREFIX = ROOT/'artifacts/trex/native-cache-derived-prefix-v1/native-cache-derived-prefix.json'
PREFIX_SHA = '1f2e7441e7ca2ed9e232e46155d1ca276e29b87ae50dd210a0f7d959f9ff7516'
EXPECTED = dict(states=1362, unique_source_samples=866, ordinary_updates=1360,
                genuine_origin_calls=42222, derived_mesh_vectors=3780912, cold_entries=2)


def approvals(ready):
    K.need(ready['actual_measured_prefix_root_review_sha256'] is not None and
           ready['actual_full_budget_approval_sha256'] is not None and
           ready['full_preparation_readiness_sha256'] is not None and
           ready['approved_full_timeout_seconds'] == 4800,
           'Held for actual measured-prefix review and exact full budget approval')
    prefix_path = ROOT/ready['actual_measured_prefix_root_review_path']
    prefix_review = read(prefix_path)
    K.need(sha(prefix_path) == ready['actual_measured_prefix_root_review_sha256'] and
           all(prefix_review[k] == v for k, v in ready['required_measured_prefix_review_fields'].items()),
           'Actual bounded-prefix review, not future full acceptance')
    budget_path = ROOT/ready['actual_full_budget_approval_path']
    budget = read(budget_path)
    K.need(sha(ROOT/ready['full_preparation_readiness_path']) == ready['full_preparation_readiness_sha256'],
           'Immutable reviewed preparation; final approval does not circularly pin its own launch readiness')
    required = dict(schema='trex-root-full1362-native-cache-derived-budget-approval-v1',
                    actual_prefix_sha256=PREFIX_SHA, actual_full_helper_sha256=sha(__file__),
                    approved_timeout_seconds=4800, approved_scope=EXPECTED,
                    accepted_for_one_fresh_full_execution=True,
                    native_all_mesh_calls_or_File_GPU_adoption_accepted=False)
    K.need(sha(budget_path) == ready['actual_full_budget_approval_sha256'] and
           all(budget[k] == v for k, v in required.items()) and
           budget['actual_prefix_review_sha256'] == ready['actual_measured_prefix_root_review_sha256'] and
           budget['preparation_readiness_sha256'] == ready['full_preparation_readiness_sha256'],
           'Separate actual approval of immutable helper/preparation and bounded4800 scope')
    prefix = read(PREFIX)
    K.need(sha(PREFIX) == PREFIX_SHA and prefix['completed'] and
           prefix['pass_bounded_method_comparison_only'] and len(prefix['rows']) == 138 and
           prefix['ordinary_updates'] == 132 and prefix['actual_native_origin_calls'] == 4278 and
           prefix['actual_native_mesh_point_calls'] == 0 and
           prefix['derived_mesh_vectors'] == 383088 and
           prefix['compared_saved_real_whole_geometry_rows'] == 11,
           'Actual measured method prefix, no reused rows or counter projection')


def source_index(slot, quarter):
    if slot == 'IDLE':
        return quarter if quarter <= 480 else quarter-480
    return 481+min(quarter, 384)


def signature(nodes):
    return {str(g): dict(parent=n['parent'], local_TRS_words=n['local_TRS_words'],
                         native_local_matrix_words=n['native_local_matrix_words'])
            for g, n in nodes.items()}


def typed_bases(nodes, typed):
    return np.asarray([h@typed.rest_inverse[i]@F.local_from_snapshot(nodes[i+4])@hi
                       for i, (h, hi) in enumerate(typed.transforms)])


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing resource helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ready = read(a.readiness)
    frozen(ready)
    V.prerequisite()
    approvals(ready)
    K.need(ready['actual_full1362_result'] is None and not a.output.exists() and
           a.output.resolve().is_relative_to(ROOT/'artifacts/trex'),
           'One fresh full method study, no historical-row union')
    a.output.mkdir(parents=True)
    output = a.output/'native-cache-derived-full.json'
    raw = a.output/'actual-native-frame-records.jsonl'
    result = dict(schema='trex-full1362-native-cache-derived-mesh-study-v1', completed=False,
                  rows=[], cold_entries=[], source_sample_identities=[], actual_native_origin_calls=0,
                  actual_native_mesh_point_calls=0, ordinary_updates=0, derived_mesh_vectors=0,
                  second_Idle_period_rows=0, finite_post_END_rows=0, quiet_return_rows=0,
                  actual_native_matrix_frames=0, native_all_mesh_point_calls_performed=False,
                  File_display_GBI_Wait_entry_physics_GPU_or_installation_accepted=False,
                  old_naive_all_call_full866_executed=False)
    arrays = {'slot': [], 'quarter': [], 'source_index': [], 'actual_local_matrix_words': [],
              'actual_origin_words': [], 'derived_packed': [], 'derived_float_local': []}
    timing = {'row': [], 'game': [], 'origin_seconds': [], 'player_seconds': [], 'derived_seconds': []}
    loop, idle_anchor = {}, None
    seen = set()
    cpu = None
    started = time.perf_counter()

    def save():
        output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')

    try:
        s, fighter, requests, attributes = V.subject(ready)
        normalized, references = N.actual_normalized_candidate(ready)
        result['attributes'] = attributes
        result['descriptor_only_seed_not_GBI_File_or_fighter_qualification'] = True
        rom = L.LoaderRom(P.ROM)
        result['native_format32_dependency'] = L.literal_proof(rom)
        result['native_zero_lock_contract'] = P.zero_lock_native_contract(rom)
        K.code_guard(rom)
        lookup = F.PrimaryLookup(rom.data)
        weighted = sorted(set(map(int, s['owners'])))
        K.need(len(weighted) == 31, 'All actual31 weighted owners')
        author = read(ROOT/'artifacts/trex/source-motion-v3/authoring.json')
        rig = author['preserved_assets']['rigs']['TrexAuthoringRig43']
        typed = N.SourceReturnObserver(s['profile']['joints'], np.asarray(s['profile']['candidate_authoring_to_model']),
                                       np.asarray(rig['world']), {n: np.asarray(b['matrix']) for n, b in rig['bones'].items()})
        with raw.open('a', encoding='utf-8', newline='\n') as stream:
            for slot, count in (('IDLE', 961), ('FIVE_GUN', 401)):
                clip = normalized['clips'][slot]
                path = Path(clip['path'])
                K.need(sha(path) == clip['sha256'], 'Exact actual normalized complete packet')
                binary, head = path.read_bytes(), clip['internal_head']
                duration, is_loop = (120, True) if slot == 'IDLE' else (96, False)
                unused, domain = N.N.program_domain(binary, head, duration, is_loop)
                reference, programs, ends = N.B.clip(binary, head, s['rest'], count)
                K.need(reference.shape == (count, 33, 9) and
                       np.array_equal(reference.view(np.uint32), references[slot].view(np.uint32)),
                       'Complete independently qualified byte-F32 two-cycle/finite-hold reference')
                if slot == 'FIVE_GUN':
                    K.need(set(ends.values()) == {384}, 'Actual finite96 END, never a Wait callback')
                result['active_phase'] = dict(slot=slot, phase='actual cold constructor/loader/first player')
                save()
                factory = P.C.ConstructorMips
                clock = time.perf_counter()
                try:
                    P.C.ConstructorMips = N.EndpointMips
                    cpu, pools, anims, entry = P.install(rom, fighter, requests, 1, binary, head, 8)
                finally:
                    P.C.ConstructorMips = factory
                cpu.map(P.POINT, bytes(16))
                K.need(type(cpu) is N.EndpointMips and not any(pc in cpu.traps for pc in (
                    N.N.PLAYER, 0x800E766C, 0x800EDF24, 0x800ECDE4, 0x800ED3C0,
                    0x800C7840, 0x800C78B8, 0x8000BFE8, 0x8000BB04)),
                    'Native parser/player/cache/point/trig/constructor paths cannot be replaced')
                result['cold_entries'].append(dict(slot=slot, seconds=time.perf_counter()-clock, actual_entry=entry))
                for q in range(count):
                    index = len(result['rows'])
                    result['active_phase'] = dict(slot=slot, quarter=q, phase='ordinary native player' if q else 'actual loaded0')
                    player_seconds = 0.
                    if q:
                        clock = time.perf_counter()
                        cpu.run(N.N.PLAYER, a0=C.O, limit=700000)
                        player_seconds = time.perf_counter()-clock
                        result['ordinary_updates'] += 1
                    before, check = N.state_check(cpu, pools, anims, entry, domain, reference, programs, q)
                    result['active_row'] = dict(slot=slot, quarter=q, actual_before=before, independent_byte_check=check)
                    K.need(check['all_scalar_AObj_cursor_clock_words_exact'] and check['original1e_minus4_comparison'],
                           'Every native scalar/AObj/cursor/clock/NULL/root state must remain exact')
                    pointers = L.pointers(cpu, pools)
                    origins = []
                    for owner in weighted:
                        game = owner+4
                        result['active_phase'].update(phase='genuine native origin/cache construction', game=game)
                        clock = time.perf_counter()
                        origins.append(P.native_point(cpu, pointers[game], (0, 0, 0)))
                        timing['row'].append(index)
                        timing['game'].append(game)
                        timing['origin_seconds'].append(time.perf_counter()-clock)
                        result['actual_native_origin_calls'] += 1
                    after_origins = L.state(cpu, pools, anims)
                    graph = V.strings(after_origins['graph'])
                    result['active_row']['actual_after_origins'] = after_origins
                    K.graph_contract(graph)
                    for game, node in after_origins['graph']['nodes'].items():
                        actual = F.local_from_snapshot(node)
                        primary = F.local_matrix(D.words(node['local_TRS_words']), lookup)
                        K.need(np.array_equal(np.asarray(actual, np.float32).view(np.uint32),
                                              np.asarray(primary, np.float32).view(np.uint32)),
                               'Raw actual cached affine words / unchanged primary must remain exact at every frame')
                        K.need(all(node[k] == before['graph']['nodes'][game][k] for k in N.N.STATE_KEYS),
                               'Native origins/cache construction may not mutate graph/TRS/AObjs/cursors/clocks')
                    actual_origins = np.asarray(origins, np.float32)
                    derived_origins = K.replay(graph, np.asarray(weighted, np.int32)+4, np.zeros((31, 3), np.float32))
                    K.need(np.array_equal(actual_origins.view(np.uint32), derived_origins.view(np.uint32)),
                           'Every real origin word, including sign of zero, must equal the proven kernel')
                    clock = time.perf_counter()
                    clouds = {kind: K.replay(graph, s['owners']+4, values).astype(np.float64)
                              for kind, values in (('packed', s['packed']), ('float_local', s['floating']))}
                    derived_seconds = time.perf_counter()-clock
                    target_index = source_index(slot, q)
                    target = s['source_truth'][target_index]
                    seen.add(target_index)
                    metrics = D.metrics(clouds['packed'], clouds['float_local'], target, s['owners'], s['support'])
                    nodes = after_origins['graph']['nodes']
                    current_signature = signature(nodes)
                    if idle_anchor is None:
                        K.need(slot == 'IDLE' and q == 0, 'Actual native Idle0 is the sole anchor')
                        idle_anchor = dict(signature=current_signature,
                                           packed=clouds['packed'].copy(), float_local=clouds['float_local'].copy(),
                                           typed_bases=typed_bases(nodes, typed))
                    sole = {side: float(np.abs(clouds['packed'][ids, 1]-target[ids, 1]).max())*.25
                            for side, ids in s['support'].items()}
                    drift = {side: float(np.linalg.norm(clouds['packed'][ids]-idle_anchor['packed'][ids], axis=1).max())*.25/
                             s['profile']['world_units_per_source_unit'] for side, ids in s['support'].items()}
                    result['active_row']['derived_metrics'] = metrics
                    K.need(metrics['predicted_row_world2_only'] and metrics['body_floor_world'] >= -.02 and
                           max(sole.values()) <= 2. and max(drift.values()) <= 2e-5,
                           'Original full1388 world2/floor/sole/source-support bounds, no error subtraction')
                    period_match, boundary = False, None
                    if slot == 'IDLE':
                        if q < 480:
                            loop[q] = dict(signature=current_signature, packed=clouds['packed'].copy(),
                                           float_local=clouds['float_local'].copy())
                        else:
                            # Loop boundaries480/960 are equivalent to source0/120;
                            # parser/AObj state is checked independently above, not forced periodic.
                            previous = loop[q-480] if q < 960 else loop[0]
                            K.need(current_signature == previous['signature'] and
                                   all(np.array_equal(clouds[k].astype(np.float32).view(np.uint32),
                                                      previous[k].astype(np.float32).view(np.uint32))
                                       for k in ('packed', 'float_local')),
                                   'Actual second native Idle period requires word-exact scalar/cache/surface repeats')
                            period_match = True
                            if q > 480:
                                result['second_Idle_period_rows'] += 1
                    elif q == 0:
                        K.need(current_signature == idle_anchor['signature'] and
                               all(np.array_equal(clouds[k].astype(np.float32).view(np.uint32),
                                                  idle_anchor[k].astype(np.float32).view(np.uint32))
                                   for k in ('packed', 'float_local')),
                               'All34 cold local TRS/cache words and whole1388 crossclip joins exact')
                    if (slot == 'IDLE' and q in (0, 480, 960)) or (slot == 'FIVE_GUN' and (q == 0 or q >= 320)):
                        # Finite raw angles retain their authored windings.  Equality
                        # here is actual local matrices/surfaces, not scalar-angle rewriting.
                        K.need(all(current_signature[g]['native_local_matrix_words'] ==
                                   idle_anchor['signature'][g]['native_local_matrix_words'] for g in current_signature) and
                               all(np.array_equal(clouds[k].astype(np.float32).view(np.uint32),
                                                  idle_anchor[k].astype(np.float32).view(np.uint32))
                                   for k in ('packed', 'float_local')),
                               'Every actual quiet/end/loop return keeps all34 cached matrices and whole surface exact')
                        delta = np.abs(typed_bases(nodes, typed)-idle_anchor['typed_bases'])
                        rotation, translation = float(delta[:, :3, :3].max()), float(delta[:, :3, 3].max())
                        surface = (float(np.linalg.norm(clouds['packed']-idle_anchor['packed'], axis=1).max())*.25/
                                   s['profile']['world_units_per_source_unit'])
                        K.need(max(rotation, translation, surface) <= 2e-5,
                               'Original typed local-source rotation/scale/translation/surface2e-5 return')
                        boundary = dict(local_source_rotation_scale_dimensionless=rotation,
                                        local_source_translation_source_units=translation,
                                        packed_surface_source_units=surface, original2e_minus5_pass=True)
                        if slot == 'FIVE_GUN' and q >= 320:
                            result['quiet_return_rows'] += 1
                    if slot == 'FIVE_GUN' and q >= 384:
                        K.need(check['expected_ended_programs'] == len(programs),
                               'Every actual finite native program must reach its independently decoded END')
                        if q > 384:
                            result['finite_post_END_rows'] += 1
                    after = L.state(cpu, pools, anims)
                    K.need(after == after_origins, 'Derived calculation must not mutate any native state/cache')
                    frame = dict(slot=slot, quarter=q, tick=q/4, source_index=target_index,
                                 source_reference_repeated=q > (480 if slot == 'IDLE' else 384),
                                 actual_scalar_state=check, actual_before_cache_modes={g: n['native_transform_mode']
                                     for g, n in before['graph']['nodes'].items()},
                                 actual_after_origin_queries=after_origins, actual_origin_words=actual_origins.view(np.uint32).tolist(),
                                 actual_native_origin_calls=31, actual_native_mesh_calls=0, derived_mesh_vectors=2776,
                                 all_real_origin_words_exact=True, all_native_cache_primary_words_exact=True,
                                 derived_metrics=metrics, source_sole_absolute_Y_world_delta=sole,
                                 source_support_drift_source_units=drift, second_period_match=period_match,
                                 typed_boundary_return=boundary, native_state_unchanged_by_derived=True,
                                 player_seconds=player_seconds, derived_seconds=derived_seconds)
                    stream.write(json.dumps(frame, allow_nan=False, separators=(',', ':'))+'\n')
                    stream.flush()
                    arrays['slot'].append(slot)
                    arrays['quarter'].append(q)
                    arrays['source_index'].append(target_index)
                    arrays['actual_local_matrix_words'].append([nodes[g]['native_local_matrix_words'] for g in [0, *range(4, 37)]])
                    arrays['actual_origin_words'].append(actual_origins.view(np.uint32).copy())
                    arrays['derived_packed'].append(clouds['packed'].astype(np.float32))
                    arrays['derived_float_local'].append(clouds['float_local'].astype(np.float32))
                    timing['player_seconds'].append(player_seconds)
                    timing['derived_seconds'].append(derived_seconds)
                    result['rows'].append(dict(slot=slot, quarter=q, source_index=target_index,
                        TOTAL=metrics['predicted_TOTAL'], motion=metrics['predicted_motion'], floor=metrics['body_floor_world'],
                        maximum_sole=max(sole.values()), maximum_source_support_drift=max(drift.values()),
                        all_scalar_words_exact=True, native_origins=31, derived_mesh_vectors=2776,
                        period_match=period_match, typed_return=boundary))
                    result['actual_native_matrix_frames'] += 1
                    result['derived_mesh_vectors'] += 2776
                    result['active_row'] = None
                    if q % 16 == 0 or q+1 == count:
                        save()
        actual = dict(states=len(result['rows']), unique_source_samples=len(seen),
                      ordinary_updates=result['ordinary_updates'], genuine_origin_calls=result['actual_native_origin_calls'],
                      derived_mesh_vectors=result['derived_mesh_vectors'], cold_entries=len(result['cold_entries']))
        K.need(actual == EXPECTED and seen == set(range(866)) and result['actual_native_matrix_frames'] == 1362 and
               result['second_Idle_period_rows'] == 480 and result['finite_post_END_rows'] == 16 and
               result['quiet_return_rows'] == 81 and result['actual_native_mesh_point_calls'] == 0,
               'Complete fresh1362 states/866 unique source rows/loop/END/real-vs-derived counts')
        dtypes = dict(slot='U8', quarter=np.int16, source_index=np.int16,
                      actual_local_matrix_words=np.uint32, actual_origin_words=np.uint32,
                      derived_packed=np.float32, derived_float_local=np.float32)
        np.savez_compressed(a.output/'native-cache-derived-clouds.npz',
                            **{k: np.asarray(v, dtype=dtypes[k]) for k, v in arrays.items()})
        np.savez_compressed(a.output/'native-cache-derived-timings.npz', **{k: np.asarray(v) for k, v in timing.items()})
        frozen(ready)
        result.update(completed=True, pass_full_native_cache_derived_method_only=True,
                      source_sample_identities=sorted(seen), unique_source_samples=866,
                      actual_raw_frame_records_sha256=sha(raw),
                      actual_cloud_archive_sha256=sha(a.output/'native-cache-derived-clouds.npz'),
                      actual_timing_archive_sha256=sha(a.output/'native-cache-derived-timings.npz'),
                      actual_prefix_sha256=PREFIX_SHA, actual_prefix_review_sha256=ready['actual_measured_prefix_root_review_sha256'],
                      actual_budget_approval_sha256=ready['actual_full_budget_approval_sha256'],
                      actual_readiness_sha256=sha(a.readiness), helper_sha256=sha(__file__),
                      seconds=time.perf_counter()-started, no_reload_cache_pose_AObj_head_or_result_forcing=True,
                      all_unique_source_geometry_predicates_and_native_loop_END_holds_pass=True)
        save()
    except BaseException as error:
        actual_cpu = getattr(error, 'actual_constructor_cpu', None) or cpu
        if actual_cpu is not None:
            result['fault_before_any_cleanup'] = (getattr(error, 'actual_pre_restore_fault_context', None) or
                getattr(actual_cpu, 'actual_fault_context', None) or N.N.fault_context(actual_cpu, 'full native-cache study before cleanup'))
        result['exception'] = traceback.format_exc()
        result['seconds'] = time.perf_counter()-started
        try:
            save()
        except BaseException:
            error.add_note('Secondary full native-cache diagnostic-save failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
