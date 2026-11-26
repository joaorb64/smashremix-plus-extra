// Existing native optional charge, common air physics/landing and finite own poses.
include "./combat_data.asm"
scope ScorpionCombat {
    OS.align(4)
    charge_frames:
    db 10,8,8,0
    ChargeSmashAttacks.set_charged_smash_attacks(Character.id.SCORPION,charge_frames)
}
Character.edit_action_parameters(SCORPION,Action.FSmashHigh,File.SCORPION_ANIM_FSMASH,ScorpionCombatData.fsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.FSmashMidHigh,File.SCORPION_ANIM_FSMASH,ScorpionCombatData.fsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.FSmash,File.SCORPION_ANIM_FSMASH,ScorpionCombatData.fsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.FSmashMidLow,File.SCORPION_ANIM_FSMASH,ScorpionCombatData.fsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.FSmashLow,File.SCORPION_ANIM_FSMASH,ScorpionCombatData.fsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.USmash,File.SCORPION_ANIM_USMASH,ScorpionCombatData.usmash,0x1)
Character.edit_action_parameters(SCORPION,Action.DSmash,File.SCORPION_ANIM_DSMASH,ScorpionCombatData.dsmash,0x1)
Character.edit_action_parameters(SCORPION,Action.AttackAirN,File.SCORPION_ANIM_NAIR,ScorpionCombatData.nair,0x1)
Character.edit_action_parameters(SCORPION,Action.LandingAirN,File.SCORPION_ANIM_LANDING_NAIR,ScorpionCombatData.landing_nair,0x1)
Character.edit_action_parameters(SCORPION,Action.AttackAirF,File.SCORPION_ANIM_FAIR,ScorpionCombatData.fair,0x1)
Character.edit_action_parameters(SCORPION,Action.LandingAirF,File.SCORPION_ANIM_LANDING_FAIR,ScorpionCombatData.landing_fair,0x1)
Character.edit_action_parameters(SCORPION,Action.AttackAirB,File.SCORPION_ANIM_BAIR,ScorpionCombatData.bair,0x1)
Character.edit_action_parameters(SCORPION,Action.LandingAirB,File.SCORPION_ANIM_LANDING_BAIR,ScorpionCombatData.landing_bair,0x1)
Character.edit_action_parameters(SCORPION,Action.AttackAirU,File.SCORPION_ANIM_UAIR,ScorpionCombatData.uair,0x1)
Character.edit_action_parameters(SCORPION,Action.LandingAirU,File.SCORPION_ANIM_LANDING_UAIR,ScorpionCombatData.landing_uair,0x1)
Character.edit_action_parameters(SCORPION,Action.AttackAirD,File.SCORPION_ANIM_DAIR,ScorpionCombatData.dair,0x1)
Character.edit_action_parameters(SCORPION,Action.LandingAirD,File.SCORPION_ANIM_LANDING_DAIR,ScorpionCombatData.landing_dair,0x1)
