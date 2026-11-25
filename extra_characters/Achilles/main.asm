// Achilles first-pass visual baseline on the native Captain skeleton.
// Visible spear/shield are props; inherited native attack hitboxes remain.
// Damage anger/scaling, shield reflection and charging spear are pending.
include "./falcon_runtime.asm"
Character.table_patch_start(crowd_chant_fgm, Character.id.ACHILLES, 0x2)
dh 0x02B7
OS.patch_end()
