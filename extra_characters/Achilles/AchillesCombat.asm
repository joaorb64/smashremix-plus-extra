// Owned spear smashes/aerials/landings on the real common native lifecycle.
include "./combat_data.asm"
scope AchillesCombat {
    OS.align(4)
    charge_frames:
    db 10,8,10,0 // actual source gather frames: forward/up/down/unused
    ChargeSmashAttacks.set_charged_smash_attacks(Character.id.ACHILLES,charge_frames)
}
Character.edit_action_parameters(ACHILLES, Action.FSmashHigh, File.ACHILLES_ANIM_FSMASH_HIGH, AchillesCombatData.fsmash_high, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FSmashMidHigh, File.ACHILLES_ANIM_FSMASH_HIGH, AchillesCombatData.fsmash_high, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FSmash, File.ACHILLES_ANIM_FSMASH, AchillesCombatData.fsmash, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FSmashMidLow, File.ACHILLES_ANIM_FSMASH_LOW, AchillesCombatData.fsmash_low, 0x1)
Character.edit_action_parameters(ACHILLES, Action.FSmashLow, File.ACHILLES_ANIM_FSMASH_LOW, AchillesCombatData.fsmash_low, 0x1)
Character.edit_action_parameters(ACHILLES, Action.USmash, File.ACHILLES_ANIM_USMASH, AchillesCombatData.usmash, 0x1)
Character.edit_action_parameters(ACHILLES, Action.DSmash, File.ACHILLES_ANIM_DSMASH, AchillesCombatData.dsmash, 0x1)
Character.edit_action_parameters(ACHILLES, Action.AttackAirN, File.ACHILLES_ANIM_NAIR, AchillesCombatData.nair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.AttackAirF, File.ACHILLES_ANIM_FAIR, AchillesCombatData.fair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.AttackAirB, File.ACHILLES_ANIM_BAIR, AchillesCombatData.bair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.AttackAirU, File.ACHILLES_ANIM_UAIR, AchillesCombatData.uair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.AttackAirD, File.ACHILLES_ANIM_DAIR, AchillesCombatData.dair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.LandingAirN, File.ACHILLES_ANIM_LANDING_NAIR, AchillesCombatData.landing_nair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.LandingAirF, File.ACHILLES_ANIM_LANDING_FAIR, AchillesCombatData.landing_fair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.LandingAirB, File.ACHILLES_ANIM_LANDING_BAIR, AchillesCombatData.landing_bair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.LandingAirU, File.ACHILLES_ANIM_LANDING_UAIR, AchillesCombatData.landing_uair, 0x1)
Character.edit_action_parameters(ACHILLES, Action.LandingAirD, File.ACHILLES_ANIM_LANDING_DAIR, AchillesCombatData.landing_dair, 0x1)
