"""Scoped FR0 double semantics for actual resident vector/sinf/cosf code.

Native instructions and literals execute from the captured ROM. No angle,
rotation or trigonometric result is supplied. Shared MIPS fixtures stay exact.
In FR0 pairs the odd register is the high word; LDC1/SDC1 preserve that order.
"""
import math
import struct
from collections import Counter
from scripts.cu_chulainn.probe_hurley_physical import CuBodyMips
from tests.blitz_mips import float_word, word_float, signed


class CuNativeMathMips(CuBodyMips):
    def __init__(self, rom):
        super().__init__(rom)
        self.native_math_entries = Counter()

    def pair(self, index):
        if index % 2 or not 0 <= index <= 30:
            raise AssertionError('Native FR0 double register pair must be even')
        return struct.unpack('>d', struct.pack('>II', self.f[index + 1], self.f[index]))[0]

    def put_pair(self, index, value):
        if index % 2 or not 0 <= index <= 30:
            raise AssertionError('Native FR0 double destination must be even')
        high, low = struct.unpack('>II', struct.pack('>d', value))
        self.f[index], self.f[index + 1] = low, high

    def ordinary(self, pc):
        if pc in (0x800192D0, 0x800303F0, 0x80035CD0):
            self.native_math_entries[pc] += 1
        word = self.read(pc, instruction=True)
        op, fmt, ft, fs, fd, fn = (word >> 26, word >> 21 & 31,
            word >> 16 & 31, word >> 11 & 31, word >> 6 & 31, word & 63)
        if op in (0x35, 0x3D):
            self.pc = pc
            address = (self.r[fmt] + signed(word & 65535, 16)) & 0xFFFFFFFF
            if address % 8 or ft % 2:
                raise AssertionError('Unaligned native FR0 double access')
            if op == 0x35:
                self.f[ft + 1], self.f[ft] = self.read(address), self.read(address + 4)
            else:
                self.write(address, self.f[ft + 1])
                self.write(address + 4, self.f[ft])
            return
        if op == 17 and fmt == 16 and fn == 33:
            self.pc = pc
            self.put_pair(fd, word_float(self.f[fs]))
            return
        if op == 17 and fmt == 20 and fn == 33:
            self.pc = pc
            self.put_pair(fd, float(signed(self.f[fs])))
            return
        if op == 17 and fmt == 17:
            self.pc = pc
            left = self.pair(fs)
            if fn in (0, 1, 2, 3, 50, 60, 62):
                right = self.pair(ft)
            if fn == 0:
                self.put_pair(fd, left + right)
            elif fn == 1:
                self.put_pair(fd, left - right)
            elif fn == 2:
                self.put_pair(fd, left * right)
            elif fn == 3:
                self.put_pair(fd, left / right)
            elif fn == 4:
                self.put_pair(fd, math.sqrt(left))
            elif fn == 5:
                self.put_pair(fd, abs(left))
            elif fn == 6:
                self.put_pair(fd, left)
            elif fn == 7:
                self.put_pair(fd, -left)
            elif fn == 13:
                self.f[fd] = math.trunc(left) & 0xFFFFFFFF
            elif fn == 32:
                self.f[fd] = float_word(left)
            elif fn == 36:
                self.f[fd] = round(left) & 0xFFFFFFFF
            elif fn == 50:
                self.condition = left == right
            elif fn == 60:
                self.condition = left < right
            elif fn == 62:
                self.condition = left <= right
            else:
                raise AssertionError('Unsupported native double opcode ' + hex(word))
            return
        super().ordinary(pc)
