# Sub-Zero - actual MK4 mesh and ice shot

The editable `subzero.blend` uses the actual **Mortal Kombat 4 Nintendo 64
Scorpion mesh**, adapted to Sub-Zero as the user requested. The supplied **MKX
Mobile Klassic Sub-Zero** archive is the visual guide for the blue/black costume,
mask and subdued eyes; its geometry is not imported. See `sources.json` and the
two source locks in `scripts/subzero/` for exact variants, hashes and credits.

All 621 original faces and their UV detail remain represented. Native texture
row clipping produces 741 triangles; the 198,352-byte model contains 32 unique
RGBA16 diffuse payloads (121,216 bytes), each at most 4 KB. Source pixels are not
downsampled. The native 26-joint rest rig, idle and both saved ice-cast Actions
are byte-for-byte preserved through body replacement. Original archives and the
rejected procedural body remain in ignored evidence storage.

## Neutral B and previews

Ground and air Neutral B use an original native ice crystal and saved cast /
recovery Actions. Existing `extra_imports/Freeze.asm` supplies real frozen
status, input lock, ice block, mashing/thawing, later-hit handling, spawn reset
and post-thaw immunity. No shared freeze code or resource check was weakened.

First tuning: 44-frame cast, release 16, 8 damage, fixed 60 knockback, speed 75,
60-frame projectile life. Freeze lasts 48 frames at 0% before mashing, scales
with percent, caps at 250 and gives 60-frame thaw immunity. These are reversible
balance defaults. Other attacks, throws and specials remain inherited.

The actual-body front/side comparison is
`artifacts/subzero/mk4-reviews/20261126-025935/source-vs-fitted.png`.
Accepted native-unlit source-motion previews are:

- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-ground.gif`
- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-air.gif`

Actions `SUBZERO_ICE_SHOT_GROUND` / `SUBZERO_ICE_SHOT_AIR` span 0..44 at 60 Hz,
nonlooping, with `ICE_RELEASE` at 16. These GIFs show the saved textured body and
skeletal motion, not live projectile or frozen-victim behavior. They supersede
all procedural-body previews, including the corrected November 25 casts.

## Build and remaining gates

```powershell
& .\scripts\build-subzero.ps1
```

Invoke directly from the current PowerShell host. The wrapper uses the existing
locked environment and shared lease, two threads and below-normal priority.
Routine export reads the saved actual-mesh scene; procedural source fallback
is disabled. Source/model/main/animations/projectile/events/dependencies install
as one hash-checked set with rollback. `-SkipExport` compiles matched inputs.

Current actual-body ROM:
`artifacts/subzero/builds/20261126-030458-009/ssb64asm_extra.z64`, scoped fighter
`0x4D`, SHA256 `cf73c296dcaa2f541f62f07cfb3b7784793bdbcdb22bb5fa142adf7124786b75`.
Full body/32 diffuse payloads, freeze resources, boot/CRC audit and 17 separate
focused/captured-code checks pass; see `docs/subzero-validation.md` for boundaries.
Older procedural-body ROMs are superseded visual candidates. No live emulator result is claimed. Manual selection/spawn, hit /
freeze, shielding, reflection, absorption, interruption and lifecycle checks
remain pending. Slide, broader custom attacks, authentic voice, portrait/stock
art replacement and presentation polish remain later work.
