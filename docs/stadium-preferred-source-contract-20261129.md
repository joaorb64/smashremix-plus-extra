# Stadium preferred-source contract comparison

The four acquired GLBs are useful original-view candidates. Stadium1 also has
an independently acquired DSM source container that retains texture animation
data omitted by its GLB conversion. No preferred source has been adopted.
Current X/Y Gyarados and WiiU Dragonite remain unchanged, as does the pending
four-model original-view readiness `0b0eaf23`.

The bounded binary/accessor inspection completed in1.3s without Blender,
posing, native execution or export. `actual-source-contract.json`
(`ddfdbf67879fe617c3cb9a397f958d6a79434485ea3c1c0237ad51bf6fa27af3`)
records every DSM byte through EOF, source parents, primitive owners, texture
pixels, clip fields and auxiliary streams. It also records all four GLB skins,
weight accessors, material flags and animation channels. All inputs remained
RAW exact. The helper is an inventory reader, not a new importer or launcher.

| Candidate | Geometry / rigid owners | Retained motion | Important remaining source contract |
|---|---|---|---|
| Stadium1 Gyarados |701 triangles;723 primitive position records;50 joints,46 weighted|7 clips; all vertices have exactly one weight1|GLB joints are flat siblings; original parent table survives in extras. Separate DSM retains two eye-material maps and four auxiliary animations.|
| Stadium1 Dragonite |679 triangles;909 position records;41 joints,30 weighted|8 clips; exactly one weight1 per vertex|Separate DSM retains original parents, one eye-material map and nine auxiliary animations. `attack_3` scales source bone40 on Y up to1.3000030517578125.|
| Stadium2 Gyarados |701 triangles;888 position records;50 joints,46 weighted|6 clips; exactly one weight1 per vertex|Flat joint scene, no original parent table found in root/skin/node metadata. Static texture/material/visibility and callback limitations are declared by the provider.|
| Stadium2 Dragonite |679 triangles;1000 position records;41 joints,30 weighted|7 clips; exactly one weight1 per vertex|Same flattened-parent and callback limitations. No independently acquired Stadium2 source container supplies the missing semantics.|

Position counts include primitive duplication; they are not welded-vertex
counts. All four retain positions, normals, UVs and rigid skin attributes.
Their small polygon count does not establish native compatibility. Ordinary
Stadium candidates do not supply the current X/Y male/female and normal/shiny
variant contract; those assets remain separate references.

## What the actual DSM files preserve

The pinned `StadiumPack.lua` reader defines original rest-parent/TRS fields
(lines214–239), primitive culling/additive and texture-channel/maps (248–280),
raw RGBA textures (345–357), skeletal frame/loop/auxiliary bindings (378–397),
and auxiliary per-channel values (400–418). Both downloaded files decode to
the exact EOF with no ignored suffix.

For both species, the Stadium1 GLB and independent DSM have identical decoded
RGBA image multisets (31 Gyarados,16 Dragonite), triangle and primitive-position
counts, rigid owner sets and original parent tables. These limited equalities
do not prove whole-motion parity or resolve the providers' Rev2 versus US1.0
source claims. Original ripper and redistribution license remain unverified.

Gyarados DSM primitives8 and10 carry channels0/1 with four-image maps. Its
86-frame Idle references auxiliary0, a five-sample blink. Dragonite primitive8
has a five-image map; its59-frame Idle references auxiliary4. The acquired rig
samples these maps with the skeletal whole-frame counter and clamps at the end
of each texture stream (`StadiumRig.lua`875–895). Texture changes must remain
discrete; the GLBs' LINEAR skeletal interpolation is not evidence for continuous
texture blending. GLB key-time spans also exclude the last sample's30Hz hold;
DSM frame counts and loop-start fields must remain authoritative for a later
source-motion comparison.

Both actual DSMs have **zero additive primitives and zero fx-frame lists**.
The format preserves an additive flag, and the acquired rig draws additive
parts in a separate second pass (914–931), but no additive effect is required
by these two measured containers. The DSM schema has no separate primitive
visibility stream; its reader/rig supplies no complete native callback or
visibility reproduction. No zero or negative scale samples were found in
either species' stored clips. This is insufficient to infer full original
visibility behavior.

The source rig deliberately separates a pure rotation/translation pivot chain
from a draw chain carrying accumulated scale (`StadiumRig.lua`31–52,396–454).
The Lua replay also offers new interpolation/anchoring/rendering choices;
those mod-specific choices are not original Stadium authority. A future
reference audit should use stored whole30Hz samples and original scale rules,
without importing the mod's smoothing, tile anchoring or toon shading.

## Exact native mapping work still required

Primary `ftdef.h:10` limits the engine to37 joint slots. Four reserved roots
leave at most33 body descriptors. The current cache32/MIN9 and File cap262140
remain unchanged. No current32/33 rig, role, texture program or helper policy
has been applied to the new sources.

- Gyarados has46 real rigid source owners, not merely50 reference nodes.
  Removing its four unweighted joints0/29/33/37 still leaves46. A33-body study
  must change at least13 source-owner bindings, or prove some owners share a
  fixed relative transform over the complete selected motion set. Any derived
  merge requires measured posed-surface/normal/UV/cache evidence under the
  unchanged bounds. The current X/Y fold map is not a valid Stadium map.
- Dragonite has30 rigid owners and11 unweighted source joints. Thirty owners
  leave only three additional body slots. Source ancestors may be removed only
  by baking their complete world contribution while preserving scale
  compensation; being unweighted does not make their motion disposable.
  Required native helper/hidden/NULL, joint5/14/27 and anatomical attribute
  roles still need an explicit own mapping. The existing WiiU32-body solution
  has24 owners and cannot be copied as this source's contract.
- All four GLBs currently flatten their joint hierarchy. Stadium1's DSM makes
  original ancestry available; Stadium2's acquired GLBs do not. Exact indexed
  material/cache emission, animated texture selection, native constructors,
  full motion, File budgets and gameplay are all unverified.

## One next step after the pending original views

Run a single bounded **Stadium1 DSM-versus-GLB Idle reference audit** for both
species:86 Gyarados and59 Dragonite whole30Hz source samples. Compare every
rigid owner's draw/pivot transforms and resulting original surface, retain
the final-frame/loop policy explicitly, and emit the paired eye-texture
indices/pixel hashes using the actual auxiliary streams. Do not fit, merge,
retime or export a native packet. This tests whether the richer DSM can serve
as a faithful source carrier and identifies the concrete blink behavior before
any33-joint mapping. It is a future scoped job, not executed evidence, and
does not duplicate the already prepared16 static original views.
