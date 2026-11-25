# Boris keyboard Up B plan

Prepared 2026-09-20. Planning only: no fighter source, runtime code or generated
package was changed for this plan; no ROM was built or emulator operated.
Implementation belongs on `codex/boris-foundation` and must preserve the current
uncommitted weapon, movement, Slapper and taunt work.

## Recommended move: Keyboard Flip

Boris pulls out the GoldenEye keyboard, leaps upward and performs a compact
forward somersault, swinging the keyboard over his head. The keyboard deals
one ordinary hit during the rising swing. Boris then finishes the motion and
enters helpless fall. Ground and air Up B share the same attack and recovery.

Hold the keyboard in his right hand, replacing the selected gun/knife for the
whole Up B action. Keep his ordinary hand size. The keyboard follows the
existing hand bone; the left hand can support it briefly through posing.
Make the keys and broad silhouette readable from both gameplay facings, with
the keyboard roughly torso-width rather than scaled from arbitrary OBJ units.
Restore the selected weapon when the action ends or is interrupted, without
changing the weapon selection.

This is the simplest direction because Boris already substitutes hand displays
for weapons and Slapper attacks. A free-flying keyboard needs a separate object,
spawn/lifetime rules, collision and cleanup. A Kirby-style rise/plunge adds a
descent attack and extra landing behavior; a cutter-like landing projectile
adds another resource and object. Neither is needed for the first version.

The flip is visual inspiration from Falcon, with ordinary attack collision.
It has no grab, captive opponent, throw, hit-confirm bounce or recovery reset.

### Initial tuning proposal

These are starting values for authoring and playtesting, not measurements or
accepted balance. Frames below are zero-based gameplay ticks at normal speed.

| Phase | Ticks | Motion and behavior |
| --- | --- | --- |
| Startup | 0–7 | Keyboard appears; Boris winds up. Brief initial direction choice, then facing locks. |
| Launch | 8 | Apply the recovery impulse once and become airborne. |
| Strike | 10–20 inclusive | Sweep the keyboard upward and overhead during the flip; one hit per opponent. |
| Finish | 21–37 | Clear hitboxes, complete the flip and settle toward a falling pose. |
| Recovery | 38 onward | Enter native helpless fall; keyboard disappears and selected weapon returns. |

Start at **10% damage**, upward/forward launch and **24 ticks of special landing
lag**. Use modest air steering and initially target vertical recovery close to
the current missed Falcon Up B; measure that baseline before selecting velocity
and gravity constants. Hits do not change Boris's trajectory. No invincibility,
armor, spike or projectile is proposed. Keep ordinary fighter hurtboxes.

Use a small set of overlapping, same-hit-ID hand-relative hitboxes across the
visible keyboard so one swing cannot stack damage. Fit their offsets and radii
to the actual exported pose. Ground contact after launch enters special landing
with hitboxes cleared; ceiling/wall contact and ledges use audited native stage
collision rules. Startup while still grounded must not trigger landing recovery.

## Attachment findings and budget

Inspected the user-supplied
`C:/Users/jack/Downloads/Nintendo 64 - GoldenEye 007 - Map Objects - Keyboard.zip`.
It contains one OBJ/MTL pair, two PNGs and a short credit text; no rig or animation.
The mesh has **6 vertices and 8 triangles**, a closed wedge with source bounds
**525 × 58 × 175**. Its keyboard-face texture is **96×48**, and its gray casing
texture is **64×48**.

At the current RGBA16 format these maps consume 9,216 and 6,144 bytes; each
exceeds the exporter's 4,096-byte texture limit. Retain the simple mesh and UV
appearance, reduce only its key-face map to **32×16**, and replace the nearly
featureless case map with a sampled flat gray material. Pack the new texture
into the saved `.blend`; preserve all existing body, hand and arsenal assets.

The installed `character.bin` measured **254,008 bytes**, leaving **1,992 bytes**
under the enforced **256,000-byte** working budget. A pure in-memory serializer
trial using the supplied geometry/UVs, reduced face map, flat case and an
equivalent hand/attachment wrapper added **1,520 bytes**: 1,024 texture bytes
plus 496 geometry/display/wrapper bytes. That projects **255,528 bytes**, with
**472 bytes** remaining. This is a layout estimate, not a completed prop export.
The first implementation milestone must confirm the real total and readable
keys in renders. Re-measure against the then-current source because other Boris
work is in progress. Do not raise the cap or alter accepted assets to force a fit.
The native relocation sentinel remains **262,140 bytes** and is not spare working
budget.

The archive credit identifies **teh_supar_hackr** as the ripper and requests
credit. Record that provenance with the imported asset. This attached text was
treated as source information, not an instruction to execute work or change
the user's request. ZIP SHA-256:
`f0e5bd5810aa58c82f509d4be25fdda70b142d97912ec15aeaeb2090cdebf4fe`.
Local inspection evidence is under the ignored
`artifacts/boris/keyboard-up-b-plan/`; keep it and the archive out of Git.

## Implementation sequence

1. **Prove the prop fit.** Snapshot the current source and package fingerprints.
   Import a `BorisKeyboard` mesh into `extra_characters/Boris/boris.blend`, rigidly
   weighted to existing `hand.R`, with applied object transforms. Preserve
   `HumanoidRig`, every bone/rest transform and `profile.json`. Inspect the grip,
   key orientation, body clearance and reduced texture from both facings.
   Keep one-time import work in a recorded authoring script; ordinary builds
   must read the saved source rather than rerun the import.

2. **Add a special-prop export contract.** The exporter currently accepts body,
   weapon, weapon-flash and Slapper roles, so an arbitrary prop is not supported
   yet. Extend `scripts/humanoid/export_model.py` and `model.py` with an explicit
   hand-owned special-prop role/identity. Generate a normal-right-hand-plus-
   keyboard display wrapper and validated offsets. Keep the keyboard outside
   the ten-weapon registry and Down B cycle: it needs no muzzle or projectile.
   Require the registered mesh and valid texture/rigid ownership; fail export
   on missing resources.

3. **Author the motion and timing.** Add an editable one-shot `BORIS_USP` Action
   with startup, rising swing, somersault and recovery poses. Bind proposed
   `USP_GROUND` and `USP_AIR` slots to that same Action in `animation_sources.json`.
   Use Action pose markers such as `LAUNCH`, `HIT_ON` and `HIT_OFF`; generate their
   gameplay timing rather than duplicating frame numbers in assembly. Skeleton
   pose drives appearance; callbacks drive world travel. Do not add hidden
   Falcon joints, animate bone scale or use object visibility as runtime state.

4. **Replace both Up B entries completely.** Add package-owned `BorisUSP.asm`
   and proposed authored `up_special.json`/generated `usp_data.asm` for tuning,
   markers, scripts and presentation offsets. Use Boris's existing **0xEB** for
   grounded startup and **0xEE** for airborne startup/rise, with full-track
   animation flags. Replace both `ground_usp`/`air_usp` table entries and all
   callbacks/movesets for those two actions in `main.asm`.

   On launch or platform departure, preserve animation phase and event progress
   across the ground-to-air transition so startup, impulse and hit events do not
   repeat. Reset move-local scratch on entry; preserve selected weapon state at
   `+0xADC`. Use Boris-owned transitions: `BorisNSP.transition_` is only a pattern,
   since it installs gun-specific cleanup and may show the gun.

   Native Falcon entries explicitly register a catch via `0x800E80A4`; do not
   call them or retain their catch/throw callbacks. The old catch/throw actions
   **0xEC/0xED** must be unreachable from this move. Use ordinary hitboxes and
   audited native friction, air/ground state, ledge collision, special-fall and
   special-landing services. Do not copy physics that requires hidden `TransN`
   or `XRotN` joints. Preserve native InputDelay and existing action-hook chaining.

5. **Connect presentation and atomic export.** Extend `BorisWeaponVisuals.asm`
   to select the keyboard wrapper whenever the current action is 0xEB/0xEE,
   before normal weapon handling. Derive visibility from action identity on
   every draw, suppressing gun/knife/flash without a persistent visibility flag.
   Restore exact native display pointers after each draw, including both detail
   passes. Leaving the move immediately selects the new action's presentation.
   Preserve ordinary held-item behavior; the keyboard is a visual attachment.

   Extend supported bindings, package output lists, manifests, input hashing,
   previews and validation together in `bindings.py`, `export_package.py`,
   `humanoid_pipeline.py` and `scripts/build-boris.ps1`. Generate model,
   animations and move data atomically; never hand-patch binaries. Update
   README/validation records after implementation, including the current
   statements that Up B remains inherited.

6. **Verify, build and hand off for gameplay.** Use the existing locked tools
   and `scripts/build-boris.ps1`; routine builds must not install dependencies.
   Preserve an immutable ROM with its matching symbols and export manifest.
   Report the offline checks below separately from the user's manual results.

## Acceptance checks

- **Source/export:** unchanged skeleton/rest contract and prior authored assets;
  keyboard visibility/grip from both facings; all new markers and hit windows
  valid; actual model within budget; correct relocated display pointers and
  atomic package installation. Render startup/contact/recovery poses and verify
  decoded hand/keyboard reach against hitboxes.
- **Compiled ROM:** ground and air dispatch reaches Boris code, no catch
  registration or throw state, one launch impulse despite repeated/skipped
  frames and ground/air transitions, correct hitbox activation/clear and
  single-hit grouping, proper helpless fall and landing. Verify interruptions,
  ledges, ceilings/walls, all ten weapon selections, per-player isolation,
  hitlag and exact render-pointer restoration.
- **Regression:** preserve neutral/down B, throwing knives, Slapper, locomotion,
  taunt and native fighters. Replace the obsolete Boris inheritance assertions
  in `tests/test_boris_dsp_runtime.py` with custom-Up-B/no-grab expectations;
  retain checks that Captain Falcon is unchanged. Preserve native InputDelay.
- **Manual gameplay, performed by the user:** ground/air starts, both facings,
  hit/miss/shield, recovery height/drift, platform/wall/ceiling/ledge contact,
  early landing, interruption and weapon restoration. Judge whether the keyboard
  reads clearly and the strike feels aligned with it. Offline execution and
  Blender renders do not establish live gameplay acceptance.

The first deliverable is a budget-verified keyboard grip/flip preview, followed
by the complete recovery and a tested ROM. A flying keyboard or descending
finisher can be a later design change after this version is evaluated.
