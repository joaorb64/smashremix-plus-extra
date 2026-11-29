"""Dragonite32 exact whole-face cache reloads using native parent/current DL pairs.

New character-local study only. Old emitter/shared defaults/source stay exact.
Native constructor/matrix/visibility/preload and full578 motion remain unproved.
"""
import argparse
from collections import Counter
import copy
import hashlib
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import gbi_writer as GW
import import_fighter as IF
import materials as MAT
import model_files as MF
import jointmap as JM
import jointattrs as JAT
import gamedata as GD
from SSB import N64, SSBtbl
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.emit_indexed_model_v1 import Tiles, mapping, source_object
from scripts.dragonite.donor_prologue_v1 import actual_prologue

PLAN = '306d3bcf24780a18eb2c97e5dc78e887f1e335009402fe22372bd23f54e4befd'
SOURCE_EXPORT = '42b163243e7bf06e02e5f8f4df3545a4c8be19ac474c960b63216778602ccba0'
GEOMETRY = 'c83e912d67ff373e5674d87c9ddf3b73e59e2d6b74faf76b0e12221781cbf4e8'
REVIEW = 'e9fa29ec938df90c78c8ff19e0c453158e18e123335efb08202a27c11ab8d436'
DONOR_CONTRACT = '0e9dadeec5e7fc3f6bdf085a2f9e99e097ed206c560fb8e4fe4435d472b96279'
EMISSION_POSITIVE = None
CACHE_POSITIVE = None
NATIVE_PRELOAD_POSITIVE = None
LEDGER_POSITIVE = 'eaa2dd7a58ca8ab70935b40979eec9c220a2aee46c836b78846e0a0e93f5cccb'
STATE_OPS = {0xD7,0xD9,0xE2,0xE3,0xE6,0xE7,0xE8,0xF0,0xF2,0xF3,0xF5,0xF9,0xFA,0xFB,0xFC,0xFD}


def matched_main(native, manifest, fit, descriptor, dls, auxiliary_arrays):
    files = manifest['fighter_files']; table = SSBtbl.fromROM(N64(Path(manifest['source']['rom']).read_bytes()))
    def unpacked_length(entry):
        return struct.unpack_from('>I', entry.data, 4)[0] if entry.data[:4] == b'vpk0' else len(entry.data)
    matches = [i for i, entry in enumerate(table) if unpacked_length(entry) == len(native.main) and bytes(entry.extract('data')) == native.main]
    D.need(len(matches) == 1, 'Actual native Main resource identity must be unique')
    ids = [v[0] for v in struct.iter_unpack('>H', table[matches[0]].idx)]
    D.need(len(ids) == len(native.main_ext), 'Actual Main external dependency order required')
    char_ids = {fid for field, fid in zip(native.main_ext, ids) if bytes(table[fid].extract('data')) == native.char}
    D.need(len(char_ids) == 1, 'Actual native character dependency identity required')
    character_id = next(iter(char_ids)); lines = ['${CHARACTER}' if fid == character_id else f'{fid:04X} retained guide resource' for fid in ids]
    reloc = JM.Relocator(native.main, files['main_int_head'], files['main_ext_head'], lines)
    jm = mapping(native, fit); notes, where = [], {}
    # Only the modelpart container is remapped here. The source electric table
    # and three-word header remain historical; new own arrays are allocated.
    mp = native.ptr_main(native.attr + MF.A_MODELPARTS)
    if mp is not None and mp[0] == 'main':
        where['modelparts'] = reloc.remap(mp[1], 4, len(native.details['hi']['joints']), jm.order, native.attr + MF.A_MODELPARTS)
        notes.append('modelpart container rebuilt in authored32 order')
    changed, cleared = {}, []
    def point(field, target):
        found = [i for i, (old, _) in enumerate(reloc.ext) if reloc.fmap.get(old, old) == field]
        if found:
            D.need(len(found) == 1 and reloc.ext_lines[found[0]] == '${CHARACTER}', 'Body route crosses a different resource')
            old, _ = reloc.ext[found[0]]; reloc.ext[found[0]] = (old, target)
        else:
            D.need(MF.u32(reloc.d, field) == 0, 'New own body route must occupy a real empty field')
            reloc.add_ext(field, target, '${CHARACTER}')
        changed[field] = target
    def clear(field):
        for old, _ in reloc.ext:
            if reloc.fmap.get(old, old) == field: reloc.fmap[old] = None
        for old in reloc.int:
            if reloc.fmap.get(old, old) == field: reloc.fmap[old] = None
        struct.pack_into('>I', reloc.d, field, 0); cleared.append(field)
    common = native.ptr_main(native.attr + MF.A_COMMONPARTS)
    D.need(common is not None and common[0] == 'main', 'Actual high/low commonpart container required')
    for detail in (0, 1):
        field = common[1] + detail * 16; point(field, descriptor)
        point(field + 4, auxiliary_arrays['mobjsubs']); point(field + 8, auxiliary_arrays['costume_matanim'])
        reloc.d[field + 12] = 1  # Native parent-pre/current-post pair; separate from detail selection.
    for old, variants in native.modelparts.items():
        owner = jm.idx(old); D.need(owner in dls, 'Actual head variant has no own source surface')
        for pair in variants:
            for part in pair:
                D.need(part['field'] is not None, 'Only actual Main-resident guide variants supported')
                field = part['field']; point(field, dls[owner])
                for delta in (4, 8, 12): clear(field + delta)
                reloc.d[field + 16] = 1
    outer = native.ptr_main(native.attr + MF.A_SKELETON)
    D.need(outer is not None and outer[0] == 'main', 'Actual native electric table container required')
    selector = MF.u32(native.main, outer[1]); mapped_selector = jm.game(selector)
    D.need(mapped_selector is not None, 'Actual skeleton selector references a removed carrier')
    # The actual donor has only three header words before defaultSize.
    # Never write slot3 in place: it would overwrite FTAttributes.size=2.5.
    header = reloc.alloc(4 * 4, 4)
    D.need(header >= len(native.main), 'Owned header must be newly allocated after the original Main')
    struct.pack_into('>I', reloc.d, header, mapped_selector)
    D.need(native.attr + MF.A_SKELETON in reloc.int, 'Actual internal skeleton selector-container pointer required')
    reloc.int[native.attr + MF.A_SKELETON] = header
    own_skeleton_tables = {}
    for sid in (1, 2, 3):
        at = reloc.alloc(32 * 8, 4); own_skeleton_tables[sid] = at
        reloc.new_int[header + sid * 4] = at
        for i in range(32):
            field = at + 8 * i; point(field, dls[i])
            # FTSkeleton.flags is u8 followed by three alignment bytes.
            reloc.d[field + 4:field + 8] = bytes((1, 0, 0, 0))
    attrs = copy.deepcopy(fit['native_joint_attributes']); attrs['texture_parts'] = [[0, 0, 0], [0, 0, 0]]
    attr_plan = JAT.plan(native, attrs, manifest['joint_attrs'])
    D.need(not attr_plan.new and not attr_plan.unlink, 'Actual32 attributes require an undeclared extra resource')
    for field, data in attr_plan.writes: reloc.d[field:field + len(data)] = data
    hurt = []
    for i in range(11):
        field = native.attr + GD.HURTBOX_OFF + i * GD.HURTBOX_SIZE; old = struct.unpack_from('>i', native.main, field)[0]
        new = jm.game(old); D.need(new is not None, 'Guide hurtbox anchor was removed; own collision pass required first')
        struct.pack_into('>i', reloc.d, field, new); hurt.append(dict(slot=i, guide_old_joint=old, mapped_own_joint=new))
    main, ih, eh, request = reloc.finish()
    D.need(len(main) <= D.CAP and all(field % 4 == target % 4 == 0 and
        field < D.CAP and target < D.CAP for chain in (MF.chain(main, ih), MF.chain(main, eh))
        for field, target in chain.items()), 'Actual Main/relocation capacity changed')
    D.need(main[native.attr:native.attr+4] == native.main[native.attr:native.attr+4] and MF.f32(main, native.attr) == 2.5, 'Default Size must stay exact and be applied once by the engine')
    return main, ih, eh, request, dict(modelpart_and_skeleton_remap=notes, changed_body_fields=changed,
        cleared_inline_material_expression_fields=cleared, fitted32_joint_attributes=attrs,
        actual_skeleton_selector_old=selector, actual_skeleton_selector_new=mapped_selector,
        actual_donor_skeleton_ids=sorted(native.skeletons), explicit_own_skeleton_ids=[1, 2, 3],
        fresh_skeleton_header=header, fresh_skeleton_header_words=4, own_skeleton_tables=own_skeleton_tables,
        legacy_header_offset=outer[1], legacy_header_selector_word_unchanged=MF.u32(main, outer[1]) == selector,
        original_default_Size_RAW_preserved=main[native.attr:native.attr+4].hex(), genuine_COMMON_auxiliary_arrays=auxiliary_arrays,
        guide_hurtbox_anchor_remap=hurt, guide_hurtbox_extents_stats_physics_unaccepted=True,
        original_shield_resource_motion_callbacks_unaccepted=True)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('fit', 'tiles', 'source', 'donor', 'plan', 'ledger', 'output'):
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--ledger-sha256', required=True)
    a = p.parse_args(); a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-native32-parent-current-indexed44-model-v4', pass_emission=False,
        installed=False, native_constructor_matrix_visibility_or_motion_verified=False)
    try:
        fit, tiles, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve())
        D.need(LEDGER_POSITIVE is not None and a.ledger_sha256 == LEDGER_POSITIVE and
            D.sha(a.ledger) == LEDGER_POSITIVE, 'Actual root-reviewed allocation measurement pin required before V4 emission')
        ledger = D.read(a.ledger)
        D.need(ledger['measurement_completed'] and ledger['helper_sha256'] ==
            '92497fb3c4c138257deb5ab12211f0ca7f2099d2f8cb328c8457b06566eadd40' and
            ledger['failed_V3_reconstruction']['blob_bytes'] == 676928 and
            ledger['failed_V3_reconstruction']['total_character_bytes'] == 740992 and
            ledger['typed64_shared_RETURN_header_shared44_reconstruction']['within_unchanged_cap'] and
            ledger['typed64_shared_RETURN_header_shared44_reconstruction']['global_VTX_pooling_unchanged'] and
            ledger['no_nested_state_calls_or_VTX_TRI_matrix_cache_or_segment_commands'],
            'Actual exact failed reconstruction and unchanged-cap shared44 feasibility required')
        inputs[str(a.ledger.resolve())] = LEDGER_POSITIVE
        ledger_expected = ledger['typed64_shared_RETURN_header_shared44_reconstruction']
        D.need(ledger['actual_typed_header_contract']['exact_state_header_bytes'] == 64 and
            ledger['actual_typed_header_contract']['actual_internal_pointer_fields'] == [] and
            ledger_expected['category_bytes']['shared_real_prologue_state_program'] == 72,
            'Actual typed64 plus returning72-byte source header feasibility required')
        review_path = ROOT / 'artifacts/dragonite/cache-reload-research-v1/independent-review-v1.json'
        D.need(D.sha(a.plan) == PLAN and D.sha(review_path) == REVIEW and
            D.sha(a.source / 'source-export.json') == SOURCE_EXPORT and
            D.sha(a.source / 'source-geometry.json') == GEOMETRY, 'Actual source and independently reviewed parent/current schedule required')
        plan = D.read(a.plan); payload = D.read(a.source / 'source-geometry.json'); source = D.read(a.source / 'source-export.json')
        D.need(source['pass_source_export'] and plan['static_plan_fits'] and plan['peak_retained'] == 22 and
            plan['minimum_scratch'] == 10 and plan['additional_matrix_alias_frames'] == 0 and len(plan['events']) == 64,
            'Measured unchanged32/2343/peak22 plan required; no alias/profile or cache cap waiver')
        inputs.update({str(a.plan.resolve()): PLAN, str(review_path): REVIEW,
            str((a.source / 'source-export.json').resolve()): SOURCE_EXPORT,
            str((a.source / 'source-geometry.json').resolve()): GEOMETRY})
        manifest = D.read(a.donor / 'manifest.json'); files = manifest['fighter_files']
        native = MF.load(a.donor / files['main'], a.donor / files['char'], files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        witness_path = ROOT / 'artifacts/dragonite/skeleton-COMMON-contract-v3/actual-donor-contract.json'
        witness = D.read(witness_path)
        D.need(D.sha(witness_path) == DONOR_CONTRACT and set(native.skeletons) == {1} and len(native.skeletons[1]) == 18,
            'Actual one-active-form donor contract required; no invented three-form predecessor')
        D.need(D.sha(a.donor / 'manifest.json') == witness['actual_donor_manifest_sha256'] and
            D.sha(a.donor / files['main']) == witness['actual_donor_main_sha256'] and
            D.sha(a.donor / files['char']) == witness['actual_donor_character_sha256'],
            'Actual donor manifest/Main/character bytes must match the primary witness')
        inputs[str(witness_path)] = DONOR_CONTRACT
        native_outer = native.ptr_main(native.attr + MF.A_SKELETON)
        D.need(native_outer is not None and native_outer[0] == 'main' and native_outer[1] + 12 == native.attr and
            MF.u32(native.main, native_outer[1]) == 7 and native.ptr_main(native_outer[1]+8) is None and
            MF.u32(native.main, native_outer[1]+8) == 0 and native.main[native.attr:native.attr+4] == bytes.fromhex('40200000'),
            'Actual three-word header/NULL slot2/Size2.5 boundary changed')
        obj, textures = source_object(payload, tiles), Tiles(tiles)
        inverse = [np.linalg.inv(j['bind_world_native']) for j in fit['joints']]
        passes = []
        for material, vertices in obj['tris']:
            corners = []
            for v in vertices:
                owner = int(obj['joint'][v]); point = (inverse[owner] @ np.r_[obj['pos'][v], 1.])[:3]
                normal = inverse[owner][:3, :3] @ obj['nrm'][v]; normal /= np.linalg.norm(normal)
                data = GW.vertex(point, normal, obj['uv'][v] * [64, 32])
                corners.append((owner, data.hex()))
            passes.append((material, corners))
        D.need(len(passes) == 2343, 'All actual1554/2343 source passes required')
        base = (len(native.char) + 7) & ~7; blob = GW.Blob(base); stored = {}
        def store(data):
            if data not in stored: stored[data] = blob.add(data, 8)
            return stored[data]
        prologue, prologue_contract = actual_prologue(native)
        D.need(D.sha(ROOT/'scripts/dragonite/donor_prologue_v1.py') ==
            '9d31836556d31c684fc40b76ea6e2637d0a261bdd022090fde0b3d2222a90021' and
            prologue_contract == ledger['actual_typed_header_contract'] and IF.MIN_FREE_SLOTS == 9,
            'Exact typed real donor lighting/FC header and unchanged MIN9 required')
        shared_header = blob.add(prologue+GW.g(0xDF000000),8)
        prologue_call = GW.g(0xDE000000)
        state_programs, setup_counts = {}, Counter()
        def setup(dw, material):
            setup_counts[material] += 1
            if material not in state_programs:
                tile = textures.get(material)
                D.need(tile.cutout and not tile.uses_mobj() and not tile.special(), 'Actual opaque indexed binary mask material required')
                prefix = GW.g(0xE7000000) + b''.join(GW.g(*c) for c in tile.state_commands())
                code, fix = tile.block(0)
                pointers = [(len(prefix)+off, store(tile.inline_data(kind))) for off,kind in fix]
                code = prefix+code
                D.need(len(code)%8 == 0 and all(code[i] in STATE_OPS for i in range(0,len(code),8)) and
                    all(code[off] == 0xFD and off%8 == 0 for off,target in pointers),
                    'Shared material program must contain only exact texture/state commands and FD relocations')
                at = blob.add(code+GW.g(0xDF000000),8)
                for off,target in pointers: blob.ptr(at+off+4,target)
                state_programs[material] = dict(offset=at, bytes=len(code)+8,
                    exact_original_unrelocated_setup_sha256=hashlib.sha256(code).hexdigest(),
                    commands_before_RETURN=len(code)//8, relocated_FD_fields=[at+off+4 for off,target in pointers])
            # Native G_DL push/return, not G_BRANCH: caller cache/matrix is unchanged.
            dw.raw(GW.g(0xDE000000),[(0,state_programs[material]['offset'])])
            dw.alpha_compare = True
        event_dls, cache, live, seen = {}, {}, {}, []
        maximum, episodes, contexts = 0, 0, []
        for index, event in enumerate(plan['events']):
            node = index // 2; owner = fit['joints'][node]['parent'] if index % 2 == 0 else node
            D.need(event['context'] == index and event['node'] == node and event['owner'] == owner and
                len(live) == event['retained_before'], 'Authored32 DFS/parent-current matrix context or live cache differs')
            dw = GW.DLWriter(blob, prologue_call); dw.fixups.append((0,0,shared_header)); dw.wedges = {}; dw.alpha_compare = False
            runs = []
            for row in event['draw']:
                material, corners = passes[row['pass_id']]
                D.need(material == row['material'] and node == max(o for o, data in corners), 'Source material or original triangle draw node moved')
                triangle = []
                for (joint, data), slot in zip(corners, row['corner_slots']):
                    if isinstance(slot, str):
                        D.need(slot == 'current_owner_scratch0..8' and joint == owner, 'Scratch VTX requires the actual current matrix owner')
                        key = (joint, data); dw.wedges[key] = bytes.fromhex(data); triangle.append(key)
                    else:
                        D.need(9 <= slot < 32 and slot in live and cache[slot] == (joint, data), 'Foreign source corner has no exact retained owner/VTX episode')
                        triangle.append(('slot', slot))
                if runs and runs[-1][0] == material: runs[-1][1].append(triangle)
                else: runs.append([material, [triangle]])
                seen.append(row['pass_id'])
            for material, triangles in runs: GW.emit_tris(dw, {material: triangles}, setup, limit=9)
            for slot in list(live):
                if live[slot] == index: del live[slot]
            for load in event['loads']:
                D.need(load['owner'] == owner and 9 <= load['slot'] < 32 and load['slot'] not in live and
                    load['last_use_context'] > index, 'Actual parent/current retained reload overwrites a live corner or changes owner')
                D.need(any((owner, load['native_VTX_hex']) in corners for _, corners in passes), 'Reload is not an actual original packed source corner')
                dw.vtx([bytes.fromhex(load['native_VTX_hex'])], load['slot'])
                cache[load['slot']] = (owner, load['native_VTX_hex']); live[load['slot']] = load['last_use_context']; episodes += 1
            D.need(len(live) == event['retained_after_load'] <= 23, 'Actual retention violates unchanged cache32/MIN9')
            maximum = max(maximum, len(live))
            if dw.alpha_compare: dw.raw(GW.g(0xE7000000) + b''.join(GW.g(*c) for c in MAT.ALPHA_COMPARE_OFF))
            if event['draw'] or event['loads']:
                D.need(owner is not None, 'Root-pre cannot invent a source matrix owner')
                event_dls[index] = dw.finish()
                contexts.append(dict(context=index, node=node, phase='pre' if index % 2 == 0 else 'post', matrix_owner=owner, DL=event_dls[index]))
        D.need(Counter(seen) == Counter(range(2343)) and not live and maximum == 22 and episodes == 270,
            'Complete exact2343/270/peak22 schedule required')
        D.need(len(state_programs) == 44 and dict(setup_counts) == ledger_expected['per_material_setup_runs'],
            'Actual44 material programs and every ordered setup run must match measured program')
        pairs = {}
        for node in range(32):
            pair = blob.add(bytes(8), 8)
            for phase in (0, 1):
                if node * 2 + phase in event_dls: blob.ptr(pair + phase * 4, event_dls[node * 2 + phase])
            pairs[node] = pair
        array = bytearray(); depths = {}
        for row in fit['joints']:
            index = row['index']; parent = row['parent']; depths[index] = 0 if parent is None else depths[parent] + 1
            v = row['bind_local_values']; array.extend(struct.pack('>II9f', depths[index], 0,
                *[v[k] for k in ('tx', 'ty', 'tz', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz')]))
        array.extend(struct.pack('>I', MF.DOBJDESC_END)); descriptor = blob.add(array, 8)
        # Real per-descriptor NULL containers, consumed by native hidden setup.
        auxiliary_arrays = dict(mobjsubs=blob.add(bytes(32 * 4), 8), costume_matanim=blob.add(bytes(32 * 4), 8))
        for node, pair in pairs.items(): blob.ptr(descriptor + node * 44 + 4, pair)
        sizes = dict(original_character_bytes=len(native.char), actual_blob_base=base, actual_blob_bytes=len(blob.b),
            actual_total_bytes=base + len(blob.b), actual_max_pointer_field=max(f for f, t in blob.ptrs),
            actual_max_pointer_target=max(t for f, t in blob.ptrs), native_cap=D.CAP)
        D.write(a.output / 'preappend-sizes.json', sizes)
        D.need(sizes['actual_total_bytes'] == ledger_expected['total_character_bytes'],
            'Actual emitted allocation size differs from the root-reviewed exact ledger')
        D.need(sizes['actual_total_bytes'] <= D.CAP and sizes['actual_max_pointer_field'] // 4 <= 65535 and
            sizes['actual_max_pointer_target'] // 4 <= 65535, 'Actual paired study exceeds unchanged native File/relocation capacity')
        character = bytes(GW.append_blob(native.char + bytes(base-len(native.char)), blob, files['char_int_head'], MF.chain))
        D.need(len(character) <= D.CAP, 'Complete paired32/indexed44 File exceeds unchanged cap')
        main, ih, eh, request, contract = matched_main(native, manifest, fit, descriptor, pairs, auxiliary_arrays)
        (a.output / 'character.bin').write_bytes(character); (a.output / 'main.bin').write_bytes(main)
        (a.output / 'main_reqlist.txt').write_text('\n'.join(request + ['END OF REQ LIST']) + '\n', encoding='utf-8')
        D.need(all(D.sha(p) == h for p, h in inputs.items()), 'Emission changed an original input')
        result.update(pass_emission=True, source_export_sha256=SOURCE_EXPORT, source_geometry_sha256=GEOMETRY,
            source_payload=str((a.source / 'source-geometry.json').resolve()), source_cache_plan_sha256=PLAN,
            static_independent_review_sha256=REVIEW, character_sha256=D.sha(a.output / 'character.bin'), main_sha256=D.sha(a.output / 'main.bin'),
            main_requests_sha256=D.sha(a.output / 'main_reqlist.txt'),
            main_heads=[ih, eh], character_head=files['char_int_head'], descriptor=descriptor, pair_tables=pairs,
            actual_contexts=contexts, appended_source_base=base, native_character_bytes=len(character), original_main_bytes=len(native.main),
            actual_preappend_sizes=sizes, source_faces=1554, masked_whole_triangle_passes=2343, source_vertices=785,
            source_references=27, descriptors=32, ordinary_parser_entries=30, distinct_owners=24,
            mixed_native_formats=tiles['formats'], exact_tile_texel_palette_bytes=83168, default_actor_Size=2.5,
            actual_electric_form_ids=[1, 2, 3], actual_donor_skeleton_ids=sorted(native.skeletons),
            explicit_new_own_skeleton_header_and_three32_tables=True, actual_donor_contract_sha256=DONOR_CONTRACT,
            genuine_auxiliary_arrays=auxiliary_arrays, genuine_auxiliary_array_entries=32, genuine_auxiliary_array_bytes_each=128,
            shared_material_state_programs=state_programs, material_setup_runs=dict(setup_counts),
            capacity_ledger_sha256=LEDGER_POSITIVE, global_VTX_batch_and_DL_pooling_unchanged=True,
            material_programs_state_only_single_return_level=True,
            shared_donor_state_prologue=dict(offset=shared_header,bytes=72,source_contract=prologue_contract),
            typed_donor_prologue_helper_sha256='9d31836556d31c684fc40b76ea6e2637d0a261bdd022090fde0b3d2222a90021',
            no_actor_Size_baked_in_positions=True, actual_input_RAW_sha256=inputs, model_Main_contract=contract,
            native_commonparts_modelparts_electric_parent_current_lowflags=1, retained_peak=22, retained_episodes=270,
            helper_sha256=D.sha(__file__), actual_model_writer='Character-local native pre/current contexts with unchanged GW.emit_tris scratch9',
            emitted_cache_native_constructor_modes_visibility_preloads_motion578_GPU_pending=True)
        D.write(a.output / 'native-model.json', result)
    except BaseException:
        result['pass_emission'] = False; result['exception'] = traceback.format_exc()
        (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(a.output / 'native-model.json', result); raise


if __name__ == '__main__':
    main()

