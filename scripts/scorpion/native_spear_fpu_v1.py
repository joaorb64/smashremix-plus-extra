"""Private FR=0 double operations for the native spear damage experiment.

The newly reached native trigonometric code uses paired 32-bit FPRs. Its
MTC1 f19=0x3fe00000/f18=0 sequence constructs double 0.5, independently
establishing the odd-high/even-low pairing. Big-endian LDC1/SDC1 must preserve
that pairing too. This mixin changes no shared CPU or product bytes.
"""
import math
import struct


class NativeSpearFpu:
    def double_at_fpr(self, index):
        if index & 1 or not 0 <= index <= 30:
            raise AssertionError('FR=0 double requires an even FPR')
        return struct.unpack('>d', struct.pack('>II', self.f[index+1], self.f[index]))[0]

    def set_double_fpr(self, index, value):
        if index & 1 or not 0 <= index <= 30 or not math.isfinite(value):
            raise AssertionError('Invalid finite FR=0 double result')
        high, low = struct.unpack('>II', struct.pack('>d', value))
        self.f[index], self.f[index+1] = low, high

    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        op, rs, rt = ins >> 26, (ins >> 21) & 31, (ins >> 16) & 31
        fs, fd, fn = (ins >> 11) & 31, (ins >> 6) & 31, ins & 63
        if op in (53, 61):
            self.pc = pc
            imm = ins & 0xffff
            address = (self.r[rs] + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xffffffff
            if address % 8 or rt & 1 or rt > 30:
                raise AssertionError('Unaligned FR=0 double transfer')
            if op == 53:
                self.f[rt+1], self.f[rt] = self.read(address), self.read(address+4)
            else:
                self.write(address, self.f[rt+1]); self.write(address+4, self.f[rt])
        elif op == 17 and ((rs in (16, 20) and fn == 33) or rs == 17):
            self.pc = pc
            self.native_double_instructions = getattr(self, 'native_double_instructions', 0) + 1
            if rs == 16:
                value = struct.unpack('>f', struct.pack('>I', self.f[fs]))[0]
                self.set_double_fpr(fd, value)
            elif rs == 20:
                value = self.f[fs]
                self.set_double_fpr(fd, float(value - 0x100000000 if value & 0x80000000 else value))
            else:
                left = self.double_at_fpr(fs)
                if not math.isfinite(left):
                    raise AssertionError('Nonfinite native double operand')
                if fn in (0, 1, 2, 3, 50, 60, 62):
                    right = self.double_at_fpr(rt)
                    if not math.isfinite(right):
                        raise AssertionError('Nonfinite native double operand')
                    if fn == 0: self.set_double_fpr(fd, left + right)
                    elif fn == 1: self.set_double_fpr(fd, left - right)
                    elif fn == 2: self.set_double_fpr(fd, left * right)
                    elif fn == 3: self.set_double_fpr(fd, left / right)
                    elif fn == 50: self.condition = left == right
                    elif fn == 60: self.condition = left < right
                    else: self.condition = left <= right
                elif fn == 4: self.set_double_fpr(fd, math.sqrt(left))
                elif fn == 5: self.set_double_fpr(fd, abs(left))
                elif fn == 6: self.set_double_fpr(fd, left)
                elif fn == 7: self.set_double_fpr(fd, -left)
                elif fn == 13:
                    result = math.trunc(left)
                    if not -0x80000000 <= result <= 0x7fffffff:
                        raise AssertionError('Native TRUNC.W.D integer overflow')
                    self.f[fd] = result & 0xffffffff
                elif fn == 32:
                    self.f[fd] = struct.unpack('>I', struct.pack('>f', left))[0]
                else:
                    raise AssertionError(f'Unsupported private double {ins:#010x} at {pc:#x}')
        else:
            super().ordinary(pc)
