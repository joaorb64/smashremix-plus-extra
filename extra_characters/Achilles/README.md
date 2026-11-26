# Achilles — acquired warrior with charging spear and shield

The package uses gamekorp's acquired **CC0 Achilles warrior mesh and diffuse**,
fitted to the unchanged native26 Captain skeleton. Spear/right hand and round
shield/left hand are original geometry added here. Owned charge/brace/recoil
Actions match actual packed weapon bounds. Outgoing damage-linked strength,
temporary per-actor red anger and native projectile reflection are implemented;
captured build and manual acceptance are recorded separately in validation.
No source rig or animation was supplied.

| Feature | Current signature group | Subsequent pass |
| --- | --- | --- |
| Damage behavior |50/100/150% →1.1/1.2/1.3 outgoing melee/throw damage and red color1 tiers | Manual balance/appearance |
| Neutral B |12tick wind, hold up to60, three spear damage bands | Manual feel/edge transitions |
| Down B | Finite native NONE-type reflector/one recoil, ordinary overload | Manual projectile matrix |
| A attacks | Two finite spear jabs, three forward angles and up/down tilts; stronger actual spear tip | Spear smashes/aerials and landings |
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

`animation_sources.json` records seventeen owned signature/jab/tilt Actions, inherited remaining gameplay and the separate
`ACHILLES_ARTICULATION_CHECK` source Action, which is an offline diagnostic and
not a gameplay override. `profile.json` fixes the native skeleton. Matched
main/model binaries, dependency lists, config offsets and source hashes are
installed together. Package-owned Falcon hooks keep remaining inherited effects
selecting loaded native resources; owned Neutral/Down B use their own physical
weapon/reflector scripts. Native Idle and the original diagnostic remain exact.

## Reproduce and acceptance

Use existing dependencies. `scripts/achilles/fetch_sources.py` reproduces the
inspected archive and validates every extracted member. Source creation is
explicit once via `scripts/heavy_resource.py` around
`scripts/achilles_pipeline.py --create`; it refuses to overwrite an authored
scene. Later exports read the saved scene without recreating or changing it.
Use `scripts/build-achilles.ps1` for a serialized scoped export/build, or
`-SkipExport` to compile the existing matched26file set. Candidate export uses
`--source-scene <saved.blend> --stage-only`, followed by strict
`--install-staged <reviewed/staged>`. Do not nest resource wrappers.

See `docs/achilles-validation.md` for the exact captured candidate. Offline
checks and the source preview do not establish gameplay acceptance. User-operated
selection/spawn, movement, jump/land, shield/hurt, basic attacks, inherited
specials, grabs/throws, costume and KO/respawn checks remain pending.

This is a visibly rough first pass: face/torso reduction, joint seams and
hand/weapon alignment need a later pass. Current native costume slots share the
first visual. Menu portrait/nameplate/stock art, announcer, authentic voice,
taunt, entrance/victory and costume colors are placeholders or pending. Standard
donor voice attributes and crowd chant are muted in config; special effects and
their audio remain inherited until their custom passes. Spear smashes/aerials
and owned landing motions are next, followed by recovery/throws and presentation.
