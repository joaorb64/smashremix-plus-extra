# Boris RC-P90 neutral special — implementation plan

Status: implementation authorized and completed offline, 2026-09-19; live
acceptance and the user's final animation remain pending. This document records
the design. See `extra_characters/Boris/README.md` for the implemented animation
handoff and `docs/boris-validation.md` for build/test evidence. Work remains on
`codex/boris-foundation` in this repository.

Implementation notes: temporary gun display uses native form invalidation and
reset, not a saved display stack (Piano's old comment was misleading). A per-move
event cursor consumes exported marker thresholds directly, including skipped or
repeated frames. Clearly marked placeholder Actions make the move testable while
awaiting the user's motion. No normal held-item visibility is changed.

## Intended move

Press neutral B: Boris brings out the RC-P90, aims forward, fires, lowers it,
and returns to normal. The weapon is visible only during this sequence. The
move works on the ground and in the air and replaces Falcon Punch's behavior,
hitboxes, effects and sound events for Boris.

Proposed first version: one short, three-shot burst per press, modest damage
and knockback, visible brief bullet tracers, and a distinct recovery. This is
a first-version baseline accepted with implementation of this plan, not final
balance. Damage, shot spacing, range and total duration remain tuning
values. No ammo/reload system is needed for this version.

Grounded Boris stays in place with normal ground friction. Airborne Boris
continues falling with normal gravity and limited horizontal control. Landing
or leaving a platform continues the same move phase without repeating shots.
Damage, capture, death or another forced exit cancels the remaining burst.
Already-created bullets complete their own lifetime.

If hold-to-fire is selected, settle that before animation authoring: use
draw, firing-loop and holster Actions with a minimum burst and release/recovery
rules instead of the single one-shot contract below.

## Findings from this checkout and supplied archive

- `extra_characters/Boris/config.yaml` inherits `CAPTAIN`. `main.asm` only
  replaces idle, taunt and walking parameters. Ground/air neutral B still uses
  Falcon's entry routines and actions `0xE4` / `0xE5`.
- The supplied ZIP contains `RCP90.obj`, `RCP90.mtl` and five opaque PNGs:
  four 32x32 maps and one 1x1 map. The mesh has 252 triangles. The textures fit
  the existing per-texture RGBA16 limits; final scale, grip and quantization
  still require validation. Treat the files as asset data; there is no animation
  or executable authoring workflow in this archive.
- The current exporter combines geometry by owning bone and gives the native
  hand forms the same display list. A gun simply weighted to the hand would
  appear permanently. Animated Blender visibility is not supported.
- `hand.R` is descriptor index 12, engine joint 16. Preserve this distinction
  when obtaining the world-space muzzle position. The existing held-item joint
  and pelvis accessory joint are not replacement gun bones.
- Animation bindings currently accept exactly `IDLE`, `TAUNT`, `WALK`; adding
  neutral B requires extending the supported export contract.

Archive: `C:/Users/jack/Downloads/Nintendo 64 - GoldenEye 007 - Weapons - RC-P90.zip`.
SHA-256: `2EE53F28602999B6682A99464E5F46094BB1B81B2ABB378124326703154BA04B`.

Useful implementation references:

| Reference | Reuse the pattern for |
| --- | --- |
| `extra_characters/Rebecca/RebeccaSpecial.asm:17` | Consume and clear a timed shot flag exactly once. |
| `extra_characters/Rebecca/RebeccaSpecial.asm:23` | Transform a muzzle offset from a model joint into world coordinates. |
| `extra_characters/Rebecca/RebeccaSpecial.asm:60` | Create a fighter-owned projectile, set speed/facing, create a muzzle effect. |
| `extra_characters/Rebecca/RebeccaSpecial.asm:97` | Explicit projectile collision and reflection callbacks. |
| `extra_characters/Snake/SnakeSpecial.asm:2089` | Preserve animation progress through a ground/air transition. |
| `smashremix/src/Piano/Piano.asm:550` | Preserve a model part's display and restore it on action change. |
| `smashremix/src/SinglePlayerModes.asm:6397` | Native model-form selection for Conker's chainsaw and Lanky's gun. |
| `smashremix/src/Peppy/PeppySpecial.asm:1283` | Stage collision, impact effects and projectile destruction. |
| `smashremix/src/items/GoldenGun.asm` | Visual bullet inspiration; its item lifecycle and extreme damage are unsuitable defaults. |

These are reference implementations, not drop-in routines: joint IDs, action
IDs, resources and callback assumptions must be adapted for Boris.

## 1. Fit the weapon and provide the animation handoff

Preserve the incoming archive and a pre-edit Blender backup under ignored
`artifacts/boris/`. Import the gun into the authoritative `boris.blend`, retain
UVs, pack its textures, and fit its grip to `hand.R`. Keep the gun as a separately
identified rigid mesh so the exporter can distinguish it from Boris's normal
body. Preserve the rig's names, hierarchy, rest transforms and `profile.json`.

Define the support-hand contact and a fixed muzzle point in hand-local space.
Provide the fitted `.blend` to the user before final animation authoring, so
both hands and the recoil can be posed against the actual weapon. The gun
follows the right hand; no added bone or independently animated gun object is
required. A static muzzle helper may assist authoring and must not alter the rig.

## 2. Add a temporary gun display

Preferred implementation: extend the model exporter to generate a separate
right-hand display containing the hand plus RC-P90, and apply it only during
the move. Piano demonstrates a native mechanism that preserves a part's display,
temporarily overrides it, and requests restoration on action change. Adapt that
mechanism for Boris. Keep all three existing right-hand forms, their high/low
pairs, and the normal body free of the gun. No existing form is proven unused.

This is the first technical proof milestone. Emit normal and gun-bearing hand
display lists, their validated relocations and generated address metadata from
the same model export. Runtime code resolves the generated display through
Boris's loaded resource; it must not embed a guessed ROM address. Keep the native
model-form tables and external dependency contract intact where possible.

Prove default-hidden, draw, holster and forced-exit restoration before building
the full move. Explicitly restore at `GUN_HIDE`, and verify that landing/leaving
a platform reapplies the visible gun when appropriate without stacking saved
model parts. Cover both detail levels, costumes and ordinary hand changes.
If the temporary display path cannot provide reliable scoped restoration, use a
separate transient visual attachment following the hand's full transform;
that fallback needs explicit creation, owner-lifetime and destruction handling.
Neither approach consumes the normal held-item slot.

Adding a fourth native hand form is another format possibility, but requires
expanding/relocating the main model-part table and its dependency chains. It is
unnecessary if the smaller temporary-display proof succeeds.

## 3. Define and export the user's animation

For the burst version, add nonlooping `NSP_GROUND` and `NSP_AIR` slots to
`scripts/humanoid/bindings.py` and `animation_sources.json`. Suggested Action
names: `BORIS_NSP_GROUND` and `BORIS_NSP_AIR`. Both slots can initially reference
the same Action if it looks appropriate in both states.

Use the existing 60 FPS `HumanoidRig` authoring contract. Animate draw/aim,
recoil and recovery through the pose bones; translate only the permitted pelvis.
Keep ground and air versions on a matching event timeline so transitions can
preserve both pose phase and shot progress.

Proposed per-Action markers: `GUN_SHOW`, `SHOT_1`, `SHOT_2`, `SHOT_3`, `GUN_HIDE`.
The Action's end defines move completion. Add exporter support that reads these
markers and generates the corresponding runtime event schedule. Validate their
presence, ordering, integer game ticks and position within the Action; all
shots must occur while the gun is shown. These markers are a new export feature,
not something the current runtime already reads.

Generate show/hide, firing flags, shot sound and muzzle flashes from this one
schedule. Export animations, model, events and affected metadata as one validated
set. A missing Action or incomplete export must leave the installed package
unchanged. Extend provenance hashing to cover every new runtime input.

## 4. Replace Boris's neutral-B state logic

Add package-local `BorisNSP.asm`, include it from `main.asm`, and override Boris's
ground/air neutral-special entry tables. Replace both action parameter records
and their main/interrupt/physics/collision handlers. Reuse Boris's `0xE4`/`0xE5`
slots for the one-shot design; the code can give them Boris-specific names.

Entry initializes the event/shot state. Timed commands apply the gun display and
request shots; the handler consumes each request once. Completion restores the
normal hand and returns to idle or fall. Ground/air transitions preserve progress
and consumed events. Use animation event scheduling rather than exact floating
point frame-equality checks. Hitlag must not create extra rounds.

Clear pending firing flags and restore visuals on every forced exit, including
damage, grab, death, respawn and Tag Team replacement. Keep transient state per
fighter so two Borises cannot affect each other's gun or burst.

Audit ordinary held-item behavior. If a carried item is temporarily hidden for
the two-handed pose, restore its prior visibility on every exit and leave its
ownership intact. `Moveset.HIDE_ITEM()` controls that carried item, not RC-P90
visibility. Preserve native B-button item-use precedence where it applies.

Retain the package's existing Falcon support needed by other specials/entry.
Audit obsolete neutral-B dependencies before removing any resource/preload.
Keep integration in Boris's package/additions and preserve native InputDelay.

## 5. Add projectiles, effects and tuning

Create a Boris-owned bullet descriptor/resource set using Rebecca/Peppy's
projectile patterns. Spawn each round at the calibrated muzzle transformed
through Boris's actual right hand, with velocity in his facing direction and
the gameplay depth convention. Add a brief muzzle flash, firing sound and impact
effect synchronized to the same shot event.

Proposed collision rules: disappear on stage, opponent or shield contact;
reflectable with correct owner/team transfer; no piercing or splash damage;
not absorbable as an energy attack. Verify the engine flags/callbacks enforce
those choices rather than inheriting laser behavior accidentally. Bound lifetime
and active projectile use. Handle genuine projectile-allocation exhaustion
locally; do not add shared null checks to conceal missing resources.

Register resource dependencies and Tag Team preloads under Boris. Keep damage,
speed, lifetime, knockback and effects in clearly named move data. The imported
gun asset supplies appearance only; it does not include a shot sound or gameplay
projectile, so select an existing game sound for the first version.

## 6. Verification and acceptance

- Python: new bindings/event validation, gun/body separation, texture and
  relocation validity, deterministic export, and complete staging failure
  preserving the previous package.
- Blender: unchanged skeleton/rest transforms; decoded fidelity of the user's
  Actions; grip, support hand and muzzle alignment during draw/fire/recovery.
- Build through `scripts/build-boris.ps1` using the existing dependency lock.
  No routine dependency installation or upgrade.
- Add a compiled-ROM neutral-B suite using that build's matching ROM/symbols:
  custom entry/action/script/resource wiring, correct hand lookup, event
  consumption, transitions and scoped cleanup. Retain the walk/model/native
  special regressions and verify native Captain's behavior is unchanged.
- User-run emulator acceptance: gun absent outside the move; draw/fire/holster
  on ground and in air; correct facing and muzzle; shield/reflection/stage
  contact; landing/edge transitions without repeated shots; interruptions,
  items, death/respawn, multiple Borises and Tag Team without lingering guns.
  Check gameplay feel and tune damage/cadence/recovery against the final animation.

Record offline checks separately from live results with the build hash and
fighter ID. The user operates the emulator. The next concrete deliverable is
the fitted gun/animation handoff and a proven visibility path; final animation
integration and timing follow when the user's Action is available.
