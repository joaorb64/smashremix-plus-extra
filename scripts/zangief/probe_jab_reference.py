"""Read actual Zangief jab clocks/rows/events before original punch authoring.

No source save, native execution, export, table edit or package write. Inherited
body motion is a clock/route reference, never an accepted fitted-source pose.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom, symbols
from SSB import N64, SSBtbl
import model_files as MF
import figatree as FT
from scripts.zangief.ground_kit_contract import inventory
from scripts.blitz_humanoid.profile import chain


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def script_events(blob, start, internal_fields):
    """Only recognized linear native prefix; never fabricate branch timing."""
    pc = start; clock = 0; events = []; returns = []
    for _ in range(80):
        if not 0 <= pc <= len(blob)-4:
            return dict(events=events, complete=False, stop='outside actual motion File')
        word = struct.unpack_from('>I', blob, pc)[0]; op = word>>26
        if word == 0:
            return dict(events=events, complete=True, terminal_tick=clock)
        if op in (1, 2):
            clock = clock+(word&0x3FFFFFF) if op == 1 else word&0x3FFFFFF; pc += 4
        elif op in (3, 4) and pc+20 <= len(blob):
            a, b, c, d, e = struct.unpack_from('>5I', blob, pc)
            short = lambda value: value-65536 if value&32768 else value
            events.append(dict(tick=clock, kind='hitbox', index=(a>>23)&7, group=(a>>20)&7,
                engine_joint=(a>>13)&127, damage=(a>>5)&255, element=a&15,
                radius=(b>>16)/2, offset=[short(b&65535), short(c>>16), short(c&65535)],
                angle=(d>>22)&1023, hit_air=d&1, hit_ground=(d>>1)&1))
            events[-1]['native_scaled_position'] = op == 4
            pc += 20
        elif op == 6:
            events.append(dict(tick=clock, kind='clear_all')); pc += 4
        elif op == 5:
            events.append(dict(tick=clock, kind='clear_one', actual_word=hex(word))); pc += 4
        elif op in (34, 36):
            if pc+4 not in internal_fields:
                return dict(events=events, complete=False, stop='branch pointer is not an actual internal relocation', offset=pc+4)
            target = (struct.unpack_from('>I', blob, pc+4)[0]&65535)*4
            if not 0 <= target < len(blob) or len(returns) >= 8:
                return dict(events=events, complete=False, stop='invalid or excessive actual branch', offset=pc, target=target)
            if op == 34:
                returns.append(pc+8)
            elif target <= pc:
                return dict(events=events, complete=False, stop='actual backward goto', tick=clock, target=target)
            pc = target
        elif op == 35:
            if not returns:
                return dict(events=events, complete=False, stop='actual return without supplied caller', tick=clock)
            pc = returns.pop()
        elif op == 37:
            return dict(events=events, complete=False, first_cycle_events_extracted=True,
                stop='actual PauseScript; callback/loop continuation requires native execution', tick=clock)
        elif op in (8, 9, 10, 11, *range(14, 31), 40, 41, 42, 43, 44, 45, 47, 48, 49, 50, 51):
            # These are FTMotionEventDefault/single-word fields in the pinned
            # primary ftdef.h/fttypes.h, not guessed multiword skips.
            events.append(dict(tick=clock, kind='flag' if 21 <= op <= 24 else 'single_word_control',
                opcode=op, value=word&0x3FFFFFF,
                flag_number=op-21 if 21 <= op <= 24 else None, actual_word=hex(word)))
            pc += 4
        else:
            return dict(events=events, complete=False, stop='uninterpreted actual opcode', opcode=op,
                offset=pc, tick=clock, actual_prefix_hex=blob[pc:pc+32].hex())
    return dict(events=events, complete=False, stop='bounded linear prefix limit')


def main():
    p = argparse.ArgumentParser(); p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--source-study', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve all jab-reference studies')
    package = ROOT/'extra_characters/Zangief'; before = inventory(package)
    author_path = a.source_study/'authoring.json'; author = json.loads(author_path.read_bytes())
    if not author['pass_all'] or author['candidate_sha256'] != 'e416613b126f9e7c707051c03ea9ee12d721fd166be5d3307273a9a11d862d1e' or sha(author['candidate']) != author['candidate_sha256'] or before != author['canonical33_RAW']:
        raise ValueError('Exact accepted seventeen-Action source and unchanged canonical33 required')
    build = json.loads((a.capture/'build.json').read_bytes().decode('utf-8-sig'))
    if sha(build['rom']).lower() != build['rom_sha256'].lower() or sha(build['symbols']).lower() != build['symbols_sha256'].lower():
        raise ValueError('Actual immutable own Zangief capture required')
    rom = CompiledRom(Path(build['rom'])); labels = symbols(Path(build['symbols']))
    char = labels['Character.ZANGIEF_character_struct']; kind = rom.fighter_id(char)
    table = SSBtbl.fromROM(N64(rom.data)); motion_file = rom.word(char+4); motion_entry = table[motion_file]
    motion = bytes(motion_entry.extract('data')); internal_fields = set(chain(motion, motion_entry.tbl))
    profile = json.loads((package/'profile.json').read_bytes())
    fighter = MF.load(package/'main.bin', package/'character.bin',
        main_int_head=profile['donor']['main']['table_head'], main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    slots = {0xBE:'JAB_1', 0xBF:'JAB_2', 0xDC:'JAB_3', 0xDD:'RAPID_START', 0xDE:'RAPID_LOOP', 0xDF:'RAPID_END'}
    rows = []
    for action, slot in slots.items():
        address = 0x80128DD8+action*20 if action < 0xDC else labels['Character.ZANGIEF_action_array']+(action-0xDC)*20
        words = struct.unpack('>5I', rom.block(address,20)); index = words[0]>>22
        file, event, flags = struct.unpack('>3I', rom.block(rom.word(char+0x64)+index*12,12))
        entry = table[file]; binary = bytes(entry.extract('data')); decoded = FT.load(fighter, binary, entry.tbl, flags)
        events = script_events(motion, event, internal_fields) if event < len(motion) else dict(complete=False, stop='NULL' if event == 0x80000000 else 'actual resident pointer', pointer=hex(event))
        rows.append(dict(slot=slot, action=action, row_address=hex(address), parameter_index=index, File=file,
            events_pointer=event, flags=flags, native_duration_ticks=decoded['frames']-1,
            native_loop=decoded['loop'], native_pointer_count=decoded['entries'],
            native_clip_sha256=hashlib.sha256(binary).hexdigest(), callbacks=[hex(n) for n in words[1:]],
            callback_first96_hex={role:rom.block(ptr,96).hex() if ptr else None for role,ptr in zip(('main','interrupt','physics','map'),words[1:])},
            events_reference=events, native_endpoint_poses={key:{n:{field:value[min(t,len(value)-1)] for field,value in tracks.items()} for n,tracks in decoded['values'].items()} for key,t in [('start',0),('terminal',decoded['frames']-1)]}))
    tables = {}
    for name in ('jab_3','rapid_jab','jab_3_timer','jab_3_action','rapid_jab_begin_action','rapid_jab_loop_action','rapid_jab_ending_action','rapid_jab_unknown'):
        cell = labels['Character.'+name+'.table']+kind*4; value = rom.word(cell)
        tables[name] = dict(actual_cell=hex(cell), actual_value=hex(value), target_first48_hex=rom.block(value,48).hex() if value >= 0x80000000 else None)
    result = dict(pass_all=True, read_only=True, native_CPU_or_Blender_executed=False,
        source_sha256=author['candidate_sha256'], source_author_sha256=sha(author_path),
        all17_reference_Action_hashes={**author['preserved12_actions'],**author['new5_actions']},
        selected_source_assets_sha256=author['all_old_source_assets_sha256'], canonical33_RAW=before,
        rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'], fighter_id=hex(kind),
        actual_motion_File=motion_file, actual_native_rows=rows, actual_own_tables=tables,
        actual_motion_internal_relocation_fields=sorted(internal_fields),
        primary_script_contracts={n:sha(ROOT/'artifacts/zangief/research/native'/n) for n in ('ftdef.h','fttypes.h','ftmain.c')},
        helper_sha256=sha(__file__), new_punch_source_or_native_acceptance=False,
        boundaries=['Inherited motions provide actual native clocks/routes only; their fitted source poses are not accepted',
            'Only explicitly decoded linear event prefixes are interpreted; unknown flag/loop opcodes retain their actual bytes and require native CPU inspection',
            'Own seventeen-Action Idle anatomy/endpoints must drive new punches, preserving all old source, native rig, skins, SPD/lariat and reviewed ground kit',
            'No new special input, projectile, armor, extracted game motion, package edit, source save or gameplay claim'])
    if inventory(package) != before or sha(author['candidate']) != result['source_sha256']:
        raise ValueError('Read-only jab planning changed source or canonical package')
    a.output.parent.mkdir(exist_ok=True, parents=True); a.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, rows=[{k:r[k] for k in ('slot','native_duration_ticks','native_loop','flags')} for r in rows], actual_own_tables=tables)))


if __name__ == '__main__':
    main()
