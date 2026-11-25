"""Verify extracted ledge motion against the actual native animation parser."""
from pathlib import Path
from copy import deepcopy
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from scripts.boris.ledge_motion import (assembly, build_ledge_data, decode_transn,
                                       native_curves, validate_ledge_timelines)
from test_boris_nsp_runtime import GOBJ, Mips, STACK
from test_humanoid_runtime import Rom

NATIVE = ROOT / "smashremix/roms/original.z64"
DOBJ, AOBJS, STREAM = 0x81002000, 0x81004000, 0x81600000


class AnimationRom(Rom):
    @staticmethod
    def offset(address):
        if 0x80000400 <= address < 0x80084800:
            return address - 0x80000000 + 0xC00
        return Rom.offset(address)


class AnimationCpu(Mips):
    def ordinary(self, pc):
        instruction = self.read(pc, instruction=True)
        op, rs, rt, imm = (instruction >> 26, instruction >> 21 & 31,
                           instruction >> 16 & 31, instruction & 65535)
        if op in (53, 61):  # ldc1/sdc1 preserve native callee-saved FPR pairs.
            imm = imm - 65536 if imm >= 32768 else imm
            address = (self.r[rs] + imm) & 0xFFFFFFFF
            for index in range(2):
                if op == 53:
                    self.f[rt + index] = self.read(address + 4 * index)
                else:
                    self.write(address + 4 * index, self.f[rt + index])
            return
        super().ordinary(pc)


def sample(rows, frame):
    row = next((row for row in rows if row[0] <= frame < row[1]), rows[-1])
    start, end = row[:2]
    u = min(1, max(0, (frame - start) / (end - start)))
    result = [0.]
    for initial, target, rate, target_rate in (row[3:7], row[7:11]):
        result.append((2 * u**3 - 3 * u**2 + 1) * initial
                      + (-2 * u**3 + 3 * u**2) * target
                      + (u**3 - 2 * u**2 + u) * (end - start) * rate
                      + (u**3 - u**2) * (end - start) * target_rate)
    return result


@unittest.skipUnless(NATIVE.exists(), "Requires the local verified native donor ROM")
class NativeLedgeMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curves, cls.digest = native_curves(NATIVE)
        cls.rom = AnimationRom(NATIVE)

    def test_generated_data_is_exact_and_all_four_native_actions_are_present(self):
        self.assertEqual(set(self.curves), {"LEDGE_QUICK1", "LEDGE_QUICK2", "LEDGE_SLOW1", "LEDGE_SLOW2"})
        actual, report = build_ledge_data(NATIVE)
        self.assertEqual(actual, assembly(self.curves, self.digest).encode("ascii"))
        installed = ROOT / "extra_characters/Boris/BorisLedgeData.asm"
        self.assertEqual(installed.read_text(encoding="ascii"), actual.decode("ascii"))
        self.assertEqual(report["native_rom_sha256"], self.digest)
        self.assertEqual([item["rows"][-1][1] for item in self.curves.values()], [7, 33, 18, 24])

    def test_curves_match_native_figatree_parser_and_native_interpolator(self):
        for name, item in self.curves.items():
            for speed in (1, .25):
                with self.subTest(action=name, speed=speed):
                    cpu = AnimationCpu(self.rom)
                    cpu.map(GOBJ, bytes(0x8000))
                    cpu.map(STREAM, bytes.fromhex(item["stream"]))
                    cpu.write(DOBJ + 4, GOBJ)
                    cpu.write(DOBJ + 0x70, STREAM)
                    cpu.write(DOBJ + 0x74, 0xFEFFFFFF)  # AOBJ_ANIM_CHANGED
                    cpu.float_at(DOBJ + 0x78, speed)
                    allocated = []

                    def allocate(state):
                        obj, track = state.r[4:6]
                        self.assertEqual(obj, DOBJ)
                        pointer = AOBJS + len(allocated) * 0x30
                        allocated.append(pointer)
                        state.write(pointer, state.read(obj + 0x6C))
                        state.write(pointer + 4, track, 1)
                        state.float_at(pointer + 8, 1.)
                        state.write(obj + 0x6C, pointer)
                        state.r[2] = pointer

                    cpu.traps[0x80008E78] = allocate
                    for tick in range(round(item["rows"][-1][1] / speed) + 1):
                        cpu.run(0x800EC238, a0=DOBJ)
                        cpu.run(0x8000CCBC, a0=DOBJ)
                        actual = [cpu.float_at(DOBJ + 0x1C + axis * 4) for axis in range(3)]
                        expected = sample(item["rows"], tick * speed)
                        for axis in range(3):
                            self.assertAlmostEqual(actual[axis], expected[axis], delta=.0002,
                                                   msg=f"{name} tick={tick * speed} axis={axis}")
                        self.assertEqual(cpu.r[29], STACK)
                    self.assertEqual(len(allocated), 3)


class LedgeMotionDecoderTests(unittest.TestCase):
    def test_edited_phase_timing_cannot_diverge_from_native_displacement(self):
        durations = {"LEDGE_QUICK1": 7, "LEDGE_QUICK2": 33,
                     "LEDGE_SLOW1": 18, "LEDGE_SLOW2": 24}
        curves = {"actions": {slot: {"rows": [(0, duration, 1 / duration, *([0.] * 8))]}
                              for slot, duration in durations.items()}}
        animations = {slot: {"duration_ticks": duration, "loop": False}
                      for slot, duration in durations.items()}
        # Unrelated clips and a cropped/retimed source are valid when the
        # exported phase still has the exact native duration.
        animations["IDLE"] = {"duration_ticks": 60, "loop": True}
        animations["LEDGE_QUICK1"].update(source_start=10, source_end=24)
        validate_ledge_timelines(curves, animations)
        for slot, duration in durations.items():
            for changed in ({"duration_ticks": duration - 1}, {"duration_ticks": duration + 1},
                            {"duration_ticks": float(duration)}, {"loop": True}, {"loop": 0}):
                with self.subTest(slot=slot, changed=changed):
                    edited = deepcopy(animations)
                    edited[slot].update(changed)
                    with self.assertRaisesRegex(ValueError, slot):
                        validate_ledge_timelines(curves, edited)
            for missing in ("animation", "curve"):
                with self.subTest(slot=slot, missing=missing):
                    edited_curves, edited_animations = deepcopy(curves), deepcopy(animations)
                    if missing == "animation":
                        del edited_animations[slot]
                    else:
                        del edited_curves["actions"][slot]
                    with self.assertRaisesRegex(ValueError, slot):
                        validate_ledge_timelines(edited_curves, edited_animations)
        for missing_report in (None, {}, {"actions": []}):
            with self.assertRaisesRegex(ValueError, "curve report"):
                validate_ledge_timelines(missing_report, animations)
        with self.assertRaisesRegex(ValueError, "animation reports"):
            validate_ledge_timelines(curves, None)

    def test_changed_axis_or_unsupported_native_event_fails_closed(self):
        # A tiny TransN resource: initial XYZ, then linear XYZ for four ticks.
        stream = bytes.fromhex("50e000000000000010e100040004000000000000")
        data = struct.pack(">I", 0xFFFF0001) + stream
        with self.assertRaisesRegex(ValueError, "X is no longer"):
            decode_transn(data)
        with self.assertRaisesRegex(ValueError, "Unsupported native TransN"):
            decode_transn(struct.pack(">I", 0xFFFF0001) + bytes.fromhex("68000000"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
