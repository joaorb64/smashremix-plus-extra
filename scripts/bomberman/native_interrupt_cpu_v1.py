"""Declared FR0/CU1 thread Status input for native nonblocking message queues.

No interrupt delivery, CP0 timer, thread switching or RCP hardware is modeled.
Only Status register moves and IE changes used by disable/restore are allowed.
"""


class InterruptStatusCpu:
    cp0_status = 0x2000FF01

    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        if ins >> 26 == 16:
            self.pc = pc
            rs, rt, rd = ins >> 21 & 31, ins >> 16 & 31, ins >> 11 & 31
            if rd != 12 or ins & 0x7FF or rs not in (0, 4):
                raise ValueError('Unsupported private CP0 operation: ' + hex(ins))
            if rs == 0:
                self.r[rt] = self.cp0_status
            else:
                value = self.r[rt]
                if (value ^ self.cp0_status) & ~1:
                    raise ValueError('Private Status context permits IE changes only')
                self.cp0_status = value
            self.r[0] = 0
            return
        return super().ordinary(pc)
