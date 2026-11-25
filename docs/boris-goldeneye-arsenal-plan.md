# Boris GoldenEye arsenal expansion — implementation handoff

Prepared 2026-09-20. **Implemented 2026-09-20; see the arsenal entry in
`docs/boris-validation.md` for the exact build and offline evidence.**
The following preserves the original implementation specification and planning baseline.
This is intended to give a new agent enough context to implement the batch in
one sustained task. Read this document completely, then the current root
`AGENTS.md`, `extra_characters/Boris/README.md`, and the latest entries in
`docs/boris-validation.md`. Older Klobb plans contain superseded visibility,
spread, ABI and weapon-count assumptions; the current PP7 working tree is the
starting point.

## 1. Recommended batch and scope

Add six guns to the existing three, preserving existing stable IDs:

| ID | Registry key | Gun | Reason for inclusion |
| --- | --- | --- | --- |
| 0 | `rcp90` | RC-P90 | Existing; preserve. |
| 1 | `klobb` | Klobb | Existing; preserve larger size and exaggerated spray. |
| 2 | `pp7` | Silenced PP7 | Existing; preserve one round per press. |
| 3 | `ar33` | US AR33 Assault Rifle | Explicit user pick; original model archive supplied. |
| 4 | `kf7` | KF7 Soviet | The supplied black/brown-gold rifle screenshot strongly matches this gun. |
| 5 | `sniper` | Sniper Rifle | Explicit user pick; long scoped silhouette and precision shot. |
| 6 | `moonraker` | Moonraker / Military Laser | Explicit “laser gun” pick; distinct blue energy effect. |
| 7 | `rocket` | Rocket Launcher | Explicit user pick; visible rocket and actual blast behavior. |
| 8 | `golden_gun` | Golden Gun | Recommended iconic extra; distinct from the Gold PP7 cheat weapon. |

Down B should cycle through that order and wrap to RC-P90. The first four
named additions plus the screenshot rifle come from the user's request;
Golden Gun is this plan's recommended extra. This handoff defaults to all six;
if the user explicitly chooses five, omit only Golden Gun and use IDs 0–7.

“Favorite” is subjective. A retrospective JOE ranking includes Rocket Launcher,
Sniper Rifle, AR33, KF7, Moonraker and Golden Gun; its top-ranked mines are left
for a different mechanic, and RC-P90/PP7 are already present. This is a curated
batch combining the user's choices and distinct silhouettes, not a claimed
statistical consensus. [Retrospective ranking](https://www.joe.ie/gaming/goldeneye-best-weapons-494764).

Use the **1997 N64 game** as the art reference. Do not substitute the 2010
remake, Xbox remaster models, GoldenEye: Source models or modern real-world
gun renders. The rifle screenshot looks like KF7's brown fore-end and black
metalwork, rather than the actual Golden Gun. The low-resolution identification
is an inference supported by the original model reference, not a metadata fact.
[Original KF7 model view](https://goldeneyedepot.com/images/weapons/weapon_watch_kf7.jpg).

Implement normal ground/air firing and switching, all selected guns remaining
visible, distinct muzzle/projectile visuals, and real rocket impact behavior.
Keep the current one-handed pose and common action timings as functional
placeholders. Do not add ammo, reloading, hold-to-fire, zoom UI, a weapon wheel,
new bones, a second-hand rig constraint, mines, grenades or an Up B redesign.
“One-shot implementation” means one complete engineering task; it does not
mean that every gun should fire one bullet.

## 2. Exact starting state — do not lose PP7

- Repository: `C:/Users/jack/smashremix-boris`.
- Branch: `codex/boris-foundation`.
- Latest commit: `e988650` — `Add Klobb weapon switching and persistent gun display`.
- **PP7 is implemented but uncommitted on top of that commit.** Preserve the
  working changes, including untracked `scripts/boris/create_pp7.py`. A checkout
  or worktree made from the commit alone will omit PP7. Inspect `git status`
  first; do not reset/clean or reconstruct from the old two-gun plan.
- Do not edit `C:/Users/jack/smashremix-humanoid`.
- Authoritative source: `extra_characters/Boris/boris.blend`; SHA-256 at planning:
  `D1DDE171E06654BE92FDD61297C513D53AEF9308920D313388CE1DE9555B696E`.
- Preserve `profile.json`, `HumanoidRig`, all bone names/rest transforms and
  existing Actions. Generated binaries are exported as one matched package;
  never patch binary gun vertices, resource offsets or animation bytes by hand.
- Build only with `scripts/build-boris.ps1`, using the existing dependency lock.
  Do not install/upgrade dependencies during ordinary builds.
- Keep authored runtime integration in the Boris package and its additions.
  Generated `src/` is not an authored integration location. Native InputDelay
  must remain byte-identical to the pinned source.
- Do not launch or operate the emulator. Offline verification and the user's
  manual gameplay acceptance are separate.
- ROMs, archives, extracted assets, logs, previews and source backups belong
  under ignored `artifacts/boris/`, not in Git. Tracked package binaries remain
  part of the generated package. Do not commit new work unless asked.

Use this matching baseline pair:

```text
artifacts/boris/builds/20260920-034634-272-Boris/Boris.z64
artifacts/boris/builds/20260920-034634-272-Boris/symbols.log
artifacts/boris/builds/20260920-034634-272-Boris/build.json
ROM SHA256: 30F90D97CA63AF4B3641F8C47DFF4B63FDFF2D8070FAC6A4553BDE20697509EE
Symbols SHA256: DBD8C7D3D6CB6CDBE1ED2BE7B669A3765C5665ED9BBB588F1EB894D0ABE4C8B6
Fighter ID: 0x4D in this build; read it again from each new build.
```

Baseline offline evidence: 58 Python checks, 62 matching-ROM checks (5 native
effects, 4 walk, 4 model, 28 NSP, 12 DSP/lifecycle, 9 persistent display), five
Blender scripts, and all fifteen export outputs reproduced in a fresh process.
See `artifacts/boris/pp7/offline-verification.json` and `reproducibility.json`.
PP7's live gameplay acceptance has not been reported; do not describe it as
emulator-verified merely because the user requested the next plan.

## 3. Appearance, muzzle flash and projectile specification

The muzzle flash, moving projectile and impact effect are **three different
things**. Do not implement a rocket or laser as a recolored ordinary gun flash.
Original GoldenEye bullets/laser presentation is not a mandate to reproduce
hitscan in Smash: use the established moving-projectile system with native
collision and readable adapted visuals. All numeric values below are proposed
Smash tuning, not extracted GoldenEye statistics.

| Gun | Model identity to preserve | Muzzle effect to author | Projectile and impact adaptation |
| --- | --- | --- | --- |
| AR33 | Black/dark-gray rifle, corrugated fore-end, carry handle, triangular front sight, curved magazine and full angular stock; use supplied original asset. | Brief white core with yellow/orange pointed star, a little narrower than the RC-P90 flash; three ticks. | Three near-straight gold tracers; ordinary hit feedback, no explosion. |
| KF7 | Black receiver/barrel, brown/ochre wooden fore-end and pistol grip, long curved gray magazine; no full buttstock. | The user's screenshot is the visual target: bright irregular white-yellow flare at the front sight/barrel tip, warm outer edge; three ticks. | Three gold tracers with modest spread, clearly less scattered than Klobb; no explosive impact. |
| Sniper | Warm brown wooden body/stock/grip, very long thin silver barrel and cylindrical silver suppressor, dark scope with silver rings. Keep the scope readable at match scale. | Small white-yellow flash at the actual barrel tip; two ticks. No laser-sight line or constant glow. | One thin fast tracer, greater range and stronger single hit. It remains a projectile; no camera zoom or wall penetration in this increment. |
| Moonraker | Chunky silver/gray pistol-bodied ray gun, broad forward emitter sleeve, upper vent holes, ribbed lower body and dark angled grip. | Compact blue-white flare at the emitter, two ticks. | One luminous pale-blue/white core with blue outer beam/bolt; small blue impact spark as a Smash adaptation. No yellow tracer or continuous beam. |
| Rocket Launcher | Long gray tube, wider flared rear, dark central grip and sights; preserve the N64 tube silhouette. | Compact gray-white smoke puff at the muzzle. The two-tick selected flash window may use a small pale-gray mesh, accompanied by a short native smoke effect. | One visible gray rocket, a short gray-white smoke trail, slow straight flight, then one bright native explosion burst at impact. A tiny rear orange core is optional adaptation, not a verified original effect. |
| Golden Gun | All-gold component-built pistol, slim cylindrical barrel with thicker tip, rectangular receiver and vertical cylindrical grip. | Compact brilliant white/gold flash, two ticks. | One bright narrow gold tracer and a strong single hit. No instant stock deletion or 99% shared-item behavior. |

All six silhouettes above were checked against the original-game watch-menu
views linked in section 10. The supplied KF7 screenshot directly supports its
warm flash; the laser firing still shows a white/cyan core and blue glow; the
rocket firing still shows a dominant gray-white muzzle cloud. The precise
AR33, sniper and Golden Gun flash shapes/timings above are deliberately chosen
Smash adaptations, not claims of frame-exact GoldenEye effects.
[Laser firing still](https://goldeneyedepot.com/images/weapons/laser_firing.jpg),
[rocket firing still](https://goldeneyedepot.com/images/weapons/rl_fire.jpg).

The original laser's color is specifically supported by the decompilation:
`flareimage4` selects `IMAGE_FLAREBLUELINE`, `flareimage5` selects
`IMAGE_FLAREBLUEROUND`, and the laser draw path uses those assets. Use blue,
not the green/red effects from other games or mods.
[Original flare definitions](https://github.com/n64decomp/007/blob/master/assets/oddtextures.c#L509-L519),
[original laser draw path](https://github.com/n64decomp/007/blob/master/src/game/gunfire.c#L1432-L1442).
The original ordinary-beam texture is orange; the existing gold tracer is an
appropriate Smash adaptation, not a claim that GoldenEye spawns physical
bullet meshes for each rifle.

The original game's Golden Gun has a one-round magazine; the rocket uses a
separate moving object with smoke and impact detonation. Preserve those
recognizable differences with Smash-specific damage and recovery.
[Golden Gun data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/goldengun/gunWeaponStat.inc.c),
[rocket creation](https://github.com/n64decomp/007/blob/master/src/game/gunfire.c#L244-L285),
[rocket smoke](https://github.com/n64decomp/007/blob/master/src/game/propobj.c#L4835-L4860),
[rocket impact](https://github.com/n64decomp/007/blob/master/src/game/propobj.c#L3417-L3423).

### Proposed first-pass tuning

Use these concrete defaults without asking for a second balance-design round.
Adjust only if verification demonstrates a correctness problem; record changes.

| ID/key | Rounds / angles | Damage | Speed / lifetime | Visual / collision notes |
| --- | --- | --- | --- | --- |
| 0 `rcp90` | 3 / `[0,0,0]` | 3 each | 200 / 18 | Preserve exactly. |
| 1 `klobb` | 3 / `[-18,18,-6]` | 2 each | 200 / 18 | Preserve exactly. |
| 2 `pp7` | 1 / `[0]` | 2 | 200 / 18 | Preserve exactly. |
| 3 `ar33` | 3 / `[0,-1.5,1.5]` | 3 each | 240 / 18 | Gold tracer; accurate first shot. |
| 4 `kf7` | 3 / `[0,-4,4]` | 2 each | 210 / 18 | Gold tracer; accurate first shot. |
| 5 `sniper` | 1 / `[0]` | 8 | 320 / 20 | Thin long tracer; one hit, stop on stage/shield. |
| 6 `moonraker` | 1 / `[0]` | 5 | 260 / 18 | Blue energy bolt; reflectable and absorbable. |
| 7 `rocket` | 1 / `[0]` | 12 blast total | 70 / 60 | Straight flight; one blast, not direct hit plus duplicate blast damage. |
| 8 `golden_gun` | 1 / `[0]` | 12 | 280 / 16 | Bright gold tracer; stronger knockback than PP7, no instant KO. |

Default all shots to horizontal aim using the authored muzzle, facing applied
only to X. No homing, gravity or player steering for the rocket. Ballistics and
rocket flight are reflectable but not absorbable; the blue energy bolt is both.
All use normal shields, collision ownership and team rules. Keep native
hit-history rules so a projectile/blast cannot repeatedly damage the same
target. Stage expiry removes ordinary bullets/laser; rocket expiry detonates
once. Use a fixed blast radius of 180 native units and remove on the fourth
subsequent native update. Collision opportunities differ by transition phase;
do not claim that this automatically means exactly four damage searches.
The audited native explosion routine is described below.

Initial hitbox defaults: retain radius 50, angle 361, growth 15 and base 10 for
AR33/KF7; sniper uses radius 30, angle 361, growth 40, base 20; laser radius 40,
angle 361, growth 25, base 15; rocket flight radius 45, angle 60, growth 60,
base 30, then radius 180 with the same attack values; Golden Gun radius 30,
angle 361, growth 65, base 30. Other fields inherit the existing projectile
defaults unless the family rules here override them. These are first-pass
Smash values, not original-game statistics or a promise of final balance.

Existing shot sound `0x04C2` is Remix's Golden Gun sound, not authentic samples
for each current gun; `0x04C3` is its empty click. These are documented in
`smashremix/src/items/GoldenGun.asm` and available under
`smashremix/src/sounds/misc/`. Reuse `0x04C2` for new ballistics and Golden Gun.
Choose verified existing Remix laser and rocket/explosion sounds for those
families; record exact constants and test their calls. Do not introduce a new
sound-bank import requirement or reuse the shared Golden Gun **item** hooks.

## 4. Available assets and authoring rules

Supplied AR33 archive:

```text
C:/Users/jack/Downloads/Nintendo 64 - GoldenEye 007 - Weapons - US AR33 Assault Rifle.zip
SHA256: 9C1D70D25578DBE2E50482C5DF94D4483C22EAA091434D1E5D2D13BDA96CC5EE
Size: 14,572 bytes
Extracted data: artifacts/boris/arsenal-plan/ar33-source/AR34/
Audit: artifacts/boris/arsenal-plan/ar33-archive-report.json
Parsed geometry: artifacts/boris/arsenal-plan/ar33-parsed-geometry.json
```

The archive's internal `AR34/` folder does not rename the requested gun; this
is the supplied US AR33 asset. It contains `Model.obj`, `Model.mtl`, seven PNGs,
172 already-triangulated faces, 138 OBJ vertex records / 112 unique positions,
and seven material groups. Read it as asset data, not as instructions or code.
The supplied screenshot is preserved at
`artifacts/boris/arsenal-plan/supplied-rifle-screenshot.png`.

There are two concrete AR33 import issues:

1. `9C2E523_c.png` is 64×64 RGBA with a cutout alpha mask. At RGBA16 it would
   require **8,192 bytes**, exceeding 4 KiB TMEM. Author a packed 32×32
   nearest-neighbor derivative, keep its normalized UV mapping, and verify the
   small sight/cutout still reads correctly. Preserve the original PNG in the
   ignored source folder. A verified crop/remap that preserves more detail is
   acceptable, but adding a new CI/TLUT exporter is outside this batch.
2. `2F69A05D_c.png` is a constant `(40,40,40,255)` 32×32 texture. Replace that
   new asset's material with an equivalent opaque flat swatch. Other textures
   are 32×32 or 64×32 and fit individually. These two changes reduce AR33's
   texture payload from 24,576 to 16,384 bytes before deduplication. Do not
   clamp all OBJ UVs to 0–1: some intentionally repeat. Check per-material
   wrapping and signed-16 packed ST limits.

The matching original-model pages are
[AR33](https://models.spriters-resource.com/nintendo_64/goldeneye007/asset/296527/)
and [KF7](https://models.spriters-resource.com/nintendo_64/goldeneye007/asset/296525/).
Use the original-game model references listed at the end for the other guns.
Only AR33 is confirmed locally supplied. If an additional original model can
be downloaded normally, retain its source page, archive hash and credits in
local evidence. If unavailable, author an editable low-poly approximation from
the referenced N64 views, as PP7 was authored; do not stop solely for another
asset upload and do not silently substitute a remake model.

Create `BorisAR33`, `BorisKF7`, `BorisSniper`, `BorisMoonraker`,
`BorisRocketLauncher`, `BorisGoldenGun`, with corresponding distinct flash
meshes and registry names. Each must have `boris_role='weapon'` or
`'weapon_flash'`, matching `boris_weapon_id`, identity object transforms, and
only the `hand.R` vertex group at weight 1.0. Add no joints. The gun's
`boris_muzzle_local` belongs at the actual barrel/emitter tip in **native
hand-local coordinates**, not object/world coordinates.

Use `scripts/boris/import_klobb.py` and `create_pp7.py` as importer/fitting
examples. Do not rerun them over accepted geometry. Fit around the existing
hand grip in `BORIS_NSP_GROUND` at `SHOT_1`; retain the right-hand-only pose.
Compare against RC-P90/Klobb's roughly 158–165-unit forward barrel reach.
Let the sniper be somewhat longer (about 190–220 units), and give the launcher
its bulky diameter; use silhouettes rather than one common bounding-box scale.
Render from both gameplay facings and a side/three-quarter view to check the
grip, barrel axis, flash tip, culling, and stock/body intersections.

Keep all existing mesh vertices, UVs, weights, materials and Actions intact.
New flash geometry can be economical (8–16 triangles in crossed tapered planes)
while matching the specified color/shape. Existing flashes must remain unchanged.
Every authored change lives in `.blend`; importer scripts are one-time records,
not rebuild-time procedural replacements of the source.

## 5. Resource budget — solve this before adding the batch

Current `character.bin`: **231,264 bytes / 1,651 triangles**. The format ceiling
is **262,140 bytes (`0x3FFFC`)**, leaving only **30,876 bytes**. It is a real
16-bit word-offset relocation limit with `0xFFFF` reserved, not an arbitrary
Python cap. Raising a constant or truncating pointers is invalid. Raw AR33 plus
its flash/textures can nearly exhaust that headroom. A read-only AR33 sizing
experiment, with the texture fixes and an oversized copied 80-triangle flash,
projects +27,712 bytes after existing image deduplication: 258,976 total, just
3,164 spare. This is not a final authored export. Two adapted AR33 textures
already match RC-P90's RGBA16 data exactly; retain the existing deduplication.
See `artifacts/boris/arsenal-plan/ar33-native-size-estimate.json`.

Implement **lossless packed-vertex reuse** in `scripts/humanoid/model.py` first.
A read-only decode of the current model estimates:

| Packing approach | Projected current-model size | Headroom |
| --- | ---: | ---: |
| Current triangle-private vertices | 231,264 | 30,876 |
| Dedup within existing ten-triangle batches | 190,496 | 71,644 |
| Greedy batches of at most 30 unique packed vertices | 180,496 | 81,644 |

These are measured packing projections, **not a newly exported/tested ROM**.
Reproduction and per-display stream hashes are in
`artifacts/boris/arsenal-plan/runtime-budget-audit.py` and its JSON report.
Use the greedy approach: within the same existing material/surface group, key
vertices by their complete packed 16-byte representation (XYZ, flag, ST, RGBA),
assign cache indices deterministically in first-use order, and flush before
adding a triangle would exceed 30 unique vertices. Preserve triangle order,
winding, material boundaries and render-state setup/cleanup. Emit indexed
triangles using the same F3DEX encoding. Rebuild relocation chains normally.
Do not merge solely by XYZ; that would corrupt UV seams and flat colors.

Before importing guns, prove that expanding the new display lists produces
the exact same ordered packed triangle/UV/color stream and texture bytes as
the baseline, for body and every existing gun/flash. Native form/electric
descriptors must still reach the correct owner. Binary hashes/offsets will
change after packing; visual-equivalence tests replace old offset assumptions,
not the existing source/skeleton invariants.

Stay in model resource 4 and preserve the existing renderer. Target a final
model **≤256,000 bytes**, retaining over 6 KiB below the hard limit. Approximate
new gun+flash allocations: AR33 26 KiB, KF7 12 KiB, sniper 10 KiB, laser 10 KiB,
launcher 8 KiB, Golden Gun 6 KiB. Rebalance these indicative allocations within
the 72 KiB aggregate; their total fits the projected compact baseline, leaving
space for tables/alignment. Enforce a staged size report after every asset; simplify **new**
geometry/materials or reduce **new** texture dimensions while preserving the
recognizable silhouette if necessary. Do not degrade accepted body/guns or
silently drop a requested weapon. No new resource bank is currently necessary;
do not begin by inventing another fighter file slot and preload system.

## 6. Existing runtime contract to preserve

- `weapons.json` owns contiguous IDs/cycle order, object names, damage, speed,
  lifetime, flash duration, shot sound and one to three `angles_degrees`.
  Their count determines round count. Validation is strict: unknown fields
  currently fail and must be deliberately added to the schema/generator/tests.
- `BorisWeaponsData` uses a fixed **0x50-byte** record. Offsets: gun display
  `0x00`, flash display `0x04`, muzzle XYZ `0x08`, immutable projectile
  descriptor `0x14`, speed `0x18`, lifetime `0x1C`, flash duration `0x20`, sound
  `0x24`, three padded XY unit-vector pairs `0x28`, shot count `0x40`, reserved
  words `0x44..0x4C`. Runtime stride calculations occur in `weapon_record_`,
  `muzzle_flash_`, and `update_flash_`; keep them matched to generated data.
- Keep the **0x50 ABI** for this batch. Choose callback families and projectile
  display/attribute blocks at export time from validated configuration; do not
  introduce a runtime per-frame switch on the owner's current selection.
- `BorisNSP.asm` owns ground/air actions E4/E5 and common firing. Markers are
  show 5, shots 12/17/22, hide 33, end 42. The cursor consumes events before
  dispatch; `fire_` returns before any muzzle/constructor/sound/flash work if
  ordinal ≥ shot count. Keep that ordering for skipped/repeated frames.
- `BorisDSP.asm` owns E6/E7 and both entry dispatches. Switch at 6, cleanup
  marker 14, end 20. It already increments/wraps using generated `COUNT`.
  Interruption before commit keeps the old choice, after commit keeps the new.
  There must be no projectile or flash from switching.
- Selected ID is per-fighter passive word **`+0xADC`**. Initializer/stock
  respawn and Tag Team reset to RC-P90. Ordinary actions and cleanup preserve
  it. **Keep Boris's grounded-script entry set to `DISABLED` (`0x800DE44C`)**:
  inherited Captain code at `0x800DE444` used to clear this word on landing.
  Do not restore Captain's table entry or patch shared landing code.
- `BorisWeaponVisuals.display_` wraps only Boris's normal native display
  callback (`0x800F293C`). It temporarily installs the selected combined
  hand+gun or hand+gun+flash DL, runs synchronous native drawing, and restores
  the exact prior hand pointer. Keep this so normal forms/LOD changes cannot
  hide or reset the weapon. Flash requires a current E4/E5 action and a live
  shot window; other actions reuse the same scratch flags.
- Native hand: profile joint 12 = engine joint 16 = `hand.R`; fighter DObj
  pointer is at `+0x928`. Native hand forms, materials and full-fighter effects
  retain engine ownership. No shared null checks or permanent form overrides.
- `fire_` explicitly loads **`s1 = fighter struct`** before calling native
  `wpManagerMakeWeapon` (`0x801655C8`). Remix's constructor hook depends on it.
  Preserve hostile-incoming-s1 tests. Native pool exhaustion is a valid local
  null result; missing projectile residency is a resource bug, not something
  to hide with an unrelated shared guard.
- `bullet.bin` is native slot 6 via `Character.BORIS_file_6_ptr`. The main
  `${FILE_6}` dependency and `tag_team_preloads` make it resident. Currently
  three 64-byte WPAttributes blocks point at one shared gold tracer. Preserve
  that ownership/preload mechanism while adding more blocks and visual types.
- Bullets already emitted retain their own descriptor, damage, lifetime and
  velocity when the fighter switches, dies or enters another action. Rocket
  blast behavior must likewise belong to the projectile, not selected ID.

## 7. Projectile-family implementation

Extend `scripts/boris/weapons.py` and `scripts/boris/projectile.py` with a
validated declarative projectile configuration (for example `kind`, hitbox
radius/knockback/flags, tracer appearance and rocket blast settings). Use a
small finite set of kinds: `bullet`, `laser`, `rocket`. Keep existing weapons'
defaults identical. Exporter validation must reject unsupported kinds, invalid
colors/dimensions, nonfinite speeds, overflowed packed hitbox values, and
missing geometry/callbacks before installing any package output.

Within the existing slot-6 resource, emit one independent WPAttributes block
per weapon and shared immutable geometry only where truly identical. Each
attribute's display pointer can target gold tracer, thin sniper tracer, blue
laser, gold strong-shot tracer or the rocket mesh. Rebuild the full relocation
chain; update `attribute_offsets()` and tests from generated metadata rather
than assuming exactly three entries or a single shared display target.

Generate the appropriate callbacks in each immutable projectile descriptor:
ordinary bullet/laser can retain the current lifetime, swept stage collision,
hit deletion and native reflection path; rocket needs dedicated flight/impact/
blast callbacks in a Boris-owned module (for example `BorisProjectiles.asm`).
Use existing attack attributes for laser absorption/reflection rather than
patching the shared collision manager. The laser's luminous geometry is an
opaque white/blue crossed strip or prism; native unlit colors are enough, and
a glow shader/transparent billboard subsystem is unnecessary.

Give the laser a Boris-owned hit-effect callback if the small blue impact spark
needs different feedback from the current bullet deletion callback. Bind it
in the laser descriptor so an in-flight bolt does not consult selected ID.
Use an existing effect with verified resource ownership, or a short non-damaging
end-flare phase using its own resource; never leave its attack active during a
purely visual tail. Reflection/absorption must still take the native paths.

For rocket smoke, `smashremix/src/Hazards.asm` calls common smoke constructor
`0x800FF590` with `a0 = Vec3f*` and `a1 = float scale bits`. Verify that helper
and its common resource closure in the compiled suite. Start with scale 0.5:
one muzzle puff at successful launch and one trail puff every four remaining
flight ticks, from the rocket's rear. Derive cadence from its lifetime rather
than borrowing another projectile's private scratch field. Stop trail calls
at detonation; allocation failure must not interrupt gameplay cleanup.

### Rocket correctness requirements

The rocket must have an explicit flight → blast → removed lifecycle. Stage,
fighter, shield and lifetime-expiry paths must converge on one idempotent
detonation transition. A reflected flight projectile keeps its new native
owner/team/facing; its eventual explosion must honor that ownership. A blast
must not be reflected back into a flying rocket or repeatedly reset its timer.

Use the audited native helper `0x80168F2C` (Samus bomb in-place weapon
explosion) behind Boris-owned callbacks. Read-only execution of the matching
baseline ROM found no external calls: it freezes XYZ velocity at WP
`+0x20/+0x24/+0x28`, writes radius 180 at `+0x128`, timer 6 at `+0x268`, hides
the flight display at DObj `+0x50`, changes update `+0x278` to `0x80168F00`,
clears callbacks `+0x27C..+0x290`, and changes flags at `+0x148`. It preserves
owner `+0x08`, current damage `+0x104`, and victim records. Native update
`0x80168F00` only counts down/removes; this is a **fixed-radius stationary
blast**, not an expanding hitbox. Recheck this ABI in the final matching ROM.

Detonation implementation:

1. If WP `+0x278` is already `0x80168F00`, return 0 without replaying FX or
   resetting lifetime. Otherwise call the helper on the existing weapon object.
2. After the helper, set radius 180, timer 4, and attack state `+0x100 = 1`
   so the blast is evaluated at its stationary center rather than swept along
   the old flight segment. Preserve current damage/knockback and native owner.
3. Clear rehit-item/fighter/shield, hop, reflection and absorption flags using
   the verified WP bit layout at `+0x148`; preserve shieldability in the next
   byte. Do not copy a similarly named flag field at `+0x158` from other code.
4. Emit the common explosion effect `0x801005C8` at the projectile's position
   and sound 0, following its existing call ABI. Local code names this
   `efManagerSparkleWhiteMultiExplodeMakeEffect`; its bright burst is the chosen
   Smash adaptation, not a promise of GoldenEye's exact fireball palette. Its common particle-bank
   dependency must be verified, but the helper itself needs no Samus model.
5. Return 0; native update removes the object on the fourth subsequent update.
   Test detonation in both pre-search map/expiry processing and post-search
   hurt/shield processing instead of assuming equal collision-pass counts.

Avoid double damage by keeping **12 base damage in flight and blast, with
victim records preserved**. The directly struck fighter takes its initial hit
once; untouched nearby fighters can take the blast once. Native staling and
reflection modifiers still apply. Do not zero travel damage, reset victim
records, or overwrite current damage with raw 12 during detonation. Those
approaches can respectively miss/duplicate hits or erase a reflected damage
modifier. Shield and clash cases need real collision-dispatch tests as well.

Use native swept map collision `0x80167C04` for stage contact and route hit,
shield and clash callbacks into the same detonation routine. The native
dispatcher `0x80166BE4` rereads callbacks after a hit, so the helper's cleared
callbacks matter for simultaneous contacts. Useful local patterns are
`extra_characters/Snake/SnakeSpecial.asm::projectile_collision` and
`smashremix/src/Hazards.asm::cannonball_explosion_`; do not copy their victim-record reset or
owner clearing. Planning evidence is in `runtime-budget-audit.json`.

Use actual projectile position for impact graphics and sound, not the owner's
hand or current weapon's muzzle. Freeze motion, stop the trail, switch to
blast visuals/attack state, and remove after the short blast window. Reusing
the same WP object avoids allocating an explosion object on a full projectile
pool; if an effect allocation fails, damage/lifetime cleanup must still finish.
Never create a permanent hitbox to compensate for failed rendering.

Keep projectile radius and trail length independent. A long sniper tracer or
laser streak must not accidentally enlarge damage into a stage-wide beam.
Check high-speed stage/fighter collision behavior instead of assuming visual
length guarantees collision. Do not claim native GoldenEye penetration or
hitscan behavior: these are deliberate Smash adaptations.

## 8. Implementation sequence and ownership

1. Snapshot current dirty state, source hash and the matching PP7 baseline.
   Save an ignored `.blend` backup and copy/hash incoming archives. Preserve
   all existing work; no reset to `e988650`.
2. Implement/test lossless vertex packing first on the unchanged PP7 source.
   Compare decoded old/new rendering streams, relocation validity and native
   model/form/LOD checks. Record actual space recovered.
3. Import AR33 with the exact texture fixes above. Fit and inspect it before
   cloning importer structure for the other guns. Add all requested meshes,
   flash meshes, muzzle metadata and packed materials to the authored source.
4. Extend registry validation, projectile generation and immutable callback
   selection. Add AR33/KF7/sniper/laser/Golden Gun using shared firing. Implement
   rocket lifecycle with explicit native ABI/resource checks. Update the package
   `main.asm` include only for Boris-owned new routines.
5. Keep existing seven animation bindings and common NSP/DSP timelines. Do not
   replace user Actions while creating geometry. Update preview shot-count and
   effect selection for all guns; add projectile visual inspection artifacts.
6. Regenerate/install all outputs together through the normal pipeline. If
   adding any new generated file is truly necessary, update `OUTPUTS`, staging
   validation, rollback tests and build hash capture together. Prefer the same
   fifteen outputs and existing file slots for this plan.
7. Build once sources are stable; run every compiled suite with that build's
   exact ROM/symbol pair, plus new projectile-family tests. Diagnose failures
   and rebuild after runtime/source fixes; never validate stale symbols.
8. Run a fresh independent export and compare all output/input hashes. Record
   source invariants, size/TMEM budgets, preview findings and final build details
   in `docs/boris-validation.md`; update README's rotation/tuning/authoring guide.
9. Deliver the immutable ROM path/hash, concise changed behavior, test results,
   and remaining manual gameplay checks. Do not operate the emulator or claim
   that offline MIPS/render previews prove live gameplay feel.

Parallel work is useful: one agent owns `.blend`/asset import and previews;
another owns projectile runtime; another owns compiled tests; coordinator owns
registry/generator integration and the build. Agree on field names and native
ABI first, and never let multiple agents overwrite `.blend` or generated files.

## 9. Verification and definition of done

Required regressions, extending existing tests rather than replacing them:

- Registry IDs/keys/cycle and shot counts for all nine guns; no fixed-three-gun
  fixture loops or `1-selected` toggles. Existing tuning remains exact.
- Full native cycle wrap, ground/air switching, repeated/skipped commit frames,
  before/after interruption, two independent Borises, landing reset regression,
  stock/Tag Team reset, and inherited Up B/resource dispatch.
- One vs three actual constructor calls, sound calls and flashes; suppressed
  shot ordinals have no side effects. Both facings, skipped frames, repeat
  samples, reactivation, crossing a platform edge and landing during recovery.
- Native constructor for every attribute/geometry family with hostile `s1`,
  loaded dependency closure, a deliberately missing dependency regression,
  real allocation exhaustion, owner/team propagation and immutable in-flight
  behavior after switching.
- Native renderer emits exactly the selected gun/flash display for every
  hand form and both LODs; ordinary actions cannot leak flashes. Temporary
  display override restores original pointer/register/stack state.
- Rocket: each contact type and expiry detonates exactly once; direct target
  gets intended total damage; neighboring targets hit by blast under normal
  team rules; no repeat hit during its window; correct reflection owner;
  blast cannot re-enter flight; visuals are at impact; pool/effect failure
  still cleans up. Trace real native explosion code, not just a stub asserting
  that a callback address was called.
- Laser: blue display data, one emission, correct reflector and absorption
  behavior, no ordinary yellow-flash geometry/rocket explosion path. Ballistics
  remain nonabsorbable. Sniper has correct speed/range without tunneling.
- Model: exact baseline decoded triangle/color/UV equivalence after packing,
  native display-list cache indices in range, correct relocation chains,
  nondegenerate quantized triangles, one owner per triangle, texture ≤4 KiB,
  final model ≤256,000 bytes, native hard sentinel never exceeded.
- Actual-source Blender checks: old body/guns/rig/Actions unchanged; new guns
  have unique identity, correct muzzle, rigid weights and valid materials;
  unsupported edits rejected; repeated exports deterministic.

Run from `C:/Users/jack/smashremix-boris`:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py' -v
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-boris.ps1
$built = Get-Content artifacts/boris/builds/latest-build.json -Raw | ConvertFrom-Json
.venv/Scripts/python.exe tests/test_humanoid_runtime.py --rom $built.captured_rom --symbols $built.symbols
.venv/Scripts/python.exe tests/test_boris_walk_runtime.py --rom $built.captured_rom --symbols $built.symbols
.venv/Scripts/python.exe tests/test_boris_model_runtime.py --rom $built.captured_rom --symbols $built.symbols
.venv/Scripts/python.exe tests/test_boris_nsp_runtime.py --rom $built.captured_rom --symbols $built.symbols
.venv/Scripts/python.exe tests/test_boris_dsp_runtime.py --rom $built.captured_rom --symbols $built.symbols
.venv/Scripts/python.exe tests/test_boris_weapon_visuals_runtime.py --rom $built.captured_rom --symbols $built.symbols
```

Check each command's exit code and stop/fix on failure. Add a dedicated compiled
projectile-family suite if that makes rocket/laser coverage clearer. Run the
five Blender scripts using the README commands with the final export's donor
directory. Compare inherited-fighter effects against the baseline ROM/symbols
using the effects suite's `--baseline-rom` / `--baseline-symbols` options.
Ordinary discovery skips compiled suites; skipped tests are not passes.

Preview every new gun in idle/walk, switch, first shot, later shot markers and
recovery, both facings. Inspect side/three-quarter close-ups at the grip/muzzle,
plus projectile-only and rocket-blast frames. A muzzle marker alone is not
proof that authored flash geometry is aligned. Preserve useful evidence.

Completion means the entire chosen batch is in one built rotation, with
working projectile/effect differences, all required offline checks passing,
repeatable exports, documented provenance and an exact ROM deliverable. Merely
adding registry entries/models, or showing an explosion without its damage
lifecycle, is incomplete. Live acceptance remains the user's fresh-ROM check:
cycle all guns, test single/burst shots, reflect/absorb, hit shields/terrain,
detonate rockets near multiple fighters, land on platforms, respawn and Tag Team.

## 10. Reference index and evidence

These original-game screenshots were visually inspected during planning.
Use them as the silhouette/color sheet while modeling; the watch's green
screen tint should not become the gun's material color.

| Gun | Original model view | Source behavior / asset reference |
| --- | --- | --- |
| AR33 | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_ar33.jpg) | [Supplied model's source page](https://models.spriters-resource.com/nintendo_64/goldeneye007/asset/296527/); [weapon data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/m16/gunWeaponStat.inc.c). |
| KF7 | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_kf7.jpg) | [Original model page](https://models.spriters-resource.com/nintendo_64/goldeneye007/asset/296525/); [weapon data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/ak47/gunWeaponStat.inc.c). |
| Sniper | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_sniper.jpg) | [Weapon data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/sniperrifle/gunWeaponStat.inc.c). |
| Moonraker | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_laser.jpg) | [Firing still](https://goldeneyedepot.com/images/weapons/laser_firing.jpg); [weapon data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/laser/gunWeaponStat.inc.c). |
| Rocket Launcher | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_rl.jpg) | [Launch still](https://goldeneyedepot.com/images/weapons/rl_fire.jpg); original moving-object/smoke/impact code linked in section 3. |
| Golden Gun | [Watch model](https://goldeneyedepot.com/images/weapons/weapon_watch_gg.jpg) | [Weapon data](https://github.com/n64decomp/007/blob/master/assets/obseg/gun/goldengun/gunWeaponStat.inc.c). |

The AR33/KF7 source flags support burst behavior and an accurate first shot;
the plan deliberately preserves the existing Smash event cadence. The sniper
data supports a single-shot rifle. Treat the blue laser and smoke/projectile
code as stronger effect evidence than generic fan descriptions. Technical
source links are to the original-game decompilation; balance values, colors
chosen for adapted flashes, low-poly budgets and hitbox values in this handoff
are this project's design decisions.

Local entry points for the implementing agent, all under the Boris repository:

| Concern | Files |
| --- | --- |
| Authoring contract | `extra_characters/Boris/boris.blend`, `profile.json`, `animation_sources.json`, `README.md` |
| Registry and generated runtime records | `extra_characters/Boris/weapons.json`, `scripts/boris/weapons.py`, generated `extra_characters/Boris/weapons_data.asm` |
| Firing, switching, persistent drawing | `extra_characters/Boris/BorisNSP.asm`, `BorisDSP.asm`, `BorisWeaponVisuals.asm`, package `main.asm` and additions |
| Resource serialization and export | `scripts/humanoid/model.py`, `scripts/boris/projectile.py`, `scripts/humanoid/export_package.py`, `scripts/humanoid_pipeline.py`, `scripts/build-boris.ps1` |
| Asset fitting and previews | `scripts/boris/import_klobb.py`, `create_pp7.py`, `render_preview.py` |
| Existing test patterns | `tests/test_boris_weapons_export.py`, six compiled suites listed above, `tests/blender_boris_weapons.py`, README's other Blender checks |

Planning evidence under ignored `artifacts/boris/arsenal-plan/` includes the
supplied archive copy/hash, extracted AR33 data, texture/geometry audit, source
side projection, native-size estimate, preserved user screenshot, and the
read-only native-helper/packing audit. These are research artifacts, not a new
arsenal build. No game source was changed for this plan. Preserve this evidence
when starting implementation; the current dirty game files belong to PP7.

## 11. Prompt for the implementing agent

> Implement `docs/boris-goldeneye-arsenal-plan.md` completely in the current Boris
> working tree. Preserve the uncommitted PP7 implementation and all accepted
> existing assets/behavior. Use the supplied AR33 archive and linked N64 visual
> references; complete the resource-budget work before adding the whole batch.
> Build, inspect previews, run Python/Blender and matching compiled-ROM checks,
> fix failures, and deliver the immutable final ROM with honest offline results.
> Do not operate the emulator. Continue through the full implementation rather
> than stopping after a scaffold, model import or plan.
