"""Execute the assembled flight function and owned-ROM input checks offline.

This small MIPS runner covers the instructions reached here, including delay
slots, and stubs only status installation, Hammer possession and model yaw.
It is CPU/function evidence; it cannot establish rendered gameplay or AI quality.
"""
import os
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "extra_characters/Gengar"
HOOK = 0x8013FD74
GOBJ, FIGHTER, ATTR = 0x80700000, 0x80701000, 0x80703000
STACK, RETURN = 0x807FF000, 0x80000000
GENGAR_ID = 0x70  # fixture ID only; scoped build resolves the actual ID


def signed(value, bits=32):
    return (value & ((1 << bits) - 1)) - ((value >> (bits - 1) & 1) << bits)


class Mips:
    def __init__(self, native, patch):
        self.native, self.patch = native, patch
        self.mem, self.regs, self.fpu = {}, [0] * 32, [0] * 32
        self.lo = 0
        self.calls = []
        self.hammer = False
        self.regs[4], self.regs[29], self.regs[31] = GOBJ, STACK, RETURN
        self.put(GOBJ + 0x84, FIGHTER)
        self.put(FIGHTER + 8, GENGAR_ID)
        self.put(FIGHTER + 0x9C8, ATTR)
        self.put(ATTR + 0x64, 6)
        self.put(ATTR + 0x44, struct.unpack(">I", struct.pack(">f", .4))[0])
        self.put(FIGHTER + 0x148, 1, 1)
        self.put(FIGHTER + 0x44, 1)

    def byte(self, address):
        if address in self.mem:
            return self.mem[address]
        if 0x80400000 <= address < 0x80400000 + len(self.patch) - 0xC0000:
            return self.patch[address - 0x80400000 + 0xC0000]
        if HOOK <= address < HOOK + 8:
            return self.patch[address - HOOK + 0xBA7B4]
        offset = address - 0x800855C0
        if 0x800855C0 <= address < 0x80400000 and offset < len(self.native):
            return self.native[offset]
        return 0

    def get(self, address, size=4):
        return int.from_bytes(bytes(self.byte(address + i) for i in range(size)), "big")

    def put(self, address, value, size=4):
        for i, byte in enumerate((value & ((1 << (size * 8)) - 1)).to_bytes(size, "big")):
            self.mem[address + i] = byte

    def float_at(self, address):
        return struct.unpack(">f", self.get(address).to_bytes(4, "big"))[0]

    def run(self, start=HOOK, stop=RETURN):
        pc, delay_target = start, None
        for _ in range(3000):
            if pc == stop:
                return
            if pc == 0x800F3794:  # ftHammerCheckHoldHammer
                self.regs[2] = int(self.hammer)
                pc = self.regs[31]
                continue
            if pc == 0x800E6F24:  # ftMainSetStatus: capture the real ABI
                self.calls.append(tuple(self.regs[4:8]) + (self.get(self.regs[29] + 0x10),))
                self.put(FIGHTER + 0x24, self.regs[5])
                # Deliberately clobber caller-saved temporaries to detect bad ABI.
                for index in (1, 2, 3, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25):
                    self.regs[index] = 0xDEADBEEF
                pc = self.regs[31]
                continue
            if pc == 0x8013FA90:  # visual-yaw call; preserve the real counter rule
                count = self.get(FIGHTER + 0xB20)
                if count:
                    self.put(FIGHTER + 0xB20, count - 1)
                pc = self.regs[31]
                continue

            w = self.get(pc)
            op, rs, rt, rd, shift, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
            imm, simm = w & 65535, signed(w & 65535, 16)
            next_pc, branch = pc + 4, None
            r = self.regs
            if op == 0:
                if fn == 0: r[rd] = r[rt] << shift
                elif fn == 8: branch = r[rs]
                elif fn == 0x10: r[rd] = 0
                elif fn == 0x12: r[rd] = self.lo
                elif fn == 0x18: self.lo = signed(r[rs]) * signed(r[rt]) & 0xFFFFFFFF
                elif fn in (0x20, 0x21): r[rd] = r[rs] + r[rt]
                elif fn in (0x22, 0x23): r[rd] = r[rs] - r[rt]
                elif fn == 0x24: r[rd] = r[rs] & r[rt]
                elif fn == 0x25: r[rd] = r[rs] | r[rt]
                elif fn == 0x2A: r[rd] = int(signed(r[rs]) < signed(r[rt]))
                elif fn == 0x2B: r[rd] = int(r[rs] < r[rt])
                else: raise AssertionError(f"unsupported R instruction {pc:08X}: {w:08X}")
            elif op in (2, 3):
                branch = ((pc + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
                if op == 3: r[31] = pc + 8
            elif op in (4, 5, 0x14, 0x15):
                taken = r[rs] == r[rt] if op in (4, 0x14) else r[rs] != r[rt]
                if taken: branch = pc + 4 + simm * 4
                elif op in (0x14, 0x15): next_pc += 4  # annul likely delay slot
            elif op == 9: r[rt] = r[rs] + simm
            elif op == 0xA: r[rt] = int(signed(r[rs]) < simm)
            elif op == 0xB: r[rt] = int(r[rs] < (simm & 0xFFFFFFFF))
            elif op == 0xC: r[rt] = r[rs] & imm
            elif op == 0xD: r[rt] = r[rs] | imm
            elif op == 0xF: r[rt] = imm << 16
            elif op in (0x20, 0x21, 0x23, 0x24, 0x25):
                size = {0x20: 1, 0x21: 2, 0x23: 4, 0x24: 1, 0x25: 2}[op]
                value = self.get((r[rs] + simm) & 0xFFFFFFFF, size)
                r[rt] = signed(value, size * 8) if op in (0x20, 0x21) else value
            elif op in (0x28, 0x29, 0x2B):
                self.put((r[rs] + simm) & 0xFFFFFFFF, r[rt], {0x28: 1, 0x29: 2, 0x2B: 4}[op])
            elif op in (0x31, 0x39):
                address = (r[rs] + simm) & 0xFFFFFFFF
                if op == 0x31: self.fpu[rt] = self.get(address)
                else: self.put(address, self.fpu[rt])
            elif op == 0x11:
                fs, fd = rd, shift
                if rs == 4: self.fpu[fs] = r[rt]  # mtc1
                elif rs == 20 and fn == 32:
                    self.fpu[fd] = struct.unpack(">I", struct.pack(">f", signed(self.fpu[fs])))[0]
                elif rs == 16 and fn == 2:
                    a = struct.unpack(">f", self.fpu[fs].to_bytes(4, "big"))[0]
                    b = struct.unpack(">f", self.fpu[rt].to_bytes(4, "big"))[0]
                    self.fpu[fd] = struct.unpack(">I", struct.pack(">f", a * b))[0]
                else: raise AssertionError(f"unsupported FP instruction {pc:08X}: {w:08X}")
            else:
                raise AssertionError(f"unsupported instruction {pc:08X}: {w:08X}")
            for i in range(32): r[i] &= 0xFFFFFFFF
            r[0] = 0
            pc = delay_target if delay_target is not None else next_pc
            delay_target = branch
        raise AssertionError("function failed to return within instruction budget")


class GengarFlightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = (ROOT / "smashremix/roms/original.z64").read_bytes()
        with tempfile.TemporaryDirectory(prefix="gengar-flight-") as directory:
            directory = Path(directory)
            fixture = directory / "fixture.asm"
            registers = Path(os.path.relpath(ROOT / "smashremix/assembler/N64.inc", directory)).as_posix()
            flight = Path(os.path.relpath(PACKAGE / "GengarFlight.asm", directory)).as_posix()
            fixture.write_text(f'''arch n64.cpu
endian msb
include "{registers}"
scope OS {{
 macro patch_start(origin, base) {{
  pushvar origin, base
  origin {{origin}}
  base {{base}}
 }}
 macro patch_end() {{
  pullvar base, origin
 }}
}}
scope Character {{
 scope id {{
  constant GENGAR({GENGAR_ID})
 }}
}}
origin 0xC0000
base 0x80400000
scope Gengar {{
 scope Action {{
  constant FlightLift1(0xF0)
  constant FlightLift2(0xF1)
  constant FlightLift3(0xF2)
  constant FlightLift4(0xF3)
  constant FlightLift5(0xF4)
 }}
 include "{flight}"
}}
''')
            output = directory / "fixture.bin"
            result = subprocess.run([str(ROOT / "smashremix/assembler/bass.exe"), "-o", str(output), str(fixture)], capture_output=True, text=True, timeout=15)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.patch = output.read_bytes()

    def machine(self):
        return Mips(self.native, self.patch)

    def test_hook_displaces_only_verified_original_prologue(self):
        self.assertEqual(self.native[0xBA7B4:0xBA7BC].hex(), "27bdffd0afbf0024")
        for kind in (0, 8, 10, 0x40, GENGAR_ID + 1):
            with self.subTest(kind=kind):
                m = self.machine()
                m.put(FIGHTER + 8, kind)
                m.regs[5], m.regs[16] = 2, 0xBADF00D
                before = list(m.regs)
                m.run(stop=HOOK + 8)
                self.assertEqual(m.regs[29], STACK - 0x30)
                self.assertEqual(m.get(STACK - 0x30 + 0x24), RETURN)
                for i in (4, 5, 16, 17, 18, 19, 20, 21, 22, 23, 28, 31):
                    self.assertEqual(m.regs[i], before[i])
                self.assertEqual(m.calls, [])

    def test_five_diminishing_lifts_then_exhaustion_execute_real_machine_code(self):
        m = self.machine()
        m.regs[16] = 0xC0FFEE
        for number, velocity in enumerate((64, 60, 52, 47, 40), 1):
            m.regs[4], m.regs[31] = GOBJ, RETURN
            m.put(FIGHTER + 0x1C2, 60, 1)
            m.run()
            self.assertEqual(m.get(FIGHTER + 0x148, 1), number + 1)
            self.assertEqual(m.float_at(FIGHTER + 0x4C), velocity)
            self.assertAlmostEqual(m.float_at(FIGHTER + 0x48), 24)
            self.assertEqual(m.calls[-1], (GOBJ, 0xEF + number, 0, 0x3F800000, 0x100))
            self.assertEqual(m.get(FIGHTER + 0x269, 1), 0xFE)
            self.assertEqual(m.get(FIGHTER + 0x192, 1) & 0x80, 0x80)
            self.assertEqual(m.regs[16], 0xC0FFEE)
            self.assertEqual(m.regs[29], STACK)
        m.regs[4], m.regs[31] = GOBJ, RETURN
        m.run()
        self.assertEqual(len(m.calls), 5)
        self.assertEqual(m.get(FIGHTER + 0x148, 1), 6)

    def test_backward_input_is_signed_and_turn_uses_native_yaw_counter(self):
        for facing, stick, expect_turn in ((1, -80, 11), (-1, 80, 11), (-1, -80, 0), (1, 0, 0)):
            with self.subTest(facing=facing, stick=stick):
                m = self.machine()
                m.put(FIGHTER + 0x44, facing)
                m.put(FIGHTER + 0x1C2, stick, 1)
                m.run()
                self.assertAlmostEqual(m.float_at(FIGHTER + 0x48), stick * .4)
                self.assertEqual(m.get(FIGHTER + 0xB20), expect_turn)

    def test_native_interrupt_requires_fresh_tap_and_uses_configured_jump_count(self):
        # Execute owned-ROM common interrupt + knee-bend input reader, then the
        # assembled hook. Stick tap counter >=4 must prevent held-stick repeats.
        for used in range(1, 7):
            for tap_age, expected in ((0, used < 6), (10, False)):
                with self.subTest(used=used, tap_age=tap_age):
                    m = self.machine()
                    m.put(FIGHTER + 0x148, used, 1)
                    m.put(FIGHTER + 0x1C3, 80, 1)
                    m.put(FIGHTER + 0x269, tap_age, 1)
                    m.run(0x8014019C)
                    self.assertEqual(bool(m.regs[2]), expected)
                    self.assertEqual(len(m.calls), int(expected))
                    self.assertEqual(m.regs[29], STACK)

    def test_native_hammer_gate_still_blocks_air_lifts(self):
        m = self.machine()
        m.hammer = True
        m.put(FIGHTER + 0x1C3, 80, 1)
        m.put(FIGHTER + 0x269, 0, 1)
        m.run(0x8014019C)
        self.assertEqual(m.regs[2], 0)
        self.assertEqual(m.calls, [])

    def test_all_new_actions_use_normal_physics_and_ai_recognized_update(self):
        main = (PACKAGE / "main.asm").read_text()
        for i in range(1, 6):
            self.assertRegex(main, rf"Character\.add_new_action\(GENGAR, FlightLift{i}, -1, ActionParams\.FlightLift{i}, 0, 0x8013FB00, 0x8013FB2C, 0x800D91EC, 0x800DE978\)")
        self.assertIn("ness_jump, Character.id.GENGAR, 0x1)\n    db OS.FALSE", main)
        self.assertNotIn("kirby_jumps:", (PACKAGE / "config.yaml").read_text())

    def test_native_button_reader_uses_taps_instead_of_held_c_buttons(self):
        for held, tapped, expected in ((0xF, 0, False), (0xF, 1, True), (0, 8, True), (0, 0, False)):
            with self.subTest(held=held, tapped=tapped):
                m = self.machine()
                m.put(FIGHTER + 0x1BC, held, 2)
                m.put(FIGHTER + 0x1BE, tapped, 2)
                m.run(0x8014019C)
                self.assertEqual(bool(m.regs[2]), expected)
                self.assertEqual(len(m.calls), int(expected))

    def test_walk_off_count_is_normalized_without_an_extra_air_charge(self):
        m = self.machine()
        m.put(FIGHTER + 0x148, 0, 1)
        m.run()
        self.assertEqual(m.calls[-1][1], 0xF0)
        self.assertEqual(m.get(FIGHTER + 0x148, 1), 2)


if __name__ == "__main__":
    unittest.main()
