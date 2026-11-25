# Skellington throw direction correction, 2026-11-24

The wrapping throw animations and the smash pass are preserved. This correction
swaps only the forward/back native release values: forward uses1, back uses2.

The release routine passes a damage-facing value into the victim's damage
initializer. For this45-degree throw, horizontal launch velocity has the
opposite sign. The previous checks verified the release argument but stopped
before the actual velocity calculation, so they accepted reversed launches.
The native [damage initializer](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftcommon/ftcommondamage.c)
provides the authoritative sign convention.

`test_skellington_back_throw.py` now reads each release flag from the compiled
ROM and executes native throw update0x8014A0C0, victim release0x8014AFD0 and
damage initialization0x80140EE4 through the actual X/Y velocity stores.
Forward must launch with the thrower's facing; back must launch opposite it.
Both facings are exercised. Position/stage services, stale damage and positive
knockback magnitude are explicit boundaries; the release/sign math is not
stubbed. Existing tests retain one-time release, frame26,10damage and hand
attachment checks.

Delivered ROM: `C:/Users/jack/Downloads/Skellington-Throw-Directions-20261124.z64`.
SHA-256: `75E4B4405513320577C28E218EF569308F1C2A23723AA257134C64B2E53DFEB1`.
Immutable capture: `artifacts/skellington/builds/20261125-020452-019-Skellington/`.
Matching symbols SHA-256:
`FEE83D2105375870285887A50E02293DEFFC3B4BB68C24A8DAE4E7AFF8981F2A`.

The new physical-velocity regression fails all four direction/facing cases on
the previous ROM and passes all four on the corrected ROM. All41 compiled
checks and51 Python checks pass; encoded audio and identity asset checks pass.
The entire ROM is byte-identical to the previous version except for the two
release-command bytes. Its checksum header, all67 other generated outputs,
Blender source, animations, smash attacks, model, voices and native InputDelay
are unchanged.

Detailed local evidence remains in ignored
`artifacts/skellington/throw-direction-20261124/`.

No Blender edits, asset changes, physics changes, new dependencies or emulator
operations are part of this correction. Heavy jobs use the shared exclusive
resource lock with two CPUs and BelowNormal priority, releasing between phases.
