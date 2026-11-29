// Safe pre-integration/default fallback. The explicit appender profile emitter
// replaces this generated copy only AFTER ordinary source patching completes.
if !{defined __EXTRA_SRAM_LAYOUT__} {
define __EXTRA_SRAM_LAYOUT__()
constant EXTRA_SRAM_BANKED96(0)
constant EXTRA_SRAM_LAYOUT_HI(0)
constant EXTRA_SRAM_LAYOUT_LO(0)
}
