# Giant fighter source scout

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
