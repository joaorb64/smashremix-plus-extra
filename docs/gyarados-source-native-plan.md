# Gyarados source and native fit study

The selected ordinary male/female source is the supplied Pokémon X/Y model.
The original male reference has2,940 vertices,5,598 faces,62 FBX bones and40
weighted source joints. Preserve its original UVs, normals, normal/shiny PNGs
and weights. The supplied Mega form remains separate and unrequested.
Existing source front/side views are under
`artifacts/giants/supplied-20261127/Gyarados/source-views-v1/`.

The later tiled V4 texture study passes2.5s and16 full source views pass20.4s
(`tiled-textures-v4/`, receipt`f86b7599`, preview`4ad1470e`). Both reviewers
personally viewed all16 original/derived normal/shiny rest/open-jaw front/side
images. Cream teardrop markings and dark segment outlines are now crisp and
distinct, resolving the rejected64-square study's visual finding. Original
62/40/5,598 geometry, skin, UVs and PNGs remain unchanged. The candidate uses
256×128 body atlases and64×64 eyes/iris, reconstructed from32 actual bounded
CI4 tiles with paired palettes. The estimated225,320-byte resource includes
65,536 index bytes,2,048 bytes for both palettes and6,328 conservative triangle
passes; it is an estimate, not emitted File/cache proof. Independent review
`ac25ad36` records all viewed hashes. Native tile masking/filter seams, cache
serialization, actual resource cap, fitted motion and GPU/gameplay remain gates.

Failed tiled attempts remain preserved: V2 assumed two TEXCOORD components
instead of the actual accessor stride3/S,T,P; V3 then exposed the original
BodyB/Eye/Iris whole-material T periods+1/+2/+3. V4 selects explicit S/T columns
and translates each whole material by its common integer period for tile
selection, retaining every original UV delta. All16,794 recovered FBX corners
agree with original DAE S/T within0.000000118 under actual REPEAT filtering.
No corner was individually clamped or wrapped. Legacy metric text saying
64-square is explicitly corrected in the review metadata; executed helpers
`a607aa0a`/`517d89d3` and original reports remain frozen.

The actual recovered V4 scene now passes4.3s (`92dc295b`, receipt `8dc4baf8`),
retaining original62 bones/40 skin owners/2,940 vertices/5,598 faces and original
normal/shiny PNGs alongside the separate33-joint rigid study. Rest source-world
surface error is0.00001128. Original-source body, jaw and whisker pose studies
measure rigid-versus-soft maximum/RMS errors of0.017295/0.002709,
0.120193/0.014723 and0.007642/0.000541 source units. Native scale is not applied;
these are measured approximation errors, with no compatibility acceptance.
Actual full-mesh source/rigid front/side comparisons pass20.1s:16 views of rest,
body sway, jaw and whisker poses, with both actual full5,598-face subjects under
the same cameras. Coordinator review `9eb172e6` and independent worker review
`3079366c` personally inspect all16 image hashes. The original appearance and
provisional rig study are accepted for continued offline fitting only. The jaw
has the largest measured approximation; cache/resource/texture/native scale,
reduced geometry, packed motion and gameplay acceptance remain pending.
Executed renderer `scripts/gyarados/render_rig_comparison.py` is SHA `e74897b6`;
its source scene was not saved or replaced by bounds/proxy geometry.

The three failed first attempts remain intact: V1 lost early child stderr;
V2 exposed an incidental Pillow import through the inventory helper; V3 exposed
comparison of string bone names against Bone objects. V4 uses local SHA and
explicit collection keys. No dependency installation, selected33 reduction,
source/weight guard or error-bound relaxation was used to make recovery pass.

Primary native headers allow37 total fighter DObjs, four reserved roots and
thus33 body joints. A separate33-joint rigid-owner study can aggregate actual
source weights and fold eight secondary owners while retaining the original
62-bone/40-weight editable reference untouched. This establishes a study
contract, not native compatibility. The ready recovery helper measures the
original soft skin against the separate rigid study in body-sway, jaw and
whisker poses, retaining original source pixels and all5,598 faces.

The original33 proposal does not fit the unchanged32-slot vertex cache with
its required nine scratch slots. Tail8→Tail9 crosses68 complete wedges at60
actual source positions; the largest seam is not removable by UV/normal
welding. Central Hips branches also require30 simultaneous retained wedges.
Source-weight thresholds reduce some individual rings, but660 combined
whole-pair evaluations still leave five cache violations even after627
owner changes, some onto bones with only0.01 original weight. That proposal
is measured evidence of a failed approach and must not be adopted.

Two current runtime slots, LFeelerA3 and RFeelerA3, own no dominant vertices
or faces. A later separate study may bake each actual source A4 world pose
relative to A2 and reuse those slots as source-coincident reload helpers.
All original A3 source bones and weights remain preserved. This hypothesis
requires actual posed error measurements, native traversal/TRS evidence and
an emitted-cache round trip. It does not solve the large jaw/tail seams by
itself and is not an accepted native rig.

The later read-only accessor-correct inventory actually completed in.75 seconds:
`scripts/gyarados/inspect_cache_seams_v2.py` SHA`e64d4f50`, proof
`artifacts/gyarados/native-plan-20261128/cache-seams-accessor-v2.json`
SHA`8bde8240`. It reads the actual stride3 S/T/P accessor rather than the older
inspector's stride2 UV-value interpretation; attribute-ID wedge counts were
unaffected. Tail8→Tail9 remains68 complete wedges at60 distinct position/normal
pairs, including after native signed8-bit normal quantization. Even an explicit
MODIFYVTX ST program would need at least three23-slot batches there. Head→jaw
has40 wedges/37 geometry pairs; the smaller Upper→LowerBeak29/23 and Neck→Head
24/20 seams might benefit from actual ST mutation, with every corner/material
preserved. No such program has been emitted or accepted.

Each zero-dominant A3 slot still has24 source vertices with positive weight.
Zero dominant geometry is not permission to delete those weights or their
motion contribution. The zero-geometry Waist is the retained root, not another
spare helper. All original62/40/5598 positions, UVs, weights and pixels stayed
exact during this measurement. Local reduction and actual traversal/cache
roundtrip remain necessary studies; neither numerical count accepts a fit.

Native anatomy attributes need their own33-joint fit. The acquired primary
`mpCommonUpdateFighterSlopeContour` dereferences the two configured foot IDs
whenever the corresponding motion flags are set; it does not guard a negative
sentinel. A serpent baseline must prevent inherited foot-IK flags from bending
tail/whisker bones, rather than setting invalid foot IDs. The separate full-body
slope flag is independent. Item/effect/shield/hurt attachments and all common
motion track counts likewise need actual source-anatomy bindings before claiming
a functional fighter. No such native configuration has been selected or changed.

Original full source resolution exceeds the one-resource texture budget before
geometry. The source-derived candidates below and the later V4 study above
do not yet establish native carrier/scale, model export, runtime animation,
installed fighter or gameplay acceptance.

The selected normal/shiny atlases are BodyA/B512×256, Eye256×256 and Iris64×64.
They occupy663,552 bytes as RGBA16. Actual normal body textures contain440/367
RGBA5551 colors, and shiny bodies474/365; lossless CI8 is insufficient for the
bodies and full-resolution CI8 still exceeds the resource budget. Existing
generic fighter import supports CI4 with explicit palette reduction. Full-size
CI4 or half-size RGBA16 each needs165,888 texture bytes before palettes and
commands. Together with the88,832-byte original geometry lower bound this
leaves only7,420 bytes for the remaining resource data, so neither is a proven
fit. Original PNG bytes remain the editable reference.

There is also a stricter per-material gate: the existing generic
`scripts/ssb64_model/materials.py` rejects textures above2,048 bytes for CI or
4,096 bytes for RGBA. Thus full-size CI4 and half-size RGBA16 cannot be submitted
as four ordinary unsplit materials even if the resource total fit. A derived
runtime candidate must use reviewed smaller atlases or explicit source-UV tile
partitioning; do not remove the texture-memory guard. CI4 can retain up to4,096
texels per material, such as128×32 or64×64. The importer already preserves
explicit paletted PNG indices across costume palettes, so normal/shiny variants
can share actual source-derived index texels when their measured color error
and fitted views are acceptable. The first measured candidate is recorded below.

The first separate64-square CI4 normal/shiny candidate actually passed its
conversion in1.0 second:8192 image bytes and256 palette bytes, same indices
between costumes and no alpha-coverage disagreement. Original source PNGs,
UVs and the full62/40/5598 source remain intact. All16 original/derived images
rendered in19.6 seconds: both costumes, rest/open-jaw, front/side.

The coordinator personally reviewed every image and withheld visual adoption.
In both side views, cream teardrop markings lose their crisp edges and dark
segment outlines become blurred bands. Face/silhouette remain recognizable,
but a numerical conversion pass does not accept this loss of detail. Negative
review`7cc0fab9ae9c6078b99d23f071add2cb21c4c7c2ef3020359299ef396d8b05c8`
is saved under `textures-v1/source-comparison-v1`. The next study must measure
the actual filter and a higher-fidelity bounded body texture route. Native
cache/geometry studies can proceed independently, without adopting these pixels.

If the full-face reload/ownership study cannot fit, a separately labeled
source-derived runtime reduction is authorized. Start only after the actual
33-joint posed recovery. Keep the original62-bone/40-weight/5,598-face source
untouched; retain a separate soft-skinned reduced copy to measure surface/UV
reduction independently from rigid-owner error. Protect jaw, eyes and long
whiskers as actual source regions, retain the segmented silhouette, and measure
all affected surfaces in body/jaw/whisker poses. Actual cache serialization,
resource size, original-versus-fit front/side and full motion review remain
acceptance gates. Do not adopt the failed627 low-weight owner reassignment.
