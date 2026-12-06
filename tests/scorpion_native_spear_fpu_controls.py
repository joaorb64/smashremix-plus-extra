"""Private CPU controls, outside the production test_scorpion registry."""
import math
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.scorpion.native_spear_fpu_v1 import NativeSpearFpu
from tests.blitz_mips import Mips, float_word


class Cpu(NativeSpearFpu, Mips):
    pass


class DoubleControls(unittest.TestCase):
    def setUp(self):
        self.c = Cpu(None)
        self.c.map(0x81000000, bytes(0x100))

    def op(self, fmt, ft, fs, fd, fn):
        self.c.write(0x81000000, (17 << 26) | (fmt << 21) | (ft << 16) | (fs << 11) | (fd << 6) | fn)
        self.c.ordinary(0x81000000)

    def test_compiler_constructed_half_has_odd_high_word(self):
        self.c.f[18], self.c.f[19] = 0, 0x3fe00000
        self.assertEqual(self.c.double_at_fpr(18), .5)

    def test_big_endian_load_and_store_use_same_pairing(self):
        c = self.c; c.r[4] = 0x81000040
        c.write(0x81000040, 0xc0040000); c.write(0x81000044, 0)
        c.write(0x81000000, (53 << 26) | (4 << 21) | (8 << 16)); c.ordinary(0x81000000)
        self.assertEqual(c.double_at_fpr(8), -2.5)
        c.r[4] += 8
        c.write(0x81000000, (61 << 26) | (4 << 21) | (8 << 16)); c.ordinary(0x81000000)
        self.assertEqual((c.read(0x81000048), c.read(0x8100004c)), (0xc0040000, 0))

    def test_single_and_signed_word_conversion(self):
        self.c.f[0] = float_word(-1.25); self.op(16, 0, 0, 12, 33)
        self.assertEqual(self.c.double_at_fpr(12), -1.25)
        self.c.f[6] = 0xfffffffd; self.op(20, 0, 6, 8, 33)
        self.assertEqual(self.c.double_at_fpr(8), -3.)

    def test_double_arithmetic_rounds_at_each_operation(self):
        c = self.c; c.set_double_fpr(0, 1.5); c.set_double_fpr(2, .25)
        for fn, expected in ((0, 1.75), (1, 1.25), (2, .375), (3, 6.)):
            self.op(17, 2, 0, 4, fn); self.assertEqual(c.double_at_fpr(4), expected)

    def test_comparisons_and_negative_truncation(self):
        c = self.c; c.set_double_fpr(0, -2.75); c.set_double_fpr(2, 1.)
        for fn, expected in ((50, False), (60, True), (62, True)):
            self.op(17, 2, 0, 4, fn); self.assertEqual(c.condition, expected)
        self.op(17, 0, 0, 4, 13); self.assertEqual(c.f[4], 0xfffffffe)

    def test_double_to_single_rounding(self):
        self.c.set_double_fpr(0, 1. + 2.**-24)
        self.op(17, 0, 0, 4, 32); self.assertEqual(self.c.f[4], float_word(1.))

    def test_odd_pair_nonfinite_and_integer_overflow_refused(self):
        with self.assertRaises(AssertionError): self.c.set_double_fpr(1, 1.)
        with self.assertRaises(AssertionError): self.c.set_double_fpr(0, math.inf)
        self.c.set_double_fpr(0, 2.**32)
        with self.assertRaises(AssertionError): self.op(17, 0, 0, 4, 13)


if __name__ == '__main__':
    unittest.main()
