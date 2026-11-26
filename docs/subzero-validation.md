# Sub-Zero actual MK4 body and ice-shot validation

November 25, 2026. First custom Neutral B with a real freeze-status integration
and original saved cast/recovery. Offline checks and corrected animation previews
pass; no emulator gameplay has been observed.

## Bounded ice-cast lifecycle correction

This correction is separate from new Slide/recovery tuning. The exact current
MK4-derived body/texture package, native profile, three saved Actions and their
three exported clips, ice bank, move timing/velocity/damage and shared Freeze
implementation remain unchanged. All11 matched source/export hashes pass;
the saved source SHA remains
`2e9e60c4bb20c03ad7064a2711aadc063f3db3fd423b8676da43ab657138f7a0`.

The original captured actual-body ROM below reproduces five genuine lifecycle
failures in seven focused cases: initial0 prematurely enters Wait; a late cast
callback emits ice during Hurt34; stale cleanup clears a new motion flag; a
late departure really calls native SetAir on the new status; and a foreign
fighter callback changes its state. Two legitimate paths pass: actual native
SetAir/SetGround preserve release/frame/adjacent bytes, and normal owned
cleanup runs after native SetStatus has already written the new action.
Evidence remains in the original capture as
`native-lifecycle-reproduction-tables.{stdout,stderr}.log` and JSON.
The earlier `native-lifecycle-reproduction` errors were an unmapped declared
native direction table, corrected with exact initialized per-port direction,
FGM, hitlag and DI arrays. No code/RAM blanket or native reset bypass is used.

The bounded source correction guards actual fighter/current cast/reciprocal
GObj and an owned callback marker, distinguishes valid initial0 from terminal0
after a positive tick, and guards late physics/kinetic callbacks. Cleanup
consumes its marker once and follows the real native new-status-first order.
A stale cleanup during a same-kind new cast leaves its fresh release latch
intact; native cast-to-cast entry initializes the new fields itself. The original
44tick duration, release16, damage8, speed75, lifetime60 and actual Freeze
behavior are preserved. No new animation/export is needed for this fix.

The existing scoped build entry now captures raw `source-inputs/`, processed
`package/`, `File.asm`, symbols, its own `freeze-textures.bin` and test hashes.
The audit uses those captured inputs and requires the captured Freeze bank;
it never falls back to another character's shared build. All six processed
owned resources are compared exactly, in addition to the existing source/HUD,
32diffuse-payload, cast/weapon/residency/Freeze and native boot/CRC proofs.
Source-only discovery currently25 cases:8 pass,17 captured-only skips.
Fresh capture `artifacts/subzero/builds/20261126-205206-192563/` passes25/25
focused checks (17native and8data), six exact processed owned resources,
32diffuse payloads/body/HUD, ice/freeze residency and native boot/CRC checks.

- ROM `ssb64asm_extra.z64`, fighter ID`0x4D`, SHA-256
  `6e59515d1ec6a29ad8162401024ea912a4d106802b9b919f783518574695a177`.
- Matching `logfile.log` SHA-256
  `ba85e90800e31b249c0955da9f8cdfda83d6a37e429d2dc46cf95b22acd5586a`.
  CIC6103 CRC`000F00DC / F8FC23C8`.
- `focused-tests.stderr.log` records all25 checks. Lifecycle test source SHA is
  `b53ec55509ee918266a3755803f5ad42721f99cdc04514bf96a0916716c8a786`.
  `ice-audit-file-alias-corrected.{stdout,stderr}.log` and JSON retain the final
  audit/checker hash. Initial `ice-audit.stderr.log` failed only because the
  verifier expected `SUBZERO_ICE_SHOT`; actual captured `File.asm` correctly
  declares `SUBZERO_FILE_ICE_SHOT`. The corrected exact inventory also proves
  that ID equals the actual native file_6 slot; no resource is skipped.
- Raw body/scene/all three clips/ice bank/move data/reqlists remain byte-exact;
  native profile SHA remains
  `7694217a865aec564706d706de8b01bd9b87c3ef52c59ae7ee03d803b23a8eb5`.
  No Blender/export was run for this bounded fix. Prior cast GIFs remain the
  exact source previews; Slide and physical recovery have not been installed.

The original failing ROM/logs are retained. This checkpoint fixes lifecycle
only; live gameplay acceptance, source motion refinement and the new kit are
separate work.

## Actual source and matched export

User authorized actual MK4 N64 Scorpion geometry as the shared ninja base,
using supplied MKX Mobile Klassic Sub-Zero as visual guidance. This is an MK4
adaptation, not imported MKX geometry. No procedural replacement body,
decimation, downloaded rig or downloaded animation is used.

- [MK4 N64 source](https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/),
  uploader BillyGaming964; archive SHA256
  `cc440984342ef78a3b71682a4c5c02560f41dbacaabcadff4424c3b9f46bd991`.
- Selected OBJ SHA256:
  `857e62dc8da80bee0c6f3b1ba2d15d0739bed835a46e53f77256c88d15866afb`.
- [MKX Mobile Klassic guide](https://models.spriters-resource.com/mobile/mortalkombatx/asset/296712/),
  uploader Ecelon; supplied ZIP SHA256
  `872b854790950b49e832500eca347471fc49b56634c39b3f28ed15379cdfce9b`.

Original rippers are not established by the supplied ZIPs. Both exact archives
are preserved under ignored `artifacts/subzero/source/`; member hashes and
texture dimensions are pinned in `scripts/subzero/mk4-base-lock.json` and
`klassic-source-lock.json`. MK4 provides 417 vertices, 621 triangles,
13 anatomical parts, 24 diffuse maps, no rig or animation. The MKX guide has an
unrigged 3,392-vertex / 5,554-triangle OBJ with 1024-square body maps; its geometry
is not fitted or exported.

The owned palette adapter retains source dimensions/detail and actual skin,
converts complete gold/orange costume shading to blue, uses an explicit mixed
hand-armor mask and subdues two eye pixels. Lossless row splitting/padding keeps
each native RGBA16 surface at most 4 KB. The shared MK4 fitter is read-only with
explicit SubZero paths/prefix; its hash is recorded in the saved scene report.

First blue fit exposed residual gold/orange costume pixels plus boot/arm fitting
issues. They were fixed before installation. Parent accepted corrected
`artifacts/subzero/mk4-reviews/20261126-025935/source-vs-fitted.png`: coherent blue
costume, preserved skin, level boots and corrected limb seams. All 621 source
faces remain covered. Native UV splitting yields 741 triangles (42 quantized
clipping slivers dropped without losing an original face). Model: 198,352 bytes,
below 0x3FFFC; 32 unique diffuse payloads totaling 121,216 bytes.

Saved actual-body scene SHA256:
`2e9e60c4bb20c03ad7064a2711aadc063f3db3fd423b8676da43ab657138f7a0`.
Native 26-joint rest matrices and all three exported animation banks remain exact:

- Idle 1,028 bytes: `e4d398a0bcb07600c83cd66eb2888940a0b102e37b7e9b3ccf95511207e36e24`.
- Ground cast 5,832 bytes: `4654f8292750c57f5cc546a7d56ad2cbd78af8241951aa55dcff0ea221f41009`.
- Air cast 6,140 bytes: `1e9eba3cde52f19d05a139b43f3e25a59e9fcc81d3288eb18ad61f32b44bafcb`.

Matched export installs source/model/main/animations/projectile/events and both
dependency lists together with whole-set hash checks/rollback. Main remains
2,004 bytes, with real `${FILE_6}` dependency for the 288-byte ice bank.
Full vertex evidence stays ignored; package manifest retains compact statistics,
hashes and bindings. Procedural source fallback is disabled.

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

Actual saved Actions: `SUBZERO_ICE_SHOT_GROUND` / `SUBZERO_ICE_SHOT_AIR`, 0..44
at 60 Hz, nonlooping. Gather through 12; palm thrust/release 16; recoil 20;
recovery 28..44. The first preview revealed accumulated transforms from evaluating
a partially keyed Action during IK and was rejected before any ROM build.

The fix solves with animation detached, resets/evaluates rest each frame,
caches bases and then keys them. Endpoint matrix error 0; evaluated-key error
at most 1.2e-7; maximum grounded foot drift 1.76 cm; release hands reach intended
forward chest-height targets. These checks and mesh/rest-rig/idle preservation
run before saving fresh candidates; older source backups remain ignored.

Current accepted actual-body native-unlit previews:

- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-ground.gif`
- `artifacts/subzero/previews/20261126-030036/subzero-ice-shot-air.gif`

Both matching contact sheets were inspected by parent: textured limbs stay joined,
blue costume is consistent, gather/thrust/recovery and endpoints are coherent.
Manifests pin the actual-body scene SHA and confirm no saved source changes.
Preview material changes occur only in memory. These show skeletal motion, not
projectile/collision/frozen-victim effects. All procedural-body GIFs are
superseded, including corrected November25 casts at232211 and malformed231823.

## Current capture and checks

Matched export evidence: `artifacts/subzero/exports/20261126-030354-633088`. The reserved scoped build passed:

```powershell
& .\scripts\build-subzero.ps1 -SkipExport -TimeoutMinutes 12
```

Historical pre-lifecycle actual-body candidate:
`artifacts/subzero/builds/20261126-030458-009/ssb64asm_extra.z64`.
Current scoped fighter ID: **0x4D** (applies only to this selected-fighter set).
ROM is 65,536,000 bytes.

- ROM SHA256: `cf73c296dcaa2f541f62f07cfb3b7784793bdbcdb22bb5fa142adf7124786b75`.
- Symbols SHA256: `42e2fb640a56b5a7cd88fd771913fc851eec294515286696af1d7c93d296a372`.
- Independent CIC-6103 CRC: `000F011C / E5FA0095`.
- Raw exported body SHA256: `1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303`.

The first full-body audit stopped on an exact 280-byte size difference. The
existing appender replaces the stock icon and appends six 40-byte palettes plus
ten 4-byte palette pointers. The corrected audit reproduces those exact shared
HUD transforms from package main/reqlist/config/stock inputs in memory, then
compares **all** expected body bytes, excluding only dependency relocation words.
No arbitrary size tolerance or ignored HUD ranges are used. No ROM rebuild or
asset change was required. Raw 198,352-byte body becomes 198,632 bytes, with
expected processed SHA256
`9a35e9515c4ead3820f66b96dc5bb56e5c9edcc920f2d5b6f8fd09f335cc07f1`
before dependency relocation. The initial error remains historical diagnostic
evidence, named `ice-audit-error.initial-hud.log` in the capture.

`ice-verification.json` and `ice-audit.log` certify the full body match, all
32 actual diffuse-payload hashes (121,216 bytes), compiled ground/air cast banks
and callbacks, resident ice bank, real Freeze hooks and texture, native boot
prerequisites, SHA and CRC. Freeze texture reference is copied into the capture
as `freeze-textures.bin`, so the audit does not depend on later shared builds.

Seventeen checks passed in a separate explicit invocation against this capture;
actual output is `focused-tests.log` (17 tests, 0.411 seconds, OK):

```powershell
$env:SUBZERO_ICE_ROM = (Resolve-Path artifacts/subzero/builds/20261126-030458-009/ssb64asm_extra.z64).Path
$env:SUBZERO_ICE_SYMBOLS = (Resolve-Path artifacts/subzero/builds/20261126-030458-009/logfile.log).Path
& .venv\Scripts\python.exe scripts/heavy_resource.py --task 'SubZero compiled ice checks' --timeout 180 -- .venv\Scripts\python.exe -m unittest tests.test_subzero_ice tests.test_subzero_package tests.test_subzero_install -v
```

The compiled MIPS runner covers release consumption/skipped frames, constructors /
facings/allocation failure, transitions/lifetime, actual native reflector,
stage-wrapper ABI, Freeze hook installation, 0%-damage routing/rejections,
frozen entry/input lock, mash timing and thaw. Package checks cover matched file
hashes, native contracts/chains, actual source provenance, preserved animation
bytes, every native diffuse payload and complete-set rollback. Native animation /
status services, effect allocation and overlap/stage geometry are explicit
boundaries. Full contact-dispatch team/owner transfer remains native and is not
claimed simulated by the reflector check. The audit reports that these tests
are separate; it does not claim to execute or certify them itself.

Canonical InputDelay is unchanged. The build and immediate audit/tests used one
existing lease at two threads/below-normal priority, then a bounded audit-only
lease after accounting for the existing HUD transform. Both leases and the build
reservation are released. No dependencies, shared source edits or emulator use.
All older procedural-body scoped ROMs are superseded visual candidates.

## Manual gates

- Select/spawn; ground/air Neutral B in both directions.
- Verify actual 0% freeze, mash escape, expiry and later-hit/fire behavior.
- Check shield, reflection/owner transfer, absorption, clash and walls.
- Check interrupted casts, landing/departure, allocation limits, frozen death /
  respawn and tag changes without stale effects or duplicate releases.
- Assess cast readability, timing, approximation and balance before polish.

These results remain unobserved. Slide, authentic voice, portrait/stock art replacement and the remaining custom kit
are later work.
