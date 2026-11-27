// Original in-place Scorpion acting on the unchanged native movement clocks.
// command=-1 retains inherited slope/footstep/Turn events; no callback or physics edit.
Character.edit_action_parameters(SCORPION,0xA,File.SCORPION_ANIM_IDLE,-1,0x1)
Character.edit_action_parameters(SCORPION,0xB,File.SCORPION_ANIM_WALK_SLOW,-1,0x1)
Character.edit_action_parameters(SCORPION,0xC,File.SCORPION_ANIM_WALK_MEDIUM,-1,0x1)
Character.edit_action_parameters(SCORPION,0xD,File.SCORPION_ANIM_WALK_FAST,-1,0x1)
Character.edit_action_parameters(SCORPION,0xF,File.SCORPION_ANIM_DASH,-1,0x1)
Character.edit_action_parameters(SCORPION,0x10,File.SCORPION_ANIM_RUN,-1,0x1)
Character.edit_action_parameters(SCORPION,0x11,File.SCORPION_ANIM_RUN_BRAKE,-1,0x1)
Character.edit_action_parameters(SCORPION,0x12,File.SCORPION_ANIM_TURN,-1,0x1)
