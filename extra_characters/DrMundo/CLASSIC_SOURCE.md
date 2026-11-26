# Classic source and guarded fit

Current offline visual candidate: `calibrated-rest-v4`,234440B/5295 native
triangles. Source/fitted front/side, walk/run/jump/fall contacts, both throws,
idle and both dosage clips were inspected. Source-axis cuts, source-contour
support and the real boot-cuff pivot resolve the earlier visible joint gaps.
All original non-syringe source faces retain area/UV accounting before native
packing. The full held/thrown cleaver surfaces match within1.205native units
against a2-unit quantization bound, with no scale change. Five labeled GIFs
and exact provenance are in `artifacts/drmundo/classic-11.11/calibrated-rest-v4/`.
This candidate is uninstalled pending the complete159-resource motion/menu
retarget and matched runtime/build checks. The six original editable Action
curves/markers/timing remain exact; their native payloads deliberately use the
classic rest transforms. Original profile/scene remain recoverable and the
native IDs/hierarchy/helper contract is retained.

The requested main design is the classic pre-rework, cartoony Dr. Mundo in the
user's second image (left side) and fourth image. The actual selected source
is Riot's patch11.11 base SKN and original512×512 diffuse, distributed by
[CommunityDragon](https://raw.communitydragon.org/11.11/game/assets/characters/drmundo/skins/base/).
Riot introduced the updated Mundo in [patch11.12](https://www.leagueoflegends.com/en-gb/news/game-updates/patch-11-12-notes/),
so11.11 is the preceding classic asset set. Credit: Riot Games, League of Legends;
CommunityDragon supplies the extracted archive. No new body was generated.

Exact download URLs, file hashes and original RGBA pixel identity are pinned in
`scripts/drmundo/classic-source-lock.json`. Use `fetch_classic_sources.py` only
for explicit acquisition. Routine export reads the packed saved source and
does not download or reconstruct it. Original raw assets stay in ignored
`artifacts/drmundo/classic-11.11/source/`.

The source contains2234 vertices and3129 triangles:3043 body and86 cleaver.
The requested absent syringe is112 triangles, exactly seven disconnected source
islands after identifying duplicate UV-seam positions. No retained body face
connects to those islands. The selected body and held cleaver retain3017
source triangles before native UV-tile clipping and integer-degenerate removal.
The original diffuse is preserved; native diffuse derives16 packed32×32 tiles
from a128×128 Lanczos resample. The separate thrown cleaver retains all86
original weapon triangles and samples the full original diffuse to vertex colors.

The archive lacks a usable source SKL. Influence IDs are mapped by measured
source anatomy, with separate classic calibration. This does not claim original
bone names or original League animations. The existing26-joint native rest rig,
profile, all editable Actions, diagnostic, idle, dosage and latest one-arm
ground/air throws remain authoritative. Every native saved Action is compared
byte for byte before/after replacement; editable curves/markers and rest
matrices are checked separately. The prior modern source is preserved in Git
at98a2810 and locally under `classic-11.11/modern-preserved/`; a modern alternate
costume is optional future work.

Raw full front/side source previews were inspected before fitting. The first
joint-centered fit was rejected: it stretched the short classic legs and caused
shirt/chest discontinuities. The native donor ankle/knee/thigh origins are
0.058/0.626/1.106m, while the old source's matching heights are12/35/63 out of219
units. Exact joint-centered placement therefore cannot reproduce the original
short-legged proportions. The second recipe uses one continuous source-position
map, broad torso/limbs, chunky boots and longer shorts while preserving those
native matrices. Original weights select rigid ownership rather than causing
different rest positions at shirt/UV seams. Source/fitted equal-height images
and actual saved idle/throw motion must be reviewed before any installation.

Both first and second fits remain rejected. A third silhouette-first candidate
restored recognizable classic proportions in front/side comparison, but actual
inherited walk/run/jump/fall playback exposed detached limbs and0.6–0.8m rigid
seam separation. Native-to-Blender matrix parity was within0.000153 native
units, so this is an actual ownership/pivot problem. V3 is also unaccepted.
The canonical installed scene/package remains the modern refined98a2810 set;
no classic scene, native profile or gameplay replacement has been installed.
The next guarded attempt changes source cut topology/rigid ownership with the
same original profile/Actions: donor thigh within shorts, visible short leg
following donor shin, and measured arm cross-sections. Any source-derived
overlap support must be counted separately and reviewed in real inherited poses.

Candidate fitting and renders live in ignored `classic-11.11/fit-v*/`. Geometry
replacement uses a fresh candidate; `drmundo_pipeline.py --source-blend <reviewed
candidate>` installs a matched export only after preserving all five installed
animation payloads and generated move timing. Projectile geometry/bounds may
change with the genuine classic cleaver. Release14, duration46, speed65,
lifetime70, damage10, dosage healing and runtime/audio callbacks stay unchanged.
Build/offline evidence remains separate from the user's manual gameplay and
visual acceptance.

The subsequent topologyv4/v5 candidates also failed inherited motion review;
they remain uninstalled. Their source area/UV partition checks pass, and the
v4 native budget probe fits at4706 triangles/214432B, but those checks do not
establish coherent movement. A separately named calibrated-rest feasibility
candidate preserves the native26 IDs/hierarchy/helper ABI, original editable
curves/markers/timing and byte-exact original profile copy. It deliberately
retargets the six native Action payloads to measured classic joint positions.
The source silhouette and short legs now read correctly, and ground/air throws
remain readable; shoulder/collar seams still need source cut/overlap work.
The candidate native probe fits at3857 triangles/189856B. Canonical modern
scene/profile are unchanged. Before any calibrated installation, all152 unique
inherited animation resources (204 valid routes), entry/menu/item compatibility
and matched native model/animation/move data require their own review/export.
Evidence: `artifacts/drmundo/classic-11.11/calibrated-rest-v1/`, including
`classic-{throw,air-throw,idle}-study.gif` and `rest-proposal.json`.
