# T. rex saved native point-kernel study

This is an investigation of a less expensive full-motion check. It does not
approve derived geometry, a full 866 run, a budget, a package, or gameplay.
The actual source3, both old and new packets, Main8/flags 8, native fixture and
all previous numerical predicates remain unchanged.

The actual new-stream endpoint result is `853bdf68â€¦`, with 15180 genuine point
calls, 770 ordinary updates, 774 exact scalar/AObj/cursor/clock observations and
five full 1388 packed/float-local rows. Its whole-body crossclip and quiet/end
returns are exact. The older nine-row result `ab19b03eâ€¦` contains 26100 genuine
point calls. These subjects remain distinct; no full 866 native rows are inferred.

`gmcollision.c:195â€“205` describes 800ED3C0..800ED490. The captured 208 bytes have
SHA256 `3a3c7ae87f2b39cf01e02e98c0334c8f0a5687a61e84ce4a08a0de8c6a8b1d3f`.
There are nine MUL.S and nine ADD.S instructions. Each coordinate is evaluated as
three separately rounded products, `(x+y)+z`, then `translation+partial`.
All three coordinates are computed before the input vector is overwritten.
There are no calls, globals, trig, inverse binds, lookups or allocation services
inside this arithmetic routine.

The ordinary no-animlocks wrapper 800EDF24..800EE018 (244 bytes, SHA256
`79b236e66efd91645f482d8b30d4078e9cc281ab5facd6818a937869628380ed`) walks from
the requested node to its actual parent. The saved 19 graph states all have
mode 1, auxiliary word 0, no animlocks, flags 8. Only that observed domain is covered.
The replay requires every actual TopN + 33 node and uses each RAW
`native_local_matrix_words` array in its observed parent order. It rejects mode 0,
special auxiliary paths, animlocks, missing nodes, bad words and cycles. It never
derives matrices from basis vectors, recomposes a world matrix, synthesizes TRS,
executes a replacement parser/player/cache, or changes native state.

The saved comparison covers 41280 original calls: 38924 packed/float-local points,
589 origins and 1767 unit-vector calls. The old observer stored unit-result minus
origin as Float64. Each recovered coordinate must be exactly representable as
Float32, have exact rational subtraction, and be uniquely separated from adjacent
Float32 values by more than the stored Float64 subtraction ULP. A zero recovered
coordinate fails rather than guessing its sign. This recovers observed outputs
for comparison only; it supplies no matrix or predicted input.

The vectorized implementation uses explicit `numpy.multiply`/`numpy.add` with
`dtype=float32`. No dot/BLAS/FMA or collapsed affine is used. Comparisons use
uint32 words, including the sign of zero. No saved output in these subjects is
zero, so saved agreement alone cannot establish signed-zero native behavior.

The separate root-only arithmetic probe executes the genuine 52-word function
on 42 declared controls: signed-zero, cancellation, and actual captured local
matrices with declared input vectors. The fixture maps only one 64-byte matrix,
one 12-byte vector and the existing bounded stack; code access is confined to the
verified captured function. It has no traps. Only the actual three temporary and
three vector stores are admitted. Both actual negative and positive zero outputs
are required. These controls are arithmetic evidence, not fighter poses or
full-motion observations. Native-control positivity remains unset until root runs
the probe.

The prospective faster method would still run the real constructor, loader,
ordinary quarter player and cache updates per frame and capture genuine local
matrix words before any derived geometry. No such full 866 method is accepted or
implemented by this study. Root must first review exact saved-call agreement and
the genuine-native controls, then decide the next bounded measurement. Real
native calls and derived point counts must always be reported separately.
