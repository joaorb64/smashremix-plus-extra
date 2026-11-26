// Own finite two-jab chain and three forward angles/up/down spear tilts.
// Existing native common input/physics/collision remain; no added statuses.
include "./attacks_data.asm"
Character.edit_action_parameters(ACHILLES, Action.Jab1, File.ACHILLES_ANIM_JAB_1, AchillesAttacksData.jab_1, 0x1)
Character.edit_action_parameters(ACHILLES, Action.Jab2, File.ACHILLES_ANIM_JAB_2, AchillesAttacksData.jab_2, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FTiltHigh, File.ACHILLES_ANIM_FTILT_HIGH, AchillesAttacksData.ftilt_high, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FTiltMidHigh, File.ACHILLES_ANIM_FTILT_HIGH, AchillesAttacksData.ftilt_high, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FTilt, File.ACHILLES_ANIM_FTILT, AchillesAttacksData.ftilt, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FTiltMidLow, File.ACHILLES_ANIM_FTILT_LOW, AchillesAttacksData.ftilt_low, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FTiltLow, File.ACHILLES_ANIM_FTILT_LOW, AchillesAttacksData.ftilt_low, 0x1)
Character.edit_action_parameters(ACHILLES, Action.UTilt, File.ACHILLES_ANIM_UTILT, AchillesAttacksData.utilt, 0x1)
Character.edit_action_parameters(ACHILLES, Action.DTilt, File.ACHILLES_ANIM_DTILT, AchillesAttacksData.dtilt, 0x1)
Character.table_patch_start(jab_3, Character.id.ACHILLES, 4)
dw Character.jab_3.DISABLED
OS.patch_end()
Character.table_patch_start(rapid_jab, Character.id.ACHILLES, 4)
dw Character.rapid_jab.DISABLED
OS.patch_end()
