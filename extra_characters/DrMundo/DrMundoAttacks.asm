// Generated finite two-jab chain/cleaver tilts; native common callbacks remain.
include "./attacks_data.asm"
Character.edit_action_parameters(DRMUNDO,Action.Jab1,File.DRMUNDO_ANIM_JAB_1,DrMundoAttacksData.jab_1,0x1)
Character.edit_action_parameters(DRMUNDO,Action.Jab2,File.DRMUNDO_ANIM_JAB_2,DrMundoAttacksData.jab_2,0x1)
Character.edit_action_parameters(DRMUNDO,Action.FTiltHigh,File.DRMUNDO_ANIM_FTILT_HIGH,DrMundoAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(DRMUNDO,Action.FTiltMidHigh,File.DRMUNDO_ANIM_FTILT_HIGH,DrMundoAttacksData.ftilt_high,0x1)
Character.edit_action_parameters(DRMUNDO,Action.FTilt,File.DRMUNDO_ANIM_FTILT,DrMundoAttacksData.ftilt,0x1)
Character.edit_action_parameters(DRMUNDO,Action.FTiltMidLow,File.DRMUNDO_ANIM_FTILT_LOW,DrMundoAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(DRMUNDO,Action.FTiltLow,File.DRMUNDO_ANIM_FTILT_LOW,DrMundoAttacksData.ftilt_low,0x1)
Character.edit_action_parameters(DRMUNDO,Action.UTilt,File.DRMUNDO_ANIM_UTILT,DrMundoAttacksData.utilt,0x1)
Character.edit_action_parameters(DRMUNDO,Action.DTilt,File.DRMUNDO_ANIM_DTILT,DrMundoAttacksData.dtilt,0x1)
Character.table_patch_start(jab_3,Character.id.DRMUNDO,4)
dw Character.jab_3.DISABLED
OS.patch_end()
Character.table_patch_start(rapid_jab,Character.id.DRMUNDO,4)
dw Character.rapid_jab.DISABLED
OS.patch_end()
