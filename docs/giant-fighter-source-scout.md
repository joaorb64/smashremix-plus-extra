# Giant fighter source scout

## Supplied sources now available

Godzilla's neutral Native28 fit `69762674` now passes (24.8s), with source/fitted
front and side reviewed together. All600 faces/1,094 vertices, source pixels
and untouched original32-joint reference remain intact. Source owners map to
anatomical native28 slots; the provisional giant setting retains Giga Bowser's
Size2.5 with a reversible four-unit/source conversion. These comparison views
do not include runtime Size, and no raw Bowser absolute-TRS motion is paired
with the changed binds. Full-bank retargeting and visible-form/LOD replacement
remain required before a fighter build.

Fourteen actual mapped faces retain three joint owners, including hip/tail/thigh
1/15/18. The generic model importer now offers explicit
`--max-triangle-joints 3`; default two-owner behavior and the existing32-slot
cache/nine-free-slot limit are preserved. Four emitted-GBI decoder regressions
pass, including earlier joints with no own face and a genuine cache-overflow
rejection. Full600-face source-native/cache validation is still pending; no
owner was collapsed or triangle dropped to bypass the prior limit.

Godzilla's corrected Z-up source-rig import now passes (24.9s): all600 original
triangles/1,094 source vertices, original diffuse/UVs/normals and32 source joints
are retained. Scene `846b1624` is self-contained; the actual inverse-bind residual
is .00001526 and evaluated rest-vertex error .000008741 source units. The original
DAE/texture hashes remain exact. Root inspected corrected front/side views; the
earlier accidental top view is preserved separately. Current evidence is
`Godzilla/source-rig-v1/source-rig.json` with
[front](../artifacts/giants/supplied-20261127/Godzilla/source-rig-v1/negative-Y.png)
and [side](../artifacts/giants/supplied-20261127/Godzilla/source-rig-v1/positive-X.png).
Native donor fitting, giant scale, inherited-animation compatibility and the
functional fighter remain pending under worker2's ownership. No source Game
motions were supplied or invented by this import.

The user supplied four archives after the initial download scout. Their selected
sources supersede the earlier unselected candidates below. Originals, extracted
members, inventories and previews are preserved under
`artifacts/giants/supplied-20261127/`. No giant fighter package is installed yet.

| Fighter | Supplied source | Actual contents and next work |
| --- | --- | --- |
| Godzilla | *Godzilla Unleashed: Double Smash*, DS | 600 triangles, original 64px diffuse and 32-joint Collada skin; no motions. Corrected source views and recovered complete source rig now pass; native fitting is next. Mechagodzilla needs a separate source and remains the same fighter's skin. |
| Gyarados | *Pokémon X/Y*, 3DS | Ordinary male/female each have 5,598 triangles and 40 deform joints; Mega is separate at 9,432/51. Normal/shiny textures and source files are preserved; no attack clips. Ordinary-male source views were inspected. Native serpentine rig/fit comes next. |
| Dragonite | *Super Smash Bros. for Wii U*, stage model | 1,554 triangles, 24-joint skin and original 512px diffuse; OBJ/FBX/DAE/SMD and MS3D supplied, no motion clips. Source front/side views are prepared; retain the DAE scene/units caveat and inspect the native fit separately. |
| T. rex | *Xbox 360 Avatar Marketplace*, Mech Alpha T-Rex Rideable Prop | Source body/UVs/textures and three guns retained. Reversible editable study adds two shoulder rotary cannons, for five mounts/2,526 triangles. Only the detached pickup star and two baked bullets are omitted from that copy. Native rig/giant fit and firing mechanics remain pending. |

Archive SHA-256 values are Godzilla `b259e96b73a5914ad68727a457f611b811f88551aed4948e897b9ef53a65c843`,
Gyarados `25145c9a36a5b41a4d6e9ee4dc1d5fe36e7a67ac78e770a80dfb347258c301d6`,
Dragonite `e5d6aa06036ed69b67c77817a851bbd9aba6c1e50fb2fe4b19483be766706542`,
and T. rex `10d7bf384f0b74380a8e145e5671cc07a7d861ed15112a40cfbbd374af44d8db`.
The Gyarados tag credits Random Talking Bush, with thanks to Ploaj. The other
archives contain no credit/readme; no ripper is inferred from tool metadata.

[T. rex five-gun layout](../artifacts/giants/supplied-20261127/Trex/five-gun-study-v1/three-quarter.png),
[Dragonite source front](../artifacts/giants/supplied-20261127/Dragonite/source-views-v3/negative-Y.png)
and [Gyarados source side](../artifacts/giants/supplied-20261127/Gyarados/source-views-v1/positive-X.png)
are source evidence. They do not establish giant scale, native animation or
gameplay. Missing preferred Stadium sources do not block the supplied Pokémon
source work; the older research remains preserved below.

## Initial scout

November 26, 2026. Queue addition and initial online source research only.
No archives have been acquired, imported, visually accepted or built in this pass.

November 27 acquisition check: both Godzilla pages remain readable, but ordinary
direct requests for their listed ZIP downloads return HTTP403. No archive bytes,
source meshes or textures were acquired. The exact links, response errors and
elapsed times are preserved in ignored
`artifacts/giants/source-candidates-20261127/acquisition.json`. This is a source-
acquisition blocker for these two candidates, with no substitute body implied.
An ordinary Chrome acquisition attempt was also stopped by Computer Use before
download: it could not verify the current Windows browser URL well enough to
enforce policy. Browser automation ended; no archive was acquired. A user-supplied
archive or another traceable source remains necessary for these candidates.
The earlier fighter passes continue meanwhile.

## User direction

Append Godzilla, Gyarados, Dragonite and T. rex in that order. All four are
**giant and oversized like Giga Bowser** as their normal fighter scale.
**Mecha Godzilla is a skin of Godzilla**, sharing its slot and moveset.
T. rex is simply "just a badass T rex"; no franchise was specified.
Prefer Pokémon Stadium sources for the Pokémon if obtainable. Exact scale,
donor, moves and inputs have not been selected.

## Model leads

These asset pages were inspected online. File inventories below are the site's
listings, not locally verified archive contents. Each remains a candidate pending
download, hashes, source/fitted front/side review, and model/texture/rig inspection.

| Use | Source and platform | Page uploader | Listed contents |
| --- | --- | --- | --- |
| Godzilla main | [Heisei Godzilla — Godzilla, PS3](https://models.spriters-resource.com/playstation_3/godzilla/asset/331412/) | Satsubatsu347 | DAE and six PNG textures, including color/eye/normal; 7 files, 36.30 MB |
| Godzilla alternate skin | [Mechagodzilla II — Godzilla, PS3](https://models.spriters-resource.com/playstation_3/godzilla/asset/331418/) | Satsubatsu347 | DAE and seven PNG textures; 8 files, 20.48 MB |
| Gyarados alternative to Stadium | [#0130 Gyarados — Pokédex 3D Pro, 3DS](https://models.spriters-resource.com/3ds/pokedex3dpro/asset/337715/) | Ploaj | model.dae, model.obj/mtl, anim.dae and PNG textures; 11 items, 1.07 MB |
| Dragonite alternative to Stadium | [#0149 Dragonite — Pokémon Snap, N64](https://models.spriters-resource.com/nintendo_64/pokemonsnap/asset/287730/) | lemurboy12 | OBJ/MTL and ten PNG textures; 12 files, 48.25 KB |
| T. rex | [Tyrannosaurus — Dinosaur King, DS](https://models.spriters-resource.com/ds_dsi/dinoking/asset/329814/) | TohkaNightmare | OBJ/MTL and three PNG textures; 5 items, 30.33 KB |

The two Godzilla listings are from the same source game. Their rigs, polygon
counts and animation compatibility remain unverified; adapting them to one
fighter's costume contract still needs investigation. No film era was chosen
by the user. The T. rex candidate likewise needs appearance review against the
requested imposing dinosaur direction.

## Acquired T. rex candidate and preferred Stadium blockers — November27

November28: all five acquired T. rex members are now extracted and hash-verified
under `trex-source-scout-20261127/original-Trex-members-v1/` (2,259,708 bytes).
The source-scene inventory/three source-axis view helper is prepared at
`scripts/trex/inspect_source.py`, readiness9d0f73bd, awaiting the shared lease.
It will read the original2.79 scene without saving and record actual bones,
weights, Actions/NLA, geometry and material colors before source appearance
review. Native donor, giant fit and motion compatibility remain open.

The creator's [Quaternius Animated Dinosaur Pack](https://quaternius.com/packs/animateddinosaurs.html)
and [own itch upload](https://quaternius.itch.io/animated-lowpoly-dinosaurs)
supplied the ordinary free December2018 ZIP,10,849,959 bytes, SHA
`d9ca7d3568bd98b323b0be9a82b546af66d77c2a18e355c1bee5c50061b8931c`.
Its included license and creator page identify CC0. This is original creator
art, with five authored diffuse colors and no image maps. Actual Trex.obj has
912 vertices/838 polygons/1820 fan triangles and no UVs. Blender2.79 and FBX
sources are present; rig and advertised six motion types remain unverified.
Root inspected the unmodified creator poster: faceted green/pale adult T. rex,
large toothed jaw, tiny arms and long tail. It is an acquired, unselected
candidate; no isolated/fitted/native front/side review or giant baseline exists.
The user's generic T. rex concept does not require the Dinosaur King franchise.
Original ZIP, member hashes, license and receipts remain ignored under
`artifacts/giants/trex-source-scout-20261127/`. Next inspect its actual scene,
rig/materials and fitted front/side appearance through the shared heavy lease.

The preferred Stadium path is more concrete but still blocked on a source
input and species mapping. The recorded [Stadium1 source](https://github.com/pret/pokestadium/blob/6995f32445e344c03f9b0c774eabcd157559f867/tools/extract_assets.sh)
splits the0x920000..0x15C0000 bank into215 PERS-SZP/Yay0 entries. This does
not establish Gyarados/Dragonite entry IDs or a geometry/UV/rig exporter; Dex
numbers130/149 must not be used as assumed container indices. Its US1.0 input
MD5 is `ed1378bc12115f71209a77844965ba50`; the checked local source roots have
only Smash/Remix ROM headers. Stadium2's reviewed extraction hook is commented
out. No input ROM, tool installation or heavy extraction was attempted.
Evidence remains in `artifacts/giants/stadium-scout-20261127/`.

Earlier TMR ZIP requests403 and the automatic approval rejection of a browser
tab opening for URL verification remain preserved; neither was retried or
bypassed. Missing preferred assets have not been replaced with procedural bodies.

## Stadium preference and next steps

November28 adds a separate Stadium2 tool lead: the author's
[Stadium2 importer](https://github.com/Deftones565/gen1recomp-mod-stadium2-importer)
and [format notes](https://github.com/Deftones565/gen1recomp-mod-stadium2-importer/blob/main/DECOMP_NOTES.md)
describe a decoder for models and motions from an owned US input with MD5
`1561c75d11cedf356a8ddb1a4a5f9d5d`. Its documented species-index audit is
specific to Stadium2. This is an untested tool lead for this checkout; no code,
ROM or model is imported/installed and no species mapping is transferred to
Stadium1. The missing local source input remains a blocker.

The checked [Pokémon Stadium](https://models.spriters-resource.com/nintendo_64/pokemonstadium/),
[Stadium 2](https://models.spriters-resource.com/nintendo_64/pokemonstadium2/) and
[Stadium (JPN)](https://models.spriters-resource.com/nintendo_64/pokemonstadiumjpn/)
indexes did not list Gyarados or Dragonite at the time of research. This is an
archive-listing gap, not a claim that the games lack their models. Continue
looking for exact Stadium assets or inspect available local source-game inputs.
[pret/pokestadium](https://github.com/pret/pokestadium) is a disassembly and
decompilation reference to investigate for direct extraction; no extractor or
species export was tested in this pass. Keep the other-game candidates labeled
with their actual provenance.

When these entries reach the development queue, acquire and preserve original
assets/credits in ignored storage, inspect them, record hashes and missing
rig/motion/audio pieces, and review native compatibility before fitting.
The listed OBJ sources provide no listed rig or motion files; anim.dae on the
Gyarados page needs actual inspection before claiming usable animation.
Use the repository's giant fighters as scale references while checking collision,
hurtboxes, camera, stage clearance and costume compatibility during the first
functional pass. No boss-only behavior or particular balance multiplier is
implied by the user's size request.
