# T. rex constant grid across selected poses

The completed V2 neutral-grid study remains negative: all 866 primary-forward
quarters were measured, with maximum world error 2.4776500268 at Idle30,
vertex988. Its actual exit1, original candidate and root review are preserved.
The older native33 four-case run also remains negative at 2.933433, despite
bit-exact primary matrix/point arithmetic. Neither is native acceptance.

The bounded witness in `balanced-grid-six-quarter-witness-v2` evaluates only
Idle0/29.75/30/30.25/60 and FiveGun5. Vertex988 is an unmerged, one-hot Bone_30
tail vertex. At Idle30 its original35 rigid error is .00004918 world units,
selected continuous error .054456, decoded continuous/int16 error .094545,
and primary neutral-grid error 2.477650. Its ideal local Z moves 9.846517
model units across those witnesses. A single position `[1223,577,-5]`, compared
with the old `[1223,577,0]`, reduces its six-quarter maximum to 1.238658.
This diagnoses lookup-basis drift at the worst vertex, without attributing
that error to a rig merge or proving that the whole pose family fits.

The six-quarter receipt is `c6724a96…`; the earlier witness remains intact.
A separate bounded check reproduced all 16,656 old/neutral-grid point results
bit for bit with the new batching arithmetic (`e5a59161…`). These are data
calculations against saved native evidence, not new native executions.

New `balance_native_static_grid_v1.py` prepares one constant signed16 grid.
Its coordinator-only fit phase decodes the unchanged two packets, requiring
every quarter to equal the saved decoder archive. It derives inverse targets
from each pose's primary lookup basis and the actual full blended source
cloud. Mean, bounding-box midpoint, farthest-pair midpoint and a bounded
32-step farthest-point center provide finite search guides. Each rounded
guide contributes its 27 integer neighbours; the original and neutral grids
are also scored, for 110 candidates per vertex. This is a finite search,
with no optimality or impossibility claim.

Candidate scoring uses the same explicit per-ancestor Float32 multiply/add
order. The implementation first checks that batching preserves the old
arithmetic words at all six witness quarters and all 31 owners. It scores
each candidate against all 866 true source clouds, applies the original
floor limit of -.02 world units and planted-support limit of 2e-5 source
units, and selects one candidate per vertex. A previously physically valid
grid cannot regress in the measured minimax objective. If this finite set
has no feasible entry, it retains that vertex and its failure explicitly.
The final candidate must then pass a separate full866 forward scan using the
unchanged nonbatched `G.cloud` implementation, world bound2 and the same
floor/support checks. No per-pose grid is emitted.

The only prepared output is a numerical NPZ plus a receipt. Inverse targets
are labelled diagnostics, never an animated mesh. All 1,388 source vertices, 2,526
triangles, five guns, source43 rig, 35 weights, three Actions, original
source UVs/pixels, selected31 owners/33 frames, profile, WORLD100/Size.25,
and original two BINs remain preserved. Only the new numerical runtime-grid
candidate may differ from the old grid. The original139 failure remains a
separate negative benchmark. No scene/model/Main is written and no scale,
rig, physics, tangent or animation is retuned.

A passing primary prediction would still require an actual matched native33
model/player/point pass in both details, cache32/MIN9/File-cap and material
proof, source/packed visual review and the independent native loop/rotary
endpoint contracts. Actual leg/slope, item, hidden controls, callbacks,
projectiles, hurtboxes, heap/build, GPU and gameplay remain unqualified.
All future full-grid/native/model positives are unset in the new readiness.
The root owns the fit job through the existing sole heavy-resource helper.
