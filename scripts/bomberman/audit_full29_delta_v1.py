"""Compare every native File in R6 and the Bomberman full29 candidate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from tests.blitz_mips import symbols
from tests.test_css_preview_runtime import CssRom
from tests.css_native_files import compiled_file_table

CHANGED_MOTIONS = {'BRAKE', 'DASH', 'DASH_ATTACK', 'FALL', 'IDLE', 'JUMP', 'JUMP_AERIAL',
                   'JUMP_SQUAT', 'LAND', 'RUN', 'RUN_TURN', 'TURN'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh comparison required')
    old_rom_path = args.baseline/'EXTRA29-FINISHING-R6-SRAM96.z64'
    new_rom_path = args.candidate/'EXTRA29-BOMBERMAN-R8-SRAM96.z64'
    old_rom, new_rom = CssRom(old_rom_path), CssRom(new_rom_path)
    old_table, new_table = compiled_file_table(old_rom), compiled_file_table(new_rom)
    if len(old_table) != len(new_table) or len(new_table) != 8351:
        raise ValueError('Native File inventory changed')
    labels = symbols(args.candidate/'symbols.log')
    struct_at = labels['Character.BOMBERMAN_character_struct']
    main_id, bomb_id = new_rom.word(struct_at), new_rom.word(struct_at+0x14)
    content = json.loads((args.candidate/'compiled-current-content.json').read_bytes())
    bom = next(row for row in content['packages'] if row['package'] == 'Bomberman')
    motion_ids = {row['File_id'] for row in bom['animations']
                  if row['alias'].removeprefix('BOMBERMAN_ANIM_') in CHANGED_MOTIONS}
    sound_shift_names = ('CBMKNUCKLES', 'CLOUD', 'KAZUYA', 'KEN', 'MKNUCKLES', 'MRGAW',
        'MRGAWPLUS', 'MRGAWTHREED', 'METAKNIGHT', 'REBECCA', 'RYU', 'SKELLINGTON', 'SNAKE', 'TERRY')
    sound_shift_ids = {new_rom.word(labels['Character.'+name+'_character_struct'])
                       for name in sound_shift_names}
    expected = {main_id, bomb_id}|motion_ids|sound_shift_ids
    if len(expected) != 28:
        raise ValueError('Expected Bomberman14 plus14 sound-indexed Main Files')
    changed = {fid for fid in range(len(old_table)) if old_table[fid].extract('data') != new_table[fid].extract('data')}
    if changed != expected:
        raise ValueError(f'Unexpected native File delta: {sorted(changed^expected)}')
    for fid in sound_shift_ids:
        old_raw = bytes(old_table[fid].extract('data'))
        new_raw = bytes(new_table[fid].extract('data'))
        differences = [i for i, (a, b) in enumerate(zip(old_raw, new_raw)) if a != b]
        if (len(old_raw) != len(new_raw) or not differences or any(i%2 == 0 for i in differences) or
                any(struct.unpack_from('>H', new_raw, i-1)[0] != struct.unpack_from('>H', old_raw, i-1)[0]+1
                    for i in differences)):
            raise ValueError('Sound reindex changed non-audio Main bytes: '+str(fid))
    old_main = bytes(old_table[main_id].extract('data'))
    new_main = bytes(new_table[main_id].extract('data'))
    attr = new_rom.word(struct_at+0x60)
    allowed = (set(range(attr+0x28, attr+0x2C))|set(range(attr+0x30, attr+0x34))|
               set(range(attr+0xB8, attr+0xBC)))
    if (old_main[attr+0xB8:attr+0xBC] != bytes.fromhex('02B7060A') or
            new_main[attr+0xB8:attr+0xBC] != bytes.fromhex('02B7060B')):
        raise ValueError('Bomberman jump-sound reindex differs')
    if any(a != b for i, (a, b) in enumerate(zip(old_main, new_main)) if i not in allowed):
        raise ValueError('Bomberman Main changed beyond dash/run speed and jump sound')
    speeds = dict(old_dash=struct.unpack_from('>f', old_main, attr+0x28)[0],
        new_dash=struct.unpack_from('>f', new_main, attr+0x28)[0],
        old_run=struct.unpack_from('>f', old_main, attr+0x30)[0],
        new_run=struct.unpack_from('>f', new_main, attr+0x30)[0])
    if speeds != dict(old_dash=54., new_dash=50., old_run=44., new_run=40.):
        raise ValueError('Compiled movement speed comparison differs')
    report = dict(schema='bomberman-full29-R6-R8-native-File-delta-v1', passed=True,
        baseline_ROM_SHA256=sha(old_rom_path), candidate_ROM_SHA256=sha(new_rom_path),
        native_File_count=len(new_table), changed_File_count=len(changed),
        changed_File_ids=sorted(changed), unchanged_File_count=len(new_table)-len(changed),
        Main_File_id=main_id, bomb_File_id=bomb_id, changed_motion_File_ids=sorted(motion_ids),
        changed_motions=sorted(CHANGED_MOTIONS), speeds=speeds,
        Bomberman_changed_File_count=14,
        sound_reindexed_Main_File_ids=sorted(sound_shift_ids),
        sound_reindex_exactly_one_new_announcer_ID=True,
        non_audio_Main_bytes_unchanged=True,
        all_other_native_Files_RAW_exact=True, whole_native_code_or_GPU_accepted=False)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
