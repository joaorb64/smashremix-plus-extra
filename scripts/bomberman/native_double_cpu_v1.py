"""Private finite FR=0 double operations for native libultra cosf execution.

VR43XX manual U10504EJ7V0UM00, LDC1 p590: low word is the even FPR,
high word the odd FPR. Shared callback fixtures remain unchanged.
"""
import math
import struct

from tests.blitz_mips import float_word, signed, word_float


class FiniteDoubleCpu:
    def double_at(self, register, value=None):
        if register & 1 or not 0 <= register <= 30:
            raise ValueError('FR=0 double requires an even FPR pair')
        if value is None:
            value = struct.unpack('>d', struct.pack('>II', self.f[register+1], self.f[register]))[0]
            if not math.isfinite(value):
                raise ArithmeticError('Nonfinite native double operand')
            return value
        if not math.isfinite(value):
            raise ArithmeticError('Nonfinite native double result')
        high, low = struct.unpack('>II', struct.pack('>d', value))
        self.f[register], self.f[register+1] = low, high

    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        op, rs, rt, fs, fd, fn = ins >> 26, ins >> 21 & 31, ins >> 16 & 31, ins >> 11 & 31, ins >> 6 & 31, ins & 63
        if op in (53, 61):
            self.pc = pc
            address = (self.r[rs] + signed(ins & 0xFFFF, 16)) & 0xFFFFFFFF
            if address % 8 or rt & 1:
                raise ValueError('Invalid native FR=0 double memory access')
            if op == 53:
                self.f[rt+1], self.f[rt] = self.read(address), self.read(address+4)
            else:
                self.write(address, self.f[rt+1]); self.write(address+4, self.f[rt])
            return
        if op == 17 and ((rs == 16 and fn == 33) or (rs == 20 and fn == 33)):
            self.pc = pc
            self.double_at(fd, float(signed(self.f[fs])) if rs == 20 else word_float(self.f[fs]))
            return
        if op == 17 and rs == 17:
            self.pc = pc
            left = self.double_at(fs)
            if fn in (0, 1, 2, 3):
                if self.fcr31 & 3:
                    raise ValueError('Private double arithmetic requires round-to-nearest')
                right = self.double_at(rt)
                value = (left+right if fn == 0 else left-right if fn == 1 else left*right if fn == 2 else left/right)
                self.double_at(fd, value)
            elif fn in (4, 5, 6, 7):
                self.double_at(fd, math.sqrt(left) if fn == 4 else abs(left) if fn == 5 else left if fn == 6 else -left)
            elif fn == 32:
                if self.fcr31 & 3:
                    raise ValueError('Private CVT.S.D requires round-to-nearest')
                self.f[fd] = float_word(left)
            elif fn in (12, 13, 14, 15, 36):
                mode = {12: 0, 13: 1, 14: 2, 15: 3}.get(fn, self.fcr31 & 3)
                value = (round, math.trunc, math.ceil, math.floor)[mode](left)
                if not -0x80000000 <= value < 0x80000000:
                    raise ArithmeticError('Out-of-range native double int32 conversion')
                self.f[fd] = value & 0xFFFFFFFF
            elif fn in (50, 60, 62):
                right = self.double_at(rt)
                self.condition = left == right if fn == 50 else left < right if fn == 60 else left <= right
            else:
                raise ValueError('Unsupported private native double instruction: ' + hex(ins))
            return
        return super().ordinary(pc)
