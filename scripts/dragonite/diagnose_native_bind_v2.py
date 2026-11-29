"""Read-only decomposition of the actual V4 neutral native surface failure.

No source/model rewriting or acceptance. The optional coordinator-only native
pass repeats one real constructor and point queries, not the full draw suite.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.native_snapshot_json_v2 import normalize_native_graph

BASE = ROOT / 'artifacts/dragonite'
FAILURE = BASE / 'indexed-prepost-model-v4/native-controls-v4/native-prepost-controls.json'
FIT = BASE / 'native32-fit-v1/native-fit-study.json'
MODEL = BASE / 'indexed-prepost-model-v4'
PAYLOAD = BASE / 'model-source-v1/source-geometry.json'
ROM = ROOT / 'artifacts/subzero/builds/20261127-225356-018341/ssb64asm_extra.z64'
PRIMARY = ROOT / 'artifacts/achilles/research/native/gmcollision.c'
LOOKUP_PRIMARY = ROOT / 'artifacts/godzilla/cache-boundary-v1/primary-lbcommon.c'
DELTA = 0x80084620
LOOKUP_RANGES = ((0x800C7840, 0x800C793C), (0x800D4CA0, 0x800D5CA0), (0x800D5E60, 0x800D5E6C))
LOOKUP_SHA = ('07f08ffa300527d379bbafb67d1c25f21fcec0d4389495bae4af601c91b0db20',
              '926011ac7b1ae378cc87bd4cfee36388cbc9338106744efb41b394f096c893c0',
              '62ae1a0eaf5a0f3664673982dd80fc57797172d6fd9be7f90fee69bd8faaaebf')
POSITIVE_NATIVE_WITNESS = None
POSITIVE_NEUTRAL_CORRECTION = None


def words(values):
    return np.asarray([struct.unpack('>f', struct.pack('>I', v))[0] for v in values], dtype=np.float32)


def local_from_snapshot(row):
    m = np.eye(4)
    m[:3, :] = words(row['native_local_matrix_words']).reshape(4, 4)[:, :3].T
    return m


class PrimaryLookup:
    def __init__(self, rom):
        for (lo, hi), expected in zip(LOOKUP_RANGES, LOOKUP_SHA):
            D.need(hashlib.sha256(rom[lo-DELTA:hi-DELTA]).hexdigest() == expected,
                   'Original ovl0 lookup text/table/literals changed')
        self.table = np.asarray(struct.unpack_from('>1024f', rom, 0x800D4CA0-DELTA), dtype=np.float32)
        self.factor, self.quarter, self.cosfactor = struct.unpack_from('>3f', rom, 0x800D5E60-DELTA)

    def value(self, angle, cosine=False):
        a = np.float32(angle)
        if cosine:
            a = np.float32(a + self.quarter)
        index = math.trunc(float(np.float32(a * np.float32(self.cosfactor if cosine else self.factor)))) & 0xFFF
        entry = 0x3FF-(index & 0x3FF) if index & 0x400 else index & 0x3FF
        value = np.float32(-self.table[entry] if index & 0x800 else self.table[entry])
        return value, dict(index4096=index, table_index1024=entry, value=float(value))


def local_matrix(values, lookup=None):
    """Primary gmCollisionTransformMatrixAll, explicit Float32 operations."""
    v = np.asarray(values, dtype=np.float32)
    if lookup:
        s = [lookup.value(a)[0] for a in v[:3]]
        c = [lookup.value(a, True)[0] for a in v[:3]]
    else:
        s, c = np.sin(v), np.cos(v)
    sx, sy, sz = s[:3]; cx, cy, cz = c[:3]
    m = np.eye(4, dtype=np.float32)
    m[:3, :3] = [[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz],
                   [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz],
                   [-sy, sx*cy, cx*cy]]
    for col in range(3):
        if v[6+col] != 1:
            m[:3, col] *= v[6+col]
    m[:3, 3] = v[3:6]
    return m.astype(float)


def compose(graph, local):
    worlds = {}
    for key, row in graph.items():
        game = int(key); parent = row['parent']
        D.need(parent == 'GObj-root' or parent in worlds, 'Snapshot parent must precede child')
        worlds[game] = local[game] if parent == 'GObj-root' else worlds[parent] @ local[game]
    return worlds


def sequential_point(graph, local, game, point):
    """Primary GetWorldPosition per ancestor, each multiply/add Float32."""
    v = np.asarray(point, dtype=np.float32)
    while True:
        m = np.asarray(local[game], dtype=np.float32)
        v = np.asarray([((m[i, 0]*v[0]+m[i, 1]*v[1])+m[i, 2]*v[2])+m[i, 3]
                        for i in range(3)], dtype=np.float32)
        parent = graph[str(game)]['parent']
        if parent == 'GObj-root':
            return v.astype(float)
        game = parent


def static_diagnosis():
    fit, failure, payload = D.read(FIT), D.read(FAILURE), D.read(PAYLOAD)
    proof = D.read(MODEL/'native-model.json')
    D.need(not failure['diagnosis_completed'] and not failure['compatible_all_controls'] and
           failure['cases'] == [] and failure['active_case'] == dict(detail=1, form='default', control='normal', target=None),
           'Preserved first neutral failure required, not a later substituted result')
    D.need(D.sha(FIT) == D.FIT and D.sha(PAYLOAD) == proof['source_geometry_sha256'] and
           D.sha(MODEL/'main.bin') == proof['main_sha256'] and D.sha(MODEL/'character.bin') == proof['character_sha256'],
           'Actual source/fit/Main/character unchanged')
    D.need(len(payload['faces']) == 1554 and len(payload['source_positions_native']) == 785 and
           len(fit['joints']) == 32 and payload['actor_Size'] == 2.5, 'Complete own source32/785/1554/Size required')
    graph = failure['actual_native_graph_at_fault']['nodes']
    lookup = PrimaryLookup(ROM.read_bytes())
    native = {int(k): local_from_snapshot(r) for k, r in graph.items()}
    native[0] = np.eye(4)  # Actual root TRS is identity; all12 cached cells are asserted below.
    predicted = {int(k): local_matrix(words(r['local_TRS_words']), lookup) for k, r in graph.items()}
    analytic = {int(k): local_matrix(words(r['local_TRS_words'])) for k, r in graph.items()}
    local_rows = []
    for key, row in graph.items():
        game = int(key)
        D.need(np.array_equal(native[game][:3, :], predicted[game][:3, :]),
               'Primary Float32/lookup reconstruction differs from actual cached native matrix')
        v = words(row['local_TRS_words'])
        local_rows.append(dict(game=game, descriptor=game-4 if game >= 4 else None,
            original_mode=row['native_transform_mode'], native12_words_exact=True,
            local_lookup_vs_continuous_trig=float(np.abs(native[game]-analytic[game]).max()),
            angle_bins=[dict(angle=float(a), sin=lookup.value(a)[1], cos=lookup.value(a, True)[1]) for a in v[:3]]))
    world, continuous = compose(graph, native), compose(graph, analytic)
    owner_rows, corners = {}, []
    for face in payload['faces']:
        for k, vertex in enumerate(face['vertices']):
            owner = face['owners'][k]; game = owner+4
            source = np.asarray(payload['source_positions_native'][vertex])
            bind = np.asarray(fit['joints'][owner]['bind_world_native'])
            unrounded = (np.linalg.inv(bind) @ np.r_[source, 1])[:3]
            packed = np.rint(unrounded)
            source_bind_packed = (bind @ np.r_[packed, 1])[:3]
            continuous_packed = (continuous[game] @ np.r_[packed, 1])[:3]
            lookup_packed = sequential_point(graph, native, game, packed)
            # Explicit unaccepted regrid study only. This does not rewrite bytes.
            regrid = np.rint((np.linalg.inv(world[game]) @ np.r_[source, 1])[:3])
            regrid_point = sequential_point(graph, native, game, regrid)
            row = dict(source_face=face['face'], corner=k, vertex=vertex, owner=owner,
                source_native=source.tolist(), analytic_bind_local_unrounded=unrounded.tolist(), packed_local=packed.astype(int).tolist(),
                analytic_bind_quantization_error_world=float(np.linalg.norm(source_bind_packed-source)*2.5),
                continuous_Float32_descriptor_error_world=float(np.linalg.norm(continuous_packed-source)*2.5),
                saved_native_sequential_error_world=float(np.linalg.norm(lookup_packed-source)*2.5),
                native_lookup_vs_continuous_packed_delta_world=float(np.linalg.norm(lookup_packed-continuous_packed)*2.5),
                saved_native_point=lookup_packed.tolist(), hypothetical_native_regrid_local=regrid.astype(int).tolist(),
                hypothetical_regrid_error_world=float(np.linalg.norm(regrid_point-source)*2.5))
            corners.append(row)
            if owner not in owner_rows or row['saved_native_sequential_error_world'] > owner_rows[owner]['saved_native_sequential_error_world']:
                owner_rows[owner] = row
    worst = failure['active_worst_source_world_corner']
    selected = next(r for r in corners if (r['source_face'], r['corner'], r['owner']) == (worst['source_face'], worst['corner'], worst['owner']))
    D.need(selected['packed_local'] == worst['packed_local'], 'Actual failing corner changed')
    selected['preserved_reported_world'] = worst['actual_native_world']
    selected['preserved_basis_reconstruction_vs_direct_sequential_delta'] = float(np.linalg.norm(np.asarray(worst['actual_native_world'])-selected['saved_native_point']))
    weighted = sorted(owner_rows)
    D.need(len(weighted) == 24 and len(corners) == 1554*3, 'All24 owners/all4662 original source corners required')
    result = dict(schema='dragonite-saved-native-neutral-bind-discrepancy-v1', saved_state_analysis_completed=True,
        native_executed=False, correction_emitted=False, source_model_or_package_changed=False,
        unchanged_world_bound=2., unchanged_actor_Size_once=2.5, source785=785, source_faces1554=1554,
        source_reference27=27, own_frames32=32, weighted_owners24=24,
        all_present_native_local12_matrices_bit_exact_to_primary_lookup=True, original_modes_and_locks_not_changed=True,
        local_angle_and_matrix_rows=local_rows, per_weighted_owner_worst=owner_rows,
        preserved_failure_corner=selected,
        maximum_analytic_bind_grid_error_world=max(r['analytic_bind_quantization_error_world'] for r in corners),
        maximum_continuous_Float32_descriptor_error_world=max(r['continuous_Float32_descriptor_error_world'] for r in corners),
        maximum_saved_native_sequential_error_world=max(r['saved_native_sequential_error_world'] for r in corners),
        maximum_hypothetical_native_regrid_error_world=max(r['hypothetical_regrid_error_world'] for r in corners),
        hypothetical_regrid_positive=False, functional_full578_GPU_or_live_positive=False,
        cause='Actual native collision uses quantized4096-angle/1024-table Float32 trig; the old geometric inverse uses continuous NumPy trig. Int16 rounding and ancestor rotation errors combine. Native ankle locked matrices exactly match the same primary rule, without forced mode changes.',
        native_runtime_witness_positive=None, correction_positive=None)
    return result, graph, native, owner_rows


def native_diagnosis(result, graph, local, owner_rows):
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing resource lease required for native execution')
    from scripts.dragonite import probe_prepost_constructor_v4 as P
    proof = D.read(MODEL/'native-model.json')
    fighter = MF.load(MODEL/'main.bin', MODEL/'character.bin', *proof['main_heads'], proof['character_head'])
    requests = (MODEL/'main_reqlist.txt').read_text().splitlines()
    D.need(requests.pop() == 'END OF REQ LIST', 'Actual ordered requests required')
    cpu, pools, unresolved = P.actual_constructor(P.NativeRom(ROM), fighter, requests, 1)
    initial, pointers = P.graph(cpu, pools)
    initial = normalize_native_graph(initial, expected_count=31)
    old_initial = D.read(FAILURE)['active_actual_constructor_graph']
    D.need(initial == old_initial, 'Recreated actual initial graph/TRS/modes/locks differ from preserved first neutral failure')
    P.install_observer(cpu, pools, fighter, 'default')
    # Exact same ordinary collision-cache priming order as the actual failed draw.
    for node in cpu.pointer_map.values():
        P.native_world(cpu, node)
    observed = normalize_native_graph(P.source_snapshot(cpu, pools), expected_count=31)['nodes']
    D.need(all(observed[k]['native_local_matrix_words'] == r['native_local_matrix_words'] for k, r in graph.items()),
           'Actual native cached matrices differ from the preserved same-constructor snapshot')
    rows = []
    for owner, row in owner_rows.items():
        point = row['packed_local']; node = pointers[owner+4]
        direct = P.native_point(cpu, node, point)
        independent = sequential_point(graph, local, owner+4, point)
        delta = float(np.abs(direct-independent).max())
        D.need(delta <= 1e-4, 'Actual native direct point differs from independent primary Float32 ancestor operations')
        rows.append(dict(owner=owner, source_face=row['source_face'], corner=row['corner'], packed_local=point,
            actual_native_point=direct.tolist(), primary_sequential_point=independent.tolist(), maximum_component_delta=delta,
            error_world=float(np.linalg.norm(direct-row['source_native'])*2.5)))
    D.need(len(rows) == 24 and not any(pc in cpu.traps for pc in (0x800ECDE4, 0x800EDF24, 0x800C7840, 0x800C78B8)),
           'All24 representatives require real native collision/lookup, no result traps')
    result.update(native_executed=True, native_runtime_witness_positive=True,
        actual_native_initial_graph=initial, actual_native_representative_points=rows,
        actual_unresolved_resources_not_consumed_or_fabricated=unresolved,
        declared_services='Existing bounded object/FTParts pools and real captured ROM resources; no draw/GPU/native angle or point results supplied.',
        native_entries={hex(k):v for k,v in cpu.native_entries.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--native', action='store_true')
    p.add_argument('--readiness', type=Path)
    a = p.parse_args()
    D.need(not a.native or a.readiness is not None, 'Native witness requires explicit frozen readiness')
    a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-saved-native-neutral-bind-discrepancy-v1', native_executed=False)
    try:
        if a.readiness:
            ready = D.read(a.readiness)
            D.need(all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
                   all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()), 'Frozen diagnosis inputs/helpers changed')
        result, graph, local, owners = static_diagnosis()
        if a.native:
            native_diagnosis(result, graph, local, owners)
        result['helper_sha256'] = D.sha(__file__)
        result['preserved_failed_receipt_sha256'] = D.sha(FAILURE)
        D.write(a.output/'native-bind-diagnosis.json', result)
    except BaseException:
        result.update(diagnosis_failed=True, exception=traceback.format_exc())
        D.write(a.output/'native-bind-diagnosis.json', result)
        raise


if __name__ == '__main__':
    main()
