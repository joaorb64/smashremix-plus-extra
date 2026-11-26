// Original finite punch/kick A group. Common native attack input and kinetics remain.
include "./attacks_data.asm"
scope ScorpionAttacks {
    scope inactive_main_: {
        lw t0,0x84(a0)
        lw t1,8(t0)
        lli t2,Character.id.SCORPION
        bne t1,t2,_end
        nop
        lw t1,4(t0)
        bne t1,a0,_end
        nop
        lw t1,0x24(t0)
        addiu t1,t1,-0xDC
        sltiu t1,t1,4
        beqz t1,_end
        nop
        j 0x800DEE54
        nop
        _end:
        jr ra
        nop
    }
}
Character.edit_action_parameters(SCORPION,Action.Jab1,File.SCORPION_ANIM_JAB_1,ScorpionAttacksData.jab_1,0x1)
Character.edit_action_parameters(SCORPION,Action.Jab2,File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.jab_2,0x1)
Character.edit_action_parameters(SCORPION,Action.FTiltHigh,File.SCORPION_ANIM_FTILT_HIGH,ScorpionAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(SCORPION,Action.FTiltMidHigh,File.SCORPION_ANIM_FTILT_HIGH,ScorpionAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(SCORPION,Action.FTilt,File.SCORPION_ANIM_FTILT,ScorpionAttacksData.ftilt,0x1)
Character.edit_action_parameters(SCORPION,Action.FTiltMidLow,File.SCORPION_ANIM_FTILT_LOW,ScorpionAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(SCORPION,Action.FTiltLow,File.SCORPION_ANIM_FTILT_LOW,ScorpionAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(SCORPION,Action.UTilt,File.SCORPION_ANIM_UTILT,ScorpionAttacksData.utilt,0x1)
Character.edit_action_parameters(SCORPION,Action.DTilt,File.SCORPION_ANIM_DTILT,ScorpionAttacksData.dtilt,0x1)
Character.table_patch_start(jab_3,Character.id.SCORPION,4)
dw Character.jab_3.DISABLED
OS.patch_end()
Character.table_patch_start(rapid_jab,Character.id.SCORPION,4)
dw Character.rapid_jab.DISABLED
OS.patch_end()
Character.edit_action_parameters(SCORPION,0xDC,File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.inactive,0x1)
Character.edit_action(SCORPION,0xDC,0x12,ScorpionAttacks.inactive_main_,0,0x800D8C14,0x800DDF44)
Character.edit_action_parameters(SCORPION,0xDD,File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.inactive,0x1)
Character.edit_action(SCORPION,0xDD,0x12,ScorpionAttacks.inactive_main_,0,0x800D8C14,0x800DDF44)
Character.edit_action_parameters(SCORPION,0xDE,File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.inactive,0x1)
Character.edit_action(SCORPION,0xDE,0x12,ScorpionAttacks.inactive_main_,0,0x800D8C14,0x800DDF44)
Character.edit_action_parameters(SCORPION,0xDF,File.SCORPION_ANIM_JAB_2,ScorpionAttacksData.inactive,0x1)
Character.edit_action(SCORPION,0xDF,0x12,ScorpionAttacks.inactive_main_,0,0x800D8C14,0x800DDF44)
