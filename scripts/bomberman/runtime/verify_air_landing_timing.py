"""Trace common aerial touchdown through the compiled Remix landing decision."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.bomberman.runtime.check_playtest_feedback_v1 import FeedbackRom
from tests.blitz_mips import Mips, float_word, word_float


def status_row(rom, fighter, status):
    index = rom.word(0x80128DD8 + status * 20) >> 22
    if index >= rom.word(fighter + 0x6C):
        raise ValueError(f'Motion index outside fighter table for status {status:#x}')
    address = rom.word(fighter + 0x64) + index * 12
    return tuple(rom.word(address + offset) for offset in (0, 4, 8))


def touchdown(rom, labels, status, *, landed, since_z):
    fighter = labels['Character.BOMBERMAN_character_struct']
    actor, fp, node = 0x81000000, 0x81001000, 0x81003000
    cpu = Mips(rom)
    cpu.map(actor, bytes(0x5000))
    for name in ('VsStats.z_cancel_miss_tracker', 'VsStats.z_cancel_success_tracker'):
        address = labels[name]
        cpu.map(address, rom.block(address, 16))
    for toggle in ('entry_z_cancel_opts', 'entry_improved_ai', 'entry_punish_on_failed_z_cancel',
                   'entry_flash_on_z_cancel'):
        address = labels['Toggles.' + toggle]
        cpu.map(address, rom.block(address, 8))
        cpu.write(address + 4, 0)
    cpu.write(actor + 0x84, fp)
    cpu.write(actor + 0x74, node)
    cpu.write(fp + 0x24, status)
    cpu.write(fp + 0x28, rom.word(0x80128DD8 + status * 20) >> 22)
    cpu.write(fp + 0x9C4, fighter)
    cpu.write(fp + 0x14C, 1)
    cpu.write(fp + 0x160, since_z)
    cpu.float_at(fp + 0x4C, -30.)
    # Each compiled aerial executes END_HITBOXES, flag1, then a positive wait.
    # A fresh actor has no live hitboxes. The parser supplies the actual flag.
    script = status_row(rom, fighter, status)[1]
    cpu.float_at(fp + 0x868, 1.)
    cpu.write(fp + 0x86C, script)
    cpu.write(fp + 0x78, node + 0x1C)
    cpu.float_at(node + 0x78, 1.)
    for name, length in (('hitbox_direction_.apply_direction_.hitbox_dir_table', 80),
                         ('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table', 48),
                         ('set_hitbox_hitlag_mul.player_table', 48), ('set_hitbox_di_mul.player_table', 48)):
        address = labels['Command.' + name]
        cpu.map(address, rom.block(address, length))
    cpu.run(0x800E02A8, a0=actor)
    flag = cpu.read(fp + 0x180)
    if flag != (rom.word(script + 4) & 0x03FFFFFF) or flag == 0:
        raise ValueError('Compiled aerial parser failed to set its landing speed flag')
    requests = []
    cpu.traps[0x800DE6B0] = lambda q: q.r.__setitem__(2, int(landed))
    cpu.traps[0x800E6F24] = lambda q: requests.append((q.r[5], word_float(q.r[7])))
    cpu.run(0x80150A08, a0=actor)
    if len(requests) != int(landed):
        raise ValueError('Unexpected status-request count at aerial touchdown')
    return dict(landing_flag=flag, request=requests[0] if landed else None)


def verify(rom_path, labels, aliases, package, *, old=False):
    sys.path.insert(0, str(ROOT / 'scripts/ssb64_model'))
    import figatree
    import model_files
    rom = FeedbackRom(rom_path)
    fighter = labels['Character.BOMBERMAN_character_struct']
    model = model_files.load(package / 'main.bin', package / 'character.bin', 0x420, 0, 8, {})
    checks = {}
    for status, label in [(0xD5, 'DAIR'), (0xD1, 'NAIR')]:
        if status_row(rom, fighter, status)[0] != aliases[label]:
            raise ValueError('Wrong initial aerial animation: ' + label)
        active = touchdown(rom, labels, status, landed=True, since_z=255)
        landing, speed = active['request']
        file_id = status_row(rom, fighter, landing)[0]
        slot = next(name for name, fid in aliases.items() if fid == file_id)
        packed = figatree.load(model, (package / 'animations' / (slot + '.bin')).read_bytes(), flags=1)
        if packed['note'] or packed['loop']:
            raise ValueError('Landing needs a finite, decodable motion')
        if old:
            if (landing, slot) != (0xDB, 'COMPAT_032') or speed != word_float(float_word(0.01)):
                raise ValueError('Historical empty-descriptor landing control differs: ' + label)
        elif (landing, speed, slot, packed['frames']) != (status + 5, 1.0, 'LAND', 13):
            raise ValueError('Active aerial must reach the 12-tick landing at native speed: ' + label)
        air = touchdown(rom, labels, status, landed=False, since_z=255)
        cancelled = touchdown(rom, labels, status, landed=True, since_z=1)
        if air['request'] is not None or cancelled['request'][0] not in (0x1F, 0x20):
            raise ValueError('Airborne or ordinary Z-cancel control differs')
        # Exercise the status's own end callback on either side of the animation-end
        # boundary. The reported duration comes from the actual packet and start rate.
        actor, fp, node = 0x81000000, 0x81001000, 0x81003000
        cpu = Mips(rom)
        cpu.map(actor, bytes(0x5000))
        cpu.write(actor + 0x84, fp)
        cpu.write(actor + 0x74, node)
        cpu.write(fp + 0x78, node + 0x1C)
        cpu.write(fp + 0x24, landing)
        cpu.float_at(node + 0x78, speed)
        toggle = labels['Toggles.entry_charged_smashes']
        cpu.map(toggle, rom.block(toggle, 8))
        cpu.write(toggle + 4, 0)
        exits = []
        cpu.traps[0x8013E1C8] = lambda q: exits.append(q.r[4])
        update = rom.word(0x80128DD8 + landing * 20 + 4)
        for remaining in (1, 0):
            cpu.float_at(actor + 0x78, float(remaining))
            cpu.run(update, a0=actor)
            if exits != ([] if remaining else [actor]):
                raise ValueError('Landing callback failed to return to Wait on animation completion')
        checks[label] = dict(action=status, flag1=active['landing_flag'], landing=landing, slot=slot,
                             rate=speed, motion_ticks=packed['frames'] - 1,
                             nominal_updates=round((packed['frames'] - 1) / speed, 2),
                             z_cancel_status=cancelled['request'][0], airborne_no_status_change=True,
                             Wait_requested_at_animation_end=True)
    return dict(cases=checks, boundaries=['ground collision query', 'status loader at 0x800E6F24',
                                         'animation clock for the landing-end callback'],
                timing='Decoded motion duration divided by the rate requested by the real landing routine')
