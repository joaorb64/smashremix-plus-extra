"""Append four NULL render-alias slots to the actual accepted V5 bank.

Preserves every old pointer-array role, old joint order, script/control byte
and relative16-bit LOOP. Only relocation words move by the16-byte table
increase. The complete old post-table blob, including unreferenced provenance,
is kept. This static parity is separate from native constructor/player proof.
"""
import argparse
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
import figatree as FT
import jointmap as JM
import model_files as MF

BANK_SHA = 'b6d504e1a56f3af3aa3dc1829f51b6de0f355dfd5a85f67c138693253c74da53'
SOURCE_SHA = '6d0894fbe7cdc6567613f50f4b2c4e8f633aad986e3616f4b538151821a0bdfa'
ALIASES = {28: 1, 29: 2, 30: 3, 31: 4}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def expand_exact(data, flags, own, mapping, old_head):
    array, pointers = FT.pointer_array(data, old_head)
    old_order, new_order = FT.joint_order(own, flags), mapping.joint_order(flags)
    need(len(array) == len(old_order), 'Every actual V5 pointer-array role must resolve without a short-array fallback')
    alias_ids = {node + 4 for node in ALIASES}
    need([g for g in new_order if g not in alias_ids] == old_order and
         set(new_order) - set(old_order) == alias_ids and len(new_order) == len(old_order) + 4,
         'Original relative parser/GObj-clock order must stay exact; exactly four aliases added')
    remap = {4 * i: 4 * new_order.index(g) for i, g in enumerate(old_order)}
    old_bytes, new_bytes = 4 * len(array), 4 * len(new_order)

    def field_address(old):
        return remap[old] if old < old_bytes else old + 16

    result = bytearray(new_bytes) + data[old_bytes:]
    moved = {}
    for field, target in pointers.items():
        need(target >= old_bytes, 'Unexpected native program points into the pointer table')
        moved[field_address(field)] = target + 16
    fields = sorted(moved)
    need(bool(fields), 'Actual nonzero File must have relocated program data')
    for i, field in enumerate(fields):
        target = moved[field]
        need(field % 4 == target % 4 == 0 and max(field, target) // 4 < 65535,
             'Expanded native relocation exceeds unchanged16-bit word address range')
        nxt = fields[i + 1] // 4 if i + 1 < len(fields) else 65535
        struct.pack_into('>HH', result, field, nxt, target // 4)
    need(len(result) == len(data) + 16 <= 0x3FFFC, 'Expanded File must fit existing native cap')
    new_array, new_ptrs = FT.pointer_array(result, fields[0])
    need(len(new_array) == len(new_order) and new_ptrs == moved, 'Actual expanded relocation chain differs')
    for i, game_id in enumerate(new_order):
        if game_id in alias_ids:
            need(new_array[i] is None and result[4 * i:4 * i + 4] == bytes(4),
                 'Render aliases must have actual NULL pointer words, never copied animation programs')
        else:
            expected = array[old_order.index(game_id)]
            need(new_array[i] == (None if expected is None else expected + 16),
                 'An original NULL/non-NULL animation role changed')
    old_blob, new_blob = bytearray(data[old_bytes:]), bytearray(result[new_bytes:])
    for field in pointers:
        if field >= old_bytes:
            old_blob[field - old_bytes:field - old_bytes + 4] = bytes(4)
            new_blob[field - old_bytes:field - old_bytes + 4] = bytes(4)
    need(old_blob == new_blob, 'Complete original program/control/provenance blob changed beyond relocation')
    return bytes(result), dict(internal_head=fields[0], external_head=0x3FFFC,
        old_pointer_count=len(old_order), new_pointer_count=len(new_order), original_joint_order=old_order,
        expanded_joint_order=new_order, four_actual_NULL_alias_indices=[new_order.index(g) for g in sorted(alias_ids)],
        all_original_program_and_NULL_roles_exact=True, original_parser_relative_order_exact=True,
        complete_original_post_table_normalized_blob_sha256=hashlib.sha256(old_blob).hexdigest(),
        complete_old_blob_preserved_with_only_relocation_changes=True, added_bytes=16,
        static_native_opcode_duration_RATE_LOOP_clock_semantics_preserved=True,
        actual_native_all156_clock_execution_pending=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--bank-dir', type=Path, required=True)
    p.add_argument('--emitted-study', type=Path, required=True)
    p.add_argument('--emitted-proof-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-V5-render-alias32-NULL-bank-study-v1', pass_all=False,
                  installed=False, native_fighter=False, resources={})

    def save():
        (output / 'render-alias-bank.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        proof_path = a.emitted_study / 'emitted-cache-context.json'
        emitted, bank = read(proof_path), read(a.bank_dir / 'native-axis-bank.json')
        need(sha(proof_path) == a.emitted_proof_sha256 and emitted['pass_all'] and
             emitted['actual_decoded_faces'] == 600 and emitted['actual_max_live_retained'] == 23 and
             emitted['actual_max_scratch_slot_count'] <= 9 and emitted['original28_indices_and_helpers5_14_27_exact'],
             'Actual accepted emitted600/cache32/MIN9/protected-helper result required')
        char_path = a.emitted_study / 'character-cache-study.bin'
        need(sha(char_path) == emitted['character_sha256'] and
             sha(a.bank_dir / 'native-axis-bank.json') == BANK_SHA and bank['pass_all'] and
             bank['actual_retargeted_nonzero_Files'] == 156, 'Exact actual V5 bank/actual emitted character bytes required')
        source_path = a.source_dir / 'source-geometry.json'
        need(sha(source_path) == SOURCE_SHA, 'Exact selected source600 required')
        payload = read(source_path)
        manifest = read(a.donor_dir / 'manifest.json')
        files = manifest['fighter_files']
        native = MF.load(a.donor_dir / files['main'], a.donor_dir / files['char'],
                         files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        own = copy.deepcopy(native)
        for joint, row in zip(own.details['hi']['joints'], payload['joints']):
            values = row['bind_local_values']
            joint.t[:] = [values[k] for k in ('tx', 'ty', 'tz')]
            joint.r[:] = [values[k] for k in ('rx', 'ry', 'rz')]
            joint.s[:] = [values[k] for k in ('sx', 'sy', 'sz')]
            joint.world[:] = row['bind_world_native']
        built_joints = MF.read_skeleton(char_path.read_bytes(), MF.chain(char_path.read_bytes(), files['char_int_head']),
                                        emitted['actual_DObjDesc'])
        added = {node: dict(parent=(0 if node == 28 else node - 1),
                           head=built_joints[node].world[:3, 3].tolist(), setup=True, animlock=True)
                 for node in ALIASES}
        mapping = JM.make_order(own, list(range(32)), added)
        need(not mapping.removed and not mapping.moved and mapping.renumbered() == [],
             'All original28 native IDs/hierarchy must remain')
        before = {row['binary']: row['binary_sha256'] for row in bank['resources'].values() if 'binary' in row}
        need(len(before) == 156 and all(sha(n) == h for n, h in before.items()), 'All actual156 V5 binaries must remain exact')
        (output / 'animations').mkdir()
        for name, row in bank['resources'].items():
            if 'binary' not in row:
                need(row == dict(original_descriptor_preserved=True, retargeted=False, no_animation_File=0),
                     'Only actual primary-proved File0 may omit a resource')
                result['resources'][name] = copy.deepcopy(row)
                continue
            data = Path(row['binary']).read_bytes()
            expanded, report = expand_exact(data, row['flags'], own, mapping, row['internal_head'])
            target = output / 'animations' / (format(row['original_File'], '04X') + '.bin')
            if target.exists():
                need(target.read_bytes() == expanded, 'One actual File requires incompatible flag layouts')
            target.write_bytes(expanded)
            result['resources'][name] = dict(report, flags=row['flags'], original_File=row['original_File'],
                binary=str(target), binary_sha256=sha(target), original_V5_binary_sha256=row['binary_sha256'])
        need(sum('binary' in r for r in result['resources'].values()) == 156 and
             all(sha(n) == h for n, h in before.items()), 'Complete156 expansion must preserve every input')
        result.update(pass_all=True, actual_V5_bank_sha256=BANK_SHA, actual_emitted_proof_sha256=a.emitted_proof_sha256,
            actual_emitted_character_sha256=emitted['character_sha256'], original_runtime_frames=28,
            expanded_runtime_frames=32, four_NULL_alias_programs_introduce_no_new_animation_commands=True,
            no_new_AObj_or_clock_activity_is_static_native_semantics_inference=True,
            all156_original_program_control_RATE_LOOP_and_parser_order_static_parity=True,
            original_parameter_rows=bank['parameter_rows'], original_action_rows=bank['action_rows'],
            original_menu_rows=bank['menu_rows'], actual_File0_engine_proof_sha256=bank['actual_File0_engine_proof_sha256'],
            original_all156_binary_sha256=before, helper_sha256=sha(__file__),
            native_constructor_display_hook_and_actual156_clock_loading_pending=True,
            own_full156_fractional_surface_review_still_pending=True)
        save()
        print(json.dumps(dict(pass_all=True, nonzero_Files=156, new_NULL_slots_each=4, native_fighter=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
