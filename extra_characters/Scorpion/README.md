# Scorpion — first spear mechanic pass

`scorpion.blend` is an **original yellow/black masked-ninja proxy**, with an
editable native-compatible rig and packed gold fabric texture. It is not a
downloaded Scorpion rip. The authored shoulder panels, mask, tabard, shin guards,
eye band and hood give the baseline a recognizable classic-ninja direction.

The source was generated explicitly once by `scripts/scorpion/create_source.py`.
Saved original cast/retract Actions and separate editable spear/rope geometry
were added in this pass. Ordinary exports read the saved scene and do not
recreate it. The body model has
1,112 rigid triangles on the verified 26-joint Falcon skeleton. Package resources
and lists are exported/installed together; the scene and pair hashes are in
`source-manifest.json`.

## Current behavior

Ground/air **Neutral B now uses custom spear cast/retract choreography and
package-owned projectile/pull code**. This is implemented offline and remains
unverified in live gameplay. It no longer binds the inherited Falcon Punch
animation or event stream.

The cast releases once at frame 12, including weapon-pool exhaustion. A real
native swept projectile carries an original kunai head and a separate rope
child whose length/angle follow the live hand endpoint. Hurt contact disables
its hitbox and starts a bounded pull through native damage velocities. The
victim stays in native hitstun/physics/map collision; there is no teleport or
hard command-grab lock. Current tuning: 5 damage, up to 18 moving pull ticks,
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
new owner's spear; no fighter passive storage is borrowed from native up/down B.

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

Other attacks, locomotion, up/down specials and throws remain inherited.
Teleport, custom A attacks, taunt and victory acting are still pending.
Standard donor voice attributes/crowd are muted; other inherited special audio
and the generic name announcement are placeholders. Costume slots share one look.

## Source search

The inspected preferred mesh is [Scorpion from Mortal Kombat Gold on Dreamcast](https://models.spriters-resource.com/dreamcast/mortalkombatgold/asset/347930/),
uploaded by **dad34853**. Its page lists OBJ, MTL and one PNG texture (239.39 KB).
The archive was not acquired: the download returned a Cloudflare browser
challenge, while local browser use was disabled. No challenge or setting was
bypassed. A [Mortal Kombat 4 N64 mesh](https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/)
is an alternative to inspect when normal downloads become available.

The original proxy is a reversible first-pass fallback. Source-game geometry
can replace it later without changing the package's native skeleton contract.
Do not label this proxy as Mortal Kombat Gold or MK4 extracted geometry.

## Export and build

From the repository root, run `scripts/build-scorpion.ps1`. It uses the existing
locked `.venv`, serializes through `scripts/heavy_resource.py`, exports the saved
scene, runs structural tests, appends only Scorpion, assembles, and captures a
fresh ROM/symbol pair in `artifacts/scorpion/builds`, then executes the compiled
spear callbacks offline against explicit native service boundaries.

Use `-SkipExport` only to compile the installed matched package. Do not nest the
wrapper inside another heavy-resource wrapper. The low-level pipeline can read
an explicit candidate `--blend` and atomically install its matched source with
`--install-source`. Model, animations, generated events/projectile data, config,
runtime/binding/audio identities are checked in the compact source manifest.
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
Keep angular proxy anatomy and pose/weapon alignment as rough first-pass gates;
these are not finished animation or gameplay acceptance.
