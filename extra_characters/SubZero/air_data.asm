// Original Sub-Zero air acting; native physics/input/callbacks unchanged.
// -1 retains actual original commands, including measured phase flags.
// TransN/Root2 spans and mixed tree orders are validated independently.
// Shared JumpSquat14/15 uses one body file; source3/4 takeoff hold.
Character.edit_action_parameters(SUBZERO,0x13,File.SUBZERO_ANIM_RUN_TURN,-1,0x40000001)
Character.edit_action_parameters(SUBZERO,0x14,File.SUBZERO_ANIM_JUMP_SQUAT,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x15,File.SUBZERO_ANIM_JUMP_SQUAT,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x16,File.SUBZERO_ANIM_JUMP_F,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x17,File.SUBZERO_ANIM_JUMP_B,-1,0x80000001)
Character.edit_action_parameters(SUBZERO,0x18,File.SUBZERO_ANIM_AIR_JUMP_F,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x19,File.SUBZERO_ANIM_AIR_JUMP_B,-1,0x80000001)
Character.edit_action_parameters(SUBZERO,0x1A,File.SUBZERO_ANIM_FALL,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x1B,File.SUBZERO_ANIM_FALL_AERIAL,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x1F,File.SUBZERO_ANIM_LANDING_LIGHT,-1,0x00000001)
Character.edit_action_parameters(SUBZERO,0x20,File.SUBZERO_ANIM_LANDING_HEAVY,-1,0x00000001)
