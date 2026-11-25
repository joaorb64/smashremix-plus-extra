"""Execute the assembled Gengar Lick callbacks with owned native kinetics.

Status installation, animation playback, X clamping and collision dispatch are
small observable stubs. The real native ground/air kinetic helpers execute.
This establishes callback ABI and state continuity, not live combat behavior.
"""
import os
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gengar_flight import (
    Mips, ROOT, PACKAGE, GOBJ, FIGHTER, STACK, RETURN,
)


CODE, TRACE, TOPN = 0x80400000, 0x80680000, 0x806F0000


def float_word(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


class LickMips(Mips):
    def byte(self, address):
        # General fighter engine code and the 8013 status overlay have distinct
        # ROM load deltas. The flight runner previously only needed the latter.
        if address not in self.mem and 0x800D0000 <= address < 0x80100000:
            return self.native[address - 0x80084800]
        return super().byte(address)


class GengarLickRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (ROOT / "smashremix/roms/original.z64").read_bytes()
        with tempfile.TemporaryDirectory(prefix="gengar-lick-") as directory:
            directory = Path(directory)
            registers = Path(os.path.relpath(ROOT / "smashremix/assembler/N64.inc", directory)).as_posix()
            lick = Path(os.path.relpath(PACKAGE / "GengarLick.asm", directory)).as_posix()
            fixture = directory / "fixture.asm"
            fixture.write_text(f'''arch n64.cpu
endian msb
include "{registers}"
origin 0xC0000
base {CODE}
dw Gengar.Lick.ground_initial_, Gengar.Lick.air_initial_
dw Gengar.Lick.ground_collision_, Gengar.Lick.air_collision_
dw Gengar.Lick.ground_transition_, Gengar.Lick.air_transition_
dw Gengar.Lick.MOVESET, TestStubs.play_, TestStubs.clamp_
dw TestStubs.ground_collision_, TestStubs.air_collision_
scope Gengar {{
 include "{lick}"
}}
scope TestStubs {{
 scope play_: {{
  li t0, {TRACE}
  lw t1, 0(t0)
  addiu t1, t1, 1
  sw t1, 0(t0)
  sw a0, 4(t0)
  lw t2, 0x84(a0)
  lw t2, 0x24(t2)
  sw t2, 8(t0)
  jr ra
  nop
 }}
 scope clamp_: {{
  li t0, {TRACE + 0x10}
  lw t1, 0(t0)
  addiu t1, t1, 1
  sw t1, 0(t0)
  sw a0, 4(t0)
  jr ra
  nop
 }}
 scope ground_collision_: {{
  li t0, {TRACE + 0x20}
  sw a0, 0(t0)
  sw a1, 4(t0)
  jr ra
  nop
 }}
 scope air_collision_: {{
  li t0, {TRACE + 0x30}
  sw a0, 0(t0)
  sw a1, 4(t0)
  jr ra
  nop
 }}
}}
''')
            output = directory / "fixture.bin"
            result = subprocess.run([str(ROOT / "smashremix/assembler/bass.exe"), "-o", str(output), str(fixture)], capture_output=True, text=True, timeout=15)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.patch = output.read_bytes()
            names = ("ground_initial", "air_initial", "ground_collision", "air_collision",
                     "ground_transition", "air_transition", "moveset", "play_stub", "clamp_stub",
                     "ground_collision_stub", "air_collision_stub")
            cls.entries = dict(zip(names, struct.unpack_from(">11I", cls.patch, 0xC0000)))

    def machine(self):
        m = LickMips(self.native, self.patch)
        for target, stub in ((0x800E0830, "play_stub"), (0x800D8EB8, "clamp_stub"),
                             (0x800DDE84, "ground_collision_stub"), (0x800DE6E4, "air_collision_stub")):
            m.put(target, 0x08000000 | ((self.entries[stub] >> 2) & 0x3FFFFFF))
            m.put(target + 4, 0)
        m.put(FIGHTER + 4, GOBJ)
        m.put(FIGHTER + 0x8E8, TOPN)
        m.put(TOPN + 0x24, float_word(25))
        for index in tuple(range(16, 24)) + (28, 30):
            m.regs[index] = 0x12340000 + index
        return m

    def run_callback(self, m, name):
        m.regs[4], m.regs[31] = GOBJ, RETURN
        before = list(m.regs)
        m.run(self.entries[name])
        self.assertEqual(m.regs[29], STACK)
        self.assertEqual(m.regs[31], RETURN)
        for index in tuple(range(16, 24)) + (28, 30):
            self.assertEqual(m.regs[index], before[index])

    def test_ground_initial_installs_fresh_attack_and_runs_events_once(self):
        m = self.machine()
        m.put(FIGHTER + 0x48, float_word(7))
        m.put(FIGHTER + 0x4C, float_word(-3))
        m.put(FIGHTER + 0x148, 0, 1)
        self.run_callback(m, "ground_initial")
        self.assertEqual(m.calls, [(GOBJ, 0xE5, 0, 0x3F800000, 0)])
        self.assertEqual((m.get(TRACE), m.get(TRACE + 4), m.get(TRACE + 8)), (1, GOBJ, 0xE5))
        self.assertEqual(m.float_at(FIGHTER + 0x48), 7)
        self.assertEqual(m.float_at(FIGHTER + 0x4C), -3)
        self.assertEqual(m.get(FIGHTER + 0x148, 1), 0)

    def test_air_initial_keeps_signed_velocity_and_remaining_air_jumps(self):
        for vertical in (-21.5, 0, 44):
            with self.subTest(vertical=vertical):
                m = self.machine()
                m.put(FIGHTER + 0x48, float_word(-14))
                m.put(FIGHTER + 0x4C, float_word(vertical))
                m.put(FIGHTER + 0x14C, 1)
                m.put(FIGHTER + 0x148, 4, 1)
                self.run_callback(m, "air_initial")
                self.assertEqual(m.calls, [(GOBJ, 0xE6, 0, 0x3F800000, 0)])
                self.assertEqual((m.get(TRACE), m.get(TRACE + 4), m.get(TRACE + 8)), (1, GOBJ, 0xE6))
                self.assertEqual(m.float_at(FIGHTER + 0x48), -14)
                self.assertEqual(m.float_at(FIGHTER + 0x4C), vertical)
                self.assertEqual(m.get(FIGHTER + 0x14C), 1)
                self.assertEqual(m.get(FIGHTER + 0x148, 1), 4)

    def test_landing_preserves_fractional_frame_and_hit_records_flag(self):
        for frame in (4, 12, 19.5, 20, 35):
            with self.subTest(frame=frame):
                m = self.machine()
                m.put(GOBJ + 0x78, float_word(frame))
                m.put(FIGHTER + 0x44, -1)
                m.put(FIGHTER + 0x48, float_word(-7.5))
                m.put(FIGHTER + 0x4C, float_word(-12))
                m.put(FIGHTER + 0x14C, 1)
                m.put(FIGHTER + 0x148, 5, 1)
                self.run_callback(m, "ground_transition")
                self.assertEqual(m.calls, [(GOBJ, 0xE5, float_word(frame), 0x3F800000, 1)])
                self.assertEqual(m.get(GOBJ + 0x78), float_word(frame))
                self.assertEqual(m.get(FIGHTER + 0x14C), 0)
                self.assertEqual(m.get(FIGHTER + 0x148, 1), 0)
                self.assertEqual(m.float_at(FIGHTER + 0x60), 7.5)
                self.assertEqual(m.float_at(FIGHTER + 0x4C), -12)
                self.assertEqual(m.get(TRACE), 0)

    def test_floor_loss_preserves_frame_and_native_walk_off_kinetics(self):
        for frame in (4, 12, 19.5, 20, 35):
            with self.subTest(frame=frame):
                m = self.machine()
                m.put(GOBJ + 0x78, float_word(frame))
                m.put(FIGHTER + 0x48, float_word(7.5))
                m.put(FIGHTER + 0x4C, float_word(-3))
                m.put(FIGHTER + 0x50, float_word(25))
                m.put(FIGHTER + 0x14C, 0)
                m.put(FIGHTER + 0x148, 0, 1)
                self.run_callback(m, "air_transition")
                self.assertEqual(m.calls, [(GOBJ, 0xE6, float_word(frame), 0x3F800000, 1)])
                self.assertEqual(m.get(GOBJ + 0x78), float_word(frame))
                self.assertEqual(m.get(FIGHTER + 0x14C), 1)
                self.assertEqual(m.get(FIGHTER + 0x148, 1), 1)
                self.assertEqual(m.float_at(FIGHTER + 0x48), 7.5)
                self.assertEqual(m.float_at(FIGHTER + 0x4C), -3)
                self.assertEqual(m.get(FIGHTER + 0x50), 0)
                self.assertEqual(m.get(TOPN + 0x24), 0)
                self.assertEqual((m.get(TRACE + 0x10), m.get(TRACE + 0x14)), (1, FIGHTER))
                self.assertEqual(m.get(TRACE), 0)

    def test_collision_wrappers_forward_correct_actor_and_transition_callback(self):
        for name, trace, transition in (("ground_collision", TRACE + 0x20, "air_transition"),
                                        ("air_collision", TRACE + 0x30, "ground_transition")):
            with self.subTest(name=name):
                m = self.machine()
                self.run_callback(m, name)
                self.assertEqual(m.get(trace), GOBJ)
                self.assertEqual(m.get(trace + 4), self.entries[transition])
                self.assertEqual(m.calls, [])

    def test_ground_air_round_trip_never_restarts_animation_or_initial_events(self):
        m = self.machine()
        m.put(GOBJ + 0x78, float_word(16.75))
        self.run_callback(m, "ground_transition")
        self.run_callback(m, "air_transition")
        self.assertEqual([call[1:3] for call in m.calls], [(0xE5, float_word(16.75)), (0xE6, float_word(16.75))])
        self.assertEqual([call[4] for call in m.calls], [1, 1])
        self.assertEqual(m.get(TRACE), 0)

    def test_moveset_label_contains_exact_generated_lick_binary(self):
        binary = (PACKAGE / "moveset/LICK.bin").read_bytes()
        offset = self.entries["moveset"] - CODE + 0xC0000
        self.assertEqual(self.patch[offset:offset + len(binary)], binary)
        self.assertNotIn("PokemonAnnouncer", (PACKAGE / "GengarLick.asm").read_text())

    def test_main_uses_native_end_callbacks_and_ordinary_air_drift(self):
        source = (PACKAGE / "main.asm").read_text()
        for state, update, physics, callback in (("E5", "0x800D94C4", "0x800D8BB4", "ground_collision_"),
                                                  ("E6", "0x800D94E8", "0x800D90E0", "air_collision_")):
            rows = re.findall(rf"Character\.edit_action\(GENGAR,\s+0x{state},([^\n]*)\)", source)
            self.assertEqual(len(rows), 1, f"one action definition required for {state}")
            arguments = [value.strip() for value in rows[0].split(",")]
            self.assertEqual(arguments[1], update)
            self.assertEqual(arguments[2], "0")
            self.assertEqual(arguments[3], physics)
            self.assertEqual(arguments[4], "Lick." + callback)


if __name__ == "__main__":
    unittest.main()
