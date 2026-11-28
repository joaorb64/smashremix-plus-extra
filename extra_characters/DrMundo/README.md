# Dr. Mundo

The installed main costume now uses the actual classic patch11.11 Riot source,
with the112 back-syringe faces omitted. Its matched5295-triangle model,
calibrated26-joint native profile,159 transported motion/menu resources, owned
shield poses and eleven measured body hurtboxes are installed together.
Original native IDs/hierarchy/setup/attachments and editable Action curves,
markers and timing are preserved. The full motion bank preserves original
donor boot trajectories; one-arm throw and regeneration mechanics remain.
Source/posed visual review, shield hurtbox coverage and fresh scoped
runtime/build/native allocation checks pass; the user still performs live acceptance.
See [classic source details](CLASSIC_SOURCE.md) and
[validation](../../docs/drmundo-validation.md). The modern source is preserved
in Git at98a2810 and ignored local evidence; an alternate costume remains optional.

The following original modern-import notes are historical provenance.

The requested main design is **classic, cartoony pre-rework Mundo, without
the syringe in his back**. The modern model below was the earlier installed
baseline before classic source acquisition/replacement. Retain it as an
alternate costume only if straightforward. The user's four reference images
are preserved locally in `artifacts/drmundo/classic-reference-20261126/`;
see `CHARACTER_PRIORITIES.md` for the visual requirements.

This package uses **actual Riot Dr.Mundo mesh and diffuse textures** from the
pinned League of Legends15.8 data distributed by CommunityDragon. It is not a
procedural proxy. Original raw files and texture pixel identities are pinned
in `scripts/drmundo/source-lock.json`; source downloads stay in ignored artifacts.

The importer preserves the visible `BodyNormal`, `Body`, `Weapon`, and `Bag`
submeshes and honors the source skin's hidden Ult/prop list. It reduces the
actual geometry by anatomical region, fits it to the unchanged native26 rig,
and converts the original diffuse maps into20 small native texture tiles.

The source SKL was unavailable from the pinned public location. The source
influence-to-anatomy mapping and limb fitting are therefore explicit first-pass
calibrations; no original bone names or source-game animations are claimed.
The detached original bonesaw is fitted to the native right hand. Later passes
must review anatomy, rigid seams, feet, clothing fidelity, grip, item handling
and weapon visibility. The inspected preview is angular with visibly asymmetric
lower legs; this remains a rough baseline rather than a polished model.

## Authoring and builds

The canonical editable source is `drmundo.blend`; the first import passed native
export validation. The original candidate and import/budget evidence stay under
`artifacts/drmundo/exports`. `scripts/drmundo_pipeline.py --create` performs the
one-time source fit without overwriting an existing canonical scene. Normal
exports read the saved scene; they do not repeat source fitting or downloads.

Run `scripts/build-drmundo.ps1` from the repository root for saved-source export,
structural checks, scoped append/assembly, and a captured ROM/symbol pair.
`-SkipExport` compiles the installed matched package. The wrapper uses existing
locked dependencies and the shared heavy-resource lease. Do not nest wrappers.

## Signature move pass

Neutral B now has owned ground/air46tick throws, release at14, and a real native
bonesaw. Its geometry is selected from the actual fitted Riot Weapon submesh;
original diffuse colors are sampled into vertex colors for this small projectile.
It deals10damage with normal hitstun, reflects, shields and expires after70ticks.
The physical weapon cannot be absorbed. A separate League-style movement slow
is not represented yet. The held source bonesaw remains visible during flight:
this first-pass regenerating-weapon choice avoids hiding the attached hand/body.

Down B is a vulnerable180tick medicine/flex channel, removing1percentage point
at each30/60/90/120/150tick milestone, for at most5 total and never below0.
Interruption stops the channel; normal air gravity/drift continue. It does not
grant armor, invincibility, permanent regeneration or League-sized healing.
These inputs and numbers are reversible Smash defaults based on Riot's
[Infected Bonesaw and Maximum Dosage identity](https://www.leagueoflegends.com/en-au/champions/drmundo/).
The acting suggests bracing/flexing; no syringe or source-game motion is claimed.

The saved scene now owns idle and four signature Actions with export-checked
markers. `scripts/drmundo_pipeline.py --author-signatures` creates this pass once
in a fresh candidate; routine export preserves the complete scene/model/move/
projectile/animation set. Do not recreate the actual-source fit.

`scripts/drmundo_pipeline.py --refine-bonesaw` updates only the two saved
ground/air throw Actions in a fresh candidate. The throwing arm winds up beside
the head, leads with the elbow, snaps forward at release14, then follows
through and recovers at46. The free hand stays low with restrained balance
motion. This path checks that the model, native rig, idle, dosage Actions,
projectile and generated move data remain unchanged before installation.

Other native attacks, up special, grabs and locomotion remain baseline behavior.
Heart Zapper, Blunt Force Trauma, attacks, acting/taunt, actor audio, announcer,
and presentation need further character-specific passes.

The user runs the emulator manually. Model export and a compiled ROM are
offline evidence; live selection, spawn, movement, visual and combat acceptance
are separate gates.

## Model checkpoint

The imported source's 15,506 visible triangles were reduced/clipped into 2,130
native triangles. The final model resource is 169,816 bytes, including native
compatibility data and 20 packed 32x32 diffuse tiles. Six source/package checks
passed. A CPU source preview was inspected at
`artifacts/drmundo/preview/first-pass.png`; this is not a runtime screenshot.
See `docs/drmundo-validation.md` for build/candidate evidence and remaining gates.
The first scoped ROM build passed with fighter ID `0x4D`; its captured hashes
and CIC6103 header checksum were verified. The exact candidate is recorded in
the validation notes. Live gameplay acceptance and the custom move passes remain
pending.
