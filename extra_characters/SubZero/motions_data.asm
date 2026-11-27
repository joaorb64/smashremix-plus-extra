// Original guarded Sub-Zero acting; native physics/input/events retained.
// -1 preserves actual inherited footstep/Turn command pointers.
// Ordinary flag1: body4..28 plus constant unused compatibility29; no TransN.
Character.edit_action_parameters(SUBZERO,0x0B,File.SUBZERO_ANIM_WALK_SLOW,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x0C,File.SUBZERO_ANIM_WALK_MEDIUM,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x0D,File.SUBZERO_ANIM_WALK_FAST,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x0F,File.SUBZERO_ANIM_DASH,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x10,File.SUBZERO_ANIM_RUN,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x11,File.SUBZERO_ANIM_RUN_BRAKE,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x12,File.SUBZERO_ANIM_TURN,-1,0x00000001)
