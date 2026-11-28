"""V2 actual own32 graph policy across constructor/lock/hidden11 transitions.

Execute through the coordinator's existing sole lease. Full MakeFighter,
FigaTree loading, procedural alias copying and native display stay separate.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
from scripts.godzilla.alias_setup import (
    CONSTRUCTOR_SHA, EMITTED_SHA, EXPANDED_SHA, BANK_SHA, ROM_SHA, MAIN_SHA,
    ALIAS_SOURCE, PROPOSED_ALIAS_REFRESH, masks, prospective_fighter,
    original_projection, sha)
from scripts.godzilla.alias_setup_v2 import graph_policy, validate_graph, display_nodes, FLAG_CLASSES
from scripts.godzilla.constructor_fixture_v3 import (
    ConstructorRom, construct, snapshot, transition, CHARACTER, ENTRIES, need)
from scripts.rodman.kit_native_fixture import fault_context


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def saved_state(value):
    # JSON object keys are strings; native snapshots use integer game IDs.
    return dict(value, nodes={int(game): row for game, row in value['nodes'].items()})


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir', 'bank-dir', 'expanded-dir', 'emitted-study',
                 'constructor-proof', 'rom', 'output-dir'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-own32-real-constructor-setup-lock-hidden11-study-v2',
        pass_bounded_setup=False, installed=False, source_Main_written=False,
        actual_native_display_executed=False, actual_FigaTree_loader_player_executed=False,
        full_MakeFighter_executed=False, functional_fighter_qualified=False, cases={})
    cpu = None
    def save():
        (output / 'native-alias-setup.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        predecessor = read(a.constructor_proof)
        need(sha(a.constructor_proof) == CONSTRUCTOR_SHA and predecessor['pass_bounded_observation'] and
             predecessor['actual_cases'] == 4 and predecessor['actual_transitions'] == 132 and
             predecessor['four_aliases_actually_constructed'] is False,
             'Actual original-mask constructor132 proof is a prerequisite')
        expanded_path = a.expanded_dir / 'render-alias-bank.json'
        bank_path = a.bank_dir / 'native-axis-bank.json'
        emitted_path = a.emitted_study / 'emitted-cache-context.json'
        expanded, bank, emitted = map(read, (expanded_path, bank_path, emitted_path))
        need(sha(expanded_path) == EXPANDED_SHA and expanded['pass_all'] and
             expanded['all156_original_program_control_RATE_LOOP_and_parser_order_static_parity'] and
             sha(bank_path) == BANK_SHA and bank['pass_all'] and
             sha(emitted_path) == EMITTED_SHA and emitted['pass_all'], 'Actual emitted32 and static156 alias bank required')
        need(sha(a.rom) == ROM_SHA, 'Exact captured native ROM required')
        manifest_path = a.donor_dir / 'manifest.json'
        need(sha(manifest_path) == '3f98cadd9e4f0cc21f52ae814e8b41eae229a98b17a22eabf58c2187c0751279',
             'Exact actual donor manifest required')
        files = read(manifest_path)['fighter_files']
        main_path, char_path = (a.donor_dir / files[k] for k in ('main', 'char'))
        need(sha(main_path) == MAIN_SHA and
             sha(char_path) == '93bdd44972e7064f9ee4bd128a945451c242285432203aeeb37347d9a8b17353',
             'Exact original28 native Main/character required')
        fighter = MF.load(main_path, char_path, files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        candidate, policy = prospective_fighter(fighter)
        result['prospective_mask_policy'] = policy
        model_path = a.emitted_study / 'character-cache-study.bin'
        need(sha(model_path) == emitted['character_sha256'] and emitted['actual_frames'] == 32 and
             emitted['actual_decoded_faces'] == 600 and emitted['original28_indices_and_helpers5_14_27_exact'],
             'Exact own32 source600/protected helpers required')
        model = model_path.read_bytes()
        pointers = MF.chain(model, files['char_int_head'])
        desc = emitted['actual_DObjDesc']
        descriptors = bytearray(model[desc:desc + 32 * 44 + 4])
        need(len(descriptors) == 32 * 44 + 4 and
             struct.unpack_from('>I', descriptors, 32 * 44)[0] == MF.DOBJDESC_END,
             'Actual emitted complete32 descriptor/sentinel required')
        relocated = bytearray(model)
        for field, target in pointers.items():
            struct.pack_into('>I', relocated, field, CHARACTER + target)
        pairs = []
        for i in range(32):
            field = desc + 44 * i + 4
            need(field in pointers, 'Actual paired descriptor pointer must be relocated')
            pairs.append(CHARACTER + pointers[field])
            struct.pack_into('>I', descriptors, 44 * i + 4, pairs[-1])
        flags = sorted({row['flags'] for row in bank['resources'].values() if 'binary' in row})
        need(tuple(flags) == FLAG_CLASSES, 'Exact actual original11 flag classes required')
        original_policy = graph_policy(fighter, bytes(descriptors))
        alias_policy = graph_policy(candidate, bytes(descriptors))
        result['actual_original_graph_policy'] = original_policy
        result['actual_alias_graph_policy'] = alias_policy
        inputs = {str(q): sha(q) for q in (manifest_path, main_path, char_path, model_path, expanded_path, bank_path,
            emitted_path, a.constructor_proof, a.rom)}
        # Validate every immutable old/expanded resource before claiming a bank prerequisite.
        for key, row in bank['resources'].items():
            if 'binary' in row:
                new = expanded['resources'][key]
                need(sha(row['binary']) == row['binary_sha256'] and sha(new['binary']) == new['binary_sha256'],
                     'Actual original/expanded File changed: ' + key)
                inputs[row['binary']] = row['binary_sha256']
                inputs[new['binary']] = new['binary_sha256']
        rom = ConstructorRom(a.rom)
        for detail in (1, 2):
            left, lp = construct(rom, fighter, bytes(descriptors), relocated, detail)
            cpu, rp = construct(rom, candidate, bytes(descriptors), relocated, detail)
            left.constructor_attr = cpu.constructor_attr = fighter.attr
            initial, original_initial = snapshot(cpu, rp), snapshot(left, lp)
            prior_case = predecessor['cases']['own32_original_masks_detail' + str(detail)]
            need(original_projection(original_initial) == original_projection(saved_state(prior_case['actual_initial_constructor'])),
                 'Unchanged control no longer matches actual pinned constructorV3 initial state')
            need(original_projection(initial) == original_projection(original_initial),
                 'Alias setup changed original constructor modes/matrices/flags/links')
            case = dict(detail=detail, initial=initial, original28_initial=original_initial, transitions=[])
            result['cases']['detail' + str(detail)] = case
            save()
            validate_graph(original_initial, original_policy, 'initial_constructor')
            case['actual_draw_reader'] = display_nodes(cpu, rp, pairs, True, alias_policy, 'initial_constructor')
            save()
            previous_row = 0
            for selected in flags:
                for phase, target in [('enter', selected), ('retained_TransN_reparent', selected), ('eject_to_zero', 0)]:
                    original = transition(left, lp, target)
                    current = transition(cpu, rp, target)
                    observed = dict(selected_flag_class=selected, phase=phase, target_flags=target,
                        original28=original, own32=current, validation_complete=False)
                    case['transitions'].append(observed)
                    save()
                    for when in ('pre_loader', 'post_native_detach_and_locks'):
                        need(original_projection(original[when]) ==
                             original_projection(saved_state(prior_case['transitions'][previous_row][when])),
                             'Unchanged control differs from actual pinned constructorV3 transition')
                        need(original_projection(current[when]) == original_projection(original[when]),
                             'Original28 native hidden/TransN/lock state changed: ' + str((detail, selected, phase, when)))
                        validate_graph(original[when], original_policy, when)
                        validate_graph(current[when], alias_policy, when)
                    observed.update(actual_draw_reader=display_nodes(cpu, rp, pairs, True, alias_policy,
                        'post_native_detach_and_locks'), validation_complete=True)
                    save()
                    previous_row += 1
            case['actual_native_entry_counts'] = {name: cpu.native_entries[pc] for name, pc in ENTRIES.items()}
            case['actual_pool_counts'] = dict(rp.counts)
            need(all(case['actual_native_entry_counts'][name] > 0 for name in
                ('setup_parts', 'SetAnimLocks', 'ClearAnimLocks', 'native_hidden_create',
                 'native_hidden_reparent_TransN', 'native_hidden_eject', 'native_matrix')),
                 'Required actual constructor/hidden/locks/matrix routines did not execute')
            save()
        need(all(sha(q) == h for q, h in inputs.items()) and masks(fighter) ==
             {'setup': (4227858400, 0), 'animlock': (35670592, 0)}, 'Original inputs changed')
        need(sum(len(case['transitions']) for case in result['cases'].values()) == 66 and
             all(row['validation_complete'] for case in result['cases'].values() for row in case['transitions']),
             'All66 paired original/alias transition rows must pass complete graph validation')
        result.update(pass_bounded_setup=True, actual_constructor_cases=4, actual_paired_transition_rows=66,
            actual_constructor_transition_executions=132, actual_all11_motion_flag_classes=flags,
            actual_four_aliases_constructed=True, original28_state_projection_bit_exact=True,
            alias_game_to_source_game=ALIAS_SOURCE, alias_setup_enabled_animlock_unchanged=True,
            actual_input_RAW_sha256=inputs, actual_constructor_prerequisite_sha256=CONSTRUCTOR_SHA,
            helper_sha256=sha(__file__), policy_helper_sha256=sha(ROOT / 'scripts/godzilla/alias_setup_v2.py'),
            original_policy_helper_sha256=sha(ROOT / 'scripts/godzilla/alias_setup.py'),
            all66_paired_rows_saved_before_validation=True,
            all132_transition_executions_pre_and_post_match_actual_descriptor_hidden_policy=True,
            proposed_alias_refresh_native_entry=hex(PROPOSED_ALIAS_REFRESH),
            boundaries=['Only private in-memory setup bits for descriptors28..31 change; no serialized Main/source/bank write',
                'Actual MakeFighter parts fragment/setup/native pools/FTParts/locks/matrix/hidden/TransN execute; full MakeFighter does not',
                'Only four existing finite DObj/XObj pool allocate/free services; no matrix, flag, hidden, lock or display result trap',
                'Original26 setup parts and six lock IDs remain; optional helpers9/31 follow unchanged native motion flags',
                'Four aliases remain true NULL without AObjs and ordinary native mode0; no wholesale mode0 conversion',
                'Actual draw reader walks allocated native pointers/reciprocal links and allows legitimate missing helpers/dynamic roots',
                'All observed parent/child/next/prev links match actual setup descriptor and native hidden create/retained TransN/detach rules',
                'Alias32 may precede genuine hidden31; no terminal-sibling assumption and no topology check omitted',
                'Reader observation is not native draw execution; old static32 visibility fixture is not acceptance',
                'Old declared loader fixture enables alias locks; its results cannot establish this distinct unlocked-alias policy',
                'New own Main/container/LOD/electric forms, actual156 loader/clock, procedural aliases, cache visibility, surfaces, heap/GPU/gameplay remain pending'])
        save()
        print(json.dumps(dict(pass_bounded_setup=True, constructor_cases=4, transition_executions=132,
            aliases_constructed=True, native_display=False, functional_fighter=False)), flush=True)
    except BaseException as error:
        cpu = getattr(error, 'actual_constructor_cpu', cpu)
        result['exception'] = traceback.format_exc()
        if cpu is not None:
            result['fault_context'] = fault_context(cpu, 'own32 setup/lock actual constructor study')
        (output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
