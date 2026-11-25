// Rodman first-pass visual baseline on the native Captain skeleton.
// Combat/animations are inherited. Basketball/dunk/rebound/fire mechanics pending.
include "./falcon_runtime.asm"
Character.table_patch_start(crowd_chant_fgm, Character.id.RODMAN, 0x2)
dh 0x02B7
OS.patch_end()
