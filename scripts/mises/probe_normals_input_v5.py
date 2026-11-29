"""V4 actual input/window gate with real A0C initializer/NULL lifecycle.

The two generic jab predicate tables are real existing tables. No six-table
replacement or old-draft compile defect is assumed. Source41/movie/install
work stays separate; physical contact/victim and fresh Files/heap remain held.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.normals_native_context_v3 import (NormalPlayer, need, sha, PINS, ATTACKS, ROUTES,
    INPUTS, CONSTRUCTORS, FP, O, TOP, body_pose, fault_context)
from scripts.mises.normal_status_lifecycle import FIELD_AUDIT,require_record


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=('smoke', 'full'), required=True)
    p.add_argument('--smoke-proof', type=Path)
    p.add_argument('--smoke-sha256')
    p.add_argument('--stale-witness',type=Path,required=True)
    p.add_argument('--stale-witness-sha256',required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-prospective-own7-native-input-constructors-v5-A0C-stale24', phase=a.phase,
        pass_all=False, complete_native_gate=False, new_compiled_File_verified=False,
        physical_victim_contact_complete=False, installed=False, input_rows=[], body_rows=[], combo_rows=[], end_rows=[])
    c = None
    def save():
        (output / 'native-normals-input.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        witness=json.loads(a.stale_witness.read_bytes())
        need(sha(a.stale_witness)==a.stale_witness_sha256 and witness['pass_all'] and
            witness['schema']=='mises-native-typed-stale-and-combo-tail-witness-v1' and
            witness['source_context_sha256']==sha(ROOT/'scripts/mises/normals_native_context_v3.py') and
            witness['helper_sha256']==sha(ROOT/'scripts/mises/probe_stale_combo_witness.py') and
            witness['stale_environment_helper_sha256']==sha(ROOT/'scripts/mises/battle_stale_environment.py') and
            len(witness['stale_rows'])==4 and len(witness['combo_rows'])==3 and witness['all_native_staling_functions_untrapped'],
            'Actual real native stale24/get/enqueue/damage/first combo-tail witness required before fresh9/full replay')
        result.update(actual_stale_witness_sha256=a.stale_witness_sha256,
            typed_stale_environment_helper_sha256=sha(ROOT/'scripts/mises/battle_stale_environment.py'))
        if a.phase == 'full':
            need(a.smoke_proof is not None and a.smoke_sha256 is not None and
                 sha(a.smoke_proof) == a.smoke_sha256, 'Actual reviewed constructor/input smoke receipt required before full windows')
            smoke = json.loads(a.smoke_proof.read_text())
            need(smoke['pass_all'] and smoke['phase'] == 'smoke' and len(smoke['input_rows']) == 9 and
                 smoke['helper_sha256'] == sha(__file__) and smoke['player_sha256'] == sha(ROOT / 'scripts/mises/normals_native_context_v3.py') and
                 smoke['true_A0C_lifecycle_verified'] and smoke['lifecycle_helper_sha256']==sha(ROOT/'scripts/mises/normal_status_lifecycle.py') and
                 smoke['actual_stale_witness_sha256']==a.stale_witness_sha256 and
                 smoke['typed_stale_environment_helper_sha256']==sha(ROOT/'scripts/mises/battle_stale_environment.py'),
                 'Same exact passed smoke/helper pair required; no fixture replacement')
            need(len(smoke.get('controlled_crouch_endpoint_rows', [])) == 40 and
                 [r['action'] for r in smoke['controlled_crouch_native_transitions']] == [0x1D, 0x1E],
                 'Actual same-helper held39/released1 down-stick endpoint smoke required')
        subject = NormalPlayer(output)
        if a.phase == 'full':
            need(sha(output / 'normal-events.bin') == smoke['actual_BASS_event_sha256'], 'Same actual assembled source events required')
            result['actual_smoke_report_sha256'] = a.smoke_sha256
        result.update(rom_sha256=PINS[next(p for p in PINS if p.name == 'ssb64asm_extra.z64')],
            actual_input_proof_pins={str(p): h for p, h in PINS.items()}, actual_owned_book_faces=48,
            actual_default_Size=subject.size, prospective_native_binding_sha256=sha(output / 'prospective-normal-bindings.asm'),
            actual_BASS_event_sha256=sha(output / 'normal-events.bin'))
        # Real directional input selects all five forward-tilt rows. The three
        # source clips intentionally cover their two native intermediate aliases.
        scenarios = [('JAB_1', 0xBE, 0, 0), ('FTILT', 0xC1, 64, 60), ('FTILT', 0xC2, 64, 20),
            ('FTILT', 0xC3, 64, 0), ('FTILT', 0xC4, 64, -20), ('FTILT', 0xC5, 64, -60),
            ('UTILT', 0xC7, 0, 80), ('DTILT', 0xC9, 0, -80)]
        for facing in ((1,) if a.phase == 'smoke' else (-1, 1)):
            for family, expected, x, y in scenarios:
                c = subject.fixture(0x1D if family == 'DTILT' else 0xA, facing)
                c.write(FP + 0x1BE, 0x8000, 2)
                c.write(FP + 0x1C2, x * facing & 255, 1)
                c.write(FP + 0x1C3, y & 255, 1)
                c.run(INPUTS[family], a0=O, limit=300000)
                need(c.r[2] == 1 and c.read(FP + 0x24) == expected and len(c.status_requests) == 1,
                     'Actual named input predicate/constructor selected another status: ' + str((family, expected, c.status_requests)))
                clock = c.float_at(O + 0x78)
                need(clock in (0., 1.), 'Actual constructor initial clock outside native0/1 samples')
                error = float(np.abs(np.asarray(body_pose(c)) - subject.expected_pose(ROUTES[expected], int(clock))).max())
                need(error <= 1e-4, 'Actual input constructor body differs at its actual native clock')
                loaded = c.status_requests[0]
                require_record(loaded)
                need(np.array_equal(np.asarray(loaded['native_loaded_first_pose']), subject.expected_pose(ROUTES[expected], 0)),
                     'Real resource-boundary native reset did not observe exact own frame0')
                result['input_rows'].append(dict(family=family, facing=facing, stick=[x * facing, y],
                    actual_status=expected, actual_input_predicate=hex(INPUTS[family]),
                    actual_constructor_request=c.status_requests[0], actual_post_constructor_clock=clock, maximum_native25_error=error))
                save()
            c = subject.fixture(0xBE, facing)
            c.run(CONSTRUCTORS['JAB_2'], a0=O, limit=300000)
            clock = c.float_at(O + 0x78)
            need(clock in (0., 1.), 'Actual followup constructor initial clock outside native0/1 samples')
            error = float(np.abs(np.asarray(body_pose(c)) - subject.expected_pose('JAB_2', int(clock))).max())
            need(c.read(FP + 0x24) == 0xBF and len(c.status_requests) == 1 and error <= 1e-4,
                 'Actual native Jab2 followup constructor did not load its exact own first pose')
            require_record(c.status_requests[0])
            result['input_rows'].append(dict(family='JAB_2', facing=facing, actual_status=0xBF,
                actual_native_followup_constructor=hex(CONSTRUCTORS['JAB_2']),
                full_combo14_input_gate_separate=True, actual_constructor_request=c.status_requests[0],
                actual_post_constructor_clock=clock, maximum_native25_error=error))
            save()
        result.update(true_A0C_lifecycle_verified=True,field_audit_sha256=FIELD_AUDIT,
            lifecycle_helper_sha256=sha(ROOT/'scripts/mises/normal_status_lifecycle.py'))
        if a.phase == 'smoke':
            # Explicit ordinary input: down tilt returns to CrouchWait only
            # while down remains held. The native dispatcher then runs that
            # new status's IASA in the same frame. A neutral stick correctly
            # requests CrouchEnd; no ready flag or callback result is supplied.
            c = subject.fixture(0xC9, 1)
            c.write(FP + 0x1C3, (-80) & 255, 1)
            result['controlled_crouch_endpoint_rows'] = []
            for tick in range(39):
                if tick:
                    subject.advance(c)
                slot = 'DTILT' if tick < 36 else 'CROUCH_WAIT'
                need(c.current['slot'] == slot, 'Held down must preserve real own CrouchWait after native DTilt36')
                error = float(np.abs(np.asarray(body_pose(c)) - subject.expected_pose(slot, tick if tick < 36 else tick - 36)).max())
                need(error <= 1e-4, 'Held-down actual DTilt/CrouchWait pose differs')
                need(bool(c.read(FP + 0x294)) == (ATTACKS['DTILT']['on'] <= tick < ATTACKS['DTILT']['off']), 'Controlled DTilt actual hit window differs')
                result['controlled_crouch_endpoint_rows'].append(dict(tick=tick, actual_stick_y=-80, active_slot=slot, maximum_native25_error=error))
            need(len(c.status_requests) == 1 and c.status_requests[0]['action'] == 0x1D and
                 c.read(FP + 0x192, 1) & 0x80 and c.read(FP + 0x174) == 120,
                 'Real native CrouchWait constructor and crouch flag/tag required')
            c.write(FP + 0x1C3, 0, 1)
            subject.advance(c)
            need(c.current['slot'] == 'CROUCH_END' and len(c.status_requests) == 2 and
                 c.status_requests[-1]['action'] == 0x1E,
                 'Released down must execute real own CrouchWait IASA/CrouchEnd constructor')
            # Captured CrouchEnd constructor requests SetStatus frame0,
            # then calls ordinary native init/player once before returning.
            need([subject.rom.word(pc) for pc in (0x801434E0, 0x801434E4, 0x801434E8, 0x801434EC, 0x801434F4)] ==
                 [0x2405001E, 0x24060000, 0x3C073F80, 0x0C039BC9, 0x0C03820C],
                 'Actual CrouchEnd frame0/SetStatus/native-init constructor changed')
            post_clock = c.float_at(O + 0x78)
            need(post_clock == 1. and c.status_requests[-1]['native_loaded_first_clock'] == 0. and
                 np.array_equal(np.asarray(c.status_requests[-1]['native_loaded_first_pose']), subject.expected_pose('CROUCH_END', 0)),
                 'Native CrouchEnd exact loaded0 and post-constructor1 clocks required')
            error = float(np.abs(np.asarray(body_pose(c)) - subject.expected_pose('CROUCH_END', 1)).max())
            need(error <= 1e-4, 'Released-down native CrouchEnd actual clock1 pose differs')
            result['controlled_crouch_endpoint_rows'].append(dict(tick=39, actual_stick_y=0, active_slot='CROUCH_END',
                native_loaded_first_clock=0., actual_post_constructor_clock=post_clock, maximum_native25_error=error))
            result['controlled_crouch_native_transitions'] = c.status_requests
            subject.unchanged()
            result.update(pass_all=True, actual_constructor_input_smoke_only=True,
                all_original_generic_jab_tables_confirmed=True,
                existing_two_cell_disabled_predicate_bytes_preserved=True,
                original_two_table_draft_not_a_demonstrated_compile_failure=True,
                full_window_combo_finite_contact_victim_gates_pending=True, helper_sha256=sha(__file__),
                player_sha256=sha(ROOT / 'scripts/mises/normals_native_context_v3.py'))
            save()
            print(json.dumps(dict(pass_all=True, phase='smoke', input_rows=len(result['input_rows']), complete_native_gate=False)))
            return
        for facing in (-1, 1):
            for slot, spec in ATTACKS.items():
                action = next(action for action, name in ROUTES.items() if name == slot)
                # Separately observe every resource sample from its real native
                # reset at0. Constructors/input above retain their actual0/1
                # clocks; no artificial rewind or supplied ready flag is used.
                c = subject.fixture(action, facing)
                if slot == 'DTILT':
                    c.write(FP + 0x1C3, (-80) & 255, 1)  # Explicit held-down scenario, no native flag override.
                c.status_requests.clear()
                for tick in range(spec['duration'] + 1):
                    if tick:
                        subject.advance(c)
                    active = c.current['slot']
                    if tick < spec['duration']:
                        error = float(np.abs(np.asarray(body_pose(c)) - subject.expected_pose(slot, tick)).max())
                        need(error <= 1e-4, 'Actual native body/event/main playback differs from accepted own source')
                        need(bool(c.read(FP + 0x294)) == (spec['on'] <= tick < spec['off']), 'Actual hitbox window differs')
                        need(c.read(FP + 0x180) == (1 if slot == 'JAB_1' and tick >= 14 else 0), 'Actual finite/combo flag timing differs')
                    else:
                        error = 0.
                        need(active == ('CROUCH_WAIT' if slot == 'DTILT' else 'IDLE'), 'Finite native end did not load matched own neutral')
                    result['body_rows'].append(dict(slot=slot, facing=facing, tick=tick, active_slot=active,
                        actual_hitbox=bool(c.read(FP + 0x294)), actual_combo_flag=c.read(FP + 0x180), maximum_native25_error=error))
                need(len(c.status_requests) == 1 and c.status_requests[0]['action'] == (0x1D if slot == 'DTILT' else 0xA),
                     'Exactly one real finite neutral constructor required')
                result['end_rows'].append(dict(slot=slot, facing=facing, actual_transition=c.status_requests[0],
                    native_CrouchWait_constructor=slot == 'DTILT', final_Wait_constructor_not_trapped=True))
                save()
            for tapped in (False, True):
                c = subject.fixture(0xA, facing)
                c.run(CONSTRUCTORS['JAB_1'], a0=O, limit=300000)
                c.status_requests.clear()
                initial_clock = c.float_at(O + 0x78)
                for update in range(30):
                    before = c.float_at(O + 0x78)
                    subject.advance(c, tap=0x8000 if tapped and before == 12. else 0)
                    if c.status_requests:
                        break
                requested = c.status_requests[0]
                need(requested['action'] == (0xBF if tapped else 0xA) and requested['source_clock_before'] == (14. if tapped else 0.),
                     'Actual buffered jab transition did not wait for exact14 or finite24')
                need(update + 1 == (14 if tapped else 24) - initial_clock, 'Actual jab timing differs from source clock without rewind')
                if tapped:
                    need(np.array_equal(np.asarray(requested['source_pose_before']), subject.expected_pose('IDLE', 0)),
                         'Actual Jab1 combo14 must occur at exact own Idle pose')
                result['combo_rows'].append(dict(facing=facing, buffered_tap13=tapped, actual_transition=requested))
            c = subject.fixture(0xA, facing)
            c.run(CONSTRUCTORS['JAB_2'], a0=O, limit=300000)
            c.status_requests.clear()
            initial_clock = c.float_at(O + 0x78)
            for update in range(31):
                before = c.float_at(O + 0x78)
                active_tap = before < 29.
                subject.advance(c, tap=0x8000 if active_tap else 0, release=0x8000 if active_tap else 0)
                need(c.read(FP + 0x24) in (0xBF, 0xA), 'Native Jab2 admitted jab3/rapid instead of finite30')
                if c.status_requests:
                    break
            need(len(c.status_requests) == 1 and c.status_requests[0]['action'] == 0xA and
                 c.status_requests[0]['source_clock_before'] == 0. and update + 1 == 30 - initial_clock,
                 'Native Jab2 failed its real finite30 endpoint')
            result['combo_rows'].append(dict(facing=facing, Jab2_tap_and_release_each_active_tick1_through29=True,
                all30_updates_no_jab3_or_rapid=True, actual_final_transition=c.status_requests))
        subject.unchanged()
        need([len(result[k]) for k in ('input_rows', 'body_rows', 'combo_rows', 'end_rows')] == [18, 450, 6, 14],
             'All18 input450 body6 combo14 finite rows required')
        result.update(pass_all=True, actual_two_predicate_tables_only=True,
            original_two_table_draft_not_a_demonstrated_compile_failure=True,
            helper_sha256=sha(__file__), player_sha256=sha(ROOT / 'scripts/mises/normals_native_context_v3.py'),
            boundaries=['Real named input predicates, constructors, callback stores/native dispatch, ordinary25 player and event parser execute',
                'Private own source resource/DObj construction, GPU cache and independent catch/common-cancel availability remain services',
                'Existing generic jab3/rapid predicate cells disabled only for this prospective own actor; no six typed-table replacement assumed',
                'Physical Size/book-surface collision/victim/group, real new Files/heap/GPU and manual gameplay remain separate gates'])
        save()
        print(json.dumps(dict(pass_all=True, phase='full', rows=len(result['body_rows']), complete_native_gate=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        (output/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n')
        if c is not None:
            result['fault_context'] = fault_context(c, 'Mises actual named input/constructor/window gate')
        save()
        raise


if __name__ == '__main__':
    main()
