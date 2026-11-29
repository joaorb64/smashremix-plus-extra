"""Inventory own qualified Mundo entry bindings; no native lifecycle execution.

This keeps ordinary menu9/A separate from gameplayE0..E3. Actual resource
headers, callback words and effect descriptors are evidence for a later owned
entrance; their resemblance to another fighter never supplies timing constants.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import traceback

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
from tests.blitz_mips import symbols
from scripts.drmundo.verify_animation_heap import NativeRom
import model_files as MF
import figatree as FT


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def inventory(path):
    return {p.relative_to(path).as_posix():sha(p) for p in sorted(Path(path).rglob('*')) if p.is_file()}


def probe(capture, output, readiness):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Run through the existing coordinator lease')
    capture, output = capture.resolve(), output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(pass_all=False, native_lifecycle_executed=False,
                  source_saved=False, new_entrance_authored=False,
                  production_changed=False)

    def save():
        (output / 'entry-binding.json').write_text(
            json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')

    try:
        ready=read(readiness)
        if any(sha(ROOT/name)!=value for name,value in ready['helper_sha256'].items()) or any(sha(ROOT/name)!=value for name,value in ready['actual_input_RAW_sha256'].items()):
            raise ValueError('Exact current entrance inventory helper/input closure required')
        capture_expected=ROOT/'artifacts/drmundo/builds/20261128-203135-063461'
        qualifier=capture/'menus-qualification.json'
        if capture!=capture_expected.resolve() or sha(qualifier)!='29832745d0cc7b73a39b117032f0b3623f6f97f6a4e183d801e692c1809f5048':
            raise ValueError('Exact actual142 menu qualification and capture required')
        historical=ROOT/'artifacts/drmundo/presentation-next-20261127/fresh142-freeze-v5/fresh142-readiness-v5.json'
        seal_path=ROOT/'artifacts/drmundo/presentation-next-20261127/fresh142-receipt-review-adapter-v2/public-success-seal.json'
        if sha(historical)!='2ee55e7fc2c6591d7980a74ac9bad4c10dd9c65fcd9155a27ab5afa51bccfbf1' or sha(seal_path)!='3a347f131a3d2a2c2d89325e9f861bbbc65518bd16b0f9ca664a66be52fd9251':
            raise ValueError('Actual265 physical freeze and public parent0 seal required')
        frozen=read(historical);seal=read(seal_path);parent=Path(seal['public_result'])
        if sha(parent)!=seal['public_result_sha256'] or read(parent)['exit_code']!=0 or not seal['actual_process_exit_observed'] or seal['actual_OS_exit_code']!=0:
            raise ValueError('Actual immutable public wrapper exit0 required')
        before=inventory(capture/'source-inputs');canonical=inventory(ROOT/'extra_characters/DrMundo')
        if len(before)!=265 or before!=frozen['complete_current_physical265_RAW'] or canonical!=before or len(frozen['existing_unowned_support4_RAW'])!=4:
            raise ValueError('All265 actual current/captured physical inputs including four support files required')
        build = read(capture / 'build.json')
        qualification = read(qualifier)
        source = capture / 'source-inputs'
        raw = qualification['raw_captured_input_hashes']
        if not qualification['all_gates_passed'] or qualification['unique_checks'] != 142 or len(raw) != 261 or (qualification['source_actions'],qualification['native_clips'])!=(59,58):
            raise ValueError('Explicit actual qualified142/261-owned plus265-physical capture required')
        if any(sha(source / name) != value for name, value in raw.items()):
            raise ValueError('Captured261-owned inputs differ')
        rom_path, symbols_path = capture / 'DrMundo-bonesaw-dosage.z64', capture / 'symbols.log'
        if sha(rom_path) != qualification['rom_sha256'] or sha(symbols_path) != qualification['symbols_sha256']:
            raise ValueError('Actual own qualified ROM and symbols must match')
        if build['rom_sha256'] != qualification['rom_sha256']:
            raise ValueError('Own capture metadata identity differs')
        rom, labels = NativeRom(rom_path), symbols(symbols_path)
        table = SSBtbl.fromROM(N64(rom.data))
        struct = labels['Character.DRMUNDO_character_struct']
        fighter_id = rom.fighter_id(struct)
        if fighter_id != int(build['fighter_id'], 16):
            raise ValueError('Use actual own captured fighter ID')
        profile = read(source / 'profile.json')
        model = MF.load(source / 'main.bin', source / 'character.bin',
                        main_int_head=profile['donor']['main']['table_head'],
                        main_ext_head=profile['donor']['main']['resource_head'],
                        char_int_head=profile['donor']['character']['table_head'])
        files = {int(value, 16): name for name, value in re.findall(
            r'constant\s+DRMUNDO_ANIM_(\w+)\((0x[\dA-Fa-f]+)\)',
            (capture / 'File.asm').read_text(encoding='utf-8-sig'))}
        param_array = rom.word(struct + 0x64)
        action_array = labels['Character.DRMUNDO_action_array']
        motion_file = rom.word(struct + 4)
        motion = bytes(table[motion_file].extract('data'))
        result.update(schema='drmundo-own-qualified265-entry-binding-v2',
                      capture=str(capture), rom_sha256=sha(rom_path),
                      symbols_sha256=sha(symbols_path),
                      qualification_sha256=sha(qualifier), physical265_RAW=before, owned261_RAW=raw, public_success_seal_sha256=sha(seal_path), current_source_Actions=59, current_owned_clips=58,
                      fighter_id=fighter_id, helper_sha256=sha(__file__),
                      entry_action_pair=[rom.word(labels['Character.entry_action.table'] + fighter_id * 8 + off)
                                         for off in (0, 4)],
                      actual_entry_script=rom.word(labels['Character.entry_script.table'] + fighter_id * 4),
                      original_rows=[], full_event_decode_or_native_playback_claimed=False)
        for action in range(0xE0, 0xE4):
            record = [rom.word(action_array + (action - 0xDC) * 20 + off)
                      for off in range(0, 20, 4)]
            index = record[0] >> 22
            params = [rom.word(param_array + index * 12 + off) for off in (0, 4, 8)]
            file_id, command, flags = params
            entry = table[file_id]
            binary = bytes(entry.extract('data'))
            name = files[file_id]
            if binary != (source / 'animations' / (name + '.bin')).read_bytes():
                raise ValueError('Actual File payload differs from captured own source')
            decoded = FT.load(model, binary, entry.tbl, flags)
            if decoded['note'] is not None or decoded['frames'] <= 1:
                raise ValueError('Actual entry header is unsupported or empty')
            target = output / ('ENTRY_' + format(action, 'X') + '.bin')
            target.write_bytes(binary)
            result['original_rows'].append(dict(
                action=action, index=index, actual_action_words=record,
                callbacks=record[1:], actual_callback_labels=[dict(address=value, labels=sorted(name for name,address in labels.items() if address==value)) for value in record[1:]], actual_parameters=params,
                actual_File_id=file_id, own_source_slot=name,
                source_resource_sha256=sha(target), bytes=len(binary),
                table_head=entry.tbl, resource_head=entry.res,
                actual_resource_frames=decoded['frames'], duration_ticks=decoded['frames'] - 1,
                loop=decoded['loop'], native_joint_order=FT.joint_order(model, flags),
                entries=decoded['entries'],
                bounded_command_lookahead_hex=None if command >= len(motion)
                else motion[command:command + 32].hex()))
            save()
        descriptor = labels['DrMundoFalcon.entry_anim_struct']
        words = [rom.word(descriptor + off) for off in range(0, 40, 4)]
        file_7, slot_pointer = rom.word(struct + 0x18), rom.word(struct + 0x40)
        if words[:2] != [0x060A0000, slot_pointer]:
            raise ValueError('Actual own descriptor does not select its actual slot7 pointer')
        effect = table[file_7]
        result.update(
            actual_own_effect_descriptor=descriptor,
            actual_own_effect_descriptor_words=words,
            actual_slot7_FileID=file_7, actual_slot7_pointer_address=slot_pointer,
            actual_effect_File_payload_sha256=hashlib.sha256(bytes(effect.extract('data'))).hexdigest(),
            own_effect_selector=labels['CaptainShared.get_entry_anim_struct_.drmundo_select_entry'],
            own_effect_file_selector=labels['CaptainShared.get_entry_file_ptr_.drmundo_select_entry_file'])
        if any(sha(source / name) != value for name, value in raw.items()):
            raise ValueError('Read-only inventory changed captured261-owned input')
        if inventory(capture/'source-inputs')!=before or inventory(ROOT/'extra_characters/DrMundo')!=before:
            raise ValueError('Read-only inventory changed any of265 captured/canonical inputs')
        if any(sha(ROOT/name)!=value for name,value in ready['helper_sha256'].items()) or any(sha(ROOT/name)!=value for name,value in ready['actual_input_RAW_sha256'].items()):
            raise ValueError('Read-only inventory closure changed')
        result.update(pass_all=True, captured265_RAW_unchanged=True, owned261_RAW_unchanged=True,
                      current59_Actions58_clips_and_classic_body_unchanged=True,
                      menu9_A_not_gameplay_E0_E3=True,
                      boundaries=['Static own File/parameter/callback/header inventory only',
                                  'Source body fit, hidden-root physics, effect visibility, event timing, camera and gameplay remain unqualified',
                                  'No timing, pose, resource ID or effect accepted from another fighter'])
        save()
        print(json.dumps(dict(pass_all=True, actual_rows=4,
                              durations=[r['duration_ticks'] for r in result['original_rows']],
                              output=str(output))))
    except BaseException:
        result['error'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--readiness',type=Path,required=True)
    args = parser.parse_args()
    probe(args.capture, args.output_dir,args.readiness)
