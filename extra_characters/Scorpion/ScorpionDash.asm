// Keep native C0 update/interrupt/physics/map; add owned mixed TransN tree.
include "./dash_data.asm"
Character.edit_action_parameters(SCORPION,0xC0,File.SCORPION_ANIM_DASH_ATTACK,ScorpionDashData.dash_attack,0x40000001)
