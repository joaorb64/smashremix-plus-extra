// First-pass native-compatible model baseline. Combat is still inherited.
include "./falcon_runtime.asm"
Character.edit_action_parameters(ZANGIEF, Action.Idle, File.ZANGIEF_ANIM_IDLE, -1, 0x1)
// REQUIRED identity follow-up: real Spinning Piledriver and Double Lariat.
// Native Falcon combat is a temporary compatibility baseline only.
