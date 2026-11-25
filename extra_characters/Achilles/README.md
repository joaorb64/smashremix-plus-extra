# Achilles — first native baseline

The package uses gamekorp's acquired **CC0 Achilles warrior mesh and diffuse**,
fitted to the unchanged native26 Captain skeleton. Spear/right hand and round
shield/left hand are original geometry added here. Visible props do not add
weapon hitboxes or projectile reflection. Combat and gameplay animation remain
the inherited native baseline; no source rig or animation was supplied.

| Feature | Current baseline | Required next pass |
| --- | --- | --- |
| Damage behavior | Native damage behavior; no custom anger effect | Stronger and visibly angrier/redder at higher damage |
| Neutral B | Inherited Captain punch | Charging spear strike |
| Down B | Inherited Captain kick | Shield projectile reflection |
| A attacks | Inherited Captain attacks | Marth Melee feel adapted to a spear |
| Up B and throws | Inherited native recovery/throws | Character-specific animation refinement |

## Source and authored scene

[Achilles Spartan Greek Warrior by gamekorp](https://opengameart.org/content/achilles-spartan-greek-warrior)
is independent Greek-warrior art released under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), published January 15,
2017. It is not a Smite asset, a Troy film rip or a historical reconstruction.
Keep gamekorp's credit and included `SOURCE_LICENSE.txt`. Raw source ZIP, original
OBJ/diffuse and supplied preview images are preserved outside Git under
`artifacts/achilles/source/`; archive/member hashes are pinned in
`scripts/achilles/source-lock.json`.

The inspected archive contains one OBJ, one 2048x2048 diffuse, license and
previews. It supplies 2768 vertices / 4848 triangles with UVs and no rig or motions.
The preview's weapons were not supplied as verified separate archive meshes;
this package's spear and shield are explicitly new work.

`achilles.blend` is the canonical editable source. It preserves the fitted,
reduced source armor/helmet crest/tunic/sandals, UVs,16 packed native diffuse
tiles, original props and native rigid skin. Body anatomy is calibrated to the
native rest pose; source poses were not imported. Per-region reduction, UV
clipping and quantized-degenerate removal are recorded in the compact manifest.
The original diffuse is resized to 128x128 and split into 16 tiles of 32x32,
preserving UV sampling by clipping geometry at tile boundaries. Each tile is
2048 bytes in RGBA16, within native TMEM.

`animation_sources.json` records inherited gameplay and the separate
`ACHILLES_ARTICULATION_CHECK` source Action, which is an offline diagnostic and
not a gameplay override. `profile.json` fixes the native skeleton. Matched
main/model binaries, dependency lists, config offsets and source hashes are
installed together. Package-owned Falcon hooks keep inherited effects selecting
loaded native resources; they do not implement Achilles's signature moves.

## Reproduce and acceptance

Use existing dependencies. `scripts/achilles/fetch_sources.py` reproduces the
inspected archive and validates every extracted member. Source creation is
explicit once via `scripts/heavy_resource.py` around
`scripts/achilles_pipeline.py --create`; it refuses to overwrite an authored
scene. Later exports read the saved scene without recreating or changing it.
Use `scripts/build-achilles.ps1` for a serialized scoped export/build, or
`-SkipExport` to compile the existing matched pair. Do not nest resource wrappers.

See `docs/achilles-validation.md` for the exact captured candidate. Offline
checks and the source preview do not establish gameplay acceptance. User-operated
selection/spawn, movement, jump/land, shield/hurt, basic attacks, inherited
specials, grabs/throws, costume and KO/respawn checks remain pending.

This is a visibly rough first pass: face/torso reduction, joint seams and
hand/weapon alignment need a later pass. Current native costume slots share the
first visual. Menu portrait/nameplate/stock art, announcer, authentic voice,
taunt, entrance/victory and costume colors are placeholders or pending. Standard
donor voice attributes and crowd chant are muted in config; special effects and
their audio remain inherited until their custom passes. Implement the required
damage strength/anger, reflection and charging spear mechanics with matching
animations, then refine A attacks/throws and presentation.
