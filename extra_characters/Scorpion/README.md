# Scorpion — MK4 source and first signature group

`scorpion.blend` now uses the **user-selected Mortal Kombat 4 Nintendo 64 mesh
and original diffuse textures**, replacing the rejected procedural body. The
editable native26 skeleton, all three original Actions and separate spear/rope
source are preserved. Six new Actions add teleport-punch recovery, flame breath,
helpless fall and landing. A attacks, throws and locomotion remain inherited.

The original source is credited to uploader **BillyGaming964** on
[The Models Resource](https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/).
The exact ZIP was supplied by the user after ordinary download was blocked;
`model_sources.json` records its SHA-256 and the selected files. Only the primary
`Scorpion.obj`, `Scorpion.mtl` and 24 referenced PNGs are adopted in `source/mk4`.
Alternate/frozen/recolor variants and the raw ZIP stay outside Git. The source
has 417 vertices/621 triangles and no rig or animations. No original-ripper
or license claim beyond the inspected uploader/source page is made.

The actual source parts were unposed to the existing native rig. Torso/hood
proportions, UVs and costume detail are retained. Source ankle/sole and arm
pivots are calibrated explicitly in `scripts/scorpion/mk4_fit.py`; no substitute
body primitives were added. Same-direction original/fitted front/side stills
and the actual cast contact sheet were reviewed before installation.

Native export has **741 rigid triangles / 198,352 bytes**, below the 256,000B
working budget. Original pixels are retained without resizing: power-of-two
width padding repeats the edge column, and image rows/UV triangles are split
for the 4KB native RGBA16 tile budget. All 621 original faces remain represented;
42 UV-split fragments with zero quantized native area are omitted. The editable
source retains 41 tiles; only 32 addressed, deduplicated payloads enter the model.
Every exported payload and native texture-load address is checked against the
selected diffuse pixels, including binary cutouts. The packed scene and adopted
original files remain available for further fitting.

## Current behavior

Ground/air **Neutral B now uses custom spear cast/retract choreography and
package-owned projectile/pull code**. This is implemented offline and remains
unverified in live gameplay. It no longer binds the inherited Falcon Punch
animation or event stream.

The cast releases once at frame 12, including weapon-pool exhaustion. A real
native swept projectile carries an original kunai head and a separate rope
child whose length/angle follow the live hand endpoint. Hurt contact disables
its hitbox and starts a bounded pull through native damage velocities. The
victim stays in native hitstun/physics/map collision; the spear does not teleport
the victim or use a hard command-grab lock. Current tuning: 5 damage, up to 18 moving pull ticks,
horizontal speed capped at 95 and remaining X distance, vertical correction
capped at 40, and 200 unit stopping separation. Native hitlag pauses the pull budget.

Contact, miss or stage blockage advances the actor to its authored retract
pose. A nondamaging return is bounded by 12 ticks; shields/clangs retract, while
reflection/absorption/blast-zone removal destroy the spear and cancel owned
control. No reflected-owner pull behavior is implemented. Owner interruption,
KO/respawn/replacement, newer target damage, capture, ended hitstun and stale
target handles cancel the pull. Each victim velocity write verifies live list
membership, the same fighter struct and fresh attributed native damage stamp.
Separate per-port owner handles prevent late Tag Team cleanup from clearing a
new owner's spear; the spear keeps its own weapon/port storage.

`SCORPION_SPEAR_CAST` and `SCORPION_SPEAR_AIR` are saved 56 tick Actions with
release 12 / retract 28 / recovery 56 markers and identical packed start/end poses.
The GIF preview shows actual saved skeletal motion, not a staged hit/collision.
The `ScorpionProjectileSource` scene owns the editable geometry serialized into
resident native projectile data; it is not included in the fighter body mesh.

The "Get over here" recording comes from MKWarehouse's Scorpion sounds archive;
`audio_sources.json` records the URL, original hash and mono conversion. No
synthetic voice was substituted. The archive groups it under Mortal Kombat,
but the exact recording release/platform/actor has not been independently
established. Native audio audition and gameplay timing remain manual gates.

A attacks, throws, locomotion, taunt and victory acting remain further passes.
Standard donor voice attributes/crowd are muted; other inherited special audio
and the generic name announcement are placeholders. Costume slots share one look.

## Up B / Down B first pass

These are original Smash adaptations of the named Teleport Punch and Flame
Breath in the Midway MK4 PlayStation manual, printed page 25. The body uses the
selected N64 source; no source-game animation or exact timing is imported.

- Up B: 44 ticks; 12 ticks of input-directed, collision-resolved transport at
  96 native units/tick, followed by reappearance and an 8-damage fist strike at
  ticks 28–31. Default direction is up. It consumes jumps after native SetAir,
  then commits to owned helpless fall and a 20-tick landing. Wall/ceiling contact
  stops further transport. There is no unchecked position warp or ECB edit.
- Down B: finite 48-tick breath, emitting three real native flame puffs at
  ticks 12/18/24. Each uses the saved jagged tongue/core geometry, lives 12
  updates, moves at 24 native units/tick and deals 3 fire damage. Hurt, shield,
  clang, reflection and absorption remove the puff; it does not rebound/control
  a reflected target. Native swept map collision blocks terrain.

The original VFX is editable in `ScorpionFlameSource`, separate from the body:
23 triangles/29 vertices, red-orange outer tongue and visible golden core.
Its derived radius is 124 native units. Default actor scale is baked once;
optional Size scales rendered/physical/map bounds once. Live owner/action/epoch
checks cancel interrupted, swapped, respawned or stale puffs. Teleport cleanup
checks its registered callback ownership, including native transitions whose
new action ID has already been installed.

Eight reviewed GIFs and complete source/native image/hash evidence are under
`artifacts/scorpion/specials-20261126/v3/`. Captions distinguish verified packed
poses and proposed puff motion from unsimulated transport/hide and emulator
footage. Source body, pixels, rig, both spear clips and authentic callout stay
exact. These are first-pass tunings; stage reach, hit feel and balance remain
user-operated gameplay gates.

## Export and build

From the repository root, run `scripts/build-scorpion.ps1`. It uses the existing
locked `.venv`, serializes through `scripts/heavy_resource.py`, exports the saved
scene, runs structural tests, appends only Scorpion, assembles, and captures a
fresh ROM/symbol/File.asm/input/processed-package capture in
`artifacts/scorpion/builds`. Captured callback/resource/voice/boot verification
is a separate explicit gate against that capture.

Use `-SkipExport` only to compile the installed matched package. Do not nest the
wrapper inside another heavy-resource wrapper. The low-level pipeline can read
an explicit reviewed study and atomically install all 22 matched outputs plus
80 references with `--install-stage`. Raw fresh-stage and normalized durable
text checks, required reference closure and complete rollback are enforced.
Model, animations, generated events/projectile data, source, config and
runtime/binding/audio identities remain one matched set.
`scripts/scorpion/author_spear.py` writes a fresh candidate when adding these
Actions; it refuses to overwrite one. Do not regenerate an edited source.
No dependency installation is performed.

The user operates the emulator manually. Compilation and structural checks do
not establish live selection, spawn, movement, combat, or visual acceptance.
Use the captured candidate and fighter ID recorded by the current build.

## Validation checkpoint

Source authoring/matched export and native endpoint/resource checks pass. See
`docs/scorpion-validation.md` for the current scoped capture, compiled callback,
native integrity/audio evidence and pending manual checks. Test both facings,
all four ports, ground/air transitions, hand/kunai/rope anchoring, actual pull
feel, shield/reflect/absorb, walls/platforms and interruption/KO/Tag Team cleanup.
Keep rigid joint seams, source head orientation and actual hand/rope alignment
as manual visual gates; these are not finished animation or gameplay acceptance.

To refit from adopted source, `prepare_mk4_textures.py` reads `source/mk4` into a
fresh ignored tile directory; `import_mk4.py --blend <saved scene> --source
<source/mk4> --textures <tile directory> --output <new candidate.blend>` preserves
all saved rig/Action/projectile data and refuses to overwrite a candidate.
Run Blender through the existing resource helper. Compare original/fitted
front/side stills and saved-action previews before exporting another fit.
`check_source_preservation.py` compares native rest bones, every saved Action
curve/marker and editable projectile geometry between two sources without saving.

Current scoped capture: `artifacts/scorpion/builds/20261126-210953-201873/`, fighter
`0x4D`; ROM SHA-256
`69a4677c918fcbd404192c124b811a7ca439de8c82feac3059ac3f8fc8435a1f`.
All seventeen new-special and thirteen existing-spear captured checks pass,
as do ten exact processed resources, eight bindings, unchanged encoded voice
and native boot/CRC checks. Live selection/combat acceptance is unobserved.
