// First-pass native-compatible model baseline. Combat is still inherited.
include "./falcon_runtime.asm"
Character.edit_action_parameters(SUBZERO, Action.Idle, File.SUBZERO_ANIM_IDLE, -1, 0x1)
// REQUIRED identity follow-up: Neutral B must create an ice projectile with
// real freeze/hit behavior. Native Falcon Punch is a temporary baseline only.
