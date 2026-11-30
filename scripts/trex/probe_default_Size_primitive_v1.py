"""Held own33 native Size fragment; explicitly not a full actor lifecycle."""
import argparse
import copy
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex import probe_native_cache_derived_prefix_v1 as V
from scripts.trex.study_point_kernel_saved_calls_v1 import frozen, read, sha
K, N, S, P, F, L, C, D = V.K, V.N, V.S, V.P, V.F, V.L, V.C, V.D
INVENTORY = ROOT/'artifacts/trex/actor-lifecycle-Size-preparation-v1/actor-Size-path.json'
INVENTORY_SHA = '994601d18f76a5328635b636214360a2c382e770ef8239c5900bfba6c630d001'
DESC = 0x81260000
SELECTED = (0, 1, 4)
OBSERVED_ENTRIES = dict(native_init_position_Size=0x800D7C94, native_Size_base=0x8050C9DC,
                        native_color_init=0x80510810, native_Size_caller=0x800E2068,
                        native_Size_adjust=0x8050C8E4, native_player_cache_invalidation=0x800EB648)


class SizeMips(N.EndpointMips):
    """Read-only first-fetch observation, retaining inherited native execution."""
    def __init__(self, *a, **k):
        self.Size_entry_counts = {name: 0 for name in OBSERVED_ENTRIES}
        super().__init__(*a, **k)

    def read(self, address, size=4, *, instruction=False):
        value = super().read(address, size, instruction=instruction)
        if instruction and not self.end_inside_ordinary:
            for name, pc in OBSERVED_ENTRIES.items():
                if address == pc:
                    self.Size_entry_counts[name] += 1
        return value


def body_proof(ready):
    K.need(ready['actual_full1362_result_sha256'] is not None and
           ready['actual_full1362_root_review_sha256'] is not None,
           'Held for actual full native-cache/derived-mesh body result and scoped root review')
    p, r = ROOT/ready['actual_full1362_result_path'], ROOT/ready['actual_full1362_root_review_path']
    data, review = read(p), read(r)
    K.need(sha(p) == ready['actual_full1362_result_sha256'] and
           sha(r) == ready['actual_full1362_root_review_sha256'] and
           all(review[k] == v for k, v in ready['required_full1362_root_fields'].items()) and
           data['completed'] and data['pass_full_native_cache_derived_method_only'] and
           len(data['rows']) == 1362 and data['unique_source_samples'] == 866 and
           data['ordinary_updates'] == 1360 and data['actual_native_origin_calls'] == 42222 and
           data['derived_mesh_vectors'] == 3780912 and data['actual_native_mesh_point_calls'] == 0,
           'Exact actual body-method scope, never File/actor/GPU acceptance')


def Size_root_observer_entry(entry, own_Size):
    """Declared expected root contract only; no CPU/snapshot observation is edited.

    Native Size is a system scale on animation-NULL TopN. The unchanged generic
    byte-state observer is reused with this explicit mathematical expectation.
    All33 body rest/NULL/program expectations remain the original actual entry.
    """
    K.need(own_Size == .25, 'This primitive measures only the chosen exact Size.25')
    expected = copy.deepcopy(entry)
    old = entry['loaded_before_first_player']['graph']['nodes'][0]['local_TRS_words']
    K.need(old[6:] == [0x3F800000]*3 and old[3:6] == [0]*3,
           'Actual old unscaled origin-root premise, no silent position/facing normalization')
    expected['loaded_before_first_player']['graph']['nodes'][0]['local_TRS_words'] = old[:6]+[0x3E800000]*3
    return expected


def native_Size_fragment(cpu, inventory, attributes):
    for row in inventory['actual_native_code'].values():
        K.need(sha_bytes(cpu.rom.block(row['start'], row['end_exclusive']-row['start'])) == row['sha256'],
               'Exact captured native actor-Size code, not freshly assembled/current output')
    copied = {}
    for name, row in inventory['actual_private_copy_tables'].items():
        raw = bytes.fromhex(row['hex'])
        K.need(cpu.rom.block(row['address'], row['length']) == raw and
               sha_bytes(raw) == row['sha256'] and cpu.region(row['address'], row['length']) is None,
               'Exact nonoverlapping private copy of recorded Size/color/Kirby table')
        cpu.map(row['address'], raw)
        copied[name] = row
    table = copied['Size.multiplier_table']['address']
    K.need([cpu.read(table+0x30+i*4) for i in range(4)] == [0]*4 and
           [cpu.read(copied['CharEnvColor.override_table']['address']+0x20+i*4) for i in range(4)] == [0]*4,
           'Declared captured NORMAL match/color state, no fake screen lookup')
    K.need(cpu.read(C.FP+0xD, 1) == 0 and cpu.read(C.FP+8) == 0x35,
           'Explicit existing fixture port0/template kind35 only, no own fighter-ID claim')
    K.need(cpu.read(C.FP+0x9C8) == C.MAIN+attributes and cpu.read(C.MAIN+attributes) == 0x3E800000,
           'Actual own Main attributes and exact chosen Size, no donor/default substitution')
    K.need(cpu.region(DESC, 36) is None, 'No descriptor/event/script arena overlap')
    desc = bytearray(36)
    struct.pack_into('>I', desc, 0x20, 28)  # Declared unused copy-kind NONE, native immediate3406001C.
    cpu.map(DESC, desc)
    before = L.state(cpu, cpu.trex_Size_pools, cpu.trex_Size_anims)
    pointer = L.pointers(cpu, cpu.trex_Size_pools)[0]
    cpu.r[16], cpu.r[3], cpu.r[10], cpu.r[6] = C.O, C.FP, DESC, C.MAIN+attributes
    cpu.run(0x800D7C94, stop_at=0x800D7CD8, limit=160000)
    K.need([cpu.read(pointer+0x40+i*4) for i in range(3)] == [0x3E800000]*3 and
           cpu.read(table+0x10) == 0x3E800000 and
           cpu.read(table) == 0x3F800000,
           'Native own attribute Size/base table exactly.25 and normal multiplier1, applied once')
    cpu.r[17] = C.FP
    cpu.run(0x800E2068, stop_at=0x800E2070, limit=160000)
    K.need([cpu.read(pointer+0x40+i*4) for i in range(3)] == [0x3E800000]*3,
           'Actual compiled Size-adjust caller keeps exact chosen default scale')
    K.need([cpu.read(C.FP+o) for o in (0xB0, 0xB4, 0xB8, 0xBC, 0xC4, 0xC8)] ==
           [cpu.read(C.MAIN+attributes+o) for o in (0x9C, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0)],
           'Native retained ECB/ledge arithmetic uses factor1; this does not establish source fit')
    K.need(bytes(cpu.read(DESC+i, 1) for i in range(36)) == bytes(desc),
           'Native fragment consumes the declared descriptor without altering it')
    after = L.state(cpu, cpu.trex_Size_pools, cpu.trex_Size_anims)
    for game, node in after['graph']['nodes'].items():
        old = before['graph']['nodes'][game]
        if game == 0:
            expected_root = {**old, 'local_TRS_words': old['local_TRS_words'][:6]+[0x3E800000]*3}
            K.need(node == expected_root,
                   'Only declared native system root scale changed')
        else:
            K.need(node == old, 'Native Size fragment may not alter any body/NULL/AObj/cache record')
    for name, row in copied.items():
        allowed = ({0, 0x10} if name == 'Size.multiplier_table' else
                   {0} if name in ('CharEnvColor.override_table', 'KirbyHats.magic_hat_on',
                                  'KirbyHats.taunt_loses_power') else set())
        raw = bytes.fromhex(row['hex'])
        K.need(all(cpu.read(row['address']+off) == int.from_bytes(raw[off:off+4], 'big')
                   for off in range(0, len(raw), 4) if off not in allowed),
               'Every other port/state/table word remains original, not just its first cells')
    K.need(cpu.read(copied['CharEnvColor.override_table']['address']) == 0 and
           cpu.read(copied['KirbyHats.magic_hat_on']['address']) == 1 and
           cpu.read(copied['KirbyHats.taunt_loses_power']['address']) == 1 and
           all(cpu.Size_entry_counts[name] == 1 for name in OBSERVED_ENTRIES
               if name != 'native_player_cache_invalidation') and
           cpu.Size_entry_counts['native_player_cache_invalidation'] == 1,
           'Actual recorded normal-state Size/color/Kirby side effects and single native entries')
    return dict(before=before, after=after, native_scale_words=[cpu.read(pointer+0x40+i*4) for i in range(3)],
                native_base_multiplier_word=cpu.read(table+0x10),
                native_normal_multiplier_word=cpu.read(table),
                actual_native_entry_counts=dict(cpu.Size_entry_counts),
                actual_retained_ECB_words=[cpu.read(C.FP+o) for o in (0xB0, 0xB4, 0xB8, 0xBC, 0xC4, 0xC8)],
                retained_ECB_arithmetic_not_source_fit_or_physics_acceptance=True,
                native_Kirby_toggle_cells={n: cpu.read(row['address']) for n, row in copied.items() if n.startswith('KirbyHats.')})


def sha_bytes(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing resource helper/lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    ready = read(a.readiness)
    frozen(ready)
    body_proof(ready)
    V.prerequisite()
    inventory = read(INVENTORY)
    K.need(sha(INVENTORY) == INVENTORY_SHA and inventory['completed'] and not inventory['actual_native_execution'],
           'Exact source-specific actor/Size code/table inventory')
    K.need(ready['actual_default_Size_primitive'] is None and not a.output.exists() and
           a.output.resolve().is_relative_to(ROOT/'artifacts/trex'), 'Fresh bounded Size-only output')
    a.output.mkdir(parents=True)
    output = a.output/'native-default-Size.json'
    result = dict(schema='trex-own33-native-default-Size-primitive-v1', completed=False, cases=[], rows=[],
                  ordinary_updates=0, scalar_states=0, actual_origin_calls=0, actual_mesh_point_calls=0,
                  derived_mesh_vectors=0, own_compiled_fighter_ID=None,
                  full_actor_lifecycle_foot_item_hurtbox_physics_File_GPU_or_installation=False)
    cpu = None
    arrays, world_anchor = {}, None
    started = time.perf_counter()

    def save():
        S.write(output, result)

    try:
        s, fighter, requests, unused = V.subject(ready)
        normalized, refs = N.actual_normalized_candidate(ready)
        rom = L.LoaderRom(P.ROM)
        K.code_guard(rom)
        lookup = F.PrimaryLookup(rom.data)
        prefix = read(V.ROOT/'artifacts/trex/native-cache-derived-prefix-v1/native-cache-derived-prefix.json')
        with np.load(V.ROOT/'artifacts/trex/native-cache-derived-prefix-v1/derived-prefix-clouds.npz', allow_pickle=False) as prior:
            for slot in ('IDLE', 'FIVE_GUN'):
                clip = normalized['clips'][slot]
                binary = Path(clip['path']).read_bytes()
                K.need(sha(clip['path']) == clip['sha256'], 'Exact chosen body packet')
                unused, domain = N.N.program_domain(binary, clip['internal_head'], 120 if slot == 'IDLE' else 96, slot == 'IDLE')
                ref, programs, ends = N.B.clip(binary, clip['internal_head'], s['rest'], 5)
                K.need(np.array_equal(ref.view(np.uint32), refs[slot][:5].view(np.uint32)), 'Exact independent body byte state')
                factory = P.C.ConstructorMips
                try:
                    P.C.ConstructorMips = SizeMips
                    cpu, pools, anims, entry = P.install(rom, fighter, requests, 1, binary, clip['internal_head'], 8)
                finally:
                    P.C.ConstructorMips = factory
                cpu.map(P.POINT, bytes(16))
                K.need(type(cpu) is SizeMips and not any(pc in cpu.traps for pc in (
                    *OBSERVED_ENTRIES.values(), N.N.PLAYER, 0x800E766C, 0x800EDF24, 0x800ECDE4,
                    0x800ED3C0, 0x800C7840, 0x800C78B8, 0x8000BFE8, 0x8000BB04)),
                    'Actual Size/parser/player/cache/point/trig code cannot be replaced')
                cpu.trex_Size_pools, cpu.trex_Size_anims = pools, anims
                result['active_phase'] = dict(slot=slot, phase='actual Init Size fragment and compiled adjust caller')
                save()
                primitive = native_Size_fragment(cpu, inventory, fighter.attr)
                expected_entry = Size_root_observer_entry(entry, s['profile']['own_Size'])
                result['cases'].append(dict(slot=slot, actual_primitive=primitive,
                                            declared_Size_root_expectation_only=True, old_generic_observer_unchanged=True))
                for q in range(5):
                    if q:
                        cpu.run(N.N.PLAYER, a0=C.O, limit=700000)
                        result['ordinary_updates'] += 1
                    before, check = N.state_check(cpu, pools, anims, expected_entry, domain, ref, programs, q)
                    K.need(check['all_scalar_AObj_cursor_clock_words_exact'] and check['original1e_minus4_comparison'],
                           'All body/NULL/AObj/clock words retain original contract, with explicit system Size root')
                    K.need(cpu.Size_entry_counts['native_player_cache_invalidation'] == q+1,
                           'Each genuine native player invalidates caches; no host cache reset')
                    result['scalar_states'] += 1
                    if q not in SELECTED:
                        continue
                    pointers = L.pointers(cpu, pools)
                    owners = sorted(set(map(int, s['owners'])))
                    actual = np.asarray([P.native_point(cpu, pointers[o+4], (0, 0, 0)) for o in owners], np.float32)
                    result['actual_origin_calls'] += 31
                    after = L.state(cpu, pools, anims)
                    graph = V.strings(after['graph'])
                    K.graph_contract(graph)
                    for game, node in after['graph']['nodes'].items():
                        primary = F.local_matrix(D.words(node['local_TRS_words']), lookup)
                        K.need(np.array_equal(np.asarray(F.local_from_snapshot(node), np.float32).view(np.uint32),
                                              np.asarray(primary, np.float32).view(np.uint32)),
                               'Actual Size-root/body affine cache words match unchanged independent primary')
                        K.need(all(node[k] == before['graph']['nodes'][game][k] for k in N.N.STATE_KEYS),
                               'Origin calls may not mutate resource/TRS/AObj/NULL fields')
                    K.need(np.array_equal(actual.view(np.uint32), K.replay(graph, np.asarray(owners, np.int32)+4,
                               np.zeros((31, 3), np.float32)).view(np.uint32)), 'Actual Size-scaled native origin words')
                    clouds = {kind: K.replay(graph, s['owners']+4, values).astype(np.float64)
                              for kind, values in (('packed', s['packed']), ('float_local', s['floating']))}
                    index = next(i for i, row in enumerate(prefix['rows']) if row['role'] == 'normalized' and
                                 row['slot'] == slot and row['quarter'] == q)
                    for kind in clouds:
                        expected_world = np.multiply(prior[f'row{index}_{kind}'], np.float32(.25), dtype=np.float32)
                        K.need(np.array_equal(clouds[kind].astype(np.float32).view(np.uint32), expected_world.view(np.uint32)),
                               'Native Size applies exactly once: actual world equals measured prior model*.25')
                    target = s['source_truth'][(0 if slot == 'IDLE' else 481)+q]
                    metrics = D.metrics(clouds['packed']/.25, clouds['float_local']/.25, target, s['owners'], s['support'])
                    if world_anchor is None:
                        K.need(slot == 'IDLE' and q == 0, 'Actual Size-scaled Idle0 support anchor')
                        world_anchor = clouds['packed'].copy()
                    sole = {side: float(np.abs(clouds['packed'][ids, 1]-target[ids, 1]*.25).max())
                            for side, ids in s['support'].items()}
                    drift = {side: float(np.linalg.norm(clouds['packed'][ids]-world_anchor[ids], axis=1).max())/
                             s['profile']['world_units_per_source_unit'] for side, ids in s['support'].items()}
                    # Division by exact power-of-two Size transports measured WORLD back
                    # to the unchanged model-input metric; it never applies Size twice.
                    K.need(metrics['predicted_row_world2_only'] and metrics['body_floor_world'] >= -.02 and
                           max(sole.values()) <= 2. and max(drift.values()) <= 2e-5,
                           'Original source-world TOTAL/motion/floor/sole/support caps after actual native Size')
                    K.need(L.state(cpu, pools, anims) == after, 'Derived computation must not alter native actor state')
                    result['rows'].append(dict(slot=slot, quarter=q, actual_native_origins=31, derived_mesh_vectors=2776,
                        actual_native_state=after, independent_state=check, actual_origin_words=actual.view(np.uint32).tolist(),
                        derived_source_world_metrics=metrics, source_sole_world_delta=sole,
                        source_support_drift_source_units=drift, one_native_Size_application_word_exact=True,
                        actual_native_entry_counts=dict(cpu.Size_entry_counts)))
                    result['derived_mesh_vectors'] += 2776
                    for kind in clouds:
                        arrays[f'{slot}_{q}_{kind}'] = clouds[kind].astype(np.float32)
                    save()
        K.need((len(result['cases']), len(result['rows']), result['scalar_states'], result['ordinary_updates'],
                result['actual_origin_calls'], result['derived_mesh_vectors']) == (2, 6, 10, 8, 186, 16656),
               'Exactly two actual Size fragments, six geometry states and ten native scalar states')
        np.savez_compressed(a.output/'native-Size-derived-clouds.npz', **arrays)
        frozen(ready)
        result.update(completed=True, pass_native_default_Size_primitive_only=True, seconds=time.perf_counter()-started,
                      actual_body_sha256=ready['actual_full1362_result_sha256'],
                      actual_body_root_sha256=ready['actual_full1362_root_review_sha256'],
                      actual_readiness_sha256=sha(a.readiness), helper_sha256=sha(__file__),
                      actual_cloud_sha256=sha(a.output/'native-Size-derived-clouds.npz'),
                      no_cache_type_pose_scalar_or_result_forcing=True)
        save()
    except BaseException as error:
        actual_cpu = getattr(error, 'actual_constructor_cpu', None) or cpu
        if actual_cpu is not None:
            result['fault_before_any_cleanup'] = (getattr(error, 'actual_pre_restore_fault_context', None) or
                getattr(actual_cpu, 'actual_fault_context', None) or N.N.fault_context(actual_cpu, 'Size primitive before cleanup'))
        result['exception'] = traceback.format_exc()
        result['seconds'] = time.perf_counter()-started
        try:
            save()
        except BaseException:
            error.add_note('Secondary native Size diagnostic-save failure: '+traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
