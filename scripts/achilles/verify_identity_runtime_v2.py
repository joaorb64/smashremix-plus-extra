"""Fresh compiled own43 Idle/Taunt body, finite end and quiet-event controls.

Actual captured Files/events/callbacks are used. DObj/AObj/resource construction
and the Wait constructor/device-output boundaries remain explicit services.
No new source clip, gameplay input, GPU or audible playback is inferred.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.achilles.identity_build_contract import sha, need, identity_branch
from scripts.achilles.identity_package import inventory
from scripts.achilles.identity_layer import CLIPS
from scripts.rodman.kit_native_fixture import KitRom, KitMips, O, FP, TOP, ATTR, body_pose, fault_context
from scripts.rodman.kit_compiled_fixture import load_actual_body
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from tests.blitz_mips import symbols
from SSB import N64, SSBtbl
from scripts.achilles.verify_identity_build_v2 import require_binding_inventory

VOICE_CONTROL = 0x81700000


def verify(folder):
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    folder = Path(folder).resolve()
    output = folder / 'identity-native.json'
    need(not output.exists(), 'Preserve actual identity runtime attempts')
    result = dict(schema='achilles-fresh-compiled43payload-42binding-quiet-identity-native-v2', pass_all=False,
        live_gameplay_verified=False, rows=[], finite_end_rows=[], controls=[])
    cpu = None
    def save():
        output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        build = json.loads((folder / 'build.json').read_text())
        rom_path, symbol_path = Path(build['rom']), Path(build['symbols'])
        need(sha(rom_path) == build['rom_sha256'] and sha(symbol_path) == build['symbols_sha256'], 'Immutable fresh capture required')
        source = folder / 'source-inputs'
        need(identity_branch(source) and inventory(source) == build['source86_RAW'], 'Actual complete captured86 required')
        compiled_path = folder / 'identity-compiled-files-v2.json'
        compiled = json.loads(compiled_path.read_text())
        need(compiled['pass_all'] and compiled['rom_sha256'] == build['rom_sha256'] and
             compiled['symbols_sha256'] == build['symbols_sha256'] and
             compiled['actual_full86_captured_source_RAW'] == build['source86_RAW'], 'Actual same-ROM45 File proof required')
        require_binding_inventory(compiled, json.loads((source / 'source-manifest.json').read_text()))
        need(compiled['helper_sha256'] == sha(ROOT / 'scripts/achilles/verify_identity_build_v2.py'),
             'Exact corrected compiled-resource observer required')
        rom, labels = KitRom(rom_path), symbols(symbol_path)
        own = rom.fighter_id(labels['Character.ACHILLES_character_struct'])
        need(own == int(build['fighter_id'], 16) == compiled['fighter_id'], 'Dynamic actual fighter ID differs')
        quiet = compiled['actual_quiet_END_address']
        need(rom.word(quiet) == 0, 'Actual compiled quiet END changed')
        rows = {row['slot']: row for row in compiled['bindings']}
        need(set(rows) == {'IDLE', 'TAUNT'}, 'Both actual new bindings required')
        table = SSBtbl.fromROM(N64(rom.data))
        packets = {slot: bytes(table[row['actual_File']].extract('data')) for slot, row in rows.items()}
        need(all(sha(source / 'animations' / (slot + '.bin')) == CLIPS[slot] for slot in rows), 'Exact reviewed new source packets required')
        tracks = {slot: decode_tracks(packet, 26) for slot, packet in packets.items()}
        profile = json.loads((source / 'profile.json').read_text())
        model, main = ((folder / 'package' / (name + '.bin')).read_bytes() for name in ('character', 'main'))
        offset = profile['descriptor']['high_offset']
        case = SimpleNamespace(rom=rom, profile=profile, descriptor=model[offset:offset + 27 * 44])
        attr = profile['engine']['attribute_offset']
        attributes = main[attr:attr + profile['engine']['attribute_size']]
        def binding(slot):
            row = rows[slot]
            return dict(binary=packets[slot], action=row['action'], index=row['index'], flags=0)
        for initial, duration in [('IDLE', 240), ('TAUNT', 60)]:
            cpu = KitMips(rom)
            cpu.map(O, bytes(0x10000))
            cpu.map(ATTR, attributes)
            cpu.map(VOICE_CONTROL, struct.pack('>II', 0x44000151, 0))
            cpu.write(O + 0x84, FP)
            cpu.write(O + 0x74, TOP)
            cpu.write(FP + 4, O)
            cpu.write(FP + 8, own)
            cpu.write(FP + 0x9C8, ATTR)
            cpu.write(FP + 0x44, 1)
            cpu.write(FP + 0x8E8, TOP)
            cpu.write(FP + 0x78, TOP + 0x1C)
            cpu.write(TOP + 0x84, 0x8100E000)
            cpu.traps[0x800EB648] = lambda state: None  # Explicit GPU matrix-cache invalidation service.
            voices, finishes, active = [], [], [initial, 0]
            def voice(state):
                need(state.r[4] == 0x151 and state.r[31] == 0x800E810C,
                     'Actual positive voice control reached an unexpected device/caller')
                voices.append(dict(fgm=state.r[4], native_caller=hex(state.r[31] - 8)))
                state.r[2] = 0  # Explicit unavailable device, native NULL branch must execute.
            cpu.traps[0x800269C0] = voice
            def wait(state):
                finishes.append(dict(tick=active[1], native_caller=hex(state.r[31] - 8), source_slot=active[0]))
                load_actual_body(case, state, binding('IDLE'), quiet, 1)
                active[0] = 'IDLE'
            cpu.traps[0x8013E1C8] = wait
            load_actual_body(case, cpu, binding(initial), quiet, 1)
            for tick in range(duration + 1):
                active[1] = tick
                if tick:
                    cpu.run(0x800E07D4, a0=O, limit=160000)
                    cpu.run(0x800E02A8, a0=O, limit=160000)
                error = max(abs(v - r) for j, values in enumerate(body_pose(cpu))
                            for v, r in zip(values, unpack_pose(tracks[initial][j].sample(tick))))
                need(error <= 1e-4, 'Actual fresh full native identity body differs: ' + str((initial, tick, error)))
                need(cpu.read(FP + 0x198) == 0 and cpu.read(FP + 0x86C) == 0 and not voices and
                     not any(cpu.read(FP + 0x294 + i * 0xC4) for i in range(4)),
                     'Actual fresh quiet events/ordinary0/hitbox state differs')
                if initial == 'TAUNT' and tick:
                    cpu.run(rows['TAUNT']['actual_action_words'][1], a0=O, limit=160000)
                    need(len(finishes) == (1 if tick == 60 else 0), 'Actual native finite Taunt main ended early/late')
                else:
                    need(not finishes, 'Idle loop unexpectedly reached a finite constructor')
                result['rows'].append(dict(initial=initial, tick=tick, maximum_native25_TRS_error=error,
                    actual_native_animation_clock=cpu.float_at(O + 0x78), quiet_END=True, actual_flags=0))
            if initial == 'TAUNT':
                need(cpu.read(FP + 0x24) == 10 and active[0] == 'IDLE', 'Actual finite Taunt did not load own compiled Idle')
                result['finite_end_rows'] = finishes
                for tick in range(1, 5):
                    cpu.run(0x800E07D4, a0=O, limit=160000)
                    cpu.run(0x800E02A8, a0=O, limit=160000)
                    error = max(abs(v - r) for j, values in enumerate(body_pose(cpu))
                                for v, r in zip(values, unpack_pose(tracks['IDLE'][j].sample(tick))))
                    need(error <= 1e-4 and not voices, 'Actual post-Taunt own Idle playback differs')
                    result['finite_end_rows'].append(dict(post_matched_Idle_tick=tick, maximum_native25_TRS_error=error))
            # Same native interpreter must detect a deliberate nonquiet control.
            cpu.write(FP + 0xA18, 0xA55AC33C)
            cpu.write(FP + 0xA1C, 0x1234, 2)
            cpu.write(FP + 0x86C, VOICE_CONTROL)
            cpu.float_at(FP + 0x868, 1.)
            cpu.run(0x800E02A8, a0=O, limit=160000)
            need(len(voices) == 1 and cpu.read(FP + 0x86C) == 0 and cpu.read(FP + 0xA18) == 0 and
                 cpu.read(FP + 0xA1C, 2) == 0, 'Positive native VOICE control or real unavailable-device NULL stores failed')
            load_actual_body(case, cpu, binding(initial), quiet, 1)
            cpu.run(0x800E02A8, a0=O, limit=160000)
            need(len(voices) == 1 and cpu.read(FP + 0x86C) == 0, 'Actual quiet reentry retained a positive event')
            result['controls'].append(dict(slot=initial, positive_native_voice_request=voices[0],
                positive_native_NULL_pointer_and_voice_ID_clear=True, quiet_reentry_no_new_voice=True))
            save()
        need(len(result['rows']) == 302 and len(result['finite_end_rows']) == 5 and len(result['controls']) == 2 and
             inventory(source) == build['source86_RAW'], 'Complete same-capture runtime rows/preserved86 required')
        result.update(pass_all=True, fighter_id=own, rom_sha256=sha(rom_path), symbols_sha256=sha(symbol_path),
            compiled45_report_sha256=sha(compiled_path), helper_sha256=sha(__file__),
            actual_owned_payloads=43, actual_parameter_bound_clips=42,
            descriptorless_GRAB_WAIT_holds_terminal_PULL=True, GRAB_WAIT_File_loaded_by_native=False,
            boundaries=['Actual compiled Files, native ordinary25 reset/load/player/event parser and finite common main execute',
                'DObj/AObj/resource construction, FTParts GPU cache invalidation and Wait constructor are explicit services',
                'Positive VOICE control uses an unavailable-device boundary; native NULL pointer/ID stores execute, audible playback is not claimed',
                'Native input/physics/terrain/rendering/actual GPU and live gameplay remain manual'])
        save()
        return result
    except BaseException:
        result['exception'] = traceback.format_exc()
        if cpu is not None:
            result['fault_context'] = fault_context(cpu, 'Achilles actual fresh compiled quiet identity')
        save()
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    result = verify(p.parse_args().capture)
    print(json.dumps(dict(pass_all=result['pass_all'], fighter_id=hex(result['fighter_id']), rows=len(result['rows']))))
