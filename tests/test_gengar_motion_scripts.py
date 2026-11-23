"""Compare Gengar presentation scripts to native controls and entry behavior."""
import os
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gengar_flight import Mips, ROOT, PACKAGE, GOBJ, FIGHTER, RETURN


DONOR = ROOT / "smashremix/src/Mewtwo/moveset"


def timeline(data, start=0):
    """Read native four-byte commands and the sixteen-byte effect command."""
    frame, events, cursor = 0, [], start
    while cursor + 4 <= len(data):
        word = struct.unpack_from(">I", data, cursor)[0]
        opcode, value = word >> 24, word & 0xFFFFFF
        cursor += 16 if opcode == 0x98 else 4
        if opcode == 0:
            return events
        if opcode == 4:
            frame += value
        elif opcode == 8:
            frame = value
        else:
            events.append((frame, opcode, value))
    raise AssertionError("moveset did not terminate within resource")


class GengarMotionScriptsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (ROOT / "smashremix/roms/original.z64").read_bytes()
        with tempfile.TemporaryDirectory(prefix="gengar-motion-") as directory:
            directory = Path(directory)
            motion = Path(os.path.relpath(PACKAGE / "GengarMotion.asm", directory)).as_posix()
            fixture = directory / "fixture.asm"
            fixture.write_text(f'''arch n64.cpu
endian msb
origin 0
base 0x80400000
dw Gengar.Motion.TURN_RUN, Gengar.Motion.GROUND_JUMP
scope Gengar {{
 include "{motion}"
}}
''')
            output = directory / "fixture.bin"
            result = subprocess.run([str(ROOT / "smashremix/assembler/bass.exe"), "-o", str(output), str(fixture)], capture_output=True, text=True, timeout=15)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.binary = output.read_bytes()
            cls.turn, cls.jump = (word[0] - 0x80400000 for word in struct.iter_unpack(">I", cls.binary[:8]))

    def test_turn_run_preserves_native_gameplay_flags_and_timing_without_dust(self):
        native = timeline((DONOR / "RUN_TURN.bin").read_bytes())
        updated = timeline(self.binary, self.turn)
        self.assertEqual(updated, [event for event in native if event[1] in (0x58, 0x5C)])
        self.assertEqual(updated, [(12, 0x58, 1), (12, 0x5C, 1)])
        self.assertTrue(any(event[1] == 0x98 for event in native))
        self.assertFalse(any(event[1] == 0x98 for event in updated))

    def test_ground_jump_keeps_generic_jump_sound_and_removes_ground_dust(self):
        native = timeline((DONOR / "JUMP_1.bin").read_bytes())
        updated = timeline(self.binary, self.jump)
        self.assertEqual(updated, [event for event in native if event[1] == 0x38])
        self.assertEqual(updated, [(0, 0x38, 0x5F)])
        self.assertTrue(any(event[1] == 0x98 for event in native))
        self.assertFalse(any(event[1] in (0x44, 0x98) for event in updated))

    def test_bindings_have_no_donor_run_victory_or_entry_presentation_scripts(self):
        source = (PACKAGE / "main.asm").read_text()
        self.assertRegex(source, r"Action\.Run,\s+File\.GENGAR_ANIM_RUN,\s+0x80000000,")
        self.assertRegex(source, r"Action\.TurnRun,\s+File\.GENGAR_ANIM_TURN_RUN,\s+Motion\.TURN_RUN,")
        for action in ("JumpF", "JumpB"):
            self.assertRegex(source, rf"Action\.{action},\s+File\.GENGAR_ANIM_HOVER_JUMP,\s+Motion\.GROUND_JUMP,")
        for menu in (1, 2, 3, 4):
            self.assertRegex(source, rf"edit_menu_action_parameters\(GENGAR,\s+0x{menu},\s+File\.GENGAR_ANIM_VICTORY_\d,\s+0x80000000,")
        for action, stem in (("DC", "ENTRY_R"), ("DD", "ENTRY_L")):
            self.assertRegex(source, rf"edit_action_parameters\(GENGAR,\s+0x{action},\s+File\.GENGAR_ANIM_{stem},\s+0x80000000,\s+0x00000001\)")
            self.assertRegex(source, rf"edit_action\(GENGAR,\s+0x{action},\s+-1,\s+0x8013D994,\s+0x00000000,\s+0x00000000,\s+0x00000000\)")

    def test_owned_rom_entry_tail_installs_protection_and_fixed_120_frame_wait(self):
        # Decode actual JALs and stores at the unchanged native entry tail.
        words = struct.unpack_from(">17I", self.native, 0x8013DD68 - 0x800855C0)
        jal = lambda word: 0x80000000 | ((word & 0x3FFFFFF) << 2)
        self.assertEqual(jal(words[0]), 0x800DEEC8)    # set fighter aerial
        self.assertEqual(jal(words[6]), 0x800E6F24)   # install appear status
        self.assertEqual(jal(words[8]), 0x8013DBAC)   # protection/camera init
        self.assertEqual(words[11], 0x24180078)      # li t8,120
        self.assertEqual(words[13], 0xAE180B18)      # entry_wait = 120
        source = (PACKAGE / "main.asm").read_text()
        self.assertRegex(source, r"entry_script, Character.id.GENGAR, 0x4\)\s+dw 0x8013DD68")

    def test_native_entry_is_protected_for_120_updates_then_restores_spawn_state(self):
        m = Mips(self.native, b"")
        # Execute the owned-ROM init function: ghost/camera bits and hidden
        # shadow/player tag are native behavior, independent of ENTRY events.
        m.run(0x8013DBAC)
        self.assertEqual(m.get(FIGHTER + 0x191, 1) & 0x4F, 0x43)
        self.assertEqual(m.get(FIGHTER + 0x18E, 1) & 0x90, 0x90)
        m.put(FIGHTER + 0xB18, 120)
        m.put(FIGHTER + 0xB1C, -1)
        m.put(FIGHTER + 0xB20, 123)
        topn = 0x806F0000
        m.put(GOBJ + 0x74, topn)
        for offset, value in ((0x854, 0x43C80000), (0x858, 0x442F0000), (0x85C, 0)):
            m.put(FIGHTER + offset, value)
        for tick in range(1, 120):
            m.regs[4], m.regs[31] = GOBJ, RETURN
            m.run(0x8013D994)
            self.assertEqual(m.get(FIGHTER + 0xB18), 120 - tick)
            self.assertEqual(m.get(FIGHTER + 0x191, 1) & 0x40, 0x40)
        m.regs[4], m.regs[31] = GOBJ, RETURN
        m.run(0x8013D994, stop=0x8013E1C8)  # native WaitSetStatus handoff
        self.assertEqual(m.get(FIGHTER + 0xB18), 0)
        self.assertEqual(m.get(FIGHTER + 0x44), 0xFFFFFFFF)
        self.assertEqual(m.get(FIGHTER + 0xEC), 123)
        self.assertEqual([m.get(topn + offset) for offset in (0x1C, 0x20, 0x24)],
                         [0x43C80000, 0x442F0000, 0])


if __name__ == "__main__":
    unittest.main()
