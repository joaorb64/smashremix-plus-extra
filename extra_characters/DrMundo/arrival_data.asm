// Original classic-Mundo arrival90/settle30; native lifecycle retained.
// Typed16 neutralTransN + unchanged25 own body; no Captain car/audio/effect.
scope DrMundoArrival {
    scope begin_: {
        lw t0, 0x0084(s1)
        bne t0, s0, _continue
        nop
        lw t0, 0x0004(s0)
        bne t0, s1, _continue
        nop
        lw t0, 0x0008(s0)
        ori t1, r0, Character.id.DRMUNDO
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
    }
    OS.align(4)
    start_moves:
    Moveset.AFTER(1)
    Moveset.SET_FLAG(2)
    Moveset.END()
    end_moves:
    Moveset.END()
}
Character.edit_action_parameters(DRMUNDO,0xE0,File.DRMUNDO_ANIM_ENTRANCE_ARRIVE,DrMundoArrival.start_moves,0x40000001)
Character.edit_action_parameters(DRMUNDO,0xE1,File.DRMUNDO_ANIM_ENTRANCE_ARRIVE,DrMundoArrival.start_moves,0x40000001)
Character.edit_action_parameters(DRMUNDO,0xE2,File.DRMUNDO_ANIM_ENTRANCE_SETTLE,DrMundoArrival.end_moves,0x40000001)
Character.edit_action_parameters(DRMUNDO,0xE3,File.DRMUNDO_ANIM_ENTRANCE_SETTLE,DrMundoArrival.end_moves,0x40000001)
Character.table_patch_start(entry_script,Character.id.DRMUNDO,0x4)
dw DrMundoArrival.begin_
OS.patch_end()
