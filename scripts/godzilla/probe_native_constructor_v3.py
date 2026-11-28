"""Observe native Godzilla setup, initial locks and11 real hidden flag classes.

No package or animation flags change. No clock/display/functional-fighter pass
is inferred. Missing four aliases under the exact original setup mask are an
explicit result, not a reason to force their allocation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import math
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import shieldpose as SP
from scripts.godzilla.constructor_fixture_v3 import (ConstructorRom, construct, snapshot, transition,
    ENTRIES, CHARACTER, COSTUME_SCRATCH, need)
from scripts.rodman.kit_native_fixture import fault_context
from tests.blitz_mips import symbols

ROM_SHA = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
BANK_SHA = 'b6d504e1a56f3af3aa3dc1829f51b6de0f355dfd5a85f67c138693253c74da53'
EMITTED_SHA = '79217763213a7a9eb313c385b55ee3a3df0ab4824db99794ee5cd606146384fa'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir', 'bank-dir', 'emitted-study', 'rom', 'symbols', 'output-dir'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-actual-native-constructor-lock-hidden11-study-v3', pass_bounded_observation=False,
        full_MakeFighter_executed=False, native_parts_constructor_fragment_executed=False,
        native_FigaTree_loader_player_or_display_qualified=False, functional_fighter_qualified=False,
        installed=False, cases={})
    cpu = None
    def save():
        (output / 'native-constructor.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        need(sha(a.rom) == ROM_SHA, 'Exact actual captured native ROM required')
        result['counter_semantics'] = 'Actual ordinary instruction steps at native entry PCs; repeated decoder reads are not separate calls'
        bank_path = a.bank_dir / 'native-axis-bank.json'
        emitted_path = a.emitted_study / 'emitted-cache-context.json'
        bank, emitted = (json.loads(q.read_text()) for q in (bank_path, emitted_path))
        need(sha(bank_path) == BANK_SHA and bank['pass_all'] and bank['actual_retargeted_nonzero_Files'] == 156,
             'Actual156 V5 resource/flag inventory required')
        need(sha(emitted_path) == EMITTED_SHA and emitted['pass_all'] and emitted['actual_frames'] == 32 and
             emitted['actual_decoded_faces'] == 600 and all(not m['uses_mobj'] for m in emitted['actual_material_flags'].values()),
             'Actual emitted own600 inline-material32 descriptor required')
        model_path = a.emitted_study / 'character-cache-study.bin'
        need(sha(model_path) == emitted['character_sha256'], 'Actual emitted model changed')
        manifest = json.loads((a.donor_dir / 'manifest.json').read_text())['fighter_files']
        fighter = MF.load(a.donor_dir / manifest['main'], a.donor_dir / manifest['char'],
                          manifest['main_int_head'], manifest['main_ext_head'], manifest['char_int_head'])
        masks = {}
        for name, field in [('setup', 0x29C), ('animlock', 0x2A0)]:
            location = fighter.ptr_main(fighter.attr + field)
            need(location is not None and location[0] == 'main', 'Actual internal native mask table required')
            masks[name] = list(struct.unpack_from('>2I', fighter.main, location[1]))
        expected_locked = [i + 4 for i in range(33) if masks['animlock'][i // 32] >> (31 - i % 32) & 1]
        rom = ConstructorRom(a.rom)
        need(rom.word(0x8003DD74) == 0xFF7FFFFF, 'Actual gcInitDObj native AOBJ_ANIM_NULL literal changed')
        sym = symbols(a.symbols)
        need(sym['Costumes.check_for_custom_costume_.image_index'] == COSTUME_SCRATCH and
             sym['Costumes.check_for_custom_costume_.special_part_index'] == COSTUME_SCRATCH + 2 and
             rom.word(COSTUME_SCRATCH) == 0x0000FFFF, 'Actual two costume scratch halfwords changed')
        result['declared_writable_costume_scratch'] = dict(address=hex(COSTUME_SCRATCH), bytes=4,
            initial_ROM_word='0x0000FFFF', native_writes_not_trapped=True)
        static = sym['Character.static_part.table'] + 0x35 * 8
        need([rom.word(static + i * 4) for i in range(2)] == [0, 0], 'Actual Giga static-part ownership changed')
        guards = {0x800D8274: 0x0C0024B4, 0x800D82F8: 0x0C03236D, 0x800D8314: 0x0C035D81,
                  0x800D8448: 0x0C03ADBB, 0x800EB784: 0x0C03B379,
                  0x800E75FC: 0x0C039A71, 0x800E7628: 0x0C039B38, 0x800E7644: 0x0C039B80}
        need(all(rom.word(pc) == word for pc, word in guards.items()), 'Actual native constructor/hidden calls changed')
        native_main_before = sha(a.donor_dir / manifest['main'])
        data = model_path.read_bytes()
        desc = emitted['actual_DObjDesc']
        source32 = data[desc:desc + 32 * 44 + 4]
        need(int.from_bytes(source32[-4:], 'big') == MF.DOBJDESC_END and
             all(int.from_bytes(source32[i * 44:i * 44 + 4], 'big') < 18 for i in range(32)),
             'Actual own descriptor count/depth/sentinel required')
        # Resolve only descriptor DL fields through the actual relocation chain.
        pointers = MF.chain(data, manifest['char_int_head'])
        character_memory = bytearray(data)
        for field, target in pointers.items():
            character_memory[field:field + 4] = (CHARACTER + target).to_bytes(4, 'big')
        relocated = bytearray(source32)
        for i in range(32):
            field = desc + i * 44 + 4
            need(field in pointers, 'Actual emitted paired DL field missing relocation')
            relocated[i * 44 + 4:i * 44 + 8] = (CHARACTER + pointers[field]).to_bytes(4, 'big')
        descriptors = {'own28_reference': bytes(relocated[:28 * 44]) + MF.DOBJDESC_END.to_bytes(4, 'big'),
                       'own32_original_masks': bytes(relocated)}
        flags = sorted({r['flags'] for r in bank['resources'].values() if 'binary' in r})
        need(len(flags) == 11, 'All actual11 motion flag classes required')
        expected_tree = SP.tree_data(fighter)
        baseline_states = {}
        for variant, descriptor in descriptors.items():
            for detail in (1, 2):
                cpu = None
                cpu, pools = construct(rom, fighter, descriptor, character_memory, detail)
                cpu.constructor_attr = fighter.attr
                initial = snapshot(cpu, pools)
                need(len(initial['present_game_joints']) == 27 and
                     not initial['original_hidden_helper_game9_present'] and not initial['original_hidden_helper_game31_present'] and
                     not any(initial['four_descriptor_alias_presence'].values()),
                     'Actual original masks must omit both withheld helpers and all four aliases')
                observed_locked = [g for g, row in initial['nodes'].items() if row['native_transform_mode'] == 3]
                need(observed_locked == expected_locked, 'Actual initial locked modes must match the unchanged native mask')
                for game, row in initial['nodes'].items():
                    need(row['native_transform_mode'] == (3 if game in expected_locked else 0),
                         'Initial native FTParts mode differs from actual constructor/lock contract')
                    if game in expected_locked:
                        written = [w for i, w in enumerate(row['native_local_matrix_words']) if i % 4 != 3]
                        need(all(math.isfinite(struct.unpack('>f', w.to_bytes(4, 'big'))[0]) for w in written) and
                             row['native_local_matrix_words'][12:15] == row['local_TRS_words'][3:6] and
                             row['XObjs'][0]['state'] == 1,
                             'Actual native locked matrix translation/initialized fields/XObj lock differ')
                case = dict(detail=detail, actual_initial_constructor=initial, transitions=[],
                    descriptor_entries=28 if variant == 'own28_reference' else 32,
                    actual_initial_modes={g: row['native_transform_mode'] for g, row in initial['nodes'].items()},
                    actual_initial_locked_game_joints=observed_locked,
                    original_setup_and_animlock_words_unchanged=True,
                    native_post_constructor_costume_scratch_words=[cpu.read(COSTUME_SCRATCH + i * 2, 2) for i in range(2)])
                for selected in flags:
                    for phase, target in [('enter', selected), ('retained_TransN_reparent', selected), ('eject_to_zero', 0)]:
                        row = transition(cpu, pools, target)
                        pre = row['pre_loader']
                        kids = SP.tree_from_data(expected_tree, target & 0xFFFFFFE0)
                        expected_ids = sorted(kids)
                        need(pre['present_game_joints'] == expected_ids,
                             'Actual native flag-dependent constructor membership differs from existing tree reader')
                        parents = {child: parent for parent, children in kids.items() for child in children}
                        need(all(pre['nodes'][g]['parent'] == parents[g] for g in parents),
                             'Actual native pre-loader hidden parents differ from existing reader')
                        row.update(selected_flag_class=selected, phase=phase, target_flags=target)
                        case['transitions'].append(row)
                case['native_entry_counts'] = {name: cpu.native_entries[pc] for name, pc in ENTRIES.items()}
                case['bounded_allocator_counts'] = dict(pools.counts)
                need(all(case['native_entry_counts'][name] > 0 for name in
                         ('native_hidden_create', 'native_hidden_reparent_TransN', 'native_hidden_eject',
                          'FTParts_native_return_to_pool', 'native_DObj_eject', 'native_sin', 'native_cos')),
                     'Actual create/reparent/eject/return/matrix routines must execute')
                # Addresses and allocation counters are not matrix/parent state.
                normalized = dict(initial=initial, transitions=case['transitions'])
                if variant == 'own28_reference':
                    baseline_states[detail] = normalized
                else:
                    need(normalized == baseline_states[detail], 'Adding unused descriptors changed actual native original28 construction')
                result['cases'][variant + '_detail' + str(detail)] = case
                save()
        need(sha(a.donor_dir / manifest['main']) == native_main_before and sha(model_path) == emitted['character_sha256'],
             'Read-only constructor study changed actual source inputs')
        result.update(pass_bounded_observation=True, native_parts_constructor_fragment_executed=True,
            actual_ROM_sha256=ROM_SHA, actual_bank_sha256=BANK_SHA, actual_emitted_proof_sha256=EMITTED_SHA,
            actual_symbol_file_sha256=sha(a.symbols), actual_Giga_static_part_mask=[0, 0], actual_motion_flag_classes=flags,
            original_setup_and_animlock_words=masks, actual_native_initial_locked_game_joints=expected_locked,
            actual_cases=4, actual_transitions=132, native_constructor_initialization_and_matrices_observed=True,
            original28_constructor_states_bit_exact_with_unconstructed32_alias_descriptors=True,
            four_aliases_actually_constructed=False, own32_setup_animlock_adapter_pending=True,
            helper_sha256=sha(__file__), fixture_sha256=sha(ROOT / 'scripts/godzilla/constructor_fixture_v3.py'),
            boundaries=['Actual MakeFighter parts fragment800D8260..800D8450 executes; full fighter preamble/resource/physics initialization does not',
                'This observes before the later ftManagerInitFighter application of Size and battle state; fresh FTStruct/default costume0 is declared',
                'Only four bounded DObj/XObj pool allocate/free calls are serviced; native object init/link/eject, FTParts init/free, SetAnimLocks and native trig/matrix execute',
                'Exact original setup/animlock/hidden/static/motion flags remain; all four aliases remain absent under actual original masks',
                'Both detail selections deliberately reference the same own descriptor/inline-material container; no complete LOD/form appearance acceptance',
                'Actual hidden dispatch/neutral reset/TransN detach/animlock transition fragments execute; FigaTree loader/player remains the separate frozen156 study',
                'No render policy, electric parts, own hurtboxes/feet/item callbacks, heap/allocation in-game, GPU or functional fighter qualification'])
        save()
        print(json.dumps(dict(pass_bounded_observation=True, cases=4, transitions=132,
            aliases_constructed=False, functional_fighter_qualified=False)))
    except BaseException as error:
        cpu = getattr(error, 'actual_constructor_cpu', cpu)
        result['exception'] = traceback.format_exc()
        if hasattr(error, 'actual_allocator_counts'):
            result['actual_allocator_counts_before_failure'] = error.actual_allocator_counts
        if cpu is not None:
            result['fault_context'] = fault_context(cpu, 'actual Godzilla native constructor/hidden/initial-lock study')
            result['actual_native_entry_counts_before_failure'] = {name: cpu.native_entries[pc] for name, pc in ENTRIES.items()}
        save()
        raise


if __name__ == '__main__':
    main()
