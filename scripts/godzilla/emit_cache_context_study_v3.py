"""Emit the measured600-face parent/current cache schedule, then decode it.

This produces an uninstalled relocatable character-data study with32 DObjDesc
entries and native lowflag1 pre/post DL pairs. It is NOT a matched fighter:
Main/LOD/forms/setup/NULL animation expansion/render hook/native draw still need
their own execution proof. Original source geometry/material/VTX bytes stay
exact; cache32 and nine scratch slots are unchanged. Actual source alpha
cutout uses the existing material state and alpha-compare cleanup unchanged.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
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
import model_files as MF
import materials as MAT
from scripts.godzilla.build_native_model import OwnMaterials, cyclic

SOURCE_SHA = '6d0894fbe7cdc6567613f50f4b2c4e8f633aad986e3616f4b538151821a0bdfa'
PLAN_SHA = 'ef20d80c85b0ce4271de8de77641431941ac8737d0491c6a89f386d4975705a4'
PROOF_SHA = 'd84fcd13067eb07058f0e56d5875a2be78e77252671f60a07fbb09b735b7781c'
ALIASES = {28: 1, 29: 2, 30: 3, 31: 4}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--cache-plan', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-emitted600-native-prepost-cache-context-study-v3',
                  pass_all=False, matched_fighter=False, installed=False,
                  native_CPU_draw_executed=False, GPU_or_live_gameplay_verified=False)

    def save():
        (output / 'emitted-cache-context.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        geometry_path, proof_path = (a.source_dir / n for n in ('source-geometry.json', 'source-export.json'))
        need(sha(geometry_path) == SOURCE_SHA and sha(proof_path) == PROOF_SHA and sha(a.cache_plan) == PLAN_SHA,
             'Exact actual source/material600 and measured cache plan required')
        payload, proof, plan = map(read, (geometry_path, proof_path, a.cache_plan))
        need(proof['pass_all'] and sha(proof['candidate']) == proof['candidate_sha256'] and
             proof['source_geometry_sha256'] == SOURCE_SHA and plan['cache_schedule_pass'] and
             plan['source_faces'] == 600 and plan['cache32'] == 32 and plan['MIN_FREE_SLOTS'] == 9 and
             plan['max_retained'] == 23 and plan['all600_faces_exactly_once'], 'Accepted unmodified cache/source inputs required')
        donor = read(a.donor_dir / 'manifest.json')
        files = donor['fighter_files']
        original = MF.load(a.donor_dir / files['main'], a.donor_dir / files['char'],
                           files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        original_inputs = {str(path): sha(path) for path in
            (geometry_path, proof_path, a.cache_plan, Path(proof['candidate']),
             a.donor_dir / files['main'], a.donor_dir / files['char'])}
        textures = OwnMaterials(payload['materials'])
        inverse = [np.linalg.inv(j['bind_world_native']) for j in payload['joints']]
        # Reconstruct every packed corner from actual source, independently of
        # the cache plan's precomputed hex fields.
        face_keys = {}
        for index, (name, corners) in enumerate(payload['tris']):
            material = textures.get(name)
            keys = []
            for v in corners:
                owner = payload['joint'][v]
                point = (inverse[owner] @ [*payload['pos'][v], 1])[:3]
                normal = inverse[owner][:3, :3] @ payload['nrm'][v]
                normal /= np.linalg.norm(normal) or 1
                data = GW.vertex(point, normal, np.asarray(payload['uv'][v]) * [material.w, material.h])
                keys.append((owner, name, data.hex()))
            face_keys[index] = keys
        need(len(face_keys) == 600, 'Complete original600 faces required')
        base = len(original.char) + (-len(original.char)) % 8
        blob, stored = GW.Blob(base), {}

        def store(data):
            if data not in stored:
                stored[data] = blob.add(data, 8)
            return stored[data]

        common = original.ptr_main(original.attr + MF.A_COMMONPARTS)
        need(common is not None and common[0] == 'main', 'Actual native commonparts container required')
        detail_flags = [original.main[common[1] + detail * 16 + 12] & 15 for detail in range(2)]
        need(detail_flags == [1, 1], 'Actual giant hi/lo pre/post pair mode required')
        prologue, prologue_origin = b'', None
        for joint in original.details['hi']['joints']:
            if joint.dl is None:
                continue
            for phase in range(2):
                target = original.char_int.get(joint.dl + phase * 4)
                if target is None:
                    continue
                candidate = IF.prologue_of(original, target)
                if len(candidate) >= 16:
                    need(all(candidate[i] in {0xE7, 0xE2, 0xE3, 0xDB, 0xD9, 0xFC, 0xFA}
                             for i in range(0, len(candidate), 8)),
                         'Only actual native Gfx lighting/state commands may form the prologue')
                    prologue = candidate
                    prologue_origin = dict(native_joint=joint.index, native_pair=joint.dl,
                        phase=('pre', 'post')[phase], actual_Gfx_DL=target,
                        original_native_Gfx_prologue_bytes=len(candidate),
                        original_native_Gfx_prologue_hex=candidate.hex())
                    break
            if prologue:
                break
        prologue = b''.join(prologue[i:i + 8] for i in range(0, len(prologue), 8)
                            if struct.unpack_from('>I', prologue, i)[0] != 0xE200001C)
        need(len(prologue) >= 16, 'Actual native giant lighting prologue required')

        def setup(dw, name):
            material = textures.get(name)
            need(not material.uses_mobj() and not material.special() and material.cutout and
                 material.transparent and not material.orig_transparent,
                 'Exact actual inline CI cutout material family required')
            dw.alpha_compare = True
            dw.raw(GW.g(0xE7000000) + b''.join(GW.g(*c) for c in material.state_commands()))
            code, fix = material.block(0)
            dw.raw(code, [(offset, store(material.inline_data(kind))) for offset, kind in fix])

        event_dls, emitted_faces = {}, []
        for event in plan['events']:
            index, owner = event['context'], event['owner']
            if not event['draw'] and not event['loads']:
                continue
            need(owner is not None and event['scratch_available_before_draw'] >= 9,
                 'Every actual VTX operation needs its measured source-owner frame/nine scratch slots')
            dw = GW.DLWriter(blob, prologue)
            dw.wedges = {}
            dw.alpha_compare = False
            runs = []
            for row in event['draw']:
                face = row['source_face']
                keys = face_keys[face]
                need(all(key[1] == row['material'] for key in keys), 'Source material changed')
                triangle = []
                for key, slot in zip(keys, row['corner_slots']):
                    if isinstance(slot, str):
                        need(slot == 'current-owner-scratch0..8' and key[0] == owner,
                             'Scratch corner must use its exact current source owner')
                        dw.wedges[key] = bytes.fromhex(key[2])
                        triangle.append(key)
                    else:
                        need(key[0] != owner and 9 <= slot < 32, 'Foreign corner must use measured retained slot9..31')
                        triangle.append(('slot', slot))
                if runs and runs[-1][0] == row['material']:
                    runs[-1][1].append(triangle)
                else:
                    runs.append([row['material'], [triangle]])
                emitted_faces.append(face)
            for name, triangles in runs:
                GW.emit_tris(dw, {name: triangles}, setup, limit=9)
            for load in event['loads']:
                need(load['source_owner'] == owner and 9 <= load['slot'] < 32,
                     'Retained VTX must load under actual native parent/current owner')
                key = (owner, load['material'], load['native_VTX_hex'])
                need(any(key in keys for keys in face_keys.values()), 'Retained corner is not an actual unchanged source VTX')
                dw.vtx([bytes.fromhex(key[2])], load['slot'])
            if dw.alpha_compare:
                dw.raw(GW.g(0xE7000000) + b''.join(GW.g(*c) for c in MAT.ALPHA_COMPARE_OFF))
            event_dls[index] = dw.finish()
        need(Counter(emitted_faces) == Counter(range(600)), 'Every source face must emit exactly once')
        pair_tables = {}
        for node in range(32):
            pair = blob.add(bytes(8), 8)
            for phase in range(2):
                if node * 2 + phase in event_dls:
                    blob.ptr(pair + 4 * phase, event_dls[node * 2 + phase])
            pair_tables[node] = pair
        descriptors = bytearray()
        depth = {}
        for index in range(32):
            semantic = ALIASES.get(index, index)
            row = payload['joints'][semantic]
            parent = row['parent'] if index < 28 else (0 if index == 28 else index - 1)
            if index >= 28:
                need(row['parent'] == semantic - 1, 'Measured alias chain must retain original1..4 parent frames')
            depth[index] = 0 if parent is None else depth[parent] + 1
            values = row['bind_local_values']
            descriptors += struct.pack('>II9f', depth[index], 0,
                *(values[k] for k in ('tx', 'ty', 'tz', 'rx', 'ry', 'rz', 'sx', 'sy', 'sz')))
        descriptors += struct.pack('>I', MF.DOBJDESC_END)
        desc = blob.add(descriptors, 8)
        for node, pair in pair_tables.items():
            blob.ptr(desc + node * MF.DOBJDESC_SIZE + 4, pair)
        sizes = dict(actual_donor_prefix_bytes=len(original.char), actual_blob_base=blob.base,
            actual_new_blob_bytes=len(blob.b), actual_total_bytes=blob.base + len(blob.b),
            actual_maximum_pointer_field=max(int(f) for f, t in blob.ptrs),
            actual_maximum_pointer_target=max(int(t) for f, t in blob.ptrs),
            native_cap=0x3FFFC, maximum_relocation_word=65535,
            actual_valid_native_prologue=prologue_origin, emitted_prologue_bytes=len(prologue))
        (output / 'preappend-sizes.json').write_text(json.dumps(sizes, indent=2) + '\n', encoding='utf-8')
        need(sizes['actual_total_bytes'] <= 0x3FFFC and
             sizes['actual_maximum_pointer_field'] // 4 <= 65535 and
             sizes['actual_maximum_pointer_target'] // 4 <= 65535,
             'Actual own source/cache blob exceeds unchanged file or relocation cap')
        char = GW.append_blob(original.char + bytes(base - len(original.char)), blob,
                              files['char_int_head'], MF.chain)
        need(len(char) <= 0x3FFFC, 'Actual emitted study exceeds unchanged relocatable cap')
        model = copy.deepcopy(original)
        model.char = char
        model.char_int = MF.chain(char, files['char_int_head'])
        joints = MF.read_skeleton(char, model.char_int, desc)
        need(len(joints) == 32, 'Actual emitted DObjDesc must have exactly32 frames')
        local_fields = lambda j: np.concatenate((j.t, j.r, j.s))
        for node in (5, 14, 27):
            need(np.array_equal(local_fields(joints[node]), local_fields(original.details['hi']['joints'][node])),
                 'Protected native hidden/item helper localTRS changed')
        alias_matrix_error = max(float(np.abs(joints[n].world - joints[o].world).max()) for n, o in ALIASES.items())
        need(alias_matrix_error == 0., 'Actual emitted bind-frame alias world matrices must match exactly')
        # Flatten actual relocated lowflag1 pairs in the primary engine's order:
        # pre DL under parent matrix, then post DL under this DObj matrix.
        flattened, contexts = [], []
        for node, joint in enumerate(joints):
            need(joint.dl == pair_tables[node], 'Actual DObj pair pointer changed')
            for phase in range(2):
                target = model.char_int.get(joint.dl + phase * 4)
                owner = joint.parent if phase == 0 else node
                if target is not None:
                    need(owner is not None, 'Root pre DL cannot claim an unowned source frame')
                    semantic = ALIASES.get(owner, owner)
                    flattened.append((semantic, target))
                    contexts.append(dict(node=node, phase=('pre', 'post')[phase], matrix_owner=owner,
                                         semantic_owner=semantic, DL=target))
        cache, live, cache_rows = [None] * 32, {}, []
        drawn, maximum_live, maximum_scratch, retained_loads = [], 0, 0, 0
        inert = {0xD9, 0xDB, 0xDC, 0xE2, 0xE3, 0xE6, 0xE7, 0xE8,
                 0xF0, 0xF2, 0xF3, 0xF5, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD, 0xD7}
        for event in plan['events']:
            index, owner = event['context'], event['owner']
            need(len(live) == event['retained_before_draw'] <= 23,
                 'Actual live retained cache differs before this context')
            face_cursor = load_cursor = 0
            released = False
            alpha_state = {}

            def release_finished():
                nonlocal released
                if not released:
                    need(face_cursor == len(event['draw']), 'Retained reload ran before all context triangles')
                    for slot in list(live):
                        if live[slot][0] == index:
                            del live[slot]
                    released = True

            if index in event_dls:
                address = event_dls[index]
                for _ in range(10000):
                    w0, w1 = struct.unpack_from('>II', char, address)
                    opcode = w0 >> 24
                    if opcode == 0x01:
                        count = (w0 >> 12) & 255
                        first = ((w0 & 255) >> 1) - count
                        need(0 < count and 0 <= first < first + count <= 32, 'Emitted VTX exceeds native32 cache')
                        target = model.char_int.get(address + 4)
                        need(target is not None and target + 16 * count <= len(char), 'Actual VTX relocation/data missing')
                        if first < 9:
                            need(first + count <= 9 and not released, 'Scratch load crosses unchanged nine-slot boundary or follows reloads')
                            maximum_scratch = max(maximum_scratch, first + count)
                        else:
                            release_finished()
                            need(count == 1 and load_cursor < len(event['loads']), 'Unexpected actual retained VTX batch')
                            load = event['loads'][load_cursor]
                            need(first == load['slot'] and first not in live and load['source_owner'] == owner and
                                 char[target:target + 16].hex() == load['native_VTX_hex'],
                                 'Actual retained slot/owner/VTX bytes differ or overwrite a live corner')
                            live[first] = (load['last_use_context'], (owner, load['material'], load['native_VTX_hex']))
                            load_cursor += 1
                            retained_loads += 1
                            maximum_live = max(maximum_live, len(live))
                            need(len(live) <= 23, 'Actual retained loads leave fewer than nine free slots')
                        for n in range(count):
                            cache[first + n] = (owner, char[target + 16 * n:target + 16 * (n + 1)].hex())
                    elif opcode in (0x05, 0x06):
                        need(not released, 'Actual draw follows retained reloads in the same context')
                        need(all(alpha_state.get(w0) == w1 for w0, w1 in MAT.ALPHA_COMPARE_ON),
                             'Actual source cutout alpha/coverage/threshold state missing at a triangle')
                        for word in (w0, w1) if opcode == 0x06 else (w0,):
                            slots = [(word >> shift & 255) // 2 for shift in (16, 8, 0)]
                            need(all(0 <= slot < 32 and cache[slot] is not None for slot in slots),
                                 'Actual emitted triangle reads an unloaded/out-of-range slot')
                            need(face_cursor < len(event['draw']), 'Unexpected extra emitted triangle')
                            row = event['draw'][face_cursor]
                            expected_corners = [(key[0], key[2]) for key in face_keys[row['source_face']]]
                            need([cache[slot] for slot in slots] == expected_corners,
                                 'Actual emitted triangle changed a source corner owner/position/normal/ST')
                            for slot in slots:
                                if slot >= 9:
                                    need(slot in live and live[slot][0] >= index, 'Actual foreign corner outlived its retained episode')
                            drawn.append(row['source_face'])
                            face_cursor += 1
                    elif opcode == 0xDF:
                        if event['draw']:
                            need(all(alpha_state.get(w0) == w1 for w0, w1 in MAT.ALPHA_COMPARE_OFF),
                                 'Actual source cutout alpha/coverage state was not cleaned before returning')
                        break
                    else:
                        need(opcode in inert, 'Unsupported matrix/cache-changing or nested emitted command: ' + hex(opcode))
                        if w0 in {command for command, value in MAT.ALPHA_COMPARE_ON + MAT.ALPHA_COMPARE_OFF}:
                            alpha_state[w0] = w1
                    address += 8
                else:
                    raise ValueError('Actual emitted context display list lacks bounded END')
            release_finished()
            need(face_cursor == len(event['draw']) and load_cursor == len(event['loads']) and
                 len(live) == event['retained_after_load'], 'Actual emitted context differs from measured schedule')
            cache_rows.append(dict(context=index, actual_triangles=face_cursor,
                actual_retained_vertex_load_commands=load_cursor, actual_live_retained_after=len(live)))
        need(Counter(drawn) == Counter(range(600)) and not live and maximum_live == 23 and maximum_scratch <= 9,
             'Actual all600 cache/face lifetime proof incomplete')
        # The existing independent native GBI reader carries one actual32-slot
        # cache across all pre/post lists. A missing VTX would omit a triangle,
        # and wrong loaded owner/normal/ST/material changes the exact counter.
        geometry, _ = MF.decode_model(model, original.details['hi']['joints'], {}, flattened)
        actual, expected = Counter(), Counter()
        for tri in geometry.tris:
            state = geometry.materials[tri.material]
            need(all(command in state['state'].values() for command in MAT.ALPHA_COMPARE_ON),
                 'Independent GBI reader did not observe actual source alpha cutout state')
            names = []
            for name, material in textures.materials.items():
                if (state['tile'] == (material.fmt, material.siz) and state['size'] == (material.w, material.h) and
                        state['img'] is not None and state['pal'] is not None and
                        char[state['img']:state['img'] + len(material.inline_data('image'))] == material.inline_data('image') and
                        char[state['pal']:state['pal'] + len(material.inline_data('palette'))] == material.inline_data('palette')):
                    names.append(name)
            need(len(names) == 1, 'Decoded native material image/palette/format/dimensions differ')
            corners = [(owner, *point, *normal, *st) for owner, point, normal, st, rgba in tri.corners]
            actual[(names[0], cyclic(corners))] += 1
        for keys in face_keys.values():
            corners = []
            for owner, name, data in keys:
                x, y, z, flag, s, t, nx, ny, nz, alpha = struct.unpack('>hhhHhhbbbB', bytes.fromhex(data))
                need(flag == 0 and alpha == 255, 'Actual original native VTX flag/alpha changed')
                corners.append((owner, x, y, z, nx, ny, nz, s / 32., t / 32.))
            expected[(name, cyclic(corners))] += 1
        need(len(geometry.tris) == 600 and actual == expected,
             'Independent actual GBI decode must preserve all600 face multiplicities, owners, geometry, normals, ST and materials')
        for path, digest in original_inputs.items():
            need(sha(path) == digest, 'Read-only emission changed an original input: ' + path)
        target = output / 'character-cache-study.bin'
        target.write_bytes(char)
        result.update(pass_all=True, source_geometry_sha256=SOURCE_SHA, actual_source_export_sha256=PROOF_SHA,
            measured_cache_plan_sha256=PLAN_SHA, source_faces=600, actual_decoded_faces=600,
            character_bytes=len(char), character_sha256=sha(target), native_cap=0x3FFFC,
            actual_DObjDesc=desc, commonparts_lowflag_required=1, actual_frames=32,
            original28_indices_and_helpers5_14_27_exact=True, alias_bind_matrix_difference=alias_matrix_error,
            unchanged_cache32=32, unchanged_MIN_FREE_SLOTS=9, planned_max_retained=23,
            actual_max_live_retained=maximum_live, actual_max_scratch_slot_count=maximum_scratch,
            actual_retained_vertex_load_commands=retained_loads, actual_cache_contexts=cache_rows,
            exact_source_positions_normals_ST_material_pixels_and_semantic_owners=True,
            actual_DL_contexts=contexts, actual_materials=len(geometry.materials),
            actual_material_flags={name: dict(cutout=t.cutout, transparent=t.transparent,
                original_transparent=t.orig_transparent, uses_mobj=t.uses_mobj(), special=t.special(),
                format=t.format, exact_existing_state_commands=t.state_commands())
                for name, t in textures.materials.items()},
            actual_source_alpha_compare_ON_at_all600_triangles=True,
            existing_alpha_compare_OFF_restored_at_all_drawing_DL_returns=True,
            original_inputs_sha256=original_inputs, actual_preappend_sizes=sizes,
            helper_sha256=sha(__file__), pending=[
                'Matched Main/commonparts hi+lo/modelparts/electric tables with lowflag1',
                'Native32 setup/animlock/NULL-pointer bank+shield expansion and original per-joint clock preservation',
                'Actual constructor/display-hook procedural transform/visibility proofs; own 600-surface full bank fractional audit',
                'Lighting views, matched source/export/build/heap and manual gameplay'])
        save()
        print(json.dumps({k: result[k] for k in ('pass_all', 'source_faces', 'actual_decoded_faces', 'character_bytes', 'matched_fighter')}))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
