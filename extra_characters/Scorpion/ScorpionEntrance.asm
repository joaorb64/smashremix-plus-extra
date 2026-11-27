// Original quiet90+30 ninja arrival; native lifecycle/physics/map retained.
// flags40000001 select16-bit TransN AND body scripts, all roots neutral.
// No donor car, new teleport effect, sound, persistent cache or callback.
scope ScorpionEntrance {
    scope begin_: {
        lw t0, 0x0084(s1)
        bne t0, s0, _continue
        nop
        lw t0, 0x0004(s0)
        bne t0, s1, _continue
        nop
        lw t0, 0x0008(s0)
        ori t1, r0, Character.id.SCORPION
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
Character.edit_action_parameters(SCORPION,0xE0,File.SCORPION_ANIM_ENTRY_START,ScorpionEntrance.start_moves,0x40000001)
Character.edit_action_parameters(SCORPION,0xE1,File.SCORPION_ANIM_ENTRY_START,ScorpionEntrance.start_moves,0x40000001)
Character.edit_action_parameters(SCORPION,0xE2,File.SCORPION_ANIM_ENTRY_END,ScorpionEntrance.end_moves,0x40000001)
Character.edit_action_parameters(SCORPION,0xE3,File.SCORPION_ANIM_ENTRY_END,ScorpionEntrance.end_moves,0x40000001)
Character.table_patch_start(entry_script,Character.id.SCORPION,0x4)
dw ScorpionEntrance.begin_
OS.patch_end()
