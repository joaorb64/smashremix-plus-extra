"""Independent actual paired32 cache/whole-source/ST/indexed44 decode study.

Default/electric pre is decoded under actual parent, post under current frame.
No native constructor, graphics matrix, hide/NULL or578 motion acceptance.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointattrs as JAT
import figatree as FT
import legs
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.audit_indexed_model_v1 import expected, emitted_tile, cyclic
from scripts.dragonite.emit_indexed_model_v1 import Tiles
from scripts.dragonite.donor_prologue_v1 import PROLOGUE_HEX

PLAN = '306d3bcf24780a18eb2c97e5dc78e887f1e335009402fe22372bd23f54e4befd'
SOURCE_EXPORT = '42b163243e7bf06e02e5f8f4df3545a4c8be19ac474c960b63216778602ccba0'
GEOMETRY = 'c83e912d67ff373e5674d87c9ddf3b73e59e2d6b74faf76b0e12221781cbf4e8'
DONOR_CONTRACT = '0e9dadeec5e7fc3f6bdf085a2f9e99e097ed206c560fb8e4fe4435d472b96279'
CACHE_POSITIVE = None
NATIVE_PRELOAD_POSITIVE = None
LEDGER_POSITIVE = 'eaa2dd7a58ca8ab70935b40979eec9c220a2aee46c836b78846e0a0e93f5cccb'
STATE_OPS = {0xD7,0xD9,0xE2,0xE3,0xE6,0xE7,0xE8,0xF0,0xF2,0xF3,0xF5,0xF9,0xFA,0xFB,0xFC,0xFD}


def packed_passes(payload, fit, tiles):
    inverse = [np.linalg.inv(j['bind_world_native']) for j in fit['joints']]
    result = []
    for face in payload['faces']:
        corners = []
        for k, vertex in enumerate(face['vertices']):
            owner = face['owners'][k]
            point = np.rint((inverse[owner] @ np.r_[payload['source_positions_native'][vertex], 1.])[:3]).astype(int)
            normal = inverse[owner][:3, :3] @ face['native_normals'][k]; normal /= np.linalg.norm(normal)
            normal = np.clip(np.rint(normal * 127), -127, 127).astype(int)
            st = np.rint((np.asarray(face['native_ST_texels'][k]) + tiles['native_global_ST_bias_texels']) * 32).astype(int)
            corners.append((owner, struct.pack('>3hH2h3bB', *point, 0, *st, *normal, 255).hex()))
        for tile in face['tile_passes']:
            result.append(dict(face=face['face'], tile=','.join(map(str, tile)), corners=corners))
    return result


def contexts_for(built, joints, pair_offsets, appended):
    result = []
    for node, joint in enumerate(joints):
        pair = pair_offsets[node]
        D.need(pair >= appended and pair + 8 <= len(built.char), 'Actual pair pointer escapes own appended character data')
        for phase in (0, 1):
            field = pair + phase * 4; dl = built.char_int.get(field)
            if dl is None: D.need(MF.u32(built.char, field) == 0, 'Actual NULL pre/post entry is not zero/unrelocated')
            else: D.need(appended <= dl < len(built.char), 'Actual pre/post DL retained a guide or foreign program')
            owner = joint.parent if phase == 0 else node
            D.need(dl is None or owner is not None, 'Root pre cannot invent a native source-owner matrix')
            result.append(dict(context=node * 2 + phase, node=node, owner=owner, DL=dl))
    return result


def validate_state_programs(built, proof, tile_plan):
    """Exact original commands/FD payloads, one bounded RETURN, no geometry/cache."""
    catalog = Tiles(tile_plan); declared = proof['shared_material_state_programs']
    D.need(set(declared) == set(catalog.materials) and len(declared) == 44,
        'Every original44 source material requires exactly one shared state program')
    result = {}; spans = []
    pack = lambda a,b=0:struct.pack('>II',a,b)
    for material,tile in catalog.materials.items():
        row = declared[material]; at = row['offset']; size = row['bytes']
        D.need(at >= proof['appended_source_base'] and at%8 == 0 and 8 <= size <= 128*8 and
            size%8 == 0 and at+size <= len(built.char) and at not in result,
            'State program is outside bounded own File or overlaps another entry point')
        prefix = pack(0xE7000000)+b''.join(pack(*c)for c in tile.state_commands())
        block,fix = tile.block(0); expected_setup = prefix+block
        original = expected_setup+pack(0xDF000000)
        D.need(size == len(original) and row['commands_before_RETURN'] == size//8-1 and
            row['exact_original_unrelocated_setup_sha256'] == hashlib.sha256(expected_setup).hexdigest(),
            'State program does not declare the exact original material setup')
        data = bytearray(built.char[at:at+size]); fields = set()
        for off,kind in fix:
            field = at+len(prefix)+off+4; fields.add(field)
            D.need(field in built.char_int and data[field-at-4] == 0xFD,
                'State FD image/palette relocation is missing or changed')
            target = built.char_int[field]; expected_bytes = tile.inline_data(kind)
            D.need(proof['appended_source_base'] <= target and target+len(expected_bytes) <= len(built.char) and
                built.char[target:target+len(expected_bytes)] == expected_bytes,
                'Shared FD target differs from original exact indexed texel/palette bytes')
            data[field-at:field-at+4] = bytes(4)
        D.need({field for field in built.char_int if at <= field < at+size} == fields and
            sorted(fields) == sorted(row['relocated_FD_fields']) and bytes(data) == original and
            all(data[i] in STATE_OPS for i in range(0,size-8,8)) and data[-8:] == pack(0xDF000000),
            'State list contains changed words, unknown relocation, nested call, geometry/cache/matrix or non-return terminator')
        commands = [struct.unpack_from('>2I',built.char,at+i)for i in range(0,size-8,8)]
        result[at] = dict(kind='material', material=material, commands=commands, bytes=size)
        spans.append((at,at+size))
    source = proof['shared_donor_state_prologue']; at = source['offset']; original = bytes.fromhex(PROLOGUE_HEX)
    contract = source['source_contract']
    D.need(source['bytes'] == 72 and at%8 == 0 and at >= proof['appended_source_base'] and
        at+72 <= len(built.char) and at not in result and contract['actual_inner_DL'] == 10440 and
        contract['pointer_pair'] == 21032 and contract['exact_state_header_bytes'] == 64 and
        contract['actual_internal_pointer_fields'] == [] and contract['exact_state_header_hex'] == original.hex() and
        built.char[10440:10440+64] == original and built.char[at:at+72] == original+pack(0xDF000000) and
        not any(at <= field < at+72 for field in built.char_int),
        'Shared real64-byte light/FC header must be exact, independently sourced and end with one bounded RETURN')
    commands = [struct.unpack_from('>2I',original,i)for i in range(0,64,8)]
    D.need(all(w0 in (0xE7000000,0xDB0A0000,0xDB0A0004,0xDB0A0018,0xDB0A001C,0xD9FFFFFF,0xFC327E05)
        for w0,w1 in commands), 'Real header contains unknown light/segment/matrix/cache/control state')
    result[at] = dict(kind='prologue',material=None,commands=commands,bytes=72)
    spans.append((at,at+72));spans.sort()
    D.need(len(result) == 45 and all(left[1] <= right[0]for left,right in zip(spans,spans[1:])),
        'Exactly45 nonoverlapping declared state-only entry points required')
    return result


def actual_cache_trace(built, contexts, plan, passes, state_programs):
    cache, live, rows, seen = [None] * 32, {}, [], []
    peak = episodes = scratch_max = loads = state_calls = prologue_calls = 0
    outer_state_words = {(0xD9FFFBFF,0),(0xE7000000,0),(0xE2001E01,0),
        (0xE2001300,0),(0xE3001001,0),(0xD9FFFFFF,0x00000400)}
    for actual, event in zip(contexts, plan['events']):
        index, owner, dl = actual['context'], actual['owner'], actual['DL']
        D.need(index == event['context'] and actual['node'] == event['node'] and owner == event['owner'] and
            len(live) == event['retained_before'], 'Actual paired graph/matrix/cache context differs from measured source schedule')
        face_cursor = load_cursor = 0; released = False; alpha = {}; active_material = None; material_returns = []; header_returned = False
        def release():
            nonlocal released
            if not released:
                D.need(face_cursor == len(event['draw']), 'Actual retained reload preceded source triangles')
                for slot in list(live):
                    if live[slot] == index: del live[slot]
                released = True
        if dl is not None:
            at = dl
            for _ in range(100000):
                w0, w1 = struct.unpack_from('>2I', built.char, at); op = w0 >> 24
                if op == 0xDE:
                    D.need(w0 == 0xDE000000 and at+4 in built.char_int and not released,
                        'Only returning material G_DL calls are allowed before retained reloads')
                    target = built.char_int[at+4]
                    D.need(target in state_programs, 'Unreviewed nested target/cycle/branch')
                    state = state_programs[target]
                    if state['kind'] == 'prologue':
                        D.need(at == dl and not header_returned and not material_returns and face_cursor == load_cursor == 0,
                            'The actual shared source header must execute exactly once at context entry')
                        header_returned = True;prologue_calls += 1
                        # Exact original light/FC words, no alpha/cache effects.
                        D.need(not alpha and all(sw0 in (0xE7000000,0xDB0A0000,0xDB0A0004,0xDB0A0018,
                            0xDB0A001C,0xD9FFFFFF,0xFC327E05)for sw0,sw1 in state['commands']),
                            'Prologue RETURN changed alpha or introduced unsupported device state')
                    else:
                        D.need(header_returned and face_cursor < len(event['draw']) and
                            state['material'] == event['draw'][face_cursor]['material'],
                            'Material call does not match the next ordered original source pass')
                        # Exact validated commands execute at one nested level.
                        # No inner DF can end the outer context or clear alpha.
                        for sw0,sw1 in state['commands']:
                            D.need(sw0>>24 in STATE_OPS, 'Unknown state command in returning material list')
                            if sw0 in (0xE2001E01,0xE2001300,0xF9000000):alpha[sw0]=sw1
                        D.need(alpha.get(0xE2001E01)==1 and alpha.get(0xE2001300)==0x1000 and alpha.get(0xF9000000)==8,
                            'Inner RETURN must preserve active original alpha/coverage for caller')
                        active_material = state['material'];state_calls += 1
                    material_returns.append(dict(call_field=at,target=target,return_to=at+8,kind=state['kind'],material=state['material'],
                        source_pass_cursor=face_cursor,alpha_active_on_RETURN=state['kind']=='material'))
                elif op == 1:
                    D.need(header_returned, 'VTX load precedes actual real-header RETURN')
                    count = (w0 >> 12) & 255; first = ((w0 & 4095) >> 1) - count
                    D.need(count > 0 and 0 <= first and first + count <= 32 and
                        w0 == 0x01000000 | (count << 12) | ((first + count) << 1) and at + 4 in built.char_int,
                        'Actual native VTX cache/range/reserved bits/relocation differs')
                    target = built.char_int[at + 4]
                    D.need(target + count * 16 <= len(built.char), 'Actual VTX data escapes native File')
                    if first < 9:
                        D.need(first + count <= 9 and not released, 'Actual scratch crosses unchanged nine slots or follows reloads')
                        scratch_max = max(scratch_max, first + count)
                    else:
                        release(); D.need(count == 1 and load_cursor < len(event['loads']), 'Unexpected actual retained load')
                        load = event['loads'][load_cursor]
                        D.need(first == load['slot'] and owner == load['owner'] and first not in live and
                            built.char[target:target+16].hex() == load['native_VTX_hex'], 'Actual retained owner/byte/slot differs or overwrites live data')
                        live[first] = load['last_use_context']; load_cursor += 1; episodes += 1; peak = max(peak, len(live))
                        D.need(len(live) <= 23, 'Actual retained lifetime violates unchanged MIN9/cache32')
                    for k in range(count): cache[first+k] = (owner, built.char[target+k*16:target+(k+1)*16].hex())
                    loads += 1
                elif op in (5, 6):
                    D.need(not released and alpha.get(0xE2001E01) == 1 and alpha.get(0xE2001300) == 0x1000 and
                        alpha.get(0xF9000000) == 8, 'Actual TRI follows reload or lacks source binary alpha/coverage threshold')
                    D.need(w1 == 0 if op == 5 else w1 >> 24 == 0, 'Actual TRI reserved word differs')
                    for word in [w0] + ([w1] if op == 6 else []):
                        raw = [word >> shift & 255 for shift in (16, 8, 0)]
                        D.need(all(v <= 62 and not v & 1 for v in raw), 'Actual TRI cache indices malformed')
                        slots = [v // 2 for v in raw]
                        D.need(face_cursor < len(event['draw']) and all(cache[s] is not None for s in slots), 'Extra TRI or unloaded actual cache slot')
                        row = event['draw'][face_cursor]; source = passes[row['pass_id']]
                        D.need(active_material == row['material'], 'Actual TRI inherited a different material state after RETURN')
                        D.need(row['source_face'] == source['face'] and [cache[s] for s in slots] == source['corners'],
                            'Actual ordered TRI changed source owner/position/normal/ST/alpha bytes')
                        D.need(all(s < 9 or s in live and live[s] >= index for s in slots), 'Actual foreign corner outlived its episode')
                        seen.append(row['pass_id']); face_cursor += 1
                elif op == 0xDF:
                    D.need(header_returned and w0 == 0xDF000000 and w1 == 0, 'Outer context requires exact END after real-header RETURN')
                    D.need(at >= dl+24 and built.char[at-24:at+8] == struct.pack('>8I',
                        0xE7000000,0,0xE3001001,0,0xD9FFFFFF,0x00000400,0xDF000000,0),
                        'Outer END must preserve original sync/TLUT/geometry cleanup words')
                    D.need(alpha.get(0xE2001E01, 0) == alpha.get(0xE2001300, 0) == 0, 'Actual DL leaks cutout state')
                    break
                else:
                    D.need((w0,w1) in outer_state_words, 'Undeclared inline state/nested/matrix/cache command in outer program: ' + hex(op))
                    if w0 in (0xE2001E01, 0xE2001300, 0xF9000000): alpha[w0] = w1
                at += 8
            else: raise ValueError('Actual context DL lacks bounded END')
        release()
        D.need(face_cursor == len(event['draw']) and load_cursor == len(event['loads']) and
            len(live) == event['retained_after_load'], 'Actual context does not implement all measured source passes/reloads')
        rows.append(dict(context=index, matrix_owner=owner, actual_triangles=face_cursor, actual_retained_loads=load_cursor, actual_live_after=len(live),actual_state_only_call_returns=material_returns))
    D.need(len(contexts) == 64 and Counter(seen) == Counter(range(2343)) and not live and peak == 22 and episodes == 270 and scratch_max <= 9,
        'Complete actual64/2343/270/peak22 cache trace required')
    return dict(actual_contexts=rows, actual_peak_retained=peak, actual_retained_load_episodes=episodes,
        actual_VTX_commands=loads, actual_maximum_scratch_slot_count=scratch_max, actual_bounded_state_only_calls=state_calls, actual_real_header_returns=prologue_calls, all2343_ordered_TRI_corners_exact=True)


def native_foot_profile_exact(actual, expected):
    """Roles/keys literal-exact; lengths exact native IEEE754 binary32 words."""
    lengths = {'l_len','r_len'}
    return (set(actual) == set(expected) == {'l','r','l_len','r_len'} and
        all(actual[key] == expected[key] for key in ('l','r')) and
        all(struct.pack('>f',actual[key]) == struct.pack('>f',expected[key]) for key in lengths))


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('fit', 'tiles', 'model', 'plan', 'output'): p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--emission-sha256', required=True); a = p.parse_args(); a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-actual-prepost32-indexed44-cache-audit-v5', pass_all=False, installed=False,
        native_constructor_matrix_preload_visibility_motion_GPU_verified=False, forms={})
    try:
        fit, tiles, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve()); plan = D.read(a.plan)
        D.need(D.sha(a.plan) == PLAN, 'Exact independently reviewed source pre/post schedule required')
        proof = D.read(a.model / 'native-model.json')
        D.need(D.sha(a.model / 'native-model.json') == a.emission_sha256 and
            proof['schema'] == 'dragonite-native32-parent-current-indexed44-model-v4' and proof['pass_emission'] and
            proof['helper_sha256'] == D.sha(ROOT / 'scripts/dragonite/emit_prepost_model_v4.py') and
            proof['actual_donor_contract_sha256'] == DONOR_CONTRACT and
            LEDGER_POSITIVE is not None and proof['capacity_ledger_sha256'] == LEDGER_POSITIVE and
            proof['typed_donor_prologue_helper_sha256'] == '9d31836556d31c684fc40b76ea6e2637d0a261bdd022090fde0b3d2222a90021' and
            D.sha(ROOT/'scripts/dragonite/donor_prologue_v1.py') == proof['typed_donor_prologue_helper_sha256'] and
            proof['global_VTX_batch_and_DL_pooling_unchanged'] and proof['material_programs_state_only_single_return_level'] and
            proof['actual_donor_skeleton_ids'] == [1] and proof['explicit_new_own_skeleton_header_and_three32_tables'] and
            proof['source_export_sha256'] == SOURCE_EXPORT and proof['source_geometry_sha256'] == GEOMETRY and
            proof['source_cache_plan_sha256'] == PLAN and proof['native_commonparts_modelparts_electric_parent_current_lowflags'] == 1 and
            D.sha(a.model / 'character.bin') == proof['character_sha256'] and D.sha(a.model / 'main.bin') == proof['main_sha256'] and
            D.sha(a.model / 'main_reqlist.txt') == proof['main_requests_sha256'],
            'Actual same-source paired32 emission/Main/model receipt and bytes required')
        D.need(all(D.sha(path) == digest for path, digest in proof['actual_input_RAW_sha256'].items()),
            'Actual emitted subject source/donor/primary witness changed')
        inputs.update(proof['actual_input_RAW_sha256'])
        inputs[str((a.model / 'native-model.json').resolve())] = a.emission_sha256
        for name,key in (('character.bin','character_sha256'),('main.bin','main_sha256'),('main_reqlist.txt','main_requests_sha256')):
            inputs[str((a.model / name).resolve())] = proof[key]
        payload = D.read(proof['source_payload']); D.need(D.sha(proof['source_payload']) == GEOMETRY, 'Actual source payload changed')
        expected_faces, packing_errors = expected(payload, fit, tiles); passes = packed_passes(payload, fit, tiles)
        built = MF.load(a.model / 'main.bin', a.model / 'character.bin', *proof['main_heads'], proof['character_head'])
        attrs = JAT.joint_attrs(built)
        D.need(len(built.char) <= D.CAP and len(built.main) <= D.CAP and MF.f32(built.main, built.attr) == 2.5 and len(FT.joint_order(built, 0)) == 30 and
            all(attrs[k] == fit['native_joint_attributes'][k] for k in ('joints', 'setup', 'animlock', 'hidden', 'effect', 'item_heavy', 'item_light')) and
            native_foot_profile_exact(attrs['foot'],fit['native_joint_attributes']['foot']),
            'Actual native cap/32 profile/30 parser/Size2.5/helper/setup/lock attributes differ')
        for detail in ('hi', 'lo'):
            joints = built.details[detail]['joints']; D.need(len(joints) == 32, 'Both actual descriptor arrays must contain authored32')
            for row, j in zip(fit['joints'], joints):
                v = row['bind_local_values']
                D.need(j.parent == row['parent'] and np.array_equal(np.asarray([*j.t, *j.r, *j.s], np.float32),
                    np.asarray([v[k] for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz')], np.float32)), 'Actual authored32 local/helper frame changed')
        pairs = {int(k): v for k, v in proof['pair_tables'].items()}
        D.need(set(pairs) == set(range(32)) and all(j.dl == pairs[j.index] for d in ('hi','lo') for j in built.details[d]['joints']),
            'Actual high/low source descriptor pair targets differ')
        common = built.ptr_main(built.attr + MF.A_COMMONPARTS)
        D.need(common is not None and common[0] == 'main' and all(built.main[common[1]+16*d+12] & 15 == 1 for d in (0,1)),
            'High/low commonpart must select native pre/current flags1')
        for owner, variants in built.modelparts.items():
            for pair in variants:
                D.need(len(pair) == 2 and all(p['dl'] == pairs[owner] and p['flags'] & 15 == 1 and
                    p['mobjsubs'] is None and p['scripts'] is None for p in pair), 'Actual high/low modelpart variant is not the owned pre/current pair')
        # Actual donor's slot3 aliases FTAttributes.size. V3 must allocate
        # a fresh complete4-word header, never reinterpret that donor float.
        contract = proof['model_Main_contract']; outer = built.ptr_main(built.attr + MF.A_SKELETON)
        header = contract['fresh_skeleton_header']; tables = {int(k):v for k,v in contract['own_skeleton_tables'].items()}
        D.need(outer == ('main', header) and header >= proof['original_main_bytes'] and
            header + 16 <= len(built.main) and built.main[built.attr:built.attr+4] == bytes.fromhex('40200000') and
            MF.u32(built.main, header) == contract['actual_skeleton_selector_new'] and header not in built.main_int and
            header not in built.main_ext and contract['actual_skeleton_selector_old'] == 7 and
            contract['legacy_header_selector_word_unchanged'] and MF.u32(built.main, contract['legacy_header_offset']) == 7,
            'Actual fresh4-word header/selector/Size2.5 or legacy donor selector differs')
        D.need(set(tables) == {1,2,3} and len(set(tables.values())) == 3,
            'Three explicit distinct owned32 skeleton arrays required')
        for sid, at in tables.items():
            D.need(at >= header + 16 and at + 32 * 8 <= len(built.main) and
                built.ptr_main(header + sid * 4) == ('main', at) and
                all(built.ptr_main(at + i*8) == ('char', pairs[i]) and built.main[at + i*8 + 4:at + i*8 + 8] == bytes((1,0,0,0)) for i in range(32)),
                'Actual owned electric table allocation/relocation/32 entries/flags differ')
        spans = sorted((at, at + 32*8) for at in tables.values())
        D.need(all(left[1] <= right[0] for left,right in zip(spans,spans[1:])),
            'Owned three electric arrays must not overlap')
        auxiliary = proof['genuine_auxiliary_arrays']
        D.need(proof['genuine_auxiliary_array_entries'] == 32 and proof['genuine_auxiliary_array_bytes_each'] == 128 and
            set(auxiliary) == {'mobjsubs','costume_matanim'} and len(set(auxiliary.values())) == 2,
            'Actual per-descriptor auxiliary container shape differs')
        for target in auxiliary.values():
            D.need(target >= proof['appended_source_base'] and target + 128 <= len(built.char) and
                built.char[target:target+128] == bytes(128) and all(target+4*i not in built.char_int for i in range(32)),
                'Genuine source32 NULL-entry char container is missing, nonzero or relocated')
        for detail in (0,1):
            field = common[1] + detail*16
            D.need(built.ptr_main(field+4) == ('char', auxiliary['mobjsubs']) and
                built.ptr_main(field+8) == ('char', auxiliary['costume_matanim']),
                'Actual COMMON auxiliary pointer must target genuine source32 containers, not NULL or fixture arrays')
        current, foot, off, note = legs.check(built)
        D.need(foot is not None and not off and not note, 'Actual own+X slope request contract failed')
        forms = [(d, built.details[d]['joints'], pairs) for d in ('hi', 'lo')]
        D.need(set(built.skeletons) == {1, 2, 3} and proof['actual_electric_form_ids'] == [1, 2, 3],
            'All three actual native electric routes must be retained')
        for sid, table in built.skeletons.items():
            D.need(set(table) == set(range(32)) and all(p['dl'] == pairs[o] and p['flags'] & 15 == 1 for o, p in table.items()),
                'Actual electric form lacks full owned32 pre/current targets/flags')
            forms.append(('electric'+str(sid), built.details['hi']['joints'], {o:p['dl'] for o,p in table.items()}))
        state_programs = validate_state_programs(built,proof,tiles)
        tile_words = {}
        for label, joints, targets in forms:
            contexts = contexts_for(built, joints, targets, proof['appended_source_base'])
            trace = actual_cache_trace(built, contexts, plan, passes, state_programs)
            draws = [(c['owner'], c['DL']) for c in contexts if c['DL'] is not None]
            geometry, _ = MF.decode_model(built, joints, {}, draws, carry_state=True)
            D.need(len(geometry.tris) == 2343, 'All actual2343 primitive passes required before material pairing')
            ordered_pass_ids = [row['pass_id'] for event in plan['events'] for row in event['draw']]
            actual = Counter()
            for index, tri in enumerate(geometry.tris):
                key, row, words = emitted_tile(built.char, geometry.materials[tri.material], tiles)
                D.need(key == passes[ordered_pass_ids[index]]['tile'], 'Actual ordered tile/material pass differs from source schedule')
                D.need(tuple(tri.tile_ul) == tuple(row['native_render_tile_UL_texels']), 'Actual emitted F2 differs')
                tile_words[key] = words
                corners = [tuple(map(int, (o, *pos, *n, round(st[0]*32), round(st[1]*32)))) for o,pos,n,st,rgba in tri.corners]
                actual[(key, cyclic(corners))] += 1
            D.need(actual == expected_faces and len(geometry.tris) == 2343, 'Independent actual GBI decode lost/rebound a source corner/material/pass')
            D.need(trace['actual_real_header_returns'] == sum(c['DL'] is not None for c in contexts),
                'Every actual context requires exactly one returned real-header call')
            D.need(trace['actual_bounded_state_only_calls'] == sum(proof['material_setup_runs'].values()),
                'Actual returning setup-call count differs from measured original ordered runs')
            result['forms'][label] = trace
        maximum = 0.
        for face in payload['faces']:
            for k, vertex in enumerate(face['vertices']):
                o = face['owners'][k]; q = np.asarray(payload['source_positions_native'][vertex]); inv = np.linalg.inv(fit['joints'][o]['bind_world_native'])
                local = np.rint((inv @ np.r_[q,1.])[:3])
                maximum = max(maximum, float(np.linalg.norm((built.details['hi']['joints'][o].world @ np.r_[local,1.])[:3]-q)*2.5))
        D.need(maximum <= 2., 'Actual int16/Float32 source surface exceeds unchanged2 at Size2.5 once')
        rgba = np.asarray(Image.open(tiles['candidate_image']).convert('RGBA'), np.uint16)
        candidate = ((rgba[:,:,0]>>3)<<11) | ((rgba[:,:,1]>>3)<<6) | ((rgba[:,:,2]>>3)<<1) | (rgba[:,:,3]>=128)
        D.need(set(tile_words) == set(tiles['tiles']), 'All44 actual native tiles must be reachable')
        comparisons = 0
        for key, words in tile_words.items():
            row = tiles['tiles'][key]; y, x = np.nonzero(words & 1); ox, oy = row['source_virtual_origin']
            D.need(len(x) == row['source_cells'] and np.array_equal(words[y,x], candidate[(oy+y-1)%256,(ox+x-1)%256]),
                'Actual mixed indexed/TLUT texel differs from reviewed source256 native5551 color')
            comparisons += len(x)
        D.need(comparisons == 45719 and not built.textureparts and all(D.sha(p) == h for p,h in inputs.items()),
            'Actual pixel coverage/expression or protected source input differs')
        result.update(pass_all=True, actual_emission_sha256=a.emission_sha256, actual_source_export_sha256=SOURCE_EXPORT,
            source_cache_plan_sha256=PLAN, actual_source_vertices=785, actual_source_faces=1554, actual_masked_passes=2343,
            actual_source_references=27, actual_native_descriptors=32, actual_ordinary_parser_entries=30,
            actual_native_tiles=44, actual_formats=tiles['formats'], actual_native_pixel_comparisons=45719,
            maximum_source_int16_plus_Float32_descriptor_error_at_Size2_5=maximum, source_surface_bound=2.,
            maximum_int16_packing_error_authoritative_frames_at_Size2_5=max(packing_errors), default_actor_Size=2.5,
            actor_Size_applied_once_to_comparison=True, actual_character_bytes=len(built.char), native_cap=D.CAP,
            exact_pixel_filter_alpha_coverage_words=True, actual_foot=current, actual_input_RAW_sha256=inputs,
            helper_sha256=D.sha(__file__), paired_pre_parent_post_current_semantics_explicit=True,
            actual_donor_skeleton_ids=[1], explicit_own_skeleton_ids=[1,2,3],
            fresh4_word_header_and_three32_tables_verified=True, actual_auxiliary_NULL_entry_containers_verified=True,
            shared44_material_plus_one_real_header_exact_state_programs_and_bounded_RETURNs_verified=True, capacity_ledger_sha256=LEDGER_POSITIVE,
            exact_profile_native_Float32_foot_lengths=True,
            encoded_foot_length_words={k:dict(actual=struct.pack('>f',attrs['foot'][k]).hex(),
                expected=struct.pack('>f',fit['native_joint_attributes']['foot'][k]).hex())for k in ('l_len','r_len')},
            native_constructor_matrix_modes_hide_NOTEXTURE_NULL_preload_proof_and_motion578_required=True)
        D.write(a.output / 'native-model-cache-audit.json', result)
    except BaseException:
        result['pass_all'] = False; result['exception'] = traceback.format_exc()
        (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(a.output / 'native-model-cache-audit.json', result); raise


if __name__ == '__main__':
    main()
