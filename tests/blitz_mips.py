"""Bounded fail-closed MIPS runner reused from the Boris verification workflow.

Executes compiled callbacks with real delay slots/FPU; engine services must
be mapped explicitly by each test. This does not run an emulator or game.
"""
import math
import struct
from pathlib import Path

class Rom:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if self.data[:4] != bytes.fromhex('80371240'):
            raise ValueError('Expected a big-endian .z64 ROM')

    @staticmethod
    def offset(address):
        if 0x80400000 <= address < 0x80800000:
            return 0x2C00000 + address - 0x80400000
        if 0x80084800 <= address < 0x80400000:
            return address - 0x80084800
        raise ValueError(f'Unmapped ROM address {address:#x}')

    def word(self, address):
        return struct.unpack_from('>I', self.data, self.offset(address))[0]

    def block(self, address, length):
        offset = self.offset(address)
        return self.data[offset:offset + length]

    def fighter_id(self, struct_address):
        matches = [index for index in range(256)
                   if struct.unpack_from('>I', self.data, 0x92610 + index * 4)[0] == struct_address]
        if len(matches) != 1:
            raise ValueError('Fighter struct is not unique in the compiled ROM')
        return matches[0]


def symbols(path):
    result = {}
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2:
            result[parts[1]] = int(parts[0], 16)
    return result
STACK, STOP = 0x81301000, 0x8FFFFFFC

def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def float_word(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def word_float(value):
    return struct.unpack(">f", struct.pack(">I", value & 0xFFFFFFFF))[0]


class CompiledRom(Rom):
    @staticmethod
    def offset(address):
        # Resident libultra sqrtf at ROM 0x34110 (two instructions).
        if 0x80033510 <= address < 0x80033518:
            return address - 0x7FFFF400
        # lbCommon's 2D vector helpers are in ovl0, whose ROM/VRAM delta
        # differs from the fighter overlay. Verified by Stereo.asm's
        # OS.patch_start(0x440A4, 0x800C86C4); scope this to used math text.
        if 0x800C7A00 <= address < 0x800C7C98:
            return address - 0x80084620
        # Weapon code lives in the battle overlay, not the earlier native code
        # segment used by the inherited selector helper. Scope the additional
        # mapping to the constructors/lifetime/blaster functions tested here.
        # Verified by OS.patch_start(0xE2B2C, 0x801680EC) in Reflect.asm.
        # Native entry's OS.patch_start(0xB8664, 0x8013DC24) uses this
        # same overlay delta just before the special/weapon functions.
        if 0x8013D930 <= address < 0x80190000:
            return address - 0x800855C0
        return Rom.offset(address)


class MipsMemoryFault(AssertionError):
    def __init__(self, pc, address, operation):
        self.pc, self.address = pc, address
        super().__init__(f"{operation} fault at PC {pc:#010x}, address {address:#010x}")


class Mips:
    """Small fail-closed big-endian interpreter for these compiled callbacks.

    Unsupported instructions, unmapped writes, unaligned accesses, unregistered
    engine calls and excessive steps fail. Delay slots and likely branches are
    real; native services are trapped only where a test explicitly registers one.
    """

    def __init__(self, rom):
        self.rom = rom
        self.r = [0] * 32
        self.f = [0] * 32
        self.hi = self.lo = 0
        self.condition = False
        self.regions = []
        self.traps = {}
        self.calls = []
        self.reads = []
        self.writes = []
        self.pc = 0
        self.r[29] = STACK
        self.map(STACK - 0x1000, bytes(0x1100))

    def map(self, address, data):
        self.regions.append((address, bytearray(data)))

    def region(self, address, length):
        for start, data in reversed(self.regions):
            offset = address - start
            if 0 <= offset <= len(data) - length:
                return data, offset
        return None

    def read(self, address, size=4, *, instruction=False):
        if address % size:
            raise AssertionError(f"Unaligned {size}-byte read at {address:#x}")
        match = self.region(address, size)
        try:
            data = match[0][match[1]:match[1] + size] if match else self.rom.block(address, size)
        except (ValueError, struct.error) as error:
            raise MipsMemoryFault(self.pc, address, "Read") from error
        if len(data) != size:
            raise MipsMemoryFault(self.pc, address, "Read")
        if not instruction:
            self.reads.append(address)
        return int.from_bytes(data, "big")

    def write(self, address, value, size=4):
        if address % size:
            raise AssertionError(f"Unaligned {size}-byte write at {address:#x}")
        match = self.region(address, size)
        if not match:
            raise AssertionError(f"Write outside fixture memory at {address:#x}")
        data, offset = match
        data[offset:offset + size] = (value & ((1 << (size * 8)) - 1)).to_bytes(size, "big")
        self.writes.append((address, size))

    def float_at(self, address, value=None):
        if value is not None:
            self.write(address, float_word(value))
        return word_float(self.read(address))

    def ordinary(self, pc):
        self.pc = pc
        ins = self.read(pc, instruction=True)
        op, rs, rt = ins >> 26, ins >> 21 & 31, ins >> 16 & 31
        rd, sh, fn, imm = ins >> 11 & 31, ins >> 6 & 31, ins & 63, ins & 0xFFFF
        r = self.r
        if op == 0:
            if fn == 0: r[rd] = r[rt] << sh
            elif fn == 2: r[rd] = r[rt] >> sh
            elif fn == 3: r[rd] = signed(r[rt]) >> sh
            elif fn == 4: r[rd] = r[rt] << (r[rs] & 31)
            elif fn == 6: r[rd] = r[rt] >> (r[rs] & 31)
            elif fn == 16: r[rd] = self.hi
            elif fn == 18: r[rd] = self.lo
            elif fn in (24, 25):
                product = (signed(r[rs]) * signed(r[rt]) if fn == 24
                           else r[rs] * r[rt]) & 0xFFFFFFFFFFFFFFFF
                self.hi, self.lo = product >> 32, product & 0xFFFFFFFF
            elif fn in (32, 33): r[rd] = r[rs] + r[rt]
            elif fn in (34, 35): r[rd] = r[rs] - r[rt]
            elif fn == 36: r[rd] = r[rs] & r[rt]
            elif fn == 37: r[rd] = r[rs] | r[rt]
            elif fn == 38: r[rd] = r[rs] ^ r[rt]
            elif fn == 39: r[rd] = ~(r[rs] | r[rt])
            elif fn == 42: r[rd] = int(signed(r[rs]) < signed(r[rt]))
            elif fn == 43: r[rd] = int(r[rs] < r[rt])
            # Menu.export_ uses DADDU rd,zero,rs as a register move. Its
            # low word is exact in this 32-bit fixture; general 64-bit DADDU
            # remains unsupported rather than discarding an addition carry.
            elif fn == 45 and (rs == 0 or rt == 0): r[rd] = r[rs] | r[rt]
            else: raise AssertionError(f"Unsupported SPECIAL {ins:#010x} at {pc:#x}")
        elif op in (8, 9): r[rt] = r[rs] + signed(imm, 16)
        elif op == 10: r[rt] = int(signed(r[rs]) < signed(imm, 16))
        elif op == 11: r[rt] = int(r[rs] < (signed(imm, 16) & 0xFFFFFFFF))
        elif op == 12: r[rt] = r[rs] & imm
        elif op == 13: r[rt] = r[rs] | imm
        elif op == 14: r[rt] = r[rs] ^ imm
        elif op == 15: r[rt] = imm << 16
        elif op in (53, 61):
            address = (r[rs] + signed(imm, 16)) & 0xFFFFFFFF
            if address % 8:
                raise AssertionError(f"Unaligned double access at {address:#x}")
            for index in range(2):
                if op == 61: self.write(address + index * 4, self.f[rt + index])
                else: self.f[rt + index] = self.read(address + index * 4)
        elif op in (32, 33, 35, 36, 37, 40, 41, 43, 49, 57):
            address = (r[rs] + signed(imm, 16)) & 0xFFFFFFFF
            size = {32: 1, 36: 1, 40: 1, 33: 2, 37: 2, 41: 2}.get(op, 4)
            if op in (40, 41, 43): self.write(address, r[rt], size)
            elif op == 57: self.write(address, self.f[rt])
            elif op == 49: self.f[rt] = self.read(address)
            else:
                value = self.read(address, size)
                r[rt] = signed(value, size * 8) if op in (32, 33) else value
        elif op == 17:
            if rs == 0: r[rt] = self.f[rd]
            elif rs == 4: self.f[rd] = r[rt]
            elif rs == 20 and fn == 32: self.f[sh] = float_word(float(signed(self.f[rd])))
            elif rs == 16:
                left, right = word_float(self.f[rd]), word_float(self.f[rt])
                if fn == 0: self.f[sh] = float_word(left + right)
                elif fn == 1: self.f[sh] = float_word(left - right)
                elif fn == 2: self.f[sh] = float_word(left * right)
                elif fn == 3: self.f[sh] = float_word(left / right)
                elif fn == 4: self.f[sh] = float_word(math.sqrt(left))
                elif fn == 6: self.f[sh] = self.f[rd]
                elif fn == 7: self.f[sh] = float_word(-left)
                elif fn == 13: self.f[sh] = int(math.trunc(left)) & 0xFFFFFFFF
                elif fn == 50: self.condition = left == right
                elif fn == 60: self.condition = left < right
                elif fn == 62: self.condition = left <= right
                else: raise AssertionError(f"Unsupported COP1 {ins:#010x} at {pc:#x}")
            else: raise AssertionError(f"Unsupported COP1 {ins:#010x} at {pc:#x}")
        else: raise AssertionError(f"Unsupported instruction {ins:#010x} at {pc:#x}")
        self.r = [value & 0xFFFFFFFF for value in r]
        self.r[0] = 0

    def run(self, entry, *, a0=None, limit=12000, stop_at=None):
        if a0 is not None:
            self.r[4] = a0
        self.r[31] = STOP
        pc = entry
        for _ in range(limit):
            self.pc = pc
            if pc == STOP or pc == stop_at:
                return
            if pc in self.traps:
                return_to = self.r[31]
                self.calls.append((pc, tuple(self.r[4:8])))
                self.traps[pc](self)
                pc = return_to
                continue
            ins = self.read(pc, instruction=True)
            op, rs, rt, imm = ins >> 26, ins >> 21 & 31, ins >> 16 & 31, ins & 0xFFFF
            if op in (2, 3) or (op == 0 and ins & 63 in (8, 9)):
                destination = (((pc + 4) & 0xF0000000) | (ins & 0x3FFFFFF) << 2
                               if op in (2, 3) else self.r[rs])
                if op == 3: self.r[31] = pc + 8
                elif op == 0 and ins & 63 == 9: self.r[ins >> 11 & 31] = pc + 8
                self.ordinary(pc + 4)
                pc = destination
            elif op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op == 17 and rs == 8:
                likely = op in (20, 21, 22, 23)
                if op in (4, 20): taken = self.r[rs] == self.r[rt]
                elif op in (5, 21): taken = self.r[rs] != self.r[rt]
                elif op in (6, 22): taken = signed(self.r[rs]) <= 0
                elif op in (7, 23): taken = signed(self.r[rs]) > 0
                elif op == 1:
                    if rt not in (0, 1, 2, 3):
                        raise AssertionError(f"Unsupported REGIMM {ins:#010x}")
                    taken = signed(self.r[rs]) >= 0 if rt & 1 else signed(self.r[rs]) < 0
                    likely = bool(rt & 2)
                else:
                    taken = self.condition if rt & 1 else not self.condition
                    likely = bool(rt & 2)
                if taken or not likely:
                    self.ordinary(pc + 4)
                pc = pc + 4 + signed(imm, 16) * 4 if taken else pc + 8
            else:
                self.ordinary(pc)
                pc += 4
        raise AssertionError(f"MIPS callback at {entry:#x} exceeded {limit} instructions")
