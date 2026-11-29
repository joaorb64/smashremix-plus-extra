# Rodman private common-math mapping V10

V9 actually failed after23.4 seconds,12 entry rows and four stale controls.
Its real body-loader status store and effect-request checks passed before the
retained original GFX command entered native position calculation. The saved
fault is PC800C7844, RA800ECE10. The native call at800ECE08 is `0C031E10`,
calling `lbCommonSin`800C7840 from `gmCollisionTransformMatrixAll`800ECDE4.
The cached primary collision source at29–44 names its six Sin/Cos calls.

The old generic battle mapping subtracts80084800 at800C7844 and reads the
ASCII word `6F66663A` (`off:`). The captured ROM's ovl0 mapping instead
subtracts80084620 and yields `C4245E60`, the actual native `lwc1` instruction.
The capture remains ROM `8a1d9287…` / symbols `20b43c89…`; neither is rewritten.
This is an address-routing defect, not evidence for emulating an ASCII opcode.

New `crouch_native_lookup_v10.py` permits only three read-only ranges, all
with captured whole-range SHA guards:

| Native range (exclusive end) | Role | ROM delta |
| --- | --- | --- |
| 800C7840–800C793C | Complete Sin and Cos functions | 80084620 |
| 800D4CA0–800D5CA0 | 1,024 Float32 lookup entries | 80084620 |
| 800D5E60–800D5E6C | Factor, quarter-turn and Cos factor | 80084620 |

Cached primary `primary-lbcommon.c` SHA `7e55835f…` identifies Sin at320–337,
Cos at339–356 and Tan beginning358. Tan is excluded. Function entry/return,
literal loads and the actual matrix caller are independently word-guarded.
No resident mapping or unrelated code/data range is broadened.

The new source player's `TiltRom` adds these ranges before the unchanged V9
fallback. The new captured player wraps its own context's exact ROM class,
so every inherited mapping remains its fallback; the actual ROM byte string
must be identical. Its future complete75 capture still requires the original
full23-File checks. No baseline capture projection supplies new resources.

The original V9 AV/effect support is imported unchanged. This preserves the
actual four-word/16-byte GFX parser, real status59 store observation, real
resource index, exact FGM73 submission and native effect13 handling. The
declared empty headless cosmetic pool remains a fixture environment, not
live effect residency or GPU acceptance. The native Sin/Cos instructions and
lookup loads run normally: no angle, float, matrix, position or result trap,
status injection, callback replacement or clock alteration is introduced.

Only five new helpers plus this document are prepared. Original111 helpers,
337 inputs, production138, canonical63, source29/native20 and all23 physical
payloads remain exact. The first root job must freshly pass40 entry samples,
stale4 and AV3/effect5 controls. Fresh243 and full1690 follow only their real
same-helper prerequisites. All V10 entry/smoke/full/compiled positives remain
unset. Model/source/package/shared interpreter files remain untouched. The
worker checked captured bytes, primary text, inherited-map/AST preservation
and corruption controls only; it did not execute native code or heavy jobs.
