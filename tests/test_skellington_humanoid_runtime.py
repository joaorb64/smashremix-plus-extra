"""Execute compiled Falcon selector paths, without an emulator dependency.

Run this explicitly after assembly:
  python tests/test_skellington_humanoid_runtime.py --rom ROM --symbols logfile.log
      [--baseline-rom previous-immutable-Humanoid.z64 --baseline-symbols symbols.log]

This verifies instruction selection and resource ownership, not live gameplay.
The deliberately bounded evaluator implements only instructions used by these
five selectors, including branch delay slots. Effect construction and the
unrelated announcer call are boundaries, never simulated game systems.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = None
STRUCT_TABLE = 0x92610  # Native ROM table of FTData pointers; extended in place.
HOOKS = {
    "kick": (0x7D6E4, 0x80101EE4, None),
    "punch": (0x7D790, 0x80101F90, None),
    "entry": (0x7EDA0, 0x801035A0, None),
    "entry_file": (0x7EDBC, 0x801035BC, 0x801035C4),
    "punch_bone": (0x7D7C8, 0x80101FC8, 0x80101FE4),
}
CONSTRUCTORS = {0x800FDB1C, 0x800FDAFC}
PLAYER, STACK = 0x81000000, 0x82000100
FALCON_HAND, MEWTWO_HAND, KIRBY_HAND = 0x91000010, 0x91000012, 0x9100001E


class Rom:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if self.data[:4] != bytes.fromhex("80371240"):
            raise ValueError("Expected a big-endian .z64 ROM")

    @staticmethod
    def offset(address):
        if 0x80400000 <= address < 0x80800000:
            return 0x2C00000 + address - 0x80400000
        if 0x80084800 <= address < 0x80400000:
            return address - 0x80084800
        raise ValueError(f"Unmapped test ROM address {address:#x}")

    def word(self, address):
        return struct.unpack_from(">I", self.data, self.offset(address))[0]

    def block(self, address, length):
        offset = self.offset(address)
        return self.data[offset:offset + length]

    def fighter_id(self, struct_address):
        # Entries are established ABI pointers, not source-level ID constants.
        matches = [i for i in range(256)
                   if struct.unpack_from(">I", self.data, STRUCT_TABLE + i * 4)[0] == struct_address]
        if len(matches) != 1:
            raise ValueError("Character struct is not unique in the compiled fighter table")
        return matches[0]


def symbols(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2:
            result[parts[1]] = int(parts[0], 16)
    return result


def selection_identity(rom, labels, value):
    """Compare resource identity even when unrelated additions move addresses."""
    for name, address in labels.items():
        if name.startswith("CaptainShared.") and "anim_struct" in name and value == address:
            return ("descriptor", name)
        if name.startswith("Character.") and name.endswith("_character_struct"):
            for offset in (0x40, 0x44):
                if value == rom.word(address + offset):
                    return ("file_slot", name, offset)
    return value  # Native ROM globals and injected bone sentinels are fixed.


def select(rom, hook, fighter_id, announcer, copy_id=7):
    """Run the real selector bytes up to the constructor or native continuation."""
    _, pc, continuation = HOOKS[hook]
    registers = [0] + [0xA0000000 + i for i in range(1, 32)]
    registers[1], registers[3], registers[4], registers[5] = 7, PLAYER, PLAYER, fighter_id
    registers[16], registers[29] = PLAYER, STACK
    initial = list(registers)
    memory = {PLAYER + 8: fighter_id, PLAYER + 0xADC: copy_id,
              PLAYER + 0x928: FALCON_HAND, PLAYER + 0x930: MEWTWO_HAND,
              PLAYER + 0x960: KIRBY_HAND, STACK + 0x18: PLAYER + 0x1000}
    reads = []

    def fields(instruction):
        return instruction >> 26, instruction >> 21 & 31, instruction >> 16 & 31, instruction & 0xFFFF

    def signed(value):
        return value if value < 0x8000 else value - 0x10000

    def ordinary(address):
        word = rom.word(address)
        opcode, source, target, immediate = fields(word)
        if word == 0:
            return
        if opcode == 15:  # lui
            registers[target] = immediate << 16
        elif opcode == 13:  # ori / lli
            registers[target] = registers[source] | immediate
        elif opcode == 9:  # addiu / li low half
            registers[target] = (registers[source] + signed(immediate)) & 0xFFFFFFFF
        elif opcode in (35, 43):  # lw / sw
            effective = (registers[source] + signed(immediate)) & 0xFFFFFFFF
            if effective % 4:
                raise AssertionError("Unaligned selector memory access")
            if opcode == 35:
                reads.append(effective)
                registers[target] = memory[effective] if effective in memory else rom.word(effective)
            else:
                if not STACK - 0x100 <= effective < STACK:
                    raise AssertionError("Selector wrote outside its stack frame")
                memory[effective] = registers[target]
        elif opcode == 0 and word & 63 in (33, 37):  # addu / or
            destination = word >> 11 & 31
            registers[destination] = ((registers[source] + registers[target]) & 0xFFFFFFFF
                                      if word & 63 == 33 else registers[source] | registers[target])
        else:
            raise AssertionError(f"Unsupported selector instruction {word:#010x} at {address:#x}")
        registers[0] = 0

    for _ in range(256):
        if continuation is not None and pc == continuation:
            output = registers[18] if hook == "entry_file" else registers[3]
            return output, reads, registers, initial, pc
        instruction = rom.word(pc)
        opcode, source, target, immediate = fields(instruction)
        if opcode in (2, 3):
            destination = (pc + 4) & 0xF0000000 | (instruction & 0x3FFFFFF) << 2
            if opcode == 3:
                registers[31] = pc + 8
            ordinary(pc + 4)
            if opcode == 3 and destination in CONSTRUCTORS:
                return registers[4], reads, registers, initial, destination
            if opcode == 3 and destination == announcer:
                # Sound-only call sits before the native resource fallback.
                pc += 8
            elif opcode == 3:
                raise AssertionError(f"Unexpected selector call {destination:#x}")
            else:
                pc = destination
        elif opcode in (4, 5, 20, 21):  # beq/bne and their likely forms
            equal = registers[source] == registers[target]
            taken = equal if opcode in (4, 20) else not equal
            if taken or opcode in (4, 5):
                ordinary(pc + 4)
            pc = pc + 4 + signed(immediate) * 4 if taken else pc + 8
        else:
            ordinary(pc)
            pc += 4
    raise AssertionError("Selector exceeded its bounded instruction budget")


@unittest.skipUnless(CONFIG, "Run explicitly with a freshly assembled ROM and matching bass symbols")
class CompiledRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = Rom(CONFIG.rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels["Character.SKELLINGTON_character_struct"]
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.announcer = cls.labels["PokemonAnnouncer.firepunch_announcement_"]
        cls.slot7 = cls.rom.word(cls.own_struct + 0x40)
        cls.slot8 = cls.rom.word(cls.own_struct + 0x44)

    def run_selector(self, hook, fighter_id=None, copy_id=7):
        return select(self.rom, hook, self.own_id if fighter_id is None else fighter_id,
                      self.announcer, copy_id)

    def test_actual_engine_hooks_reach_humanoid_hand_and_own_resources(self):
        for name in ("kick", "punch", "entry"):
            output, _, registers, initial, boundary = self.run_selector(name)
            self.assertEqual(output, self.labels[f"SkellingtonFalcon.{name}_anim_struct"])
            self.assertEqual(boundary, 0x800FDAFC if name == "entry" else 0x800FDB1C)
            for reg in (8, 9, 29):
                self.assertEqual(registers[reg], initial[reg], f"{name} did not restore register {reg}")
        output, _, registers, initial, _ = self.run_selector("entry_file")
        self.assertEqual(output, self.slot7)
        for reg in (8, 9, 29):
            self.assertEqual(registers[reg], initial[reg])
        output, reads, _, _, _ = self.run_selector("punch_bone")
        profile = json.loads((ROOT / "extra_characters/Skellington/profile.json").read_text())
        hand = next(joint for joint in profile["joints"] if joint["name"] == "hand.R")
        self.assertEqual(hand["engine_id"], 16)
        self.assertTrue(hand["setup"], "The selected hand must exist in the spawned skeleton")
        # FTStruct.joints begins at 0x8E8; distinguish gameplay joint identity
        # from descriptor index (which excludes the four common engine nodes).
        self.assertEqual(0x8E8 + 4 * hand["engine_id"], 0x928)
        self.assertEqual(output, FALCON_HAND)
        self.assertIn(PLAYER + 0x928, reads)
        self.assertNotIn(PLAYER + 0x960, reads)

    def test_own_resource_slots_and_native_descriptor_layout_are_matched(self):
        native_struct = struct.unpack_from(">I", self.rom.data, STRUCT_TABLE + 7 * 4)[0]
        own_file_table = self.labels["Character.SKELLINGTON_file_table"]
        self.assertNotEqual(self.slot7, self.slot8)
        for slot in (self.slot7, self.slot8):
            self.assertTrue(own_file_table <= slot < own_file_table + 32)
        self.assertNotEqual(self.slot7, self.rom.word(native_struct + 0x40))
        self.assertNotEqual(self.slot8, self.rom.word(native_struct + 0x44))
        self.assertEqual(self.rom.word(self.own_struct + 0x18), self.rom.word(native_struct + 0x18))
        self.assertEqual(self.rom.word(self.own_struct + 0x1C), self.rom.word(native_struct + 0x1C))
        for name, native_address, slot in (("kick", 0x8012E2C4, self.slot7),
                                           ("punch", 0x8012E2EC, self.slot8),
                                           ("entry", 0x8012E6A4, self.slot7)):
            expected = bytearray(self.rom.block(native_address, 40))
            struct.pack_into(">I", expected, 4, slot)
            self.assertEqual(self.rom.block(self.labels[f"SkellingtonFalcon.{name}_anim_struct"], 40), expected)

    def test_native_and_copy_bone_paths_remain_distinct(self):
        self.assertEqual(self.run_selector("punch_bone", 7)[0], FALCON_HAND)
        self.assertEqual(self.run_selector("punch_bone", 0x15)[0], FALCON_HAND)
        self.assertEqual(self.run_selector("punch_bone", 8, self.own_id)[0], KIRBY_HAND)
        mewtwo = self.rom.fighter_id(self.labels["Character.MTWO_character_struct"])
        self.assertEqual(self.run_selector("punch_bone", mewtwo)[0], MEWTWO_HAND)

    def test_tag_team_preloads_keep_native_effect_files_resident(self):
        head = self.rom.word(self.labels["TagTeam.preload_map"] + self.own_id * 4)
        self.assertNotEqual(head, 0)
        self.assertEqual(head, self.labels[f"TagTeam.preload_{self.own_id}"])
        # The framework prepends the donor's primary moveset to explicit
        # effect preloads. Verify the complete list, including its terminator.
        expected=[self.rom.word(self.own_struct+0x04),self.rom.word(self.own_struct+0x1C),self.rom.word(self.own_struct+0x18)]
        file6=self.rom.word(self.own_struct+0x14)
        if file6:expected.append(file6) # selected separate hill resource
        expected.append(0)
        files=struct.unpack('>'+str(len(expected))+'H',self.rom.block(head,len(expected)*2))
        self.assertEqual(files,tuple(expected))

    def test_other_fighter_selections_match_previous_immutable_rom(self):
        if CONFIG.baseline_rom is None:
            self.skipTest("No prior immutable ROM supplied for comparative regression")
        baseline = Rom(CONFIG.baseline_rom)
        previous_labels = symbols(CONFIG.baseline_symbols)
        previous_announcer = previous_labels["PokemonAnnouncer.firepunch_announcement_"]
        fighters = [(str(i), i, i) for i in range(27)]
        for label, address in self.labels.items():
            if (label.startswith("Character.") and label.endswith("_character_struct")
                    and label != "Character.SKELLINGTON_character_struct"):
                fighters.append((label, self.rom.fighter_id(address),
                                 baseline.fighter_id(previous_labels[label])))
        for fighter, fighter_id, previous_id in fighters:
            for name in HOOKS:
                with self.subTest(fighter=fighter, selector=name):
                    expected = select(baseline, name, previous_id, previous_announcer)[0]
                    actual = self.run_selector(name, fighter_id)[0]
                    self.assertEqual(selection_identity(self.rom, self.labels, actual),
                                     selection_identity(baseline, previous_labels, expected))
        # Kirby copy routing must retain the prior native and clone choices.
        for label in ("GND", "JFALCON", "WOLF", "MTWO", "DRAGONKING"):
            copied = self.rom.fighter_id(self.labels[f"Character.{label}_character_struct"])
            previous_copy = baseline.fighter_id(previous_labels[f"Character.{label}_character_struct"])
            actual = self.run_selector("punch", 8, copied)[0]
            expected = select(baseline, "punch", 8, previous_announcer, previous_copy)[0]
            self.assertEqual(selection_identity(self.rom, self.labels, actual),
                             selection_identity(baseline, previous_labels, expected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--baseline-rom", type=Path)
    parser.add_argument("--baseline-symbols", type=Path)
    CONFIG = parser.parse_args()
    if bool(CONFIG.baseline_rom) != bool(CONFIG.baseline_symbols):
        parser.error("Baseline comparison requires both --baseline-rom and --baseline-symbols")
    # Discovery deliberately skips this artifact-dependent suite. An explicit
    # invocation must fail if artifacts are stale, missing, or unsupported.
    CompiledRuntimeTests.__unittest_skip__ = False
    print(f"Compiled-ROM selector checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
