// Generated original two-punch chain/roundhouse/uppercut/sweep bindings.
include "./attacks_data.asm"
Character.edit_action_parameters(SUBZERO,Action.Jab1,File.SUBZERO_ANIM_JAB_1,SubZeroAttacksData.jab_1,0x1)
Character.edit_action_parameters(SUBZERO,Action.Jab2,File.SUBZERO_ANIM_JAB_2,SubZeroAttacksData.jab_2,0x1)
Character.edit_action_parameters(SUBZERO,Action.FTiltHigh,File.SUBZERO_ANIM_FTILT_HIGH,SubZeroAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(SUBZERO,Action.FTiltMidHigh,File.SUBZERO_ANIM_FTILT_HIGH,SubZeroAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(SUBZERO,Action.FTilt,File.SUBZERO_ANIM_FTILT,SubZeroAttacksData.ftilt,0x1)
Character.edit_action_parameters(SUBZERO,Action.FTiltMidLow,File.SUBZERO_ANIM_FTILT_LOW,SubZeroAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(SUBZERO,Action.FTiltLow,File.SUBZERO_ANIM_FTILT_LOW,SubZeroAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(SUBZERO,Action.UTilt,File.SUBZERO_ANIM_UTILT,SubZeroAttacksData.utilt,0x1)
Character.edit_action_parameters(SUBZERO,Action.DTilt,File.SUBZERO_ANIM_DTILT,SubZeroAttacksData.dtilt,0x1)
Character.table_patch_start(jab_3,Character.id.SUBZERO,4)
dw Character.jab_3.DISABLED
OS.patch_end()
Character.table_patch_start(rapid_jab,Character.id.SUBZERO,4)
dw Character.rapid_jab.DISABLED
OS.patch_end()
