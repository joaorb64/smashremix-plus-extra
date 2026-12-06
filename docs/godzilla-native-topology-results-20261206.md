# Godzilla native topology and outer boundary

Two actual constructor/loader cases reproduce the old visibility guard's
NULL read at FP+0x90C, the absent game9 node. Both details legitimately omit
empty leaf helpers9/31; their pre/post display-list pointers are NULL and they
own no triangles. The old wrapper falls back before preload/alias selection.
It preserves actor and callback bytes. This is a native branch witness, not a
draw or deformation pass.

The named flags8 adapter validates the exact actual graph, ownership,
parent/child/sibling reciprocity and empty-leaf pairs. It accepts both details
and rejects nine recorded corruptions. Two actual native cases reach its
pre-mutation boundary with every real body-node slot populated and unchanged
actor/parts/attribute bytes. Preload and alias mutation remain unexecuted.

Each case also makes an independent, untrapped call to the actual outer display
routine800F293C. Both reach PC800F297C and refuse the unmapped scene-owned fog
store at801312F0. The partial actor fixture does not initialize a complete
scene/camera/video/lighting context. It supplies no plausible replacement
globals, color, visibility, matrices or RSP result. This refusal is the measured
fixture boundary, not an in-game crash claim or successful rendered frame.

Actual reports under
`artifacts/godzilla/functional-flags8-topology-outer-preparation-v2`:

- `native-old-guard-v2/guard-witness.json`: SHA632f4add083c6c4d49bb456ba8710c8591692545f7fdc12995f27529708617c6.
- `native-topology-outer-v2/topology-outer.json`: SHA58d6bb51ea141b98e9335873c8a7967fb96cf1e18f5ffc76704762168e8852bc.
- `root-native-review-v1.json`: SHA1cfcf79d0153d6b77d8921ec00597c86cc0c5e1c16bfc273f9528ffd590a41ff.

The earlier BASS scope-syntax failure and V1 outputs remain intact. The V2
commands complete7.6s and7.2s through the existing sole resource lease. The
separate native world-geometry negative `d588884d` remains unresolved. Source4,
flags8/order30, model/packets, Size/File integration and gameplay acceptance
are not changed or cleared by this diagnostic.
