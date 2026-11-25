# Dr. Mundo first pass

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

## Required custom passes

Native combat and animations remain placeholders. The visible bonesaw does
not yet implement its projectile or matching custom attack hitboxes. Signature
identity targets are the [Infected Bonesaw, regeneration/Maximum Dosage, and mad
physician acting](https://www.leagueoflegends.com/en-au/champions/drmundo/).
They remain pending until their mechanics, animations and cleanup are implemented.
Actor audio, announcer, taunt and presentation also need character-specific passes.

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
