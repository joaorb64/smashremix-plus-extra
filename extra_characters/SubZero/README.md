# Sub-Zero - actual MK4 mesh and owned specials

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
balance defaults. The bounded lifecycle checkpoint `ef4160b` preserves those
values and rejects late/foreign callbacks, duplicate releases and stale cleanup.
Other attacks and throws remain inherited.

DownB now has an original low Slide:40ticks, launch6, physical10damage boot
window6..17, facing-local ground speed42, native friction and brake18. Native
physics applies facing and floor angle once. Air DownB is a finite20tick whiff;
floor loss ends the Slide contact/speed and enters that whiff. UpB is an original
physical rising-palm Smash recovery, not an MK4 move/motion claim:38ticks,
launch6 at horizontal13 times facing/vertical60, physical9damage window8..13,
then native helpless and a20tick landing. Actual maximum jumps is consumed after
native SetAir; genuine landing resets the jump byte. No armor or ECB changes.

The new six editable Actions and native clips extend the exact three original
clips. Body/native profile/rest/UVs/pixels and all original shader defaults,
including four retained unused materials, remain unchanged. No source animation
was supplied with the selected OBJ. The Midway N64 manual names Slide; these
animations and timings are authored Smash adaptations.

The actual-body front/side comparison is
`artifacts/subzero/mk4-reviews/20261126-025935/source-vs-fitted.png`.
Accepted native-unlit source-motion previews are:

- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-ground.gif`
- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-air.gif`

Actions `SUBZERO_ICE_SHOT_GROUND` / `SUBZERO_ICE_SHOT_AIR` span 0..44 at 60 Hz,
nonlooping, with `ICE_RELEASE` at 16. These GIFs show the saved textured body and
skeletal motion, not live projectile or frozen-victim behavior. They supersede
all procedural-body previews, including the corrected November 25 casts.

Reviewed actor-only physical-special studies are under
`artifacts/subzero/specials/specials-v4/`: `subzero-slide-ground-side.gif`,
`subzero-usp-ground-side.gif`, `subzero-usp-air-side.gif`,
`subzero-slide-air-whiff-side.gif` and `subzero-landing-special-side.gif`.
Native travel/terrain/projectile behavior is omitted. The matched source scene
SHA is `c27be5294707450bd1fc09dba32980a7ada6b58c2785cfe21502393f8f222504`;
stage `artifacts/subzero/exports/20261126-212824-122615/staged` passed19file,
741face/32tile, contact, sole/floor, readback and40pixel camera proofs. Baseline
rigid joint seams remain a later fit/presentation pass.

## Build and remaining gates

```powershell
& .\scripts\build-subzero.ps1
```

Invoke directly from the current PowerShell host. The wrapper uses the existing
locked environment and shared lease, two threads and below-normal priority.
Routine export reads the saved actual-mesh scene; procedural source fallback
is disabled. Source/model/main/animations/projectile/events/dependencies install
as one hash-checked set with rollback. `-SkipExport` compiles matched inputs.

Current matching capture `artifacts/subzero/builds/20261126-214216-883973/`
passes38focused checks (27native/11data), all12exact processed resources,
body/HUD/32tiles/Freeze and native boot/CRC proofs. Scoped fighter ID`0x4D`, ROM
SHA-256 `b8bfb8faa3573e02420f586c6cade2c020ad4cfa49a15b88970deb9b5dd0d31e`,
CRC `0009C1AE / EE8A014B`. The prior lifecycle-only capture remains historical;
see `docs/subzero-validation.md` for exact symbols, source history and boundaries.
Older procedural-body ROMs are superseded visual candidates. No live emulator result is claimed. Manual selection/spawn, hit /
freeze, shielding, reflection, absorption, interruption and lifecycle checks
remain pending. Broader custom attacks, throws, authentic voice, portrait/stock
art replacement and presentation polish remain later work.
