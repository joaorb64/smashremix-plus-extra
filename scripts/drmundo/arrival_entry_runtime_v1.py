"""Unbound Mundo entry source proposal; no table, package or FP allocation.

The actual caller has already saved entry position/floor/facing. Its s0 is FP,
s1 is GObj and its stack/RA must reach the native DD68 continuation unchanged.
Root must assemble/execute reciprocal guards before any package adoption.
"""
import struct

CONTINUE = 0x8013DD68
SAVED_LR = 0xB1C
IS_ROTATE = 0xB24
# Existing Moveset.AFTER(1), SET_FLAG(2), END. Flag2 releases shadow hide in
# native AppearUpdateEffects; flag1 would have unrelated effect semantics.
START_EVENTS = struct.pack('>3I', 0x08000001, 0x5C000001, 0)
END_EVENTS = struct.pack('>I', 0)


def begin_body(actual_own_id):
    if type(actual_own_id) is not int or not 0 <= actual_own_id < 256:
        raise ValueError('Use the exact dynamic fighter ID from the own captured struct')
    return f'''        lw t0, 0x0084(s1)
        bne t0, s0, _continue
        nop
        lw t0, 0x0004(s0)
        bne t0, s1, _continue
        nop
        lw t0, 0x0008(s0)
        ori t1, r0, {actual_own_id}
        bne t0, t1, _continue
        nop
        lw t0, 0x0B1C(s0)
        ori t1, r0, 1
        beq t0, t1, _own
        addiu t2, r0, -1
        bne t0, t2, _continue
        nop
    _own:
        sw t0, 0x0044(s0)
        sw r0, 0x0B24(s0)
    _continue:
        j 0x8013DD68
        nop
'''
