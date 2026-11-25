# Sub-Zero ice-shot validation

November 25, 2026. First custom Neutral B with a real freeze-status integration
and original saved cast/recovery. Offline checks and corrected animation previews
pass; no emulator gameplay has been observed.

## Source and matched export

The original temporary masked-ninja mesh, native 26 rest contract and idle are
preserved:860 triangles / 67,136-byte model; 1,028-byte idle with unchanged SHA
`e4d398a0bcb07600c83cd66eb2888940a0b102e37b7e9b3ccf95511207e36e24`.
Current scene SHA:
`cbc972c3a62b877cd81757008cd06cddbe78f709605fad62493496660a1fa508`.

Main is now 2,004 bytes: a real `${FILE_6}` dependency makes the 288-byte ice bank
resident. Source, main/model, three animations, projectile, marker constants and
both dependency lists install together with hash validation/rollback. Full
vertex evidence stays ignored; compact manifest retains hashes/statistics.
Final author/export evidence: `artifacts/subzero/exports/20261125-232149-354599`.

## Move and freeze

- Ground/air Neutral B 44 frames; release 16; 8 damage; fixed 60 knockback; speed 75;
  projectile life 60. Zero knockback scaling/base 60 exceeds Freeze's 43.75
  single-hit threshold at 0%. These are reversible tuning defaults.
- Existing `extra_imports/Freeze.asm` intercepts actual damage, then installs
  its frozen update/physics/input lock. Vanilla damage-type5 alone is unfinished.
  Its formula `6 * damage + floor(previous_percent/2)` gives 48 frames at 0%,
  before mashing. Its 250-frame cap, later-hit/fire rules, captured-target
  exclusion, 60-frame thaw immunity, spawn reset, shatter and cleanup remain used.
- Release is consumed before allocation, including pool failure. Landing and
  platform departure retain frame/event progress. No persistent victim or
  original-owner pointer is kept. Other gameplay remains native Falcon.
- Native `0x80167C04` is `wpMapTestAllCheckCollEnd(GObj*)`, using the common swept
  map service. `0x80168A14` is the true reflector callback using the reflecting
  owner and Remix's reflector patch. Knuckles' bypass concerns repurposing it
  as a *clang* callback. This crystal has no independent spin phase requiring
  Blitz's rotation-preserving wrapper. Shield/clash/absorb removal stays native.

Primary ABI references inspected: [wpmap.c](https://github.com/VetriTheRetri/ssb-decomp-re/blob/master/src/wp/wpmap.c),
[wpfoxblaster.c](https://github.com/VetriTheRetri/ssb-decomp-re/blob/master/src/wp/wpfox/wpfoxblaster.c),
[wpmain.c](https://github.com/VetriTheRetri/ssb-decomp-re/blob/master/src/wp/wpmain.c).
Inspection copies remain ignored in `artifacts/subzero/research`.

## Corrected GIFs

Actual saved Actions: `SUBZERO_ICE_SHOT_GROUND` / `SUBZERO_ICE_SHOT_AIR`, 0–44
at 60 Hz, nonlooping. Gather through 12; palm thrust/release 16; recoil 20;
recovery 28–44. The first preview revealed accumulated transforms from evaluating
a partially keyed Action during IK and was rejected before any ROM build.

The fix solves with animation detached, resets/evaluates rest each frame,
caches bases and then keys them. Endpoint matrix error 0; evaluated-key error
at most 1.2e-7; maximum grounded foot drift 1.76 cm; release hands reach intended
forward chest-height targets. These checks and mesh/rest-rig/idle preservation
run before saving fresh candidates; older source backups remain ignored.

Current accepted rough previews:

- `artifacts/subzero/previews/20261125-232211/subzero-ice-shot-ground.gif`
- `artifacts/subzero/previews/20261125-232211/subzero-ice-shot-air.gif`

Manifests pin the scene hash and confirm no source save/change. They show
skeletal motion only: projectile, collision and frozen-victim effects are not
rendered. Malformed231823 previews are explicitly superseded.

## Current capture and checks

The scoped build passed in 113.1 seconds:

```powershell
& .\scripts\build-subzero.ps1 -SkipExport -TimeoutMinutes 12
```

Capture: `artifacts/subzero/builds/20261125-232308-459/`, with matching ROM,
symbols, logs and metadata. ROM is65,536,000bytes; fighter `0x4D` for this set.

- ROM SHA: `65c62ef893b27b7a4081ab4aba9f49e974e5cf6164296960c4b072293e542340`.
- Symbols SHA: `42e2fb640a56b5a7cd88fd771913fc851eec294515286696af1d7c93d296a372`.
- Independently matched CIC-6103 CRC: `000373A0 / B65BC1F6`.
- `ice-verification.json` confirms compiled ground/air animation bytes,
  callbacks/empty commands/flags, projectile file `0x1551` and main residency,
  three installed Freeze hooks, texture bank `0x1555`, native bootcode/entry,
  loader/heap/DMA prerequisites. It does not run/certify the separate MIPS suite.

Sixteen checks passed in this separate explicit captured-ROM invocation:

```powershell
$env:SUBZERO_ICE_ROM = (Resolve-Path artifacts/subzero/builds/20261125-232308-459/ssb64asm_extra.z64).Path
$env:SUBZERO_ICE_SYMBOLS = (Resolve-Path artifacts/subzero/builds/20261125-232308-459/logfile.log).Path
& .venv\Scripts\python.exe scripts/heavy_resource.py --task 'SubZero compiled ice checks' --timeout 180 -- .venv\Scripts\python.exe -m unittest tests.test_subzero_ice tests.test_subzero_package tests.test_subzero_install -v
```

The bounded runner executes captured MIPS instructions/delay slots: release
consumption/skipped frames, constructor/two facings/allocation failure,
transitions/lifetime, actual native reflector, stage-wrapper ABI, real Freeze
hook installation,0%-damage routing/rejections, frozen entry/input lock,
mash timing and thaw. Native animation/status services, effect allocation,
overlap/stage geometry are explicit boundaries. Full native contact-dispatch
owner/team transfer is retained, not claimed simulated by the reflector test.
Format/marker/resource/hash and whole-set rollback checks complete the 16.

The audit initially looked up native file6 at array index 6; it was corrected
to the native one-based slot's array index 5, with no ROM/export change. The
final resource audit passes. Canonical InputDelay/source hashes are preserved;
heavy work used the existing lease, two threads and below-normal priority.
The slot was explicitly released. No dependencies, shared freeze edits or
emulator use. The 220624 model-only ROM is superseded.

## Manual gates

- Select/spawn; ground/air Neutral B in both directions.
- Verify actual 0% freeze, mash escape, expiry and later-hit/fire behavior.
- Check shield, reflection/owner transfer, absorption, clash and walls.
- Check interrupted casts, landing/departure, allocation limits, frozen death /
  respawn and tag changes without stale effects or duplicate releases.
- Assess cast readability, timing, approximation and balance before polish.

These results remain unobserved. Authentic model/voice sources, slide and the
remaining custom kit are later work.
