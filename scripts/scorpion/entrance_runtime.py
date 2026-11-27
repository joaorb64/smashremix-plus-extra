"""Character-owned entry setup source; native lifecycle remains the dispatcher."""


def begin_body(kind):
    """Naked entry-script jump target: preserve shared initializer SP/RA/s0/s1.

    Native SetStatus later derives TopN yaw from LR. Use the actual saved
    facing, keep entry_pos/floor untouched, and skip the donor car branch.
    There is no per-frame owned callback or persistent resource/cache.
    """
    return f'''        lw t0, 0x0084(s1)
        bne t0, s0, _continue
        nop
        lw t0, 0x0004(s0)
        bne t0, s1, _continue
        nop
        lw t0, 0x0008(s0)
        ori t1, r0, {kind}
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
