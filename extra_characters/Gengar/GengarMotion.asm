// Small presentation-only scripts. Keep native gameplay flags/timing and the
// universal ground-jump cue without grounded running/jumping dust effects.
scope Motion {
    TURN_RUN:
    dw 0x0800000C                              // after frame 12
    dw 0x58000001                              // native turn-run motion flag1
    dw 0x5C000001                              // native turn-run motion flag2
    dw 0x00000000                              // end

    GROUND_JUMP:
    dw 0x3800005F                              // generic jump SFX (not a voice)
    dw 0x00000000                              // end; no grounded dust emitter
}
