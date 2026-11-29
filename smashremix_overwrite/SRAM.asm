// Explicit opt-in profile, emitted by the existing appender after source generation.
include "ExtraSRAMLayout.asm"
if EXTRA_SRAM_BANKED96 {
    include "SRAM96.asm"
} else {
    include "SRAMLegacy.asm"
}
