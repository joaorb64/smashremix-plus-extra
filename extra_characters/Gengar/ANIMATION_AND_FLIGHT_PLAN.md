# Gengar animation flight and presentation plan

Prepared November 22, 2026. Implementation is tracked in
[POLISH_STATUS.md](POLISH_STATUS.md); the sequence below retains the original
design and acceptance criteria. Audio is deferred by the user. The starting point is the repaired build
in `REPAIR_STATUS.md`, including the user's successful check of the major visual
defects. Existing uncommitted sources, authored actions and repair evidence must
remain preserved.

The target is a mischievous anime ghost: Gengar hangs in the air, glides toward
his opponent, gathers himself for sudden attacks, and settles back into an
unhurried hover. Repeated jump presses should feel like willing himself upward.
Every gameplay and menu animation gets an explicit review and disposition.

## Proposed movement design

- Start with **six total jumps: one ground takeoff plus five airborne lifts**.
  Use Kirby's diminishing lift behavior as the first tuning baseline, with
  Gengar-specific visuals and air control. The count remains an exposed tuning
  choice after the prototype is tested.
- Each fresh airborne jump press gives an immediate, readable lift. Use a short
  gather-and-rise gesture followed by relaxed drifting; arms and feet trail the
  body. Later lifts have less upward power, and the final lift has a distinct
  visual settle so exhaustion is readable.
- Keep a slow ordinary fall, useful horizontal steering and a deliberate fast
  fall. Measure total recovery height and airtime alongside Kirby; avoid tuning
  only by how a single jump feels.
- Restore air lifts on ordinary landing. Damage must not refill them. Verify
  walk-off, ledge, respawn and mode-specific reset behavior against the engine's
  normal rules. Teleport retains its existing recovery restrictions unless a
  separate balance change is deliberately made.
- Keep actual fighter movement in the jump/physics system. Animation supplies
  pose, anticipation and small visual motion, with attacks and hurtboxes kept
  aligned to the displayed body.

This is a finite multi-jump flight mechanic. Sustained airtime comes from repeated
lifts and steering; unlimited flight is outside this proposal.

## Animation direction

Build a small reference board before animating. Use the official
[Gengar versus Noctowl clip](https://www.youtube.com/watch?v=-nninPLjZOs) and
[Journeys Gengar clip](https://www.youtube.com/watch?v=iM4UrcNUvaM) as reference
sources to inspect, then select specific poses and beats for the board. The
[official Pokédex](https://www.pokemon.com/us/pokedex/0094) also establishes the
shadow theme. These are references, not claims that footage was analyzed
frame-by-frame during planning.

Working art direction:

- **Body leads.** Arms, hands and feet settle a few frames later. Use clear arcs,
  slight asymmetry and gentle changes of tilt.
- **Different kinds of stillness.** Idle is calm and watchful; flight is buoyant;
  charged attacks are tense; recovery relaxes. Replace the shared generic bob
  with distinct authored motion for each family.
- **Feet express rather than propel.** Tuck, trail and dangle them while gliding.
  Crouch can sink closer to the shadow; heavy impacts can briefly compress the
  pose before Gengar floats back up.
- **Sharp attacks, soft recovery.** Preserve readable preparation, a crisp strike
  pose and a controlled return. Secondary ghost motion must not obscure attack
  direction or hitstun.
- **Face and silhouette carry personality.** Favor the grin, eye direction,
  shoulder shapes, wrist gestures and readable tongue poses.
- **Shadow effects punctuate actions.** Use restrained shadow ripples or short
  wisps at lifts, entry, teleport and selected attacks. Add them after the motion
  reads without effects.

Start the movement preview with the current 24-unit hover elevation and a small
3–5-unit visual bob. These are provisional art settings. Establish common neutral
poses at action boundaries and review movement at actual gameplay camera scale.

## Milestone 1 Flight mechanics prototype

**Deliverable:** a playable candidate with the proposed jump count and simple,
clearly readable flight poses, before the full animation pass.

The existing implementation points are:

- `config.yaml`: movement attributes, `num_jumps`, and `kirby_jumps` configuration.
- `smashremix_extra/character/processor.py` and
  `smashremix_extra/smashremix/kirbyshared.py`: current configuration/injection
  support for extra jumps.
- `src/jigglypuffkirbyshared.asm`: generated runtime integration to inspect.
- `main.asm`: Gengar actions, animation flags, recovery and CPU hooks.

This needs a scoped compatibility change, not just `num_jumps: 6`:

1. Trace which actions the engine actually selects for every airborne lift.
   Kirby's `Jump2` through `Jump6` use `0xDF` through `0xE3`; Gengar already uses
   `0xDF` through `0xE2` for Shadow Ball phases. Allocate Gengar-owned lift actions
   and route dispatch through their symbols. Never overwrite the special states.
2. Extend the shared jump integration with a per-character action mapping where
   needed, retaining the existing default path for Kirby/Puff and other users.
   Use package-owned action and physics code for Gengar-specific behavior.
3. Replace Gengar's currently enabled Ness/Mewtwo animated double-jump physics
   with the chosen multi-jump path. Remove the movement dependency on the native
   Mewtwo TransN jump curve from the new flight actions. Keep the current model
   hierarchy and base-character ABI.
4. Tune initial aerial lift, later-lift decay, gravity, horizontal control and
   terminal velocity together. Start with the native Kirby curve rather than
   the appender's generic parameter defaults. Values in that curve are engine
   parameters, not percentages to copy into unrelated attributes.
5. Give the new actions Gengar training/debug names. Update CPU recovery logic
   so AI can use the additional lifts. Check Kirby's copied Shadow Ball continues
   to behave normally.

**Acceptance:** five usable airborne lifts, correct exhaustion/reset behavior,
no special-action collisions, responsive steering, landing and damage
interruptions, and CPU recovery. Check from standing takeoff and walk-off, in
both directions, and before/after teleport. Compare unchanged Kirby/Puff behavior
and another configured multi-jump character after any shared-code change.

## Milestone 2 Author the movement family

**Deliverable:** one coherent set of movement animations using the final flight
prototype, with named Blender actions and a short gameplay comparison.

Author idle and two occasional idle variations; slow/medium/fast glides; dash
start; fast glide; brake; stationary turn; moving turn; takeoff; each air-lift
gesture; rise; drift; normal fall; fast fall; light/heavy landing; platform drop;
teeter; and crouch enter/hold/exit. Shared clips are acceptable where they look
intentional, but every binding must be checked.

The first lift can be an eager upward stretch, middle lifts can alternate small
body/hand accents, and the last lift should settle into a recognizable descent.
Use a few compatible lift variants rather than five identical resets. Animation
length must not delay another valid jump press.

Connect currently untouched transitions such as brake, turn, jumpsquat and walk
end. Match body height, facing, limb pose and visual velocity at their boundaries;
do not reset the bob abruptly every time an input changes.

**Acceptance:** an uninterrupted idle-to-glide-to-turn-to-flight-to-landing
sequence reads as the same floating creature, with no planted running cycle,
snap, detached part, footstep dust mismatch or stretched limb seam.

## Milestone 3 Author combat and specials

**Deliverable:** readable, distinct attack families with consistent ghost motion.

| Family | Concrete animation work |
|---|---|
| Jabs and rapid jab | Distinct windups, wrist/arm accents, clear loop and exit, relaxed hover recovery. |
| Tilts and angled variants | Different directional silhouettes; body lean and hand/tongue motion aligned to the actual strike. |
| Smashes and dash attack | Strong preparation and release poses, controlled overshoot, matching angled variants and recovery. |
| Five aerials and their landings | Clear direction and active moment, trailing feet, distinct recoveries, and the correct landing-lag pose. |
| Grab, pull and throws | Hovering reach, readable held-opponent position, separate forward/back throw preparation and release. |
| Neutral B | Characterful gather/charge loop/release/cancel, a grin-oriented forward cast, and continuous body-relative orb placement. |
| Down B | Deliberate eerie preparation, readable glare/strike beat and a relaxed hover return. |
| Up B | Gather, disappear, travel cue and reappearance that connect to flight/fall/landing. |

Keep current damage, active windows, projectile release and cancel rules while
the poses are improved. Record any necessary timing or hitbox change as a
separate gameplay decision. Verify both facing directions and ground/air phases.
Extend the explicit tongue visibility rules only for deliberately authored uses,
then check interruption and cleanup for each new use.

**Acceptance:** pose and hitbox/projectile timing agree; charge and cancel loops
stay continuous; attacks return cleanly to the current airborne or hovering state.

## Milestone 4 Reactions defense and support actions

**Deliverable:** complete coverage of the actions that usually retain donor motion.

| Family | Concrete animation work |
|---|---|
| Shield | Enter, hold, directional leaning, release, shield stun and shield break. |
| Evasion and recovery | Forward/back rolls, techs, getups and getup attacks with recognizable invulnerability timing. |
| Damage | High/mid/low reactions, stronger launch poses, tumble, wall/ceiling contact and defeat. Keep hitstun unmistakable. |
| Ledges | Catch, hold, quick/slow climb, attacks and recovery transitions with correct hand attachment. |
| Items | Light/heavy pickup, carry, throw, firing/swinging, hammer and item drops, with actual objects following the displayed hands. |
| Exceptional states | Being grabbed/thrown/inhaled, sleep, stun, knockdowns, stage interactions and other referenced shared states. |
| Lifecycle | Death, respawn and invulnerability-platform wait connected to the hover neutral. |

Create a coverage ledger from all installed gameplay/menu bindings and every
referenced animation. For each, record its source, authored action, action flags,
runtime slot order, root-motion policy, event timings, parts/attachments, entry
and exit checks, and status. Unused legacy assets are inventoried separately.
Completion requires no installed binding left unreviewed; a shared clip is not
permission to skip testing its other contexts.

## Milestone 5 Face and presentation

**Deliverable:** finished character identity across selection, match entry and
results.

- **Face expressions:** identify the real eye/mouth material regions and add a
  small Gengar-owned expression set: normal grin, focused attack, laugh and hurt.
  The head/face currently share the body island, and several facial-looking
  bones have no visible geometry. Implement actual per-fighter texture/display
  variants that reference Gengar assets, including a correct reset variant.
  Keep mirror-match expressions and costume palettes independent. Expand the
  rig only if a specific approved pose cannot be achieved within its capabilities.
- **CSS name:** use `GENGAR` in the established game style at the expected 72x16
  CSS texture size. The needed font is already bundled. Regenerate the existing
  image deliberately, since its presence bypasses automatic generation. Check
  spacing, shadow, centering and readability in the built player panel. Check
  single-player nameplates, results, menu labels and debug/action names too.
- **CSS model/portrait:** a clear three-quarter hover and mischievous grin;
  update portrait, flash portrait and stock/HUD presentation to match the final
  model/colors where needed.
- **Entrance:** adapt the supplied `GENGAR_SHADOW_EMERGE` into a shadow rise,
  grin/pose and settle into hover. Replace the corresponding entry script as
  well as the animation, in both directions, retaining engine entry timing and
  protection.
- **Taunt and results:** replace the articulation diagnostic with the supplied
  laugh; author three distinct victory poses, loss/clap, continue and data-screen
  poses. Use deliberate tongue behavior only where it is part of the pose.
- **Costumes:** replace the disabled legacy recolor path with palette selection
  covering the articulated display lists. Finish all eight slots and team colors,
  verify contrast, and test two costumes simultaneously in a mirror match.
- **Effects:** add restrained shadow/wisp accents and remove leftover donor
  effects that undermine the ghost presentation. Verify performance and sorting.

## Milestone 6 Audio

**Deliverable:** Gengar's selection call and voice identity integrated with clear
sound mappings and checked in all relevant screens/actions.

| Asset | Needed from the user | Work handled in the repository |
|---|---|---|
| Announcer saying "Gengar!" | **Provide or select the recording.** This is the only external asset needed for a named selection call. | Trim, level, convert, register through `sounds`/`announcer_fgm`, and check CSS plus single-player timing. |
| Gengar cry/laugh | Optional, but recommended if a specific anime voice is wanted. | Use short variants for identity, taunt and victory. |
| Exertion, damage and KO | Optional separate clips, or a small approved source set to edit. | Assign distinct appropriate events and remove unintended Mewtwo vocal cues. |
| Crowd chant | Optional recording if desired. | Replace the inherited Mewtwo chant with the selected Gengar or neutral treatment. |
| Move effects and victory music | No new recording required to proceed. | Reuse suitable existing Pokémon/ghost effects and the chosen existing theme. |

Preferred delivery is separate clean **16-bit PCM WAV** clips, preferably mono,
without background music, heavy processing or clipped peaks. The current
pipeline converts WAV to the game's VADPCM AIFC format and handles configured
sample rates. The user does not need to produce N64-format audio. Keep announcer
and Gengar's own voice as separate assets.

Optional user input: two or three favorite anime clips/timecodes and any specific
costume preferences. Those can refine the pose board; neither is needed to begin
the flight or animation work. No model editing, animation authoring or coding
work is required from the user.

## Production workflow and final acceptance

1. Preserve the repaired candidate and the source library as the fallback.
   Build the coverage ledger and reference pose board.
2. Finish the flight prototype before committing to the full airborne animation
   set. Record actual selected action IDs and remaining jumps during tests.
3. Author named actions in the Blender library. Keep the model ABI, action
   manifest, exporter and gameplay scripts aligned. Use the generator/exporter
   as a reproducible build path for those actions. Any required model-resource
   change gets matched metadata and renewed validation.
4. For each family, review a pose sheet and short motion preview, export/decode
   the actual packed tracks, check transitions and gameplay events, build, then
   validate the exact ROM live. Complete a checkpoint before moving to the next
   family. A build alone does not pass the animation gate.
5. Keep the existing regressions and add meaningful checks for jump routing and
   exhaustion, root mapping, move timing, part cleanup, expressions and per-player
   palettes. Measure heap/performance impact when adding variants and effects.
6. Run complete matches across opponents/stages, repeated specials, interrupted
   actions, items, death/respawn, results/rematch and mirror costumes. Confirm CPU
   recovery. Then integrate the same package into the combined roster and repeat
   the affected checks; qualify additional modes only when tested.
7. Record the final source checkpoint, fresh fighter ID, ROM hash, audio sources,
   animation coverage and remaining limitations in one release note. The final
   preview should demonstrate movement, all five lifts, representative combat,
   damage, entry, taunt, selection call and results.

Current desktop capture/input automation has failed in the recent repair pass.
Restore that test connection early. If it remains unavailable, use an identified
candidate ROM, user gameplay feedback and read-only action telemetry, and label
the resulting evidence accurately. Any needed manual test should be a short,
specific check of a completed candidate.

**Recommended first implementation:** the collision-safe six-jump prototype and
one representative flight sequence. Once its control and overall feel are
accepted, proceed through movement, combat, reactions/support, presentation and
audio in that order. Audio collection can run alongside the animation work.
