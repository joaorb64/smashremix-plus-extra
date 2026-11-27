# Skellington forward curled-hill entry candidate

November 27, 2026. The reviewed v2 matched package is installed. Scoped capture
`20261127-024946-026-Skellington` assembled successfully in 140.8 seconds and
is **offline-qualified**: all 47 captured native cases, 59 data checks,
68 compiled resources and 64 animation bindings pass. Corrected fixture checks
ran against the same immutable ROM; no runtime or resource changes were needed.
No emulator or GPU result is claimed. The original fighter is preserved in Git
and in the exact 97-file backup at
`artifacts/skellington/exports/entry-stage-v2/baseline-package`.

The user's direction is two tentative forward steps near the hill crest while
the curl rolls forward, then disappears downward and inward. The selected
reversible v7 option uses the actual saved Kingdom Hearts II body, unchanged
native rig/profile, original 65 Actions and a new original hill prop. It keeps
the 60-tick endpoint, spawn anchor, existing native entry lifecycle and original
menu ENTRY. It does not make the scenic prop a physical gameplay platform.

## Reviewed animation and geometry

The complete source and packed body/prop sequences were reviewed, including all
63 packed PNGs and all three encoded native GIFs. These are model-space offline
previews with temporary guides, not game footage:

| View | Preview |
| --- | --- |
| Camera-facing reference | [Native GIF](../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-front-native.gif) |
| Profile reference | [Native GIF](../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-side-native.gif) |
| Angled reference | [Native GIF](../artifacts/skellington/curled-hill-study-20261126/v7-fuller-option/curled-hill-three-quarter-native.gif) |

The actor is 10,304 bytes, SHA-256
`71b69f295c5b4d9f8ec852b5757c30ddff72ad71143aed845b0fc9738b9b414a`.
Its separate editable scene is
`b57a962d721739022ca94a2e3b924a94159597458b1fbb6285a003be5cf89260`;
the original scene stays
`9da84acff6294be68c82cd4309fc992a25a5d9002d6c19b397c1dc682822c659`.
All 68 original exported fighter outputs are raw-identical in both reviewed
stages. Only the two declared profile-identity metadata files differ between
stage v1 and portable v2; scenes, runtime and native resource bytes are exact.

All 3,502 body faces, 61 integer poses and actual saved source are matched.
The integer packed boot/hill minimum is −1.380747 native. The stronger 864-clock
test includes 1/16 subdivisions and both sides of each half-frame switch:
nearest-pose selection has minimum −1.790010 and maximum planted-foot gap
+1.383717 native, inside the unchanged ±2 model-native guard. The actor remains
fractionally interpolated. Floor selection fails at −2.968047 and is retained
as a negative control. Source IK residual is about 3.201e-7 m. All ten tracked
coil material rows roll CCW while traveling forward; static winding alone is
not treated as proof of rolling direction.

## Qualified native preparation

The immutable hill remains separate from the unchanged 247,808-byte body. It
has 132 unique source faces and 264 submitted oriented triangles, using exact
forward/reverse TRI2 pairs. Both native cull bits are preserved. All 11,224
cached positions and UV/RGBA bytes are retained; size is **251,216 bytes**, SHA
`64d5054ee973afbadbac0c9362f96a12534af81cc6de127361b4049e4c2a4398`.
Each visible draw needs 64 bytes from the actual graphics arena, not a reused
mutable per-actor vertex buffer.

Actual native Master setup, recursive DObj traversal, cached matrix submission,
material/fog paths and the unchanged owned head/hand display callback execute
in the context probe. All 3,502 body triangle states and the final state seen
by the next actor are exact against baseline; matrix depth returns to zero.
Uncached native matrix calls verify actual ROOT4 Y=444.75 and exact inverse
cancellation. The supplied kind28 TopN fixture uses native Q8 scale, not ideal
float scale: requested 1.0499999523 becomes 1.046875. Its native-reference error
is at most 5.685e-14; the retained ideal-float difference is 1.581226 native.
The live loaded prefix kinds still require the captured/manual checks. A
read-only primary constructor audit provides the concrete route: native
[ftManagerMakeFighter](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/ft/ftmanager.c)
creates TopN/common parts with kind 0x4B and allocates FTParts for every nonnull
joint. A NULL display becomes modelpart ID −1, without automatically marking
the root hidden or texture-disabled. The actual kind75
[lbCommonFighterPartsFuncMatrix](https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/lb/lbcommon.c)
selects the same native TRS/Q8 routine for a scaled unlocked part, or the
unscaled TRS routine for scale1. This source audit is distinct from execution
of the complete loaded-prefix callback.

The complete owned wrapper preserves caller GPR/FPU32/HI/LO/FCSR before native
delegation and after pointer cleanup, compared with the original callback. Ten
entry/head/scare/taunt/menu cases, recursive drawing, failure/foreign ownership,
four-port begin resets and the original initializer's head reset pass. The
inner entry continuation rejoins 0x8013DD68 with its original stack/context.

The saved-source exporter reads actual mesh faces, palette and 4,148 evaluated
shape-key positions. A first Windows case-insensitive filename collision is
preserved as an invalid export; the corrected export checks the actor at
`animations/ENTRY_HILL.bin` and prop at root `entry_hill.bin` after all writes.
Profile identity pins LF-normalized content and exact JSON values while retaining
the original raw SHA as provenance; EOL conversion is accepted and value changes
remain rejected.

## Fresh capture gates

The installed stage binds only battle E0/E1 to ENTRY_HILL; menu index 0xA keeps
the original ENTRY. File6 and its Tag Team preload are explicit. A single new
main dependency footer must add exactly four processed bytes: its former last
successor changes, the new word is FFFF0000, and its external dependency resolves
once to the captured own File6. The existing HUD palette promotion is derived
separately below; every other relocation word and both complete chains are
checked exactly.

The standard locked build captures raw inputs, processed package, File.asm,
donor support, export report, matching ROM/symbols and canonical InputDelay.
Completed verification comprises the 41 prior native cases, six new entry cases,
all **68 resources / 64 animations**, exact source actor/prop sizes and hashes,
the precise main footer and common boot/CRC audit. The prior-native fighter
comparison against the captured Scorpion baseline also passed. The five suites
contain 5 humanoid, 27 runtime, 3 smash, 6 back-throw and 6 entry cases. Data
discovery reports 106 total with 47 capture-only skips: 59 actual data checks
plus the separately executed 47 native cases give 106 unique checks.

`entry_native_files.py` executes actual recursive native GetFileSize, main heap
request/load, pointer relocation, FTData setup and status lookup. Only DMA,
existing VPK decoding, the general allocator and unrelated particle allocation
are service boundaries. The fixture maps exactly the requested heap and the
captured named writable file table; no hidden extra allocation is supplied.
The immutable Scorpion ABI smoke passed first. The fresh captured own loading
case and corrected initializer/audit checks also pass as described below.

The first captured native-loader case already passes against **actual own ID
0x4D**, Main **0x154F**, body **0x1550**, File6 hill **0x1551** and shield
**0x1552**. Actual native GetFileSize requests **542,992 bytes** for nine unique
resident files. The real relocation/load consumes exactly that requested block;
its end equals the allocated end, with no extra fixture capacity. All native
file pointer fields and all 61 hill pose pointers resolve correctly. See
`entry-native-files.json` in the immutable capture.

The first prior/new suites exposed four fixture issues, preserved with original
helpers and SHA receipts under `first-failed-fixtures`. The old entry fixture
did not map the new exact 128-byte compiled private cache. The genuine TopN DObj
already existed at GObj+0x74, but its constructor-required FP+0x8E8 link was
missing before actual SetAir, whose instruction writes TopN+0x24. The Fright
fixture inferred attributes from `len(main)-0x348`: the footer shifted that
address to a **44.0 walk-duration field** instead of actual FTData+0x60's size
**1.0499999523**. Both original collision Boolean expectations remain intact.

The independent footer checker also omitted the existing HUD processor's
precise palette promotion: FTSprites+4 at **0x3A4** moves from internal to
external references, linking 0x3A0→0x3A4→0x3A8. Its exact new array target is
**248,048**, derived independently from the original 247,808-byte character
plus six 32-byte palettes/eight-byte pads. Ten native array pointers follow.
The corrected checker reconstructs only that promotion and the one footer,
then compares both complete chains and every relocation word. It does not
mask unrelated data. The candidate runtime/resources have not changed for
these fixture corrections; the original logs and first failure receipts remain.

Current capture ROM SHA-256:
`391ac75ff1a9652ec2c266472bf6e0b45f1135e9ccbc0fe1a91427e37ca1e970`.
Symbols SHA-256:
`0914647ee337a02a4d8525d897ce780f09cf7a4d7953775aace3a4a2b35d0c47`.
Captured fighter ID is **0x4D**, CRC **FFB0C1CD / 4C024E58**.

The canonical-only routine export passed in 29.7 seconds at
`artifacts/skellington/exports/entry-20261127-030824-f2f0j9ue/package`.
All **104 protected inputs** are raw-identical across that fresh export, the
installed package and immutable capture, with **zero metadata exceptions**.
This uses the saved canonical secondary scene and authoritative package runtime,
without ignored study paths. `root-portable-proof.json` records every identity.
Reproduce through the ordinary default entry-aware pipeline:

```powershell
.venv/Scripts/python.exe scripts/skellington_pipeline.py
```

`finalize_entry_capture.py --capture <capture>` checks the executed helper and
log hashes, exact counts, immutable ROM/symbols, loader allocation, resource and
boot receipts and every raw portable input before updating build/latest status.
It preserves `build.assembled.json`, original failed receipts and fixture copies,
and writes `entry-qualification.json`. The historical PREINSTALLDRAFT comment in
the compiled runtime header predates installation; its qualified bytes remain
unchanged rather than rebuilding for a comment.

Live camera framing, GPU display, four-player/scene memory competition, repeated
entries/respawns and normal head/hand effects remain manual checks. Missing live
acceptance does not block these independent captured/offline gates or later
character passes. The package's [study record](../extra_characters/Skellington/ENTRANCE_STUDY.md)
retains failed candidates, source provenance and primary native references.
