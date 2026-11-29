"""Real candidate32 constructor/draw/cache suppression diagnosis, not adoption.

Consumes actual paired Main/character bytes without synthetic commonparts.
Finite native allocators/resource relocation and graphics-output boundaries are
declared. Native construction/locks/point math/default/electric selection run.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import struct
import sys
import traceback

import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.audit_prepost_model_v5 import contexts_for, packed_passes, validate_state_programs
from scripts.godzilla import constructor_fixture_v3 as C
from scripts.rodman.kit_native_fixture import fault_context
from tests.blitz_mips import symbols

ROM_SHA = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
SYMBOLS_SHA = '4659dbd0b027ecef226e4cb91a26a039a398920b5924ab20aedc8360ae5dd228'
PAIRED_READY = '80a87619c55ebe92ad4019bb3317e66a480bd1c9703928819e6c3cf817a2b8f8'
EMISSION_POSITIVE = None
CACHE_POSITIVE = None
NATIVE_PRELOAD_POSITIVE = None
DLBUF, POINT = 0x81700000, 0x817F0000


class NativeRom(C.ConstructorRom):
    @staticmethod
    def offset(address):
        # Existing primary bounded ranges: real empty-MObj removal and drawing.
        if 0x800091F4 <= address < 0x8000926C or 0x80012D90 <= address < 0x80013D90:
            return address - 0x7FFFF400
        return C.ConstructorRom.offset(address)


def relocated(data, pointers, base):
    result = bytearray(data)
    for field, target in pointers.items(): struct.pack_into('>I', result, field, base + target)
    return result


def actual_constructor(rom, fighter, requests, detail):
    """Same native fragment/pools as existing fixture; actual Main paths only."""
    cpu = C.ConstructorMips(rom)
    D.need(rom.word(C.COSTUME_SCRATCH) == 0x0000FFFF, 'Actual captured costume scratch changed')
    cpu.map(C.COSTUME_SCRATCH, rom.block(C.COSTUME_SCRATCH, 4))
    cpu.map(C.O, bytes(0x10000))
    main = relocated(fighter.main, fighter.main_int, C.MAIN)
    D.need(len(requests) == len(fighter.main_ext), 'Actual Main dependency/relocation order required')
    unresolved = []
    for (field, target), request in zip(fighter.main_ext.items(), requests):
        if request == '${CHARACTER}': struct.pack_into('>I', main, field, C.CHARACTER + target)
        else: unresolved.append(dict(field=field, original_request=request, intentionally_not_fabricated=True))
    cpu.map(C.MAIN, main)
    cpu.map(C.CHARACTER, relocated(fighter.char, fighter.char_int, C.CHARACTER))
    pools = C.Pools(cpu)
    cpu.write(C.O + 0x84, C.FP); cpu.write(C.FP + 4, C.O)
    cpu.write(C.FP + 8, 0x35)  # Actual captured ordinary Giga engine-template class, not a Dragonite fighter-ID claim.
    cpu.write(C.FP + 0xE, detail, 1); cpu.write(C.FP + 0x10, 0, 1)
    cpu.write(C.FP + 0x9C8, C.MAIN + fighter.attr); cpu.write(C.FP + 0x190, 0)
    cpu.r[29] -= 0x100
    cpu.r[3], cpu.r[4] = C.FP, C.O
    cpu.r[16], cpu.r[20], cpu.r[21], cpu.r[22] = 0, C.MAIN + fighter.attr, C.FP, C.DESC_ARG
    cpu.write(cpu.r[29] + 0x60, C.O)
    try:
        cpu.run(0x800D8260, stop_at=0x800D8450, limit=1000000)
        D.need(cpu.native_entries[C.ENTRIES['setup_parts']] == 1 and cpu.native_entries[C.ENTRIES['SetAnimLocks']] == 1 and
            cpu.native_entries[C.ENTRIES['FTParts_native_initialization']] > 0 and cpu.native_entries[C.ENTRIES['native_matrix']] > 0,
            'Actual constructor/FTParts/locks/native matrices must execute')
    except BaseException as error:
        error.actual_constructor_cpu = cpu
        error.actual_constructor_pools = pools
        error.actual_allocator_counts = dict(pools.counts)
        error.actual_unresolved_external_resources = unresolved
        raise
    cpu.constructor_attr = fighter.attr
    return cpu, pools, unresolved


def source_snapshot(cpu, pools):
    observed = C.snapshot(cpu, pools)
    # The unchanged shared reader has Godzilla-specific descriptive labels.
    # These Dragonite source frames are ordinary authored frames, not aliases.
    for key in ('original_hidden_helper_game9_present', 'original_hidden_helper_game31_present', 'four_descriptor_alias_presence'):
        observed.pop(key)
    observed['actual_optional_source_helper_presence'] = {str(i):i+4 in observed['present_game_joints'] for i in (8,31)}
    return observed


def graph(cpu, pools):
    observed = source_snapshot(cpu, pools)
    pointers = {game: cpu.read(C.FP + 0x8E8 + game * 4) for game in observed['present_game_joints']}
    inverse = {node: game for game, node in pointers.items()}
    D.need(all(0 <= game < 36 for game in pointers) and len(pointers) <= 36,
        'Actual source32 plus native controls exceeds unchanged37-entry ABI')
    root = cpu.read(C.O + 0x74); seen = set(); order = []
    def visit(node, parent):
        previous = 0
        while node:
            D.need(node in inverse and node not in seen and cpu.read(node + 0x14) == parent and cpu.read(node + 0xC) == previous,
                'Actual allocated native graph has foreign/cyclic/nonreciprocal ancestry')
            seen.add(node); order.append(inverse[node])
            visit(cpu.read(node + 0x10), node)
            next_node = cpu.read(node + 8)
            if next_node: D.need(cpu.read(next_node + 0xC) == node, 'Actual native sibling backlink differs')
            previous, node = node, next_node
    visit(root, 1)
    D.need(seen == set(pointers.values()), 'Actual allocated DObj was detached/unreachable from native root')
    observed.update(actual_DFS_order=order, actual_gobj_root_game=inverse.get(root))
    return observed, pointers


def native_point(cpu, node, point):
    saved = cpu.r.copy(), cpu.f.copy(), cpu.hi, cpu.lo, cpu.condition, cpu.pc
    try:
        for i, value in enumerate(point): cpu.float_at(POINT + 4 * i, float(value))
        cpu.r[5] = POINT; cpu.run(0x800EDF24, a0=node, limit=500000)
        result = np.asarray([cpu.float_at(POINT + 4 * i) for i in range(3)])
        D.need(np.isfinite(result).all(), 'Actual native point returned nonfinite data; unsupported mode must not be normalized')
        return result
    finally:
        cpu.r[:], cpu.f[:], cpu.hi, cpu.lo, cpu.condition, cpu.pc = saved


def native_world(cpu, node):
    origin = native_point(cpu, node, (0, 0, 0))
    return np.column_stack([native_point(cpu, node, p) - origin for p in np.eye(3)]), origin


def install_observer(cpu, pools, fighter, form):
    cpu.map(DLBUF, bytes(0x10000)); cpu.map(POINT, bytes(16))
    cpu.map(0x800465B0, struct.pack('>4I', DLBUF, 0, 0, 0))
    cpu.map(0x800D62D0, struct.pack('>3f', 1., 1., 1.))
    cpu.actual_DL = []; cpu.prepared = set(); cpu.worlds = {}; cpu.graphics_services = []
    cpu.pointer_map = graph(cpu, pools)[1]; inverse = {node: game for game, node in cpu.pointer_map.items()}
    write = cpu.write
    def observe(address, value, size=4):
        write(address, value, size)
        if size == 4 and DLBUF <= address < DLBUF + 0x10000 and address % 8 == 4:
            D.need(cpu.read(address-4) == 0xDE000000 and cpu.r[17] in inverse, 'Actual native graphics output escaped observed DObj/DL contract')
            node = cpu.r[17]; game = inverse[node]; phase = 'post' if node in cpu.prepared else 'pre'
            matrix_node = node if phase == 'post' else cpu.read(node + 0x14)
            D.need(matrix_node in inverse and C.CHARACTER <= value < C.CHARACTER + len(fighter.char), 'Actual DL has a foreign matrix/program')
            if form == 'default': pair = cpu.read(node + 0x50)
            else:
                D.need(game >= 4, 'Electric source DL came from a native control-only DObj')
                field = fighter.skeletons[form][game-4]['field']; pair = cpu.read(C.MAIN + field)
            D.need(pair and cpu.read(pair + (4 if phase == 'post' else 0)) == value,
                'Actual native default/electric selected DObj pair pointer/phase differs')
            if matrix_node not in cpu.worlds: cpu.worlds[matrix_node] = native_world(cpu, matrix_node)
            cpu.actual_DL.append(dict(game=game, descriptor=game-4, phase=phase, matrix_game=inverse[matrix_node],
                target=value-C.CHARACTER, actual_selected_pair=pair-C.CHARACTER, mode_at_DL_emission=cpu.read(cpu.read(matrix_node+0x84))))
    cpu.write = observe
    def matrix_boundary(state):
        D.need(state is cpu and state.r[4] == 0x800465B0 and state.r[5] in inverse, 'Foreign RSP graphics-matrix boundary request')
        node = state.r[5]; state.prepared.add(node)
        if node not in state.worlds: state.worlds[node] = native_world(state, node)
        # Only RSP packing/output is supplied. Collision/point matrices above
        # execute real native code, preserving actual mode0/1/3 behavior.
        state.graphics_services.append(dict(kind='RSP_matrix_output_only', game=inverse[node], actual_mode=state.read(state.read(node+0x84))))
        state.r[2] = 0
    def fog_boundary(state):
        D.need(state is cpu and state.r[5] == C.FP and state.r[4] & 15 == 1, 'Foreign native fog/device request')
        state.graphics_services.append(dict(kind='fog_device_output_only', flags=state.r[4]))
    cpu.traps[0x80010D70] = matrix_boundary
    cpu.traps[0x800F1C08] = fog_boundary


def corner_key(tri, material):
    corners = [(o, tuple(p), tuple(n), tuple(st), tuple(c)) for o,p,n,st,c in tri.corners]
    return material, min(tuple(corners[i:]+corners[:i]) for i in range(3))


def decode_draw(cpu, fighter, joints, poison):
    cache = [(-100-i, (30000-i, 29000-i, 28000-i), (127, 0, 0), (-500.-i, -400.-i), (127,0,0,255)) for i in range(32)]
    if poison:
        cache = [(-200-i, (-30000+i, -29000+i, -28000+i), (0,127,0), (500.+i,400.+i),(0,127,0,255)) for i in range(32)]
    draws = [(r['matrix_game']-4, r['target']) for r in cpu.actual_DL]
    D.need(all(owner >= 0 for owner, dl in draws), 'A control-only matrix attempted to draw source geometry')
    geometry, _ = MF.decode_model(fighter, joints, {}, draws, cache=cache, carry_state=True)
    keys, invalid = Counter(), []
    for tri in geometry.tris:
        # Full emitted texture/material state is part of the native sequence.
        material = repr(geometry.materials[tri.material])
        keys[corner_key(tri, material)] += 1
        invalid.extend(o for o, *rest in tri.corners if o < 0)
    return geometry, keys, sorted(set(invalid))


def draw(cpu, pools, fighter, joints, form, poison):
    before, _ = graph(cpu, pools)
    cpu.actual_DL.clear(); cpu.prepared.clear(); cpu.worlds.clear(); cpu.graphics_services.clear()
    cpu.write(0x800465B0, DLBUF)
    # Existing native collision queries genuinely prime their caches first.
    for node in cpu.pointer_map.values(): native_world(cpu, node)
    cpu.run(0x800F1E60 if form == 'default' else 0x800F21B4, a0=cpu.read(C.O+0x74), limit=2000000)
    after, _ = graph(cpu, pools)
    for game, row in before['nodes'].items():
        actual = after['nodes'][game]
        D.need(all(row[k] == actual[k] for k in ('parent','child','next','prev','local_TRS_words','flags','FTParts_flags','XObjs')),
            'Native draw changed protected graph/TRS/flags/locks')
    geometry, keys, invalid = decode_draw(cpu, fighter, joints, poison)
    return geometry, keys, dict(actual_native_DL_rows=list(cpu.actual_DL), actual_poison_pattern=poison,
        poison_owner_survivors=invalid, actual_decoded_triangles=len(geometry.tris),
        actual_native_point_cache_and_world_API_executed=True, RSP_matrix_packing_or_GPU_executed=False,
        graphics_services=list(cpu.graphics_services))


def require_v3_allocations(built, emission, audit):
    """Read actual owned header/table/byte-flags/COMMON assets; no fixture repair."""
    D.need(emission['actual_donor_skeleton_ids'] == [1] and
        emission['explicit_new_own_skeleton_header_and_three32_tables'] and
        audit['actual_donor_skeleton_ids'] == [1] and audit['explicit_own_skeleton_ids'] == [1,2,3] and
        audit['fresh4_word_header_and_three32_tables_verified'] and audit['actual_auxiliary_NULL_entry_containers_verified'],
        'Actual V3 explicit own allocations are required; donor history has only one active form')
    declared = emission['model_Main_contract']; header = declared['fresh_skeleton_header']
    tables = {int(k):v for k,v in declared['own_skeleton_tables'].items()}
    pairs = {int(k):v for k,v in emission['pair_tables'].items()}
    D.need(built.ptr_main(built.attr+MF.A_SKELETON) == ('main',header) and
        header >= emission['original_main_bytes'] and header+16 <= len(built.main) and
        built.main[built.attr:built.attr+4] == bytes.fromhex('40200000') and
        MF.u32(built.main,header) == declared['actual_skeleton_selector_new'] and
        set(tables) == set(built.skeletons) == {1,2,3} and len(set(tables.values())) == 3,
        'Actual fresh4-word selector/header/three distinct own forms/defaultSize differs')
    for sid,at in tables.items():
        D.need(at >= header+16 and at+32*8 <= len(built.main) and
            built.ptr_main(header+sid*4) == ('main',at) and set(built.skeletons[sid]) == set(range(32)) and
            all(built.ptr_main(at+i*8) == ('char',pairs[i]) and built.main[at+i*8+4:at+i*8+8] == bytes((1,0,0,0)) for i in range(32)),
            'Actual electric32 entries require genuine pair targets and u8 flags01000000')
    auxiliary = emission['genuine_auxiliary_arrays']; common = built.ptr_main(built.attr+MF.A_COMMONPARTS)
    D.need(set(auxiliary) == {'mobjsubs','costume_matanim'} and len(set(auxiliary.values())) == 2 and
        emission['genuine_auxiliary_array_entries'] == 32 and emission['genuine_auxiliary_array_bytes_each'] == 128 and
        common is not None and common[0] == 'main', 'Actual COMMON source32 containers are required')
    for at in auxiliary.values():
        D.need(emission['appended_source_base'] <= at and at+128 <= len(built.char) and
            built.char[at:at+128] == bytes(128) and all(at+i*4 not in built.char_int for i in range(32)),
            'Genuine auxiliary char arrays must contain32 real unrelocated NULL entries')
    for detail in (0,1):
        at = common[1]+16*detail
        D.need(built.ptr_main(at+4) == ('char',auxiliary['mobjsubs']) and
            built.ptr_main(at+8) == ('char',auxiliary['costume_matanim']) and built.main[at+12]&15 == 1,
            'Actual high/low COMMON pointers/mode must remain source assets, never fixture replacements')


def require_v4_return_state_contract(built, emission, audit, tiles):
    """Actual45 state targets and reviewed RETURN receipts, no flat-DL assumption."""
    D.need(emission['capacity_ledger_sha256'] == audit['capacity_ledger_sha256'] ==
        'eaa2dd7a58ca8ab70935b40979eec9c220a2aee46c836b78846e0a0e93f5cccb' and
        emission['global_VTX_batch_and_DL_pooling_unchanged'] and emission['material_programs_state_only_single_return_level'] and
        audit['shared44_material_plus_one_real_header_exact_state_programs_and_bounded_RETURNs_verified'] and
        len(built.char) == emission['native_character_bytes'] == 259920 <= D.CAP,
        'Actual V4 measured-capacity/complete-File/state-only RETURN contracts required')
    programs = validate_state_programs(built,emission,tiles)
    D.need(len(programs) == 45 and Counter(p['kind']for p in programs.values()) == {'material':44,'prologue':1} and
        set(audit['forms']) == {'hi','lo','electric1','electric2','electric3'},
        'Actual45 explicit state-only targets and all five audited draw routes required')
    for form,trace in audit['forms'].items():
        D.need(trace['actual_bounded_state_only_calls'] == sum(emission['material_setup_runs'].values()) == 1470 and
            trace['actual_real_header_returns'] == len(emission['actual_contexts']) and
            trace['all2343_ordered_TRI_corners_exact'] and trace['actual_peak_retained'] == 22 and
            trace['actual_retained_load_episodes'] == 270 and trace['actual_maximum_scratch_slot_count'] <= 9,
            'Actual RETURN/source/cache counts differ from the complete source schedule')
        returns = [row for context in trace['actual_contexts']for row in context['actual_state_only_call_returns']]
        D.need(Counter(row['kind']for row in returns) == {'material':1470,'prologue':len(emission['actual_contexts'])},
            'Every material/header call must have its explicit bounded return receipt')
        for row in returns:
            field,target = row['call_field'],row['target']
            D.need(field%8 == 0 and 0 <= field < len(built.char)-7 and target in programs and
                built.char_int.get(field+4) == target and MF.u32(built.char,field) == 0xDE000000 and
                row['return_to'] == field+8 and row['kind'] == programs[target]['kind'] and
                row['material'] == programs[target]['material'] and
                row['alpha_active_on_RETURN'] == (row['kind']=='material'),
                'Actual returning G_DL target/word/caller-resume/alpha receipt differs')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('fit','tiles','model','audit','plan','rom','symbols','output'): p.add_argument('--'+key, type=Path, required=True)
    for key in ('emission-sha256','cache-sha256'): p.add_argument('--'+key, required=True)
    a = p.parse_args()
    D.need(all(re.fullmatch('[0-9a-f]{64}', h) for h in (a.emission_sha256,a.cache_sha256)), 'Actual paired emission/cache positive identities required')
    a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-real32-native-prepost-cache-controls-v4', diagnosis_completed=False,
        compatible_all_controls=False, native_fighter_accepted=False, installed=False, full_MakeFighter_executed=False,
        RSP_matrix_packing_or_GPU_executed=False, native_Size_pipeline_executed=False,
        source_error_Size_multiplier_applied_once=2.5, cases=[])
    cpu = None
    def save(): D.write(a.output/'native-prepost-controls.json', result)
    try:
        ready_path = ROOT/'artifacts/dragonite/prepost-audit-ready-v5/readiness.json'; ready = D.read(ready_path)
        D.need(D.sha(ready_path) == PAIRED_READY and all(D.sha(ROOT/p)==h for p,h in ready['helper_sha256'].items()) and
            all(D.sha(p)==h for p,h in ready['actual_input_RAW_sha256'].items()), 'Original64 and new audit65 inputs/helpers changed')
        fit, tiles, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve())
        proof = D.read(a.model/'native-model.json'); audit = D.read(a.audit/'native-model-cache-audit.json')
        D.need(proof['schema'] == 'dragonite-native32-parent-current-indexed44-model-v4' and
            audit['schema'] == 'dragonite-actual-prepost32-indexed44-cache-audit-v5' and
            proof['helper_sha256'] == ready['helper_sha256']['scripts/dragonite/emit_prepost_model_v4.py'] and
            audit['helper_sha256'] == ready['helper_sha256']['scripts/dragonite/audit_prepost_model_v5.py'],
            'Actual V4 producer and V5 independent-audit identities required')
        D.need(D.sha(a.model/'native-model.json') == a.emission_sha256 and proof['pass_emission'] and
            D.sha(a.audit/'native-model-cache-audit.json') == a.cache_sha256 and audit['pass_all'] and
            audit['actual_emission_sha256'] == a.emission_sha256 and audit['actual_native_descriptors'] == 32 and
            audit['actual_masked_passes'] == 2343 and audit['source_surface_bound'] == 2. and audit['default_actor_Size'] == 2.5,
            'Actual same-source paired emission/independent cache2 proof required')
        D.need(D.sha(a.rom) == ROM_SHA and D.sha(a.symbols) == SYMBOLS_SHA and
            D.sha(a.model/'character.bin') == proof['character_sha256'] and D.sha(a.model/'main.bin') == proof['main_sha256'],
            'Exact captured native engine/symbols/paired model/Main required')
        inputs.update({str(p.resolve()):D.sha(p) for p in (a.model/'native-model.json',a.audit/'native-model-cache-audit.json',
            a.model/'main.bin',a.model/'character.bin',a.model/'main_reqlist.txt',a.plan,a.rom,a.symbols)})
        rom = NativeRom(a.rom); sym = symbols(a.symbols)
        D.need(sym['Costumes.check_for_custom_costume_.image_index'] == C.COSTUME_SCRATCH and
            sym['Costumes.check_for_custom_costume_.special_part_index'] == C.COSTUME_SCRATCH+2 and
            [rom.word(sym['Character.static_part.table']+0x35*8+i*4) for i in (0,1)] == [0,0], 'Actual captured template-class/static-part contract changed')
        D.need(rom.word(0x800F2228) == 0x0C000000 | ((sym['Skeleton.skeleton_mode_2_'] >> 2) & 0x03FFFFFF) and
            rom.word(sym['Skeleton.skeleton_mode_2_']) == 0x8D8F0A88 and
            rom.word(0x800F2234) == 0x000FC0C0 and rom.word(0x800F2238) == 0x0018CF82 and
            all(rom.word(sym['Skeleton.enable_for_port']+4*i)==0 for i in range(4)),
            'Actual skeleton selector must read FP+A88 bits27..28 through its real captured hook')
        fighter = MF.load(a.model/'main.bin',a.model/'character.bin',*proof['main_heads'],proof['character_head'])
        require_v3_allocations(fighter,proof,audit)
        require_v4_return_state_contract(fighter,proof,audit,tiles)
        D.need(D.sha(a.model/'main_reqlist.txt') == proof['main_requests_sha256'], 'Actual V4 request bytes changed')
        requests = (a.model/'main_reqlist.txt').read_text().splitlines(); D.need(requests[-1]=='END OF REQ LIST','Actual request-list sentinel required'); requests=requests[:-1]
        plan = D.read(a.plan); pairs = {int(k):v for k,v in proof['pair_tables'].items()}
        payload = D.read(proof['source_payload']); owners = {o for face in payload['faces'] for o in face['owners']}
        D.need(set(owners) <= set(range(32)) and len(owners)==24 and len(plan['events'])==64 and
            all(not e['draw'] for e in plan['events'][::2]), 'Actual32/24-owner/preload-only pre-context contract required')
        # The authored neck precedes the original guide head. Use the actual
        # available modelpart slot, never the inherited descriptor3 fixture.
        modelpart_targets = sorted(fighter.modelparts)
        D.need(len(modelpart_targets) == 1, 'Actual Main must provide one unambiguous head modelpart slot')
        head_target = modelpart_targets[0]
        D.need(head_target == 4 and head_target+4 == 8 and
            fit['native_order_old_or_temporary'][head_target] == 3 and
            all(p['dl'] == pairs[head_target] and p['flags']&15 == 1
                for pair in fighter.modelparts[head_target] for p in pair),
            'Actual Main/fit head descriptor4/game8/own pointer-pair contract differs')
        result['actual_modelpart_minus1_target'] = dict(descriptor=head_target,game_joint=head_target+4,
            source_guide_head_descriptor=3,actual_Main_modelpart_slots=modelpart_targets,
            variants=[[dict(field=p['field'],pair=p['dl'],flags=p['flags'])for p in pair]
                for pair in fighter.modelparts[head_target]],
            derived_from_actual_Main_and_fit_order=True,no_NULL_fabrication=True)
        result['broad_visibility_control_target'] = dict(descriptor=3,game_joint=7,
            distinct_from_actual_head_modelpart_test=True)
        save()
        cases = [('normal',None),('actual_native_modelpart_minus1',head_target),('NOTEXTURE_input',3),('HIDDEN_input',3),('electric_NULL_entry_input',3)]
        for detail in (1,2):
            joints = fighter.details['hi' if detail==1 else 'lo']['joints']
            full_contexts = contexts_for(fighter,joints,pairs,proof['appended_source_base'])
            expected, _ = MF.decode_model(fighter,joints,{},[(c['owner'],c['DL'])for c in full_contexts if c['DL'] is not None],carry_state=True)
            baseline_by_host = {}
            for tri in expected.tris:
                baseline_by_host.setdefault(tri.joint,Counter())[corner_key(tri,repr(expected.materials[tri.material]))] += 1
            for form in ('default',1,2,3):
                for control,target in cases:
                    if control=='electric_NULL_entry_input' and form=='default': continue
                    result['active_case']=dict(detail=detail,form=form,control=control,target=target);save()
                    cpu,pools,unresolved = actual_constructor(rom,fighter,requests,detail)
                    initial,pointers = graph(cpu,pools)
                    result['active_actual_constructor_graph'] = initial
                    result['active_actual_DObj_pair_pointers'] = {str(g):hex(cpu.read(node+0x50)) for g,node in pointers.items() if g>=4}
                    result['active_unresolved_guide_resources'] = unresolved
                    save()
                    D.need(all(o+4 in pointers for o in owners), 'Actual constructor omits a weighted source owner; no allocation may be forced')
                    install_observer(cpu,pools,fighter,form)
                    if form != 'default':
                        # Native lw FP+A88 then sll3/srl30 extracts these bits.
                        # The captured Skeleton hook still executes normally.
                        cpu.write(C.FP+0xA88,(cpu.read(C.FP+0xA88)&~0x18000000)|(form<<27))
                    removed = set(); control_applied = True; unsupported_control_reason = None
                    if target is not None:
                        node=pointers[target+4]
                        if control=='actual_native_modelpart_minus1':
                            cpu.r[5],cpu.r[6]=target+4,0xFFFFFFFF;cpu.run(0x800E8C70,a0=C.O,limit=200000)
                            control_applied = cpu.read(node+0x50)==0
                            if not control_applied: unsupported_control_reason='Actual modelpart-1 callback did not clear its DObj pair; no NULL was fabricated'
                            if form=='default' and control_applied:removed={target}
                        elif control=='NOTEXTURE_input':cpu.write(node+0x54,cpu.read(node+0x54,1)|1,1);removed={target}
                        elif control=='HIDDEN_input':
                            cpu.write(node+0x54,cpu.read(node+0x54,1)|2,1);removed={target}
                            changed=True
                            while changed:
                                added={j.index for j in joints if j.parent in removed};changed=not added<=removed;removed|=added
                        else:
                            cpu.write(C.MAIN+fighter.skeletons[form][target]['field'],0);removed={target}
                    wanted=sum((v for h,v in baseline_by_host.items()if h not in removed),Counter())
                    result['active_control_graph'] = graph(cpu,pools)[0]
                    save()
                    observed_rows=[];compatibility=control_applied;maximum_source_error=0.
                    for poison in (0,1):
                        geometry,actual,row=draw(cpu,pools,fighter,joints,form,poison)
                        missing,extra=wanted-actual,actual-wanted
                        row.update(missing_expected_passes=sum(missing.values()),extra_or_corrupt_passes=sum(extra.values()),
                            compatible_with_only_requested_suppression=not missing and not extra)
                        compatibility &= bool(row['compatible_with_only_requested_suppression'])
                        if control=='normal':
                            D.need(not missing and not extra and len(geometry.tris)==2343 and not row['poison_owner_survivors'],
                                'Actual neutral native stream lost/rebound a source corner or retained poison')
                            ordered=[r['pass_id']for e in plan['events']for r in e['draw']]
                            pass_sources=[face for face in payload['faces']for tile in face['tile_passes']]
                            for i,tri in enumerate(geometry.tris):
                                face=pass_sources[ordered[i]]
                                for k,(owner,position,normal,st,rgba) in enumerate(tri.corners):
                                    node=pointers[owner+4];basis,origin=cpu.worlds[node]
                                    actual_world=basis@np.asarray(position)+origin
                                    source=np.asarray(payload['source_positions_native'][face['vertices'][k]])
                                    error=float(np.linalg.norm(actual_world-source)*2.5)
                                    if error>maximum_source_error:
                                        maximum_source_error=error
                                        result['active_worst_source_world_corner']=dict(pass_id=ordered[i],source_face=face['face'],corner=k,
                                            owner=owner,packed_local=list(position),actual_native_world=actual_world.tolist(),
                                            actual_source_native=source.tolist(),error_at_Size2_5=error)
                            save()
                            D.need(maximum_source_error<=2., 'Actual native constructor/cache-transformed source surface exceeds unchanged2 at Size2.5 once')
                        observed_rows.append(row)
                    result['cases'].append(dict(detail=detail,form=form,control=control,target=target,
                        actual_initial_graph=initial,actual_optional8_31_presence={str(i):i+4 in pointers for i in (8,31)},
                        actual_native_constructor_entries={hex(k):v for k,v in cpu.native_entries.items()},
                        maximum_native_world_source_error_at_Size2_5=maximum_source_error if control=='normal'else None,
                        only_expected_suppressed_draw_nodes=sorted(removed),compatible=compatibility,observations=observed_rows,
                        requested_control_applied=control_applied,unsupported_control_reason=unsupported_control_reason,
                        unresolved_guide_external_resources_not_substituted=unresolved))
                    save()
        D.need(len(result['cases'])==38 and all(D.sha(p)==h for p,h in inputs.items()),'All38 real constructor/control cases and immutable inputs required')
        result.update(diagnosis_completed=True,compatible_all_controls=all(r['compatible']for r in result['cases']),
            actual_cases=38,actual_poisoned_native_draws=76,actual_emission_sha256=a.emission_sha256,
            independent_cache_audit_sha256=a.cache_sha256,helper_sha256=D.sha(__file__),actual_input_RAW_sha256=inputs,
            retained_audit65_readiness_sha256=PAIRED_READY, genuine_V3_header_u8_tables_COMMON_asserted=True, V4_state_RETURNs_asserted=True,
            actual_Main_commonparts_never_replaced=True,native_constructor_default_electric_point_math_executed=True,
            boundary='No static graph/forced setup or modes. Explicit hide/NOTEXTURE/NULL diagnostic inputs; unsupported native behavior remains a counterexample. RSP packing/fog output supplied; GPU/motion578/full Files/physics/heap/fighter remain unaccepted.')
        save()
    except BaseException as error:
        result['diagnosis_completed']=False;result['compatible_all_controls']=False;result['exception']=traceback.format_exc()
        cpu=getattr(error,'actual_constructor_cpu',cpu)
        pools=getattr(error,'actual_constructor_pools',locals().get('pools'))
        if cpu is not None:
            result['actual_fault_context']=fault_context(cpu,'actual Dragonite constructor/prepost control before any fixture restore')
            result['actual_allocator_counts']=getattr(error,'actual_allocator_counts',None)
            result['actual_unresolved_external_resources']=getattr(error,'actual_unresolved_external_resources',None)
            result['actual_native_DL_at_fault']=getattr(cpu,'actual_DL',None)
            try: result['actual_native_graph_at_fault']=source_snapshot(cpu,pools)
            except BaseException as snapshot_error: result['fault_snapshot_unavailable_reason']=str(snapshot_error)
        save();(a.output/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
