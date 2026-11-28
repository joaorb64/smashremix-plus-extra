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
executed; localLOD, packet emission and emitted-byte inspection remain drafts.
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

Draft `emit_native_tile_packets.py` SHA`bc1c3436` requires the actual passed
RGB guard receipt. It uses the existing indexed-image/material block writer,
emitting64 paired CI4/TLUT/material packets and6328 whole-source-triangle ST
records. Pointer operands are bank-relative relocation targets. They are not
a loaded fighter resource. The separate ST bank contains actual signed10.5
texture-coordinate words with common whole-material source periods retained;
it adds no half-texel compensation or per-corner wrapping. No fitted3D vertices,
rigid-owner assignment,32-slot cache schedule or complete File is emitted.

Draft `inspect_native_tile_seams.py` SHA`55b5eb48` requires the real guard and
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
source-face UV witness review and local refinement remain pending; this proxy
does not establish a hardware RSP/blender/VI failure. The original source RGB
visual acceptance remains separate, and all native cap/cache limits stay fixed.
