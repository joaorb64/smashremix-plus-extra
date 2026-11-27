// Original heavy classic-Mundo movement, native input/physics/events unchanged.
// -1 keeps the exact original movement/footstep/Turn command pointer.
// Ordinary flag1/native25 body + constant unused source helper29; no TransN.
Character.edit_action_parameters(DRMUNDO,0x0B,File.DRMUNDO_ANIM_WALK_SLOW,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x0C,File.DRMUNDO_ANIM_WALK_MEDIUM,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x0D,File.DRMUNDO_ANIM_WALK_FAST,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x0F,File.DRMUNDO_ANIM_DASH,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x10,File.DRMUNDO_ANIM_RUN,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x11,File.DRMUNDO_ANIM_RUN_BRAKE,-1,0x00000001)
Character.edit_action_parameters(DRMUNDO,0x12,File.DRMUNDO_ANIM_TURN,-1,0x00000001)
