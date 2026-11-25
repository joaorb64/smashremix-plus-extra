# Boris authoring guide

Status: **candidate; live emulator qualification is pending**. Builds and
offline tests establish source/export correctness, not gameplay acceptance.
Do not treat this as a frozen runtime skeleton until the live checklist below
has passed against the same final ROM.

## Start animating

Open `boris.blend` in Blender 5.2.0 LTS. Select `HumanoidRig`, enter Pose Mode,
and animate bones in the **Pose** bone collection. The **Runtime compatibility**
collection is hidden intentionally. `HumanoidMesh` now contains the fitted
GoldenEye 007 Boris Grishenko mesh, its original UVs and 20 packed textures.
The original rig names/rest transforms and original three Actions are preserved.
Boris owns neutral B and Down B: neutral B uses the selected weapon from the ten-weapon
GoldenEye arsenal, and Down B cycles between them. The selected weapon stays visible in the right hand
during idle and movement. A attacks replace it with the GoldenEye Slapper:
1.25× hands for ordinary strikes and 2× hands for smashes throughout each action.
The selected weapon returns afterward. Throwing Knives use a separate throwing
motion and leave the hand empty between release and rearm. Boris also has authored
run/jump, dash, stop and pivot poses, with lower jumps and his own slower ground
and air movement. The current source also includes the keyboard-flip Up B.
Other uncovered gameplay retains its Falcon paths. Firing and switching use
ordinary editable Actions; see the handoff below.

`USER_IDLE` is a small, editable 60-tick breathing loop. `ARTICULATION` is a
160-tick diagnostic motion demonstrating independent and combined human poses.
`BORIS_WALK` is the returned 43-tick walking loop. `BORIS_RUN` is the returned
46-tick run, and `BORIS_JUMP` holds the full editable jump sequence at frames
0–84. `BORIS_TAUNT` is the 157-tick "I am invincible!" taunt; its untouched
supplied source is preserved as `BORIS_TAUNT_ORIGINAL`. These are ordinary
Blender Actions. Save the file after editing.

From the repository root, export and build with one command:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-boris.ps1
```

The command extracts the verified native donor, starts a fresh Blender process,
exports model and animations into staging, validates every output file
before installing them, and builds the ROM. It does not save or overwrite the
Blender source. Logs, export reports, and immutable ROM snapshots are under
`artifacts/boris/`. The build prints the current fighter ID and ROM hash.

The source bindings live in `animation_sources.json`:

- `IDLE`: `USER_IDLE`, looping.
- `TAUNT`: `BORIS_TAUNT`, one-shot; voice/pose timing derives from its Action
  markers (details below).
- `WALK`: `BORIS_WALK`, looping across slow, medium and fast walking.
- `RUN`: `BORIS_RUN`, looping; footsteps derive from its Action markers.
- `DASH`, `RUN_BRAKE`, `TURN`, `TURN_RUN`: Boris's authored ground transitions.
- `JUMP_SQUAT`, `JUMP`, `JUMP_BACK`, `JUMP_AERIAL`, `JUMP_AERIAL_BACK`,
  `FALL`, `LANDING`: ranged/retimed one-shot clips from `BORIS_JUMP`.
- `NSP_GROUND`: `BORIS_NSP_GROUND`, one-shot selected-weapon burst.
- `NSP_AIR`: `BORIS_NSP_AIR`, one-shot burst with matching timing.
- Other guns: `NSP_<WEAPON>_GROUND/AIR`, independently timed Action pairs.
- `DSP_GROUND`: `BORIS_DSP_GROUND`, one-shot weapon switch.
- `DSP_AIR`: `BORIS_DSP_AIR`, one-shot switch with matching timing.
- `USP_GROUND`, `USP_AIR`: keyboard-flip Up B with matched event timing.
- `KNIFE_GROUND`: `BORIS_KNIFE_GROUND`, one-shot throwing motion.
- `KNIFE_AIR`: `BORIS_KNIFE_AIR`, one-shot throw with matching timing.
- Thirty-three Slapper attack/recovery bindings, detailed below. Only
  `RAPID_LOOP` loops; the other melee Actions are one-shots.

To try your first one-shot, create a named Action such as `WAVE`, save the scene,
and change the `TAUNT` action name to `WAVE`. To replace the idle, edit
`USER_IDLE` or change its binding. No exporter code changes are needed.
Grabs, throws, stage entry, selection and result poses now have Boris-owned
source; see the presentation handoff below. Uncovered item/status animations
retain their inherited paths.

## Throws and presentation polish

Forward throw is a two-handed shove (9%, release tick 13, 34 ticks total).
Back throw is an awkward rear toss (11%, release tick 20, 42 ticks total).
The low grab and pull, victim carry positions, native release events and bare
hand presentation are authored together. Native GrabWait holds Pull's final
pose; it has no independent motion descriptor.

Character select now shows BORIS name art, his own model-rendered portrait and
flash, and a glasses-and-checked-shirt stock/D-pad icon. Single-player names,
progress and boss icons are also installed. Selection uses the existing
“I am invincible!” line instead of “Bonus Character”; a dedicated spoken
“Boris!” recording is still an optional future asset.

The stage entrance adjusts his glasses without Falcon's vehicle. Three
victory poses, selection reaction and a loser clap replace inherited menu
motions. See [boris-throws-presentation.md](../../docs/boris-throws-presentation.md)
for source, integration and offline verification details. Builds export the
saved Actions and stock sprite with the model; no generated binaries are
hand-edited. Gameplay/UI composition still require the user's live review.

## Low attacks, hip-fire and silhouette polish — 2026-11-22

The hip-fire portion was subsequently rejected and replaced by standing aim;
see the upright-firing handoff below. The low melee strikes and slimmer mesh
remain in place.

The standing jab chain, rapid slaps and level/downward forward tilts now strike
in the same low band as the working down tilt. Neutral B uses a bent-knee
hip-fire pose with its actual muzzle lowered; its shot timing, projectile
angles and weapon balance are unchanged. The shirt is up to 10% narrower and
18% shallower through the waist, fading toward seams. Height, textures and the
rig/rest contract are preserved. All edits live in this `.blend`;
`scripts/boris/polish_source.py` records the one-time operation.

See [the polish audit](../../docs/boris-polish-audit.md) for measurements,
verification, the Jigglypuff live checklist, shared gun-cadence findings, and
missing audio/menu assets. A clean “Boris!” recording remains a future asset; the presentation pass
now reuses the supplied “I am invincible!” line in place of the fallback.

## Standing firing restoration — 2026-11-22

All nine guns now use the preserved upright, one-handed firing motion. The
gun is raised to chest height, the free arm hangs at the side, and the pelvis,
torso and legs stay at standing idle throughout startup, shots and recovery.
The rejected crouch/thrust is archived locally and is no longer an active
Action or cadence reference. Gun timings, damage and Klobb's deliberate
scatter are unchanged. See [boris-upright-firing.md](../../docs/boris-upright-firing.md).

## "I am invincible!" taunt

`BORIS_TAUNT` is a 157-tick (about 2.62-second) one-shot authored from the
supplied 150-tick handoff Action. The speaking gestures between the original
`VOICE_END` (116) and the extended window were stretched so the spoken line
fits at natural speed; startup and recovery keep their original pace. The
voice is the original 1.50-second cut (24,065 samples, ending at tick
118.24): a re-cut 1.66-second ending was reviewed and rejected in favor of
the original take. During the flex, Boris turns his pelvis 75
degrees toward the camera (the default right-facing view) and returns before
the idle join. Pose markers drive the generated `taunt_data.asm` constants:
`VOICE_START` 28 (four ticks before the fists-up pose), `VOICE_PEAK` 73
(alignment reference only), `VOICE_END` 119, `FISTS_DOWN` 131. The untouched
import is preserved as `BORIS_TAUNT_ORIGINAL`.

The dedicated `BorisTaunt.asm` moveset plays one `Boris.FGM.I_AM_INVINCIBLE`
voice at `VOICE_START` and opens the native shield/grab cancel window at
`VOICE_END`; damage interruption and normal action changes stop the line. The
voice is the mono 16 kHz `sounds/i_am_invincible.wav`, encoded to VADPCM at
build time and registered as sound placeholder `7FF0` in `config.yaml`.
During the whole taunt the selected gun/knife and its flash are hidden and
Boris uses his ordinary fists; the previous weapon presentation returns on
completion or any interruption. Export rejects missing, duplicate, out-of-order
or out-of-range markers and a voice clip that would cross `VOICE_END`.

## Slapper A attacks

Boris now has authored palm strikes for jabs 1–3, a rapid-slap sequence, dash
attack, all five forward-tilt angles, up/down tilts, three forward-smash angles,
up/down smash, all five aerials and their routed landings, both get-up attacks,
and the quick/slow ledge-attack phases. Forward smash's unused intermediate
angle records and unused specific aerial landings retain native routing.

Every covered non-smash action shows **1.25× hands**; every smash shows **2× hands**.
These are linear palm/finger scales relative to the same naturally fitted 1×
Slapper. Both hands use the action's size for startup, contact and recovery.
The selected gun/knife and its flash are hidden during melee without changing
selection. Normal movement, ordinary landings, damage and other actions choose
their own presentation immediately. Dedicated aerial attack landings keep 1.25×
hands until recovery ends. Item attacks remain item attacks.

The four editable meshes retain the legacy names `BorisSlapper2x.L/.R` and
`BorisSlapper4x.L/.R`. Here `2` and `4` are stable normal/smash display selectors;
the actual scales are `boris_hand_scale` on the meshes and `hand_scales` in
`melee.json`. Export rejects a mismatch. These names do not prescribe geometry size.
They replace the original hand display rather than overlap its fist. Mesh
properties identify `boris_role='hand_variant'`, hand side and size. Each is
rigidly owned by its existing `hand.L` or `hand.R`; the rig and rest transforms
are unchanged. The wrist seam stays fitted. Do not animate bone scale or
visibility. `BorisWeaponVisuals.asm` substitutes both displays only for the
native draw and restores the exact pointers afterward.

The source is the user's GoldenEye `Slapper(1).zip`, ripped by
**teh_supar_hackr**. The imported first-person sleeve was removed. New hand
geometry was reduced and its skin maps packed into two shared atlases with
16-pixel tiles. The revised hands use a warmer, lower-contrast palette sampled
from Boris's forearms. A 180-degree rotation about the fingers corrects the
original palm-direction assumption without reversing left/right anatomy.
The wrist covers are smaller; terminal forearm UVs avoid a colored texture
footer previously hidden by the oversized covers. Body/weapon geometry and
the original packed textures remain intact.
`scripts/boris/import_slapper.py`, `scripts/boris/refine_slapper_wrist.py` and
`scripts/boris/create_melee_actions.py` record one-time authoring. The fixed
skin wrist covers stay fitted while the palm/fingers change size. Ordinary
builds export the saved `.blend`. `scripts/boris/revise_slapper.py` records the
subsequent size, orientation, skin-color and wrist-UV correction.

`melee.json` owns action classification and damage/launch/hitbox tuning.
Its duration/marker fields are initial authoring hints; the saved Actions and
their Action pose markers own exported timing. Each hit has `HIT_n_ON` and
`HIT_n_OFF` with an inclusive start and exclusive end. `CHAIN_OPEN` controls
jab continuation, `LOOP_CHECK` the rapid-jab continuation check, and
`LANDING_ON/OFF` aerial landing/autocancel windows. Recovery Actions use
`INTANGIBLE_END` where required. Preserve marker order and place all events
before the Action endpoint. Export generates `melee_data.asm` alongside the
model and animation resources; do not hand-edit generated data.

Hand-centered hitboxes explicitly match the 1.25×/2× geometry; the size multiplier
does not multiply damage or knockback. All replaced attacks use hand strikes
instead of Falcon's foot hitboxes. Jab and dash movement use native ground
friction without Falcon's hidden animation-driven lunge. `BorisMelee.asm`
composes the locomotion action hook and handles Boris's jab continuation.
Ledge movement preserves the original native curves through a temporary
displacement descriptor around native physics. Those curves are extracted
from the verified donor by `scripts/boris/ledge_motion.py` and exported into
`BorisLedgeData.asm`; they do not add a bone or alter the rig.
Export requires the ledge clips to retain their native durations (7/33 ticks
for quick phases, 18/24 for slow phases) so pose and displacement stay aligned.

Render the melee suite without saving the source:

```powershell
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --melee --output-dir artifacts/boris/slapper/previews
```

Use `--melee-slots JAB1,FSMASH` for a subset and `--motion-sequence` for
two-tick frame sequences. Preview visibility matches the runtime hand swap.
Offline checks validate exports, scripted events and native execution; manual
emulator acceptance of movement, hit reach and attack feel remains required.

## Run and jump

`scripts/boris/import_locomotion.py` records the one-time import of the two
Actions. It appends them without replacing existing meshes, materials, packed
textures, the rig or old Actions. The run's unsupported `item_light` rotation
curves were removed; that compatibility joint stays fixed. The real selected
weapon continues to follow `hand.R` throughout movement.

Run uses the complete 0–46 source range at 1.0 playback. Its Action pose markers
`RUN_STEP_LEFT` at 0 and `RUN_STEP_RIGHT` at 23 drive footstep sound/dust timing
through generated `locomotion_data.asm`. `BorisLocomotion.asm` retains native
slope contouring and waits for the actual animation loop before repeating.
Do not hand-edit the generated timing file.

`scripts/boris/create_locomotion_transitions.py` records the authored dash,
stop and pivot clips. They derive from the accepted idle/run poses and preserve
all prior Actions, meshes, textures and the rest rig:

| Binding / Action | Ticks | Pose joins |
| --- | ---: | --- |
| `DASH` / `BORIS_DASH` | 29 | Idle at 0; Run frame 0 at native dash-to-run tick 16; Idle at 29 if the dash ends. |
| `RUN_BRAKE` / `BORIS_RUN_BRAKE` | 30 | Run contact pose settles back to Idle. |
| `TURN` / `BORIS_TURN` | 12 | Turns to reversed Idle by facing-flip tick 4. |
| `TURN_RUN` / `BORIS_TURN_RUN` | 28 | Turns to reversed Run contact by facing-flip tick 19. |

The native dash-to-run input window is animation frame 16 through just before
17 at normal playback. The dash clip approaches that join using the end of
the actual run cycle; after the window its unused tail settles to idle.
Pivots keep the native entry world heading while the authored pelvis turns
180 degrees. This matches the next state's facing initialization without
rotating the fighter twice. Native sound/dust and facing/input events remain
in the existing movesets. Fixed brake/pivot clips begin at a run contact pose;
they do not dynamically blend every possible incoming run-cycle phase.

Falcon's running turn obtains physical displacement from a hidden `TransN`
joint, which the fixed Boris skeleton does not contain. Boris's existing
per-character `on_action_changed` entry installs a TurnRun-only physics
routine that evaluates the native displacement curve, scale and facing sign,
then scales travel by Boris's configured run speed divided by Falcon's 75.
At run speed 45, the pivot travels 60% of its original distance and cannot
bypass the slower run tuning. The ratio is read from the fighter's attributes.
It uses otherwise-unused motion flag 0 for the previous sample and resets it
on every entry. Flags 1/2 keep their native facing/brake events. Native status
changes restore normal physics on interruption or completion; no shared status
or InputDelay code is changed.

Use `--transitions --motion-sequence --weapon ar33` with
`scripts/boris/render_preview.py` to render these clips. Run
`tests/blender_boris_transitions.py` with a pre-import `--baseline` snapshot,
and `tests/test_boris_transitions_runtime.py --rom ROM --symbols SYMBOLS` for
compiled pose joins, input/facing events and native displacement comparisons.

Jump source ranges and exported durations are explicit in `animation_sources.json`:

| Binding | Source frames | Exported ticks |
| --- | --- | ---: |
| `JUMP_SQUAT` | 0–13 | 4 |
| `JUMP` | 14–40 | 35 |
| `JUMP_BACK` | 14–40 | 40 |
| `JUMP_AERIAL` | 14–40 | 50 |
| `JUMP_AERIAL_BACK` | 14–40 | 35 |
| `FALL` | 40–56 | 16, then hold |
| `LANDING` | 75–84 | 11 |

The new clips preserve native jump-state lengths and the four-tick squat.
Light landing plays at 1.0 and heavy landing at 0.5, as before. The fall holds
the airborne frame-56 pose; the source's later landing anticipation is excluded
so Boris does not crouch for landing while still airborne. The original full
Action and its `TAKEOFF`/`APEX`/`LAND` markers remain editable and intact.
Native callbacks still own jump transitions, collisions and recovery. The
source apex marker does not trigger a gameplay state, and landing only begins
on ground contact. World movement is never baked into the animation.

`config.yaml` owns Boris's movement preset. Run/dash are another 25% slower
than the previous 60/64 build, or 40% below Falcon's original 75/80:

| Attribute | Falcon / previous Boris | Current Boris |
| --- | ---: | ---: |
| Run / dash speed | 75 / 80 (previous Boris: 60 / 64) | 45 / 48 |
| Walk speed multiplier | 0.32 | 0.28 |
| Ground jump height multiplier / base | 1.0 / 24 | 0.9 / 22 |
| Ground jump horizontal multiplier | 0.31 | 0.26 |
| Aerial jump horizontal / height multiplier | 0.35 / 0.9 | 0.28 / 0.85 |
| Air acceleration / maximum horizontal speed | 0.04 / 31 | 0.03 / 25 |
| Gravity per tick | 3.4 | 3.6 |
| Fall / fast-fall speed limit | 66 / 100 | 60 / 90 |

These values lower both full jumps and short hops, reduce the double jump's
lift and lateral reach, and curb aerial drift. The stronger gravity makes the
ascent end sooner; lower fall limits keep the descent controllable. Native
traction, dash deceleration, air friction, four-tick jump startup, 16-tick
dash-to-run threshold, landing recovery, two-jump count and knockback weight
retain their prior values. Existing animation poses/timing remain intact.

The optional binding fields `start` and `end` select an inclusive source range;
`duration_ticks` resamples that range across the specified number of 60 Hz
intervals, including both endpoint poses. They affect visual timing. They are
rejected on the special-move slots whose existing event schedules require
their original timeline. All generated resources are validated/installed together.

Preview the motion with an actual selected weapon:

```powershell
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --locomotion --weapon ar33 --output-dir artifacts/boris/run-jump/previews/ar33
```

Run `tests/blender_boris_locomotion.py` in Blender and
`tests/test_boris_locomotion_runtime.py --rom ROM --symbols SYMBOLS` alongside
the existing checks. The user should manually check run/stop/reverse, slopes,
short/full/backward/double jumps, fast fall, platform/ceiling contact, varied
landing heights, interruption and continuous weapon presentation. Rendered
previews and compiled checks do not establish live gameplay acceptance.

## RC-P90 animation handoff

The fitted `BorisRCP90` mesh lives in this same `.blend`, rigidly attached to
`hand.R`; it preserves the supplied model's UVs and packed textures. The gun
is 35% larger than the initial import, scaled around the right-hand grip. The
standing firing Actions keep the free arm relaxed at the side. Keep the
gun's grip/scale in place while authoring. Its `boris_weapon_id='rcp90'`,
`boris_muzzle_local` and `boris_role='weapon'` properties identify the display
and muzzle.
Do not add bones, modify the rest rig or animate object visibility. The game
keeps the selected gun visible. Blender shows the mesh for posing;
the preview script selects one weapon and applies shot-only flash visibility.

`BorisMuzzleFlash` is a separate rigid `hand.R` mesh at the barrel tip, with
`boris_role='weapon_flash'` and `boris_weapon_id='rcp90'`. Its pointed white/yellow/orange geometry appears
for three animation ticks per shot and follows the gun's pose. Keep it aligned
with the muzzle when editing the gun. It uses opaque solid materials and two
crossed planes; no particle sprite or animated object visibility is needed.

`BORIS_NSP_GROUND` and `BORIS_NSP_AIR` own RC-P90's standing burst.
Each other gun has a `BORIS_NSP_<WEAPON>_GROUND/AIR` pair bound in
`animation_sources.json`. Their duration and markers must match within each
pair and agree with that weapon's `firing` entry in `weapons.json`, so landing
or leaving a platform preserves its own firing/recovery phase. The prior
standing reference motions are retained under
`BORIS_NSP_GROUND_UPRIGHT_REFERENCE` and `BORIS_NSP_AIR_UPRIGHT_REFERENCE`.

Use **Action pose markers**, not scene timeline markers. Current timing at
60 FPS, with the Action starting at frame 0:

| Marker | Frame | Behavior |
| --- | ---: | --- |
| `GUN_SHOW` | 3 | Begin RC-P90's active burst window. The gun is already visible. |
| `SHOT_1` | 6 | Fire the first round. |
| `SHOT_2` | 8 | Fire the second round. |
| `SHOT_3` | 10 | Fire the third round. |
| `GUN_HIDE` | 13 | End the burst window and clear its flash. The gun stays visible. |
| Action end | 26 | Return to idle/fall. |

Keep this ordering, with show after the first frame and hide before the final
frame. Export converts the marker positions to integer 60 Hz ticks relative
to each Action's start and generates `nsp_data.asm`; never edit that generated
file. Weapon-owned runtime event tables are generated in `weapons_data.asm`.
Change the saved Action markers and the weapon's declared cadence together;
export rejects stale or mismatched schedules. Assembly does not own shot times.
The historical `GUN_SHOW`/`GUN_HIDE` marker names remain for Action compatibility;
they no longer control whether the selected weapon appears during normal play.

RC-P90 neutral B fires one three-round burst per press. Its tuning is 2% per hit,
speed 240 native units/tick and lifetime 18 ticks. Rounds stop on stage, shield,
fighter or clashing hitbox contact, can be reflected, and cannot be absorbed.
The move uses normal gravity/friction and airborne control. Taking damage or
another forced action cancels remaining shots and the flash; existing
bullets finish independently. The gun does not occupy the normal held-item slot.
Each shot briefly shows a pointed white/yellow/orange flash at the barrel tip. Impacts
use the normal hit feedback without an added red explosion.
All of this still needs the user's live emulator acceptance against the build.

`BorisNSP.asm` owns shared firing behavior; `weapons.json` owns each weapon's tuning.
`scripts/boris/projectile.py` owns projectile attributes and tracer geometry.
Ordinary export regenerates the bullet, gun and animation resources together.
It also generates the main resource's `${FILE_6}` dependency so normal match
loading makes the bullet available before the first shot.
`scripts/boris/import_rcp90.py` records the one-time import/test-motion creation;
builds never rerun it or overwrite authored Actions.

Render the current draw/fire/recovery poses after locating Blender as below:

```powershell
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --neutral-special --output-dir artifacts/boris/nsp-preview
```

## Down B and the Klobb

Down B cycles **RC-P90 (0) → Klobb (1) → PP7 (2) → AR33 (3) → KF7 (4) →
Sniper (5) → Moonraker (6) → Rocket Launcher (7) → Golden Gun (8) →
Throwing Knives (9) → RC-P90**
on the ground or in air.
Selection belongs to each fighter independently. It survives landing, ordinary
actions, damage and interrupted moves; fresh spawn, stock respawn and Tag Team
re-entry reset to RC-P90. The selected weapon cannot change during an active
burst. Already-fired bullets retain their original attributes and velocity.

`BORIS_DSP_GROUND` and `BORIS_DSP_AIR` are nonlooping placeholder Actions. Keep
their Action pose markers and duration matched: `SWITCH_WEAPON` at tick 6,
`GUN_HIDE` at 14, and Action end at 20. Export derives `dsp_data.asm` from those
markers, with no dummy shot markers. The commit presents the newly selected gun
and plays an existing empty-gun click; it fires no bullet or flash. Interruption
before commit keeps the previous selection; after commit it keeps the new one.
Landing or leaving a platform preserves the phase and never commits twice.
The old inherited Falcon landing callback cleared the selection word; Boris
now bypasses that clear while retaining native landing and air-dodge behavior.
The weapon stays visible before and after both switch markers.

`BorisKlobb` is the supplied GoldenEye model fitted to the same right hand.
It is now twice its first-import size, scaled around that grip to give a muzzle
reach comparable to the accepted RC-P90. The smaller flash was repositioned
without enlarging it.
It has its own `boris_muzzle_local`; do not reuse the RC-P90 muzzle position.
`BorisKlobbMuzzleFlash` uses the accepted pointed shape at 60% of its dimensions,
centered on the Klobb barrel tip. Both are rigidly weighted to `hand.R`, with
roles `weapon`/`weapon_flash` and `boris_weapon_id='klobb'`.
The Klobb has its own fast-start three-shot Actions:
1% per round, speed 175, lifetime 18 and three-tick flash. Its deterministic
shot angles are −22°, +14°, −10°; facing mirrors horizontal velocity only. Native
reflection preserves vertical velocity and rotates the tracer to its new path.
This deliberately inaccurate scatter preserves the GoldenEye Klobb joke; keep
it when adjusting damage, firing speed or recovery.
RC-P90 uses 2% per round with tighter, faster bursts and its accepted larger model.

The silenced `BorisPP7` is a low-poly pistol authored from the user's supplied
reference images, with an angular dark slide, trigger guard, grip and long
suppressor. It has its own muzzle at the suppressor tip. `BorisPP7MuzzleFlash`
copies Klobb's flash dimensions, translated to that muzzle. Both use `hand.R`
and the same weapon/flash roles with `boris_weapon_id='pp7'`.

PP7 fires **one slightly downward round per neutral-B press**, at `SHOT_1`
(tick 6). Its damage is 3%, speed 220 and lifetime 18; sound and three-tick
flash match Klobb. Its dedicated Action returns at tick 18 and contains no
dummy second or third shot. Repeated or skipped animation frames cannot create
extra rounds. It stays selected and visible like the
other guns and does not fire continuously while B is held.

`BorisWeaponVisuals.asm` presents the selected gun on every normal fighter draw,
including after ordinary action changes and native hand/detail updates. The
temporary display substitution is restored immediately after drawing, so native
hand forms, held-item state and animation callbacks retain their normal ownership.
Unrelated moves cannot request a muzzle flash by reusing the motion flags. Native
whole-fighter visibility and special rendering effects still belong to the engine.

The authored `weapons.json` list owns stable IDs/cycle order, mesh and flash mesh
names, damage, speed, lifetime, flash duration, sound, one to three shot angles,
and gun `firing` entries containing shot ticks and recovery after the last shot.
The number of angles determines the number of rounds: `[0]` is a single straight
shot, `[0, 0, 0]` is a three-round straight burst.
Geometry, muzzle coordinates and matching Action markers remain in `boris.blend`. Export
generates `weapons_data.asm` with display offsets, muzzle vectors, immutable
projectile descriptors, shot counts, sine/cosine pairs, action pairs and event
tables. A single `bullet.bin` holds all ten
attribute blocks and six distinct projectile displays in slot 6. Do not hand-edit any
generated table or resource. The main dependency and Tag Team preload keep that
resource resident; native Falcon resources remain available for entry and swaps.

To add another gun, append the next stable ID and a unique key to the registry,
add its named gun/flash meshes in this `.blend` with matching metadata and its
own muzzle. Also extend the supported firing slots/action allocation in
`scripts/boris/firing.py` and the explicit native action declarations in
`main.asm`, then author its matching ground/air pair. The appender counts those
declarations when reserving native action slots. Recheck resource, quantization
and texture limits; keep existing stable IDs in place. Each Action contains
only its actual shot markers. Generated records keep the 0x50-byte stride:
shot count at 0x40, optional launch callback at 0x44, ground/air halfwords at
0x48, and a firing-table pointer at 0x4C. Knife's pointer is zero because its
dedicated throw path owns timing. Unused vector slots remain zero-padded.

## GoldenEye arsenal

These are Smash tuning values, with the original 1997 N64 game's silhouettes
and colors. Each gun now has an independently timed standing Action pair;
switching retains its existing motion and timing. See
[the gun balance handoff](../../docs/boris-gun-balance.md) for shot schedules,
recovery, intended roles and the live checklist.

| Gun | Rounds / angles | Damage per round | Speed / lifetime | Flash ticks |
| --- | --- | ---: | --- | ---: |
| RC-P90 | 3 / −4°, −4°, −4° | 2 | 240 / 18 | 3 |
| Klobb | 3 / −22°, +14°, −10° | 1 | 175 / 18 | 3 |
| Silenced PP7 | 1 / −4° | 3 | 220 / 18 | 3 |
| AR33 | 3 / −4°, −5.5°, −2.5° | 4 | 280 / 18 | 3 |
| KF7 | 3 / −4°, −8°, 0° | 3 | 220 / 18 | 3 |
| Sniper Rifle | 1 / −4° | 10 | 360 / 20 | 2 |
| Moonraker | 1 / −4° | 4 | 300 / 18 | 2 |
| Rocket Launcher | 1 / −4° | 14 total per target | 70 / 60 | 2 |
| Golden Gun | 1 / −4° | 18 | 320 / 16 | 2 |
| Throwing Knives | 1 / 0° | 6 | 110 / 30 | 0 |

AR33 uses the supplied original model, with its cutout map packed at 32×32 and
its constant dark texture replaced by an equivalent flat swatch. KF7, Sniper,
Moonraker, Rocket Launcher and Golden Gun are editable low-poly approximations
of the original N64 watch-menu references. `scripts/boris/create_arsenal.py`
records the one-time authoring; ordinary builds read the saved `.blend`.
Every new gun and its flash is rigidly attached to `hand.R`, with its own
`boris_muzzle_local` at the barrel or emitter tip. The prior meshes, materials,
rig and Actions are preserved.

AR33/KF7 use the existing gold tracer. Sniper uses a longer, thinner tracer;
Golden Gun has a bright narrow gold shot with stronger knockback. Moonraker
has blue/white muzzle geometry, a blue bolt and a short, non-damaging blue
impact spark. All flight projectiles can be reflected and shielded; only
Moonraker can be absorbed. The ballistic sound is existing `0x04C2`, Moonraker
uses Fox's native blaster `0x0007`, and rocket launch/impact use native small
explosion `0x0000`. These are existing Smash sounds, not imported gun samples.

Rockets fly straight, emit a half-scale common smoke puff at launch and every
four remaining flight ticks, and detonate on stage/fighter/shield/clash contact
or expiry. `BorisProjectiles.asm` converts the same native weapon object to a
stationary radius-180 blast, emits the common bright explosion effect at impact,
and removes it on the fourth subsequent native update. It preserves current
damage, reflected ownership/team and victim history: the directly struck fighter
takes one hit, while untouched nearby targets can be hit by the blast. Native
staling/reflection modifiers still apply. The blast cannot reflect into flight
or restart its lifetime. Collision-search opportunities depend on transition
phase; the four-update lifetime is not a claim of four damage searches.

New registry entries may specify `projectile` with `kind` (`bullet`, `laser`,
`rocket`, `knife`), `radius`, `angle`, `knockback_scale`, `knockback_base`, and
`appearance` (`length`, `width`, opaque byte `core_color`/`edge_color`). Rocket
also requires `blast: {"radius": 180, "lifetime": 4}` to match the audited
native lifecycle. Dimensions affect visual geometry only; hitbox radius remains
independent. Family callbacks are chosen at export, so switching never changes
an already-fired projectile. Invalid fields, dimensions, colors or packed
values fail before package installation.

Throwing Knives are selection 9, after Golden Gun. `BorisThrowingKnife` is an
editable low-poly approximation of the user's original-game screenshot: dark
ribbed handle, gold guard and a broad silver blade. Boris deliberately holds
the **silver blade in his fist**, with the brown handle and gold guard pointing
up and away from his body, and the blade angled down beneath him, matching the
user's GoldenEye grip reference. This is an intentional
blade grip. The held knife is 179 native units long, approximately twice the
90-unit thrown knife. The release point is at the fist's grip center.
`BORIS_KNIFE_GROUND` and `BORIS_KNIFE_AIR` provide a dedicated shoulder/elbow
wind-up, forward throw, follow-through and recovery. Their Action pose markers
are `KNIFE_RELEASE` at tick 12 and `KNIFE_REARM` at tick 28, with the Action
ending at tick 34. Keep their markers and durations matched; export generates
`knife_data.asm` from the source. One knife is emitted per activation. After a
successful release the held knife disappears, leaving the hand visible until
rearm; interruption restores normal selected-weapon presentation. Landing and
leaving a platform preserve the throw phase without a second release. The gun
Actions are unchanged. There is no ammunition or continuous throwing while B
is held.

The projectile's broad face lies in the gameplay XY plane. It spins clockwise
30 degrees per native update about Z, independently of its straight horizontal
flight and travel facing. Native reflection changes velocity/ownership normally
while a Boris wrapper preserves its spin phase. It stops on terrain, shield,
fighter or projectile clash, expires after 30 updates, and cannot be absorbed.
Collision radius 35 is independent of the 90×24 visual dimensions; angle 361,
growth 30 and base 20 are first-pass tuning. Throw sound `0x0012` is the existing
native light swish. Knives create no gun flash or smoke.

For a flash-free weapon, the registry uses `flash_mesh: null` and
`flash_duration: 0` together. No dummy flash geometry is authored. Its generated
flash-table pointer safely aliases the ordinary hand+weapon display, and no
flash window is opened. `projectile.kind: "knife"` selects the knife's immutable
spin/launch/reflection callbacks. `scripts/boris/create_throwing_knife.py`
records the one-time authoring; normal builds use the saved `.blend`.
The subsequent grip correction and throwing Actions are recorded in
`scripts/boris/create_knife_throw.py`.
The final blade-in-fist placement is recorded in
`scripts/boris/refit_knife_blade_grip.py`; it preserves those throwing Actions.
`scripts/boris/mirror_knife_grip.py` records the subsequent horizontal reflection
around the grip that makes the handle lean away from Boris.

Remote and proximity mines are a separate proposed increment, not implemented.
See `docs/boris-goldeneye-mines-plan.md` for the Peppy/native item audit and plan.

The exporter losslessly reuses complete packed vertices within material groups,
with deterministic cache batches of at most 30 vertices. It preserves ordered
triangles, UV seams, colors and render state. The final arsenal targets at most
256,000 model bytes beneath the native 262,140-byte relocation sentinel;
new geometry must fit this budget without degrading accepted assets.

Preview each selected gun and the switch presentation independently:

```powershell
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --neutral-special --weapon klobb --output-dir artifacts/boris/klobb-preview
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --down-special --weapon klobb --output-dir artifacts/boris/switch-preview
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --knife-special --output-dir artifacts/boris/knife-preview
```

Use any registry key (for example `ar33`, `moonraker`, or `rocket`) for the other selections. Down-special preview holds that
selection across its pose samples. Omit both move options to inspect idle,
walking and articulation with the selected gun. These are offline Blender
images, not gameplay.
`scripts/boris/import_klobb.py` records the one-time import and is never run by
routine builds. Builds neither install dependencies nor overwrite the source.
`scripts/boris/create_pp7.py` likewise records one-time PP7 mesh authoring.

## Authoring contract

- Keep the armature's bone names, hierarchy, rest transforms and object
  transforms unchanged. Pose bones; do not edit the armature's rest skeleton.
  Set the armature to **Pose Position** when exporting Actions.
- Rotate the visible pose bones freely. Translate `pelvis` for body movement.
  The game controls the fighter's world position and facing separately.
- Bone scale/stretch, shape keys, and translated limb joints are unsupported.
  The exporter reports these explicitly.
- Use one Action on this armature. Bake and remove constraints/drivers first;
  mute NLA tracks. The initial handoff uses FK without add-ons or control rigs.
- The scene runs at 60 FPS. BORIS_WALK spans frames 0–43, with frame 43
  returning to frame 0, for 43 animation intervals. The idle example spans
  frames 0–60. These define 60 animation intervals
  and 61 sampled poses. A loop must return to its starting pose. The exporter
  samples every game tick and accounts for scene FPS; duration must map to an
  integer number of game ticks.
- Animations from another skeleton require retargeting onto this rig. Importing
  an arbitrary animation file does not establish that mapping automatically.

For mesh edits, keep exactly one full-weight bone owner per vertex and the same
owner for all three vertices of each triangle. Split sections at joint
boundaries; do not smooth-weight across them. Triangulate edits before export.
Keep the single Armature modifier, apply mesh object transforms, and leave
shape keys and other modifiers out of the export source. Keep vertex-group
deformation enabled, bone envelopes disabled, and the modifier visible in both
viewport and render. Weighted bones must have deformation enabled. Modifier
masks and animated materials are rejected explicitly.

Materials use a simple Principled BSDF connected directly to Material Output.
An opaque Base Color exports as a native vertex color. Alternatively, one Image
Texture may connect directly to Base Color, with its Alpha optionally connected
to Principled Alpha for binary cutouts. Pack static byte RGBA sRGB images into
the `.blend`; use the active UV map, FLAT projection and Closest or Linear
sampling. Images export as RGBA16, with each texture fitting 4 KiB of TMEM.
Use EXTEND for non-power-of-two dimensions; REPEAT requires power-of-two
dimensions. Arbitrary shader graphs, partial transparency and animated
materials remain unsupported. PBR roughness, metallic effects and Blender
lighting are not runtime material features.

The supplied glasses had 37 partially transparent edge pixels. The authored
packed copy thresholds these at 0.5 to match native one-bit cutout alpha. The
original archive and PNG remain untouched in local import evidence.

The mesh uses rigid sections with closed joint ends: 385 vertices, 685
triangles and 16 visible owners. It preserves the face, glasses, patterned
shirt, shorts and shoes from the supplied mesh. Native hand variants and
electrical visual references use the corresponding generated sections. Joint
seams and shoulder/leg proportions remain first-pass art to assess in gameplay.

`scripts/boris/import_goldeneye.py` records the one-time OBJ fitting operation;
ordinary builds never run it or regenerate the authored mesh. The source
archive and mannequin backup are under `artifacts/boris/mesh-import/` locally.
`scripts/boris/render_preview.py` renders idle/walk/articulation previews in a
temporary Blender process without saving changes to the source.

After a successful export, render fresh previews from the current source:

```powershell
$export = Get-Content artifacts/boris/builds/latest-build.json -Raw | ConvertFrom-Json
$manifest = Get-Content $export.export_manifest -Raw | ConvertFrom-Json
& $manifest.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python scripts/boris/render_preview.py -- --output-dir artifacts/boris/preview
if ($LASTEXITCODE -ne 0) { throw 'Boris preview rendering failed' }
```

The preview uses unlit image colors to inspect UVs and rigid joint seams. Live
texture rendering still needs a manual check against the matching built ROM.
Make the next modeling edits directly in `boris.blend`; rerunning the import
script replaces the authored mesh and is only intended for an explicit refit.

## Rebuild on a clean checkout

The verified tools are Windows, Git, Python 3.14.6, Pipenv 2026.8.0 and Blender
5.2.0 LTS. Run these commands from the repository root. Initialize the pinned
submodule and copy your vanilla USA SSB64 ROM in big-endian (`.z64`) format;
replace the source path below with your local file:

```powershell
git submodule update --init --recursive
if ($LASTEXITCODE -ne 0) { throw 'Submodule initialization failed.' }
Copy-Item -LiteralPath 'C:\path\Super Smash Bros (USA).z64' -Destination '.\smashremix\roms\ssb.rom'
```

Create `original.z64` with the pinned submodule's supplied patch and executable:

```powershell
& '.\smashremix\xdelta.exe' -d -s '.\smashremix\roms\ssb.rom' '.\smashremix\original.xdelta' '.\smashremix\roms\original.z64'
if ($LASTEXITCODE -ne 0) { throw 'Original ROM preparation failed.' }
$donorHash = (Get-FileHash -LiteralPath '.\smashremix\roms\original.z64' -Algorithm SHA256).Hash
if ($donorHash -ne 'CF2E1875A9B136975E03799FEB1EF38D1C351EC153017CE077E3092C72627846') {
    throw 'Original ROM does not match the qualified donor.'
}
```

This command creates a new file; if `original.z64` already exists, verify its
hash instead of repeating the patch command. Install the existing Python
dependency lock once, then verify the donor profile:

```powershell
python -m pip install pipenv==2026.8.0
if ($LASTEXITCODE -ne 0) { throw 'Pipenv installation failed.' }
$env:PIPENV_VENV_IN_PROJECT = '1'
$env:PIPENV_IGNORE_VIRTUALENVS = '1'
$env:PIPENV_PIPFILE = Join-Path (Get-Location) 'Pipfile'
python -m pipenv sync
if ($LASTEXITCODE -ne 0) { throw 'Locked dependency installation failed.' }
.venv/Scripts/python.exe scripts/humanoid/profile.py verify
if ($LASTEXITCODE -ne 0) { throw 'Donor profile verification failed.' }
```

Use Blender 5.2.x. The wrapper discovers a compatible installation or accepts
an explicit `-BlenderPath`; `BLENDER_EXE` is also supported. Other API series
are rejected with the detected version and path. Run the one-command build
shown above after setup. Builds do not install or upgrade packages or modify
the lock file.

The runtime contract is `profile.json`, derived from the verified native
main/model pair. `scripts/humanoid/rig.py` constructs its Blender representation.
The `.blend` owns geometry and Actions. Runtime binaries are generated outputs.
`scene.py` creates the initial asset only and is never run during ordinary
export; it refuses to overwrite an existing scene.

`falcon_runtime.asm` and `additions/falcon_runtime.yaml` retain this fighter's
native punch, kick and entry resource registrations with its own slots and
verified hand joint. These registrations remain available for compatibility;
the former punch registration is retained for compatibility but is not called
by Boris's new neutral B. These runtime files do not affect Blender authoring.

## Validation

Python checks:

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

After a successful build, check the compiled native-effect selectors and their
resource ownership using that build's matching ROM and symbols:

```powershell
$built = Get-Content artifacts/boris/builds/latest-build.json -Raw | ConvertFrom-Json
.venv/Scripts/python.exe tests/test_humanoid_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled runtime checks failed' }
.venv/Scripts/python.exe tests/test_boris_walk_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled walk checks failed' }
.venv/Scripts/python.exe tests/test_boris_model_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled Boris model checks failed' }
.venv/Scripts/python.exe tests/test_boris_nsp_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled weapon burst checks failed' }
.venv/Scripts/python.exe tests/test_boris_dsp_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled switch/lifecycle checks failed' }
.venv/Scripts/python.exe tests/test_boris_weapon_visuals_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled persistent weapon display checks failed' }
.venv/Scripts/python.exe tests/test_boris_projectiles_runtime.py --rom $built.captured_rom --symbols $built.symbols
if ($LASTEXITCODE -ne 0) { throw 'Compiled projectile-family checks failed' }
```

These bounded checks execute compiled selectors, the native fighter file-slot
setup and weapon constructor, including their branch delay slots. The neutral-B
suite resolves the main resource's dependency closure and reproduces the first-
shot exception when the bullet dependency is removed. Display checks execute
native hand traversal and verify emitted gun/flash display-list commands.
Allocation, matrix/material setup, final rasterization and collision services
remain test boundaries; this does not simulate gameplay.
An optional `--baseline-rom` and
matching `--baseline-symbols` compare existing fighters against an earlier
build. Ordinary test discovery skips this artifact-dependent suite explicitly.

Run the Blender integration checks after the setup above:

```powershell
$export = .venv/Scripts/python.exe scripts/humanoid_pipeline.py | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Export failed' }
& $export.blender --background --factory-startup --python-exit-code 1 --python tests/blender_humanoid_animation.py
if ($LASTEXITCODE -ne 0) { throw 'Animation integration failed' }
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_humanoid_model.py -- --native-dir (Join-Path $export.stage 'donor')
if ($LASTEXITCODE -ne 0) { throw 'Model integration failed' }
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_boris_textures.py -- --native-dir (Join-Path $export.stage 'donor')
if ($LASTEXITCODE -ne 0) { throw 'Texture integration failed' }
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_boris_nsp.py -- --native-dir (Join-Path $export.stage 'donor')
if ($LASTEXITCODE -ne 0) { throw 'RC-P90 integration failed' }
& $export.blender --background extra_characters/Boris/boris.blend --python-exit-code 1 --python tests/blender_boris_weapons.py -- --native-dir (Join-Path $export.stage 'donor')
if ($LASTEXITCODE -ne 0) { throw 'Weapon/switch integration failed' }
```

These check source edits, immutable skeleton data, invalid-input rejection and
decoded-pose fidelity. They do not save the scene. Export staging records
the exact source/profile hashes and output hashes. Repeated fresh Blender
processes must produce identical package binaries; raw `.blend` byte identity
is not used as a regeneration requirement.

For the current candidate, select the bonus-character strip at the left of
character select. Hover there and use **R** to cycle forward or **Z** backward.
Boris is immediately after Piano; from the initial Dark Samus selection,
one Z press wraps to it. Its portrait depicts Boris and its nameplate reads
**BORIS**. Selection plays his supplied **“I am invincible!”** line. These
bindings are checked offline; live behavior still needs confirmation.

In a match, the default taunt input is **L**, which plays `BORIS_TAUNT` with
Boris's "I am invincible!" voice line.
Per-player taunt remapping can change that input. These are N64 controller
buttons; use their bindings in your emulator. Idle and taunt use the supplied
Blender Actions. Gently tilt the analog stick to test BORIS_WALK; a full flick
can enter Boris's authored dash/run actions. All three walking states share the
authored 43-tick loop. Walk phase lengths are generated from the exported
Action duration, so changing its duration does not require a configuration edit.
Walking is slower; run/dash are 40% slower than Falcon. Matching
stride to ground motion is an authoring decision to judge in the emulator.

Live acceptance still required on a fresh final ROM:

1. Native baseline and untouched donor clone spawn correctly.
2. Boris selection and spawn display the textured parts, correct scale and
   facing. Check face/shirt UVs and glasses cutouts, including both directions.
3. Idle loops for at least ten cycles; taunt plays once and returns to idle.
4. Required poses and transitions match the Blender diagnostic.
5. Walk/run, jump/fall, shield, attacks, grabs/items and visual-state changes work.
   Test the RC-P90 burst and down-B both grounded and airborne; test up-B both hitting
   and missing an opponent. Repeat specials after Tag Team character swaps.
6. Damage, death and respawn work.
7. A changed mesh and Action appear in-game after a clean export/build.
8. No temporary harness remains; repeat the clean-ROM smoke test.
9. RC-P90: exactly three shots per B press; correct muzzle/facing and recovery;
   landing/edge transitions do not restart the burst. Damage, capture, death,
   respawn and Tag Team clear burst/flash state while keeping the gun visible
   (respawn and Tag Team re-entry select RC-P90). Test held items, two Borises,
   both detail levels, shields, reflection, terrain and projectile lifetime.
10. Start with RC-P90, press Down B to select Klobb, then neutral B for its
    smaller-flash spray; Down B selects PP7, the six new guns and Throwing Knives
    before returning to RC-P90. Repeat in air, around landing,
    before/after interrupted commit, after respawn and Tag Team, and with two
    Borises. Check the selected gun stays visible through idle, walking, jumps,
    platform landings. A attacks must show the Slapper and restore that same
    selected weapon afterward. Neither idle nor switching should fire or
    show a flash, and landing must not change the selected weapon.
11. PP7: exactly one round, one shot sound and one flash per B press on ground
    and in air; no surplus rounds during recovery. Repeat neutral B,
    cross a platform edge or land during recovery, interrupt the move, and
    switch back to verify RC-P90 and Klobb still fire three rounds.
12. Cycle all nine guns on ground and in air. Check single/burst counts, distinct
    muzzle/projectile visuals, rifle accuracy, sniper speed, Golden Gun knockback,
    laser reflection/absorption, shields and terrain. Fire rockets into fighters,
    shields and walls, and near multiple opponents; check one hit per victim,
    reflected ownership, smoke, impact position and prompt blast cleanup.
13. Select Throwing Knives after Golden Gun. Check the large blade grip in
    idle/walk and both facings: the fist should hold the silver blade, with the
    gold guard and brown handle above it and leaning away from Boris. The blade
    should angle down beneath him. Check the overhand wind-up, forward
    throw, empty-hand follow-through and rearm; one smaller knife per B press,
    clockwise end-over-end spin, no muzzle flash, and reflection without
    reversing/resetting the spin. Repeat in air, on platform transitions,
    interrupted by damage, and after respawn/Tag Team. Check a second Boris
    independently and switch back to guns to verify their firing poses.

14. Slapper: test jab chains and rapid-jab release, dash/tilts and angles,
    all smashes, all aerials and their landing/autocancel paths, both get-up
    attacks and quick/slow ledge attacks. Verify 1.25× hands on ordinary moves,
    2× on smashes, clear wrist joins, hand-aligned hits and no gun/flash during
    melee. Interrupt attacks, switch weapons before and after them, respawn,
    use Tag Team and test two Borises independently. Check both facings,
    slopes and moving platforms, especially ledge movement.

Record live evidence with the build's current fighter ID and ROM hash. Do not
infer these results from compilation or Blender rendering.

See `docs/boris-validation.md` for this project's provenance, evidence and remaining live checks.
The inherited humanoid validation document records the earlier foundation only.
