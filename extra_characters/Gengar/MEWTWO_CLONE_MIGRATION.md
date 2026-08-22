# Gengar Mewtwo-clone migration

## Product goal

Gengar is a Mewtwo clone with a Gengar model and presentation. Until explicitly
customized, every input and game state should use Mewtwo's behavior, animation,
moveset data, and supporting resources. The owner can later adjust movement
attributes and replace a small number of animations such as idle, taunt, jump,
or jab without rebuilding the character architecture.

The desired authoring loop is:

```text
edit one animation in Blender
    -> export and validate
    -> build the focused ROM
    -> perform the corresponding input in Project64
```

All unmodified actions continue to use known-good Mewtwo assets.

## Architectural facts

- Remix Mewtwo is declared with Yoshi as its primary/base fighter, then
  replaces the standard action parameters and adds Mewtwo-specific actions,
  movesets, callbacks, resources, and table hooks.
- The +EXTRA appender currently accepts only entries in `PRIMARY_MOVESETS` as
  `base_character`, so `base_character: MTWO` is not presently valid.
- A faithful clone therefore needs Yoshi's primary contract plus Mewtwo's
  complete override layer, or a narrowly designed appender feature that emits
  the equivalent result.
- Mewtwo-specific code contains character-ID checks. Referencing Mewtwo's
  animation files and action IDs alone does not guarantee that Shadow Ball,
  Teleport, Disable, rapid jab, effects, AI, and cleanup will treat Gengar as
  Mewtwo.
- Bowser/Giga Bowser is a useful precedent for separate character identities
  that share a source character's resources and behavior while selectively
  overriding data. It is not a drop-in template: Giga Bowser still enumerates
  action parameters and ID-specific cases explicitly.

## Baselines

### Rollback and asset baseline

The current committed Gengar package remains recoverable and contains proven
assets and techniques:

- Stadium 2 mesh and textures;
- CSS presentation and blink;
- portraits, nameplates, stock icon, and Pokemon HUD emblem;
- stable resource offsets, relocation audits, and patching scripts;
- a live-verified fixed-strength projectile implementation.

This package is not the target gameplay architecture. Do not extend its
Captain-derived charge, Teleport, or rig work during the migration.

### New production baseline

The first new production candidate must be visually and mechanically unchanged
Mewtwo in Gengar's slot. It must not contain the Stadium Gengar model, altered
physics, Gengar animations, or selective move substitutions.

## Execution plan

Each phase is a separate agent task. Do not start the next phase until the
current gate passes. Experimental candidates must remain recoverable and must
not overwrite the committed baseline without an explicit promotion decision.

### Phase 0: wind down Captain-rig research

1. Stop the failed one-arm vertical-slice implementation.
2. Restore any tracked runtime files changed by the experiment.
3. Inventory all untracked Blender, render, audit, contract, and helper files.
4. Record the failed candidate's fault PC, game state, hashes, changes, and
   static-audit results.
5. Label the Captain-derived mapping as superseded research.

Gate: the committed Gengar package is intact and the research is preserved but
cannot be mistaken for the production rig.

### Phase 1: inventory the complete Mewtwo contract

Trace Mewtwo's implementation and produce a dependency matrix covering:

- character definition and primary moveset;
- main, character, shield, projectile, graphics, and auxiliary resources;
- every standard and added action parameter;
- move-script files;
- Shadow Ball, Teleport, and Disable entry points and states;
- rapid-jab tables;
- item, grab, throw, damage, death, respawn, and menu actions;
- AI, graphics, sound, Kirby-copy, results, data-screen, and preload behavior;
- every meaningful `Character.id.MTWO` check or Mewtwo-only table entry.

Choose between:

1. emitting a Gengar-specific copy of Mewtwo's override layer; or
2. adding a narrow reusable appender concept for a secondary/custom parent.

Prefer the smaller implementation with fewer shared-runtime changes. Do not
implement the clone in this phase.

Gate: every required dependency and ID-specific branch has an explicit clone,
reuse, extension, or deferral decision.

### Phase 2: build an unchanged Mewtwo clone

Build Gengar as a separate character ID using Mewtwo's original model,
skeleton, animations, moveset data, attributes, shield pose, specials, and
supporting resources. Mewtwo itself must remain unchanged.

Do not import Gengar visuals, change physics, or author animations.

Gate A, static/build:

- focused build exits successfully and reports the current fighter ID;
- ROM timestamp and hash are recorded;
- matched resources and dependency lists validate;
- `src/InputDelay.asm` matches the canonical Remix copy;
- no unrelated shared-runtime changes are present.

Gate B, live behavior:

- CSS and VS spawn identify the Gengar slot candidate;
- idle, walk, run, crouch, jump, fall, landing, and ledges work;
- jab/rapid jab, tilts, smashes, aerials, and landing states work;
- grab, forward throw, and back throw work;
- shield, rolls, items, damage, tumble, death, and respawn work;
- grounded/aerial Shadow Ball begin, charge, release, interruption, collision,
  and repeated use work;
- grounded/aerial Teleport and all relevant transitions work;
- grounded/aerial Disable works;
- Project64 remains responsive after repeated interactions.

The agent owns this smoke test. The owner should not be the first person to
discover a crashing clone.

### Phase 3: install the complete rigid Gengar visual

Keep Mewtwo's 32-joint hierarchy and complete gameplay contract unchanged.
Install the complete runtime-proven Stadium mesh and its matched display-list,
vertex, texture, palette, material, and relocation closure as one rigid visual
owned by part 1. Disable visible native Mewtwo payloads without deleting or
reinterpreting their structural joints or attachment semantics.

The earlier body-plus-one-arm prototype is rejected research. Its coordinate-
space and material findings remain documented, but articulation is not a gate
for the production visual.

Gate: one complete correctly textured Gengar appears alone on CSS and remains
intact through the Phase 2 gameplay smoke tests. No limb articulation is
claimed. This gate passed on 2026-08-22; exact hashes and runtime evidence are
recorded in `STATUS.md` and `PHASE3_MEWTWO_MODEL_INSPECTION.md`.

### Phase 4: migrate presentation assets

Port the already-proven Gengar portrait, flash portrait, nameplates, stock
icon, Pokemon series emblem, costume palettes, CSS scale, and appropriate blink
behavior onto the new Mewtwo-clone resources. Migrate one presentation layer at
a time and retain the Mewtwo-gameplay smoke baseline.

Gate: Gengar is visually identified correctly on CSS and in VS, with correct
HUD assets, while the full clone behavior remains stable.

### Phase 5: adjust attributes and physics

Change only documented character attributes such as gravity, air speed, fall
speed, jump height, weight, dash speed, and run speed. Do not combine attribute
changes with animations or special-state changes.

Gate: the owner approves the movement feel after the agent proves that all
movement transitions, specials, recovery, damage, and respawn remain stable.

### Phase 6: establish root/body animation authoring

Create one authoritative Blender file using the runtime-proven Mewtwo joint
contract and rigid Gengar body. Establish a deterministic root/body animation
exporter and validator without requiring limb partitioning.

Begin by round-tripping one low-risk animation while retaining Mewtwo's action,
callbacks, and moveset data. Good initial candidates are idle or taunt; jab is
also acceptable if the owner prefers a simple punch. Only the animation file
should change.

Gate: the owner can edit the Blender action, export it, run one validation/build
command, launch the ROM, and see the change while every other action continues
to use Mewtwo's known-good animation.

### Phase 7: optional advanced articulation

Only after presentation, physics, and the root/body authoring loop pass may a
new task reconsider limb mapping. Treat the rejected body-plus-arm work as
diagnostic evidence, not a candidate to resume. Any articulated design must
independently prove coordinate conversion, self-contained materials, required
attachment semantics, and a reversible migration from the passing rigid
visual.

Gate: optional and separately scoped. The rigid visual remains the rollback
baseline and is not blocked by the absence of articulated limbs.

## Failure policy

- A build is not gameplay evidence.
- On the first runtime crash, record the fault PC, exact state, active hashes,
  and changed compatibility layer before editing again.
- A second attempt requires a new evidence-supported hypothesis.
- After two failures through the same approach, restore the last passing gate
  and stop. Do not generate a third speculative build.
- Never combine model, animation, move-script, and callback changes in one
  diagnostic candidate.
- Never ask the owner to validate an experimental build. Owner review is for
  promoted feel and visual judgment after technical gates pass.

## Definition of the foundation milestone

The foundation is complete when the rigid Gengar model runs on the complete
Mewtwo contract, all uncustomized actions retain Mewtwo's working behavior and
animations, presentation assets identify Gengar correctly, and one root/body
animation can be edited and round-tripped without reimporting or repartitioning
the model. Advanced limb articulation is optional and is not part of the
foundation gate.
