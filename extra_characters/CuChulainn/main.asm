// First-pass native-compatible model baseline. Combat is still inherited.
include "./falcon_runtime.asm"
Character.edit_action_parameters(CUCHULAINN, Action.Idle, File.CUCHULAINN_ANIM_IDLE, -1, 0x1)
// Required next mechanics: Gae Bulg spear attack and Down B mounted chariot.
// The spear/shield meshes are visual attachments; no weapon mechanics implied.
// Native Falcon combat is a temporary compatibility baseline only.
