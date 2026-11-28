"""Native28 versus alias32 loader/player parity over actual inherited Files.

Smoke covers each actual flag class and both32-bit Files. Full requires every
actual156 File through two nominal cycles, plus actual File0 loader branches.
The native construction service is explicit; no display/constructor/surface or
functional-fighter acceptance follows from this clock comparison.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import jointmap as JM
import model_files as MF
import shieldpose as SP
from scripts.godzilla.native_bank_fixture import (KitRom, KitMips, O, FP, TOP, NODES, SCRIPT, TRS,
    install, state, alias_null, need)
from scripts.rodman.kit_native_fixture import fault_context

BANK_SHA = 'b6d504e1a56f3af3aa3dc1829f51b6de0f355dfd5a85f67c138693253c74da53'
ROM_SHA = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
EMITTED_SHA = '79217763213a7a9eb313c385b55ee3a3df0ab4824db99794ee5cd606146384fa'
FILE0_SHA = '2e5aef7e01ccc6ec356e413bf4e2b0b9c75775538c73c4c7cfda7b1477ea8ad2'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def zero_branch(rom, sentinel):
    for row in sentinel['actual_engine_words']:
        need(rom.word(int(row['pc'], 16)) == int(row['word'], 16), 'Actual File0 native branch changed')
    c = KitMips(rom)
    c.map(O, bytes(0x3000))
    motion = 0x81250000
    c.map(motion, bytes(12))
    c.r[17], c.r[9] = FP, motion
    c.write(FP + 0x9CC, 0xA55AC33C)
    # Only the actual native File0 selection/NULL-body gate executes here.
    # Keep an explicit prior-state marker; NULL is not treated as a rest pose.
    c.write(FP + 0x24, 0xB7)
    c.run(0x800E7584, stop_at=0x800E75A8, limit=100)
    need(c.read(FP + 0x9CC) == 0 and not c.calls, 'File0 must NULL figatree without resource lookup')
    target = 0x800E75B8 + (0xCB << 2)
    c.run(0x800E75A8, stop_at=target, limit=100)
    need(c.read(FP + 0x24) == 0xB7, 'File0 branch must not invent a replacement action')
    return dict(actual_native_branch_executed=True, branch_target=hex(target), resource_lookup_calls=0,
        no_replacement_body_loaded=True, previous_animation_carryover_beyond_this_branch_not_qualified=True,
        preserved_zero_parameter_indices=sentinel['actual_zero_parameter_indices'],
        preserved_actual12_action_rows=sentinel['actual_action_rows'], preserved_actual_menu7=sentinel['actual_menu_rows'])


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--source-dir', type=Path, required=True)
    p.add_argument('--bank-dir', type=Path, required=True)
    p.add_argument('--expanded-dir', type=Path, required=True)
    p.add_argument('--expanded-proof-sha256', required=True)
    p.add_argument('--emitted-study', type=Path, required=True)
    p.add_argument('--file-zero-proof', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--phase', choices=('smoke', 'full'), required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-actual-native-28to32-NULL-bank-clock-study-v1', phase=a.phase,
        smoke_passed=False, full156_passed=False, native_constructor_executed=False,
        native_display_or_source_surface_qualified=False, installed=False, resources={})
    old_cpu = new_cpu = None

    def save():
        (output / 'native-alias-bank.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    try:
        bank_path = a.bank_dir / 'native-axis-bank.json'
        expanded_path = a.expanded_dir / 'render-alias-bank.json'
        bank, expanded = read(bank_path), read(expanded_path)
        emitted_path = a.emitted_study / 'emitted-cache-context.json'
        emitted = read(emitted_path)
        need(sha(bank_path) == BANK_SHA and bank['pass_all'] and bank['actual_retargeted_nonzero_Files'] == 156,
             'Actual accepted V5 bank required')
        need(sha(expanded_path) == a.expanded_proof_sha256 and expanded['pass_all'] and
             expanded['actual_V5_bank_sha256'] == BANK_SHA and expanded['expanded_runtime_frames'] == 32,
             'Actual complete32-slot static expansion must pass before native loading')
        need(sha(emitted_path) == EMITTED_SHA == expanded['actual_emitted_proof_sha256'] and
             sha(a.emitted_study / 'character-cache-study.bin') == emitted['character_sha256'],
             'Same actual emitted32 source600 model required')
        need(sha(a.rom) == ROM_SHA and sha(a.file_zero_proof) == FILE0_SHA == bank['actual_File0_engine_proof_sha256'],
             'Actual native ROM/File0 primary branch evidence required')
        manifest = read(a.donor_dir / 'manifest.json')
        files = manifest['fighter_files']
        native = MF.load(a.donor_dir / files['main'], a.donor_dir / files['char'],
                         files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        payload_path = a.source_dir / 'source-geometry.json'
        need(sha(payload_path) == '6d0894fbe7cdc6567613f50f4b2c4e8f633aad986e3616f4b538151821a0bdfa', 'Actual original selected axis-fit source required')
        payload = read(payload_path)
        own = copy.deepcopy(native)
        for joint, row in zip(own.details['hi']['joints'], payload['joints']):
            values = row['bind_local_values']
            joint.t[:] = [values[k] for k in ('tx', 'ty', 'tz')]
            joint.r[:] = [values[k] for k in ('rx', 'ry', 'rz')]
            joint.s[:] = [values[k] for k in ('sx', 'sy', 'sz')]
            joint.world[:] = row['bind_world_native']
        old_joints = own.details['hi']['joints']
        char = (a.emitted_study / 'character-cache-study.bin').read_bytes()
        new_joints = MF.read_skeleton(char, MF.chain(char, files['char_int_head']), emitted['actual_DObjDesc'])
        added = {i: dict(parent=0 if i == 28 else i - 1, head=new_joints[i].world[:3, 3].tolist(), setup=True, animlock=True)
                 for i in range(28, 32)}
        mapping = JM.make_order(own, list(range(32)), added)
        old_tree, new_tree = SP.tree_data(own), mapping.tree
        need(len(old_tree['setup']) == 26 and len(new_tree['setup']) == 30 and
             {9, 31}.isdisjoint(g for g, d in old_tree['setup']), 'Actual conditional helpers must stay absent from default setup')
        rows = [(key, row) for key, row in bank['resources'].items() if 'binary' in row]
        need(len(rows) == 156 and set(expanded['resources']) == set(bank['resources']), 'Complete156 and File0 inventories required')
        for key, row in rows:
            need(sha(row['binary']) == row['binary_sha256'] and
                 sha(expanded['resources'][key]['binary']) == expanded['resources'][key]['binary_sha256'],
                 'Actual V5/expanded native File changed')
        if a.phase == 'smoke':
            selected = {}
            for key, row in sorted(rows, key=lambda item: item[1]['decoded_frames']):
                selected.setdefault(row['flags'], (key, row))
            selected = {key: row for key, row in selected.values()}
            selected.update((key, row) for key, row in rows if row['flags'] & 8)
            rows = [(key, row) for key, row in rows if key in selected]
        rom = KitRom(a.rom)
        result.update(actual_V5_bank_sha256=BANK_SHA, actual_expanded_bank_sha256=sha(expanded_path),
            actual_source_geometry_sha256=sha(payload_path), actual_emitted_proof_sha256=EMITTED_SHA,
            actual_ROM_sha256=ROM_SHA, original_default_setup_parts=26, expanded_default_setup_parts=30,
            original_hidden_table=SP.hidden_parts(own), flag_classes=sorted({row['flags'] for row in bank['resources'].values() if 'binary' in row}),
            actual_File0_branch=zero_branch(rom, read(a.file_zero_proof)))
        (output / 'traces').mkdir()
        import numpy as np
        total_samples = 0
        for key, row in rows:
            target = expanded['resources'][key]
            data, new_data = Path(row['binary']).read_bytes(), Path(target['binary']).read_bytes()
            old_cpu, old_info = install(rom, own, old_joints, old_tree, data, row['internal_head'], row['flags'])
            new_cpu, new_info = install(rom, own, new_joints, new_tree, new_data, target['internal_head'], row['flags'], aliases=True)
            need(set(new_info['present']) - {32, 33, 34, 35} == set(old_info['present']) and
                 old_info['pre_load_parser_order'] == [g for g in new_info['pre_load_parser_order'] if g < 32],
                 'Actual original flag-dependent tree/parser membership changed')
            sample_count = 2 * row['decoded_frames'] + 3
            _, pointers = FT.pointer_array(data, row['internal_head'])
            array, _ = FT.pointer_array(data, row['internal_head'])
            expected = {}
            for game, start in zip(old_info['pre_load_parser_order'], array):
                if start is not None:
                    expected[game] = MF.simulate_anim(data, pointers, start, sample_count)[0] if row['flags'] & 8 else FT.simulate16(data, start, sample_count)[0]
            current = {game: dict(zip(JA.EDITABLE, [old_cpu.float_at((TOP if game == 0 else NODES + game * 0x100) + off) for off in TRS]))
                       for game in old_info['present']}
            old_trace, new_trace, clock_trace, max_reader = [], [], [], 0.
            for sample in range(sample_count):
                if sample:
                    old_cpu.run(0x800E07D4, a0=O, limit=240000)
                    new_cpu.run(0x800E07D4, a0=O, limit=240000)
                left, right = state(old_cpu, old_info['present']), state(new_cpu, old_info['present'], delta=16)
                need(left == right, 'Actual native original28 state/control/clock differs after trueNULL expansion: ' + str((key, sample)))
                alias_null(new_cpu)
                for game, sequence in expected.items():
                    current[game].update({JA.NAMES[k]: v for k, v in sequence[sample].items() if k != 3})
                    observed = [old_cpu.float_at(NODES + game * 0x100 + off) for off in TRS]
                    wanted = [current[game][name] for name in JA.EDITABLE]
                    error = max(abs(a - b) for a, b in zip(observed, wanted))
                    max_reader = max(max_reader, error)
                    need(error <= 1e-4, 'Actual native channels disagree with existing independent reader: ' + str((key, sample, game, error)))
                old_trace.append([left['joints'][g]['TRS_words'] for g in old_info['present']])
                new_trace.append([right['joints'][g]['TRS_words'] for g in old_info['present']])
                clock_trace.append(left['GObj_frame_word'])
            trace = output / 'traces' / (key + '.npz')
            np.savez_compressed(trace, old_TRS_words=np.array(old_trace, dtype=np.uint32), expanded_TRS_words=np.array(new_trace, dtype=np.uint32),
                GObj_clock_words=np.array(clock_trace, dtype=np.uint32), game_joint_order=np.array(old_info['present']))
            result['resources'][key] = dict(original_File=row['original_File'], flags=row['flags'], native_samples=sample_count,
                original_binary_sha256=sha(row['binary']), expanded_binary_sha256=sha(target['binary']),
                original_present_game_joints=old_info['present'], expanded_present_game_joints=new_info['present'],
                original_post_load_parents=old_info['post_load_parents'], expanded_post_load_parents=new_info['post_load_parents'],
                all_original_native_TRS_flags_script_cursor_wait_and_GObj_clock_bit_exact=True,
                actual_four_NULL_alias_no_AObj_no_program_no_clock=True, maximum_independent_reader_error=max_reader,
                trace_sha256=sha(trace))
            total_samples += sample_count
            save()
            print(json.dumps(dict(completed=len(result['resources']), target=len(rows), File=row['original_File'], flags=row['flags'], samples=sample_count)), flush=True)
        need(len(result['resources']) == len(rows), 'Every selected native File must close')
        if a.phase == 'full':
            need(len(rows) == 156 and set(result['resources']) == {k for k, r in bank['resources'].items() if 'binary' in r}, 'Full156 acceptance requires every actual nonzero File')
        result.update(smoke_passed=a.phase == 'smoke', full156_passed=a.phase == 'full', actual_paired_native_samples=total_samples,
            helper_sha256=sha(__file__), fixture_sha256=sha(ROOT / 'scripts/godzilla/native_bank_fixture.py'),
            boundaries=['Native neutral reset/load/TransN detach/initial animlock fragment and real16/32 player execute for actual flag trees',
                'DObj/FTParts and ten original-channel AObj lists are explicit construction services; actual full constructor/allocator and cross-motion lock transitions are not qualified',
                'Body28 bind values are own axis-fit source; conditional helpers5/27 and native hidden roots are not forced into every tree',
                'Actual body Main/foot IK/hurtbox/item/hidden-part callbacks remain separate gates; original Giga control template is not an accepted own Main',
                'Default/electric visibility196 uses a different static32 fixture and cannot establish these constructor/clock results',
                'No full156 fractional source surfaces, live RSP/GPU, heap/allocation or functional fighter claim'])
        save()
        print(json.dumps(dict(phase=a.phase, native_Files=len(rows), full156_passed=result['full156_passed'], native_constructor=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        for name, cpu in [('old28', old_cpu), ('expanded32', new_cpu)]:
            if cpu is not None:
                result[name + '_fault_context'] = fault_context(cpu, 'Godzilla actual native loader/player comparison')
        save()
        raise


if __name__ == '__main__':
    main()
