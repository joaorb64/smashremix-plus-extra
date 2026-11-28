"""Bounded own jab/rapid callback discovery; no source or runtime edits.

Actual selectors/constructors/main/interrupts execute. SetStatus body/resource
construction and frame-zero playback are logged services, never motion/contact
acceptance. This discovers source join edges before six punch takes are saved.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'scripts/ssb64_model')]
from SSB import N64, SSBtbl
from tests.blitz_mips import symbols, word_float
from scripts.rodman.kit_native_fixture import KitMips, KitRom, fault_context
from scripts.zangief.ground_kit_contract import inventory, sha

O, FP, ATTR, TOP = 0x81000000, 0x81001000, 0x81008000, 0x81007000


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve each actual dispatch attempt')
    a.output.mkdir(parents=True); result = dict(pass_all=False, callback_discovery_only=True,
        constructors=[], mains=[], interrupts=[], source_or_runtime_changed=False)
    cpu = None; active = None
    def save():
        (a.output/'native-jab-dispatch.json').write_text(json.dumps(result, indent=2)+'\n')
    try:
        reference = json.loads(a.reference.read_bytes()); package = ROOT/'extra_characters/Zangief'
        before = inventory(package)
        if not reference['pass_all'] or not reference['read_only'] or reference['native_CPU_or_Blender_executed'] or before != reference['canonical33_RAW']:
            raise ValueError('Exact current own read-only jab reference required')
        build = json.loads((a.capture/'build.json').read_bytes().decode('utf-8-sig'))
        if sha(build['rom']).lower() != reference['rom_sha256'].lower() or sha(build['symbols']).lower() != reference['symbols_sha256'].lower():
            raise ValueError('Native capture differs from actual own jab inventory')
        rom = KitRom(Path(build['rom'])); labels = symbols(Path(build['symbols']))
        character = labels['Character.ZANGIEF_character_struct']; kind = rom.fighter_id(character)
        table = SSBtbl.fromROM(N64(rom.data)); main_data = bytes(table[rom.word(character)].extract('data'))
        profile = json.loads((package/'profile.json').read_bytes()); offset = profile['engine']['attribute_offset']
        attributes = main_data[offset:offset+profile['engine']['attribute_size']]
        counter_words = {0x800EA5BC:0x3C048013, 0x800EA5C0:0x24840D94,
            0x800EA5C4:0x94830000, 0x800EA5D8:0xA48E0000, 0x800EA5DC:0xA4980000}
        if any(rom.word(pc) != word for pc,word in counter_words.items()):
            raise ValueError('Actual native16-bit gFTManagerMotionCount ABI differs')
        stat_words = {0x800EA74C:0x3C048013, 0x800EA750:0x24840D96,
            0x800EA754:0x94830000, 0x800EA768:0xA48E0000, 0x800EA76C:0xA4980000}
        if any(rom.word(pc) != word for pc,word in stat_words.items()):
            raise ValueError('Actual native16-bit gFTManagerStatUpdateCount ABI differs')
        battle_words = {0x800EA7D4:0x8F1850E8,0x800EA7D8:0x24010005,
            0x800EA7E0:0x93190000,0x800EA7E4:0x17210030}
        if any(rom.word(pc) != word for pc,word in battle_words.items()):
            raise ValueError('Actual native1P-only bonus-stat branch differs')
        result['native_motion_counter'] = dict(address='0x80130D94', bytes=2, supplied_initial=0x173,
            primary_ftparam_sha256=sha(ROOT/'artifacts/zangief/research/native/ftparam.c'),
            actual_instruction_witnesses={hex(pc):hex(word) for pc,word in counter_words.items()},
            native_increment_and_SetMotionID_execute=True, broad_global_RAM_mapping=False)
        result['native_stat_update_counter'] = dict(address='0x80130D96', bytes=2, supplied_initial=0x2A7,
            primary_ftparam_sha256=sha(ROOT/'artifacts/zangief/research/native/ftparam.c'),
            actual_instruction_witnesses={hex(pc):hex(word) for pc,word in stat_words.items()},
            native_increment_and_SetStatUpdate_execute=True, broad_global_RAM_mapping=False)
        result['native_non1P_bonus_control'] = dict(actual_BattleState_pointer_cell='0x800A50E8',mapped_pointer_bytes=4,
            supplied_header_address='0x8100F000',mapped_header_bytes=1,supplied_game_type=0,
            actual_excluded_1P_game_type=5,primary_ftparam_sha256=sha(ROOT/'artifacts/zangief/research/native/ftparam.c'),
            actual_instruction_witnesses={hex(pc):hex(word) for pc,word in battle_words.items()},
            actual_native_branch_executes=True,invalid_AFA90010_not_mapped=True)
        rows = {r['action']:r for r in reference['actual_native_rows']}
        def fixture(action, clock=5., ready=0, buffer=0, rapid=0, fresh=0, held=0, facing=1):
            nonlocal cpu
            c = KitMips(rom); cpu = c; c.map(O, bytes(0x10000)); c.map(ATTR, attributes)
            c.map(0x80130D94, struct.pack('>H',0x173))
            c.map(0x80130D96, struct.pack('>H',0x2A7))
            c.map(0x800A50E8, struct.pack('>I',0x8100F000));c.map(0x8100F000,bytes([0]))
            c.write(O+0x84, FP); c.write(O+0x74, TOP); c.write(FP+4, O); c.write(FP+8, kind)
            c.float_at(TOP+0x78, 1.)  # Actual ordinary60Hz body advance rate used by native jab timers.
            c.write(FP+0x9C8, ATTR); c.write(FP+0x24, action); c.write(FP+0x44, facing&0xFFFFFFFF)
            c.write(FP+0x180, ready); c.write(FP+0xB18, buffer); c.write(FP+0xB1C, 0); c.write(FP+0x18C, rapid)
            c.write(FP+0x1B4, 0x8000, 2); c.write(FP+0x1BE, fresh, 2); c.write(FP+0x1BC, held, 2)
            c.float_at(FP+0x150, 24.); c.float_at(O+0x78, clock)
            c.status_requests = []; c.services = []
            def status(s):
                requested = s.r[5]
                if s.r[4] != O or requested not in {0xA, *rows}:
                    raise ValueError('Unexpected actual jab constructor status/owner: '+str(requested))
                c.status_requests.append(dict(action=requested, start=word_float(s.r[6]), rate=word_float(s.r[7]),
                    preserve=s.read(s.r[29]+0x10), native_RA=hex(s.r[31])))
                s.write(FP+0x24, requested); s.float_at(O+0x78, word_float(s.r[6]))
            c.traps[0x800E6F24] = status
            c.traps[0x800E0830] = lambda s: c.services.append(dict(boundary='frame-zero body/event resource service not supplied', native_RA=hex(s.r[31])))
            for entry in (0x80149E24, 0x80146064):
                def unavailable(s, entry=entry):
                    c.services.append(dict(boundary='independent interrupt availability supplied false', entry=hex(entry), native_RA=hex(s.r[31])))
                    s.r[2] = 0
                c.traps[entry] = unavailable
            return c
        for entry, action in ((0x8014EA44,0xBE),(0x8014EAD8,0xBF),(0x8014EBB4,0xDC),(0x8014F0F4,0xDD),(0x8014F3C0,0xDE),(0x8014F45C,0xDF)):
            active = dict(phase='constructor', entry=hex(entry), action=action); c = fixture(action)
            c.run(entry, a0=O, limit=160000)
            if [r['action'] for r in c.status_requests] != [action]:
                raise ValueError('Actual own ordinary constructor does not select its inventoried action')
            result['constructors'].append(dict(**active, actual_status=c.status_requests, services=c.services,
                ready_after=c.read(FP+0x180), buffer_after=c.read(FP+0xB18), Jab3_timer_after=c.float_at(FP+0x150)))
        save()
        for action, row in rows.items():
            callback = int(row['callbacks'][0],16)
            for clock in (5., 0., -1.):
                for ready in (0,1):
                    for buffer in (0,1):
                        for rapid in (0,1<<20):
                            active = dict(phase='main', action=action, slot=row['slot'], clock=clock, ready=ready, buffer=buffer, rapid_bits=rapid)
                            c = fixture(action, clock, ready, buffer, rapid); c.run(callback, a0=O, limit=160000)
                            result['mains'].append(dict(**active, actual_status=c.status_requests, services=c.services,
                                ready_after=c.read(FP+0x180), buffer_after=c.read(FP+0xB18),
                                rapid_counter_after=c.read(FP+0x158), state_after=c.read(FP+0x24)))
            save()
        for action, row in rows.items():
            callback = int(row['callbacks'][1],16)
            if not callback:
                continue
            for facing in (-1,1):
                for ready in (0,1):
                    for case,fresh,held in (('no_input',0,0),('fresh_A',0x8000,0),('held_A_only',0,0x8000),('wrong_fresh_mask',0x4000,0)):
                        active = dict(phase='interrupt', action=action, slot=row['slot'], facing=facing, ready=ready, case=case)
                        c = fixture(action, 5., ready, 1, 1<<20, fresh, held, facing); c.run(callback, a0=O, limit=160000)
                        result['interrupts'].append(dict(**active, actual_status=c.status_requests, services=c.services,
                            queued_after=c.read(FP+0xB1C), buffer_after=c.read(FP+0xB18), state_after=c.read(FP+0x24)))
            save()
        if inventory(package) != before:
            raise ValueError('Read-only native callback discovery changed current package')
        result.update(pass_all=True, helper_sha256=sha(__file__), reference_sha256=sha(a.reference),
            rom_sha256=reference['rom_sha256'], symbols_sha256=reference['symbols_sha256'], fighter_id=hex(kind),
            all_canonical_inputs_RAW_unchanged=True, new_punch_source_or_native_acceptance=False,
            boundaries=['Actual own captured selectors/constructors/main/interrupt instructions execute; no temporary table/selector edit',
                'Native SetStatus resource/body construction and initial body/event player are explicit logged services',
                'Independent jab/item interrupt providers are supplied unavailable; no contact, item, complete body, PauseScript resumption or gameplay acceptance',
                'Ready/buffer/rapid bits are explicitly supplied discovery controls, not claimed authored event scripts or input behavior'])
        save(); print(json.dumps(dict(pass_all=True, constructors=len(result['constructors']), mains=len(result['mains']), interrupts=len(result['interrupts']), native_acceptance=False)))
    except BaseException:
        result.update(exception=traceback.format_exc(), active_case=active,
            native_context=None if cpu is None else fault_context(cpu, 'exact failing own jab callback before any restoration'))
        save(); (a.output/'exception.txt').write_text(result['exception']); raise


if __name__ == '__main__':
    main()
