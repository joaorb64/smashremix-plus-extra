// DrMundo first-pass visual baseline on the native Captain skeleton.
// Combat and animations are inherited pending DrMundo-specific move passes.
// Neutral B currently remains the donor move; cleaver/regeneration is NOT implemented.
include "./falcon_runtime.asm"
// Preserve a neutral generic name placeholder and mute the inherited crowd chant.
Character.table_patch_start(crowd_chant_fgm, Character.id.DRMUNDO, 0x2)
dh 0x02B7
OS.patch_end()
