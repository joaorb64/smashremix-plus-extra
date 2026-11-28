# Gyarados emitted tile and filter study

The selected original62-bone/40-deform/5598-face source, UVs, weights and paired
normal/shiny pixels remain untouched. The reviewed256×128 body atlas in
`tiled-textures-v4` is a source appearance reference. The rejected64-square
candidate remains negative evidence. Neither source preview establishes native
material, cache, File budget or GPU quality.

`NATIVE_TILE_READINESS_V1.json` under `artifacts/gyarados/runtime-fit-20261128`
records direct root-only commands and frozen helper identities for the RGB
guard derivation,16 source views, independent localLOD study, packet emitter
and emitted-byte inspection. RGB derivation and sixteen source views have now
executed. Packet emission and emitted-byte inspection also passed their
bounded numerical runs, as recorded below; localLOD remains a draft.
Existing
helpers remain `prepare_RGB_guard_tiles.py` SHA`9fc73e00`,
`preview_RGB_guard_tiles.py` SHA`6360e355`, and
`author_local_cache_lod.py` SHA`aa0bac59`.

The RGB guard experiment declares a separate per-tile reduction from15 global
opaque colors to at most8 paired opaque colors plus their transparent RGB
counterparts. Its changed palette quality passed separate source review. It preserves
the default native filter and alpha/coverage behavior. The shared palette
encoder returns zero for transparent RGBA5551 entries, which would discard
these guard colors. The new character-local packet emitter preserves their
RGB555 bits and alpha0 explicitly. Shared materials/importer code is unchanged.

Executed `emit_native_tile_packets.py` SHA`bc1c3436` requires the actual passed
RGB guard receipt. It uses the existing indexed-image/material block writer,
emitting64 paired CI4/TLUT/material packets and6328 whole-source-triangle ST
records. Pointer operands are bank-relative relocation targets. They are not
a loaded fighter resource. The separate ST bank contains actual signed10.5
texture-coordinate words with common whole-material source periods retained;
it adds no half-texel compensation or per-corner wrapping. No fitted3D vertices,
rigid-owner assignment,32-slot cache schedule or complete File is emitted.

Executed `inspect_native_tile_seams.py` SHA`55b5eb48` requires the real guard and
emitter receipt hashes and reads the emitted binary bytes. It independently
decodes CI4 indices,16-entry RGB5551 palettes, image/TLUT addresses, tile
dimensions/clamp/masks, filter, alpha and coverage words. It checks all5598
original source triangles and6328 actual native ST records. Transparent guard
RGB must survive the native readback. Four diagnostic boards show actual native
tile interiors beside CPU seam findings for both body materials and palettes.

The CPU filter uses triangular three-texel interpolation, as documented by
Nintendo for G_TF_BILERP. It is not a four-point Pillow/Blender bilinear sample.
The SDK also documents texture-coordinate phase and the need for neighboring
texels at tiled filter boundaries. The proposed transparent whole-triangle
mask program has not proved equivalent seam behavior. See the primary
[texture-filter description](https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro12/12-05.html)
and [texture-coordinate/tile-boundary discussion](https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro13/13-07.html).

The seam study samples source faces across real tile boundaries at1/32-texel
offsets. It records potential full-coverage alpha holes, multiple surviving
passes, filtered-alpha sums and the RGB range between first/last passing tile
orders. This is a CPU diagnostic, not a prediction of final GPU pixels. RDP
integer rounding, perspective, coverage quantization, Z, blending, fog, dithering
and VI are omitted; Nintendo's
[coverage controls](https://ultra64.ca/files/documentation/online-manuals/man/pro-man/pro15/15-07.html)
explain why those remain separate gates. A completed inspection keeps
`seams_accepted`, `GPU_verified` and `native_fighter_or_cache_accepted` false.

Light component checks pass using one actual existingV4 tile: native material
generation produces27 Gfx words and independent readback preserves its CI4
indices/alpha. A transparent-RGB555 bit check and both triangular-filter
branches pass. Read-only source-layout inspection confirms5598 faces,
6328 bounding-box passes and maximum absolute signed10.5 word2327. These checks
do not establish full packet emission or a seam pass.

Actual RGB derivation receipt is `9ce0f4e579558132fec49b204ce0583112fcdda76fa34bdae56e48c664a74be6`.
The actual sixteen-view manifest is `7295eff3235266900fa77a0bf19b01a6a42548decc4297915e638cbef0296ff8`.
Coordinator review `0366676b` and independent worker review `4af3dbaa` personally
cover all sixteen original/derived normal/shiny rest/open-jaw front/side images.
Cream drops and segment borders remain readable with modest body palette
banding/softening; face, eyes, teeth, fins and whiskers retain the original
appearance. Body RGB RMS is11.95/11.99 for normal/shiny BodyA and10.75/9.90 for
BodyB, with zero measured alpha disagreement in the reconstructed atlas. This
advances actual packet inspection only, not native adoption. All source and
review artifacts are under `RGB-guard-tiles-v1` beside the readiness record.

Draft `preview_local_cache_lod.py` SHA`a14631c6` requires an actual passed local
reduction receipt before rendering. It compares original5598, reduced soft
skin and reduced rigid33 surfaces across four representative poses, front/side
and both original palettes:48 full images. Its output cannot approve a native
cache, filter seam, scaled File, continuous motion or GPU result.

Original-versus-LOD source views, posed soft/rigid error, the actual33-joint
fitted model, emitted32-slot cache/MIN9 traversal, complete0x3FFFC File budget,
common native motions and actual GPU/gameplay review remain pending. No source
or package adoption follows automatically from these experiments.

The actual64 CI4/TLUT/Gfx packet emitter passed1.3 seconds, proof`11af44ad`;
all6328 ST passes preserve the5598 original faces. Independent actual-byte
readback and CPU three-point seam inspection passed8.0 seconds, proof`963cef0a`.
These establish packet/material/ST decoding, not a fitted File or cache.

Root personally inspected all four actual normal/shiny BodyA/BodyB diagnostic
boards, review`2cd640e6`. Packet interiors retain readable cream segments and
body borders. The CPU proxy reports zero full-coverage holes but23639 BodyA
and19542 BodyB multiple-alpha survivors per costume, with sizeable first/last
drawn RGB differences from the reference. Seams are not accepted. Actual
source-face UV witness review is now recorded below; local refinement is
unexecuted. This proxy does not establish a hardware RSP/blender/VI failure. The original source RGB
visual acceptance remains separate, and all native cap/cache limits stay fixed.


The worker personally viewed the same four boards and traced eight worst
witnesses into actual original source UV triangles, confirming nonnegative
barycentric coverage and actual emitted signed10.5 coordinates/CI4/TLUT
contributors. Its receipt is `seams-v1/worker-source-face-witness-review-v1.json`,
SHA`da9e41bee00c0d77cba55bd8a0ae61554dce6be9d103e616c10a9cd86913836d`.
At BodyB face1023 the incoming tile survives the full-coverage CPU proxy with
alpha8.5146 while mostly carrying cream transparent guard RGB over a blue
source texel. The current transparent ring extends its own opaque edge; that
color need not match the neighboring source ST texel. This is a concrete
source/packet-proxy cause, not a GPU observation.

The separate unexecuted neighbor-source V2 trains at most8 paired opaque
colors and their alpha0 counterparts on each tile's interior plus its actual
one-texel source ring. The ring samples neighboring source-global ST texels,
including the original REPEAT periods at atlas edges. Source triangle UVs,
geometry, weights and pixels stay exact; filter, alpha, coverage, CI4/TMEM and
cache/File limits stay fixed. Palette RMS, all16 original/derived source views
and fresh actual emitted-byte/filter diagnostics must be reviewed again.
Periodic outer-boundary alpha coverage is still unproved.

`NEIGHBOR_RGB_GUARD_READINESS_V2.json` SHA`573b1e29` records exact coordinator-only
jobs for the new derivation,16 source views, packet emission and inspection.
New helper `prepare_RGB_guard_tiles_v2.py` SHA`50767894` is unexecuted. Thin
preview/emitter/inspection adapters preserve the existing algorithms and
explicitly record both base and adapter helper hashes with the new derivation
identity. All old RGB, packet, diagnostic and negative evidence remains intact.

A separate used outer-period witness subset3fe20841 tests eight actual source
faces ending at S256. Twenty-six of64 source-covered CPU-proxy samples become
holes, while216 BodyA and208 BodyB faces reach within one texel of the outer
period. Neighbor RGB V2 alone does not repair alpha coverage there. The light
virtual-period/filter plan3551d149 preserves all5598 faces and6328 old passes,
proposing327 periodic and288 neighbor-filter passes (6943 total), adding7380
ST bytes with maximum signed10.5 word2327. These are source/UV planning
measurements; no new packet, cache, complete File, hardware filter or GPU
acceptance follows. Actual emission and repeated full diagnostics are pending.

New periodic source-face support remains gated on the actual neighbor-source
RGBV2 outputs, emitted64 packets and a pinned root review of all16 source
images. It preserves the6328 existing ST records as a byte-exact prefix and
reuses all CI4/TLUT/filter/alpha/coverage bytes. Whole-triangle integer periods
plus the measured filter support add327 periodic and288 neighboring passes:
6943 total,7380 extra ST bytes, maximum signed10.5 word2327. No corner is
wrapped separately and no position, face, owner or barycentric vertex is added.

The first new numerical draft counted7273 passes by extending both sides of
the existing tile rectangle; its helper and failure are preserved. Independent
readback of all30 actual Body packet masks confirms opaque centers x..x+w-1,
y..y+h-1. Three-point support reaches x-1..x+w,y-1..y+h, so the old upper bound
already contains that side's one-texel support. Correcting this convention
reproduces the immutable3551d149 plan without changing any native word or cap.
The corrected read-only plan passed in.49 seconds. Actual mask readback is
`d11ca326`; the prior actual outer witness remains `3fe20841`.

An in-memory check using the actual V1 emitted pixels and the proposed periods
revisits every64 used outer source point in both palettes. Prior full-coverage
CPU-proxy holes52/128 become0/128; receipt`ab804748`. This is planning against
V1 alpha masks, not actual RGBV2 emission or hardware acceptance. The new
inspector also includes actual outer S/T source edges, periodic stitched
references and first/last draw-order RGB diagnostics. Its actual packet and
ST work cannot run until the real RGBV2/root-review prerequisites are pinned.
The frozen neutral33 fit, localLOD draft, source62/40/5598, all earlier RGB and
negative evidence, cache32/MIN9/engine37 and complete-file cap remain intact.
