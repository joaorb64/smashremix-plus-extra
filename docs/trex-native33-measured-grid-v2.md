# T-Rex measured static grid V2

The actual native33 V3 run completed all four neutral cases and 5,552 selected
vertex queries. It failed the unchanged world bound: maximum source error
2.933433 native units exceeds 2. Its primary matrix and point parity are zero.
Receipt `4749546f…` and root review `c9746e19…` remain negative native evidence.

The first grid study then stopped before writing a candidate or sampling the
866 quarters. Its compound assertion required both exact point reproduction
and identical local matrices across all four cases. Read-only diagnosis
separates those conditions:

| Case | Same topology | Own matrices reproduce old points bit for bit | Matrices equal first Idle |
| --- | --- | --- | --- |
| High Idle | yes | yes | yes |
| High Five Gun | yes | yes | no |
| Low Idle | yes | yes | yes |
| Low Five Gun | yes | yes | no |

All 1,388 vertex/owner/old-grid identities agree in each case. The recorded
native points are exactly representable Float32, and the vector operation
order reproduces their Float32 words exactly, including signed zero. Five Gun
has real cached-matrix differences at games 7, 8, 10, 11, 12, 15, 16 and 17;
the largest component difference from Idle is .0001220703125. The original
assertion failed on cross-clip matrix identity, not vector arithmetic.

New `regrid_actual_native33_v2.py` validates the complete reciprocal native
graph, matching parent/child/previous/next topology between cases. Each case
must use its own actual cached matrices to reproduce every old point bit for
bit. Cross-clip matrix equality is retained as a diagnostic rather than an
acceptance condition. The first failed grid attempt and its frozen 48-helper
history remain unchanged.

The candidate construction stays fixed: invert only the first actual high
Idle0 basis, choose one signed16 grid, and reuse it for every clip, pose and
detail. There is no per-case regridding. The original inversion, neighbouring
integer search and full866 primary lookup prediction loops remain exact.
Source scenes, all weights and owners, source pixels, packets, Size, merges,
the native cap and the world bound of 2 remain unchanged.

The single proposed grid is also evaluated against each of the four recorded
bases. Those results are arithmetic diagnostics, with actual candidate-native
positives unset. Even a passing full866 prediction does not establish that a
new model has run through the native constructor/player/point path, or that
GBI, cache, material and visual checks have passed.

Bounded four-case diagnosis and exact old/new maps are frozen under
`artifacts/trex/measured-native-grid-preparation-v2` and
`artifacts/trex/measured-native-grid-ready-v2/readiness.json`. The root owns the
single heavy lane and the fresh V2 grid job. This worker ran only read-only
old-point arithmetic and source/AST checks; it did not invert a candidate,
evaluate866, run native code, emit a model or save a source scene.
