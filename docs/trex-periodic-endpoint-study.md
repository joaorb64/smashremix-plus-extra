# T. rex rotary endpoint representation

The actual selected WORLD100/Size 0.25 source fit passed its 866-pose source,
codec and saved-scene checks. Root reviewed its front and side previews. The
fit receipt is `0517fc02588d8d85ec8bf9a4f912f1ca41e1fcfb4648f0c1cb3fd71e38e5090b`;
the neutral-only root review is
`a719c1e4bb94ab68daddea11badaab97f2a81e47143a72675aadf85f746a1157`.
Both packets remain RAW equal to the failed first fit. This establishes neither
native33 compatibility nor a native rotary return.

The separate read-only search uses the captured primary lookup and the actual
FIVE_GUN program. Right spin starts at Float32 `40490FDB`. Its old returned
angle `C1AFEDDF` selects different sine/cosine words. The nearest matching word
is `C1AFEDE0`, one Float32 step more negative (−0.0000019073486328125 radians).
It produces the same `80000000`/`BF800000` sine/cosine words as the start.
The semantic command parser identifies 17 Right-rx VALUE fields at ticks 80–96.
The proposed candidate changes only those words; all rates, controls, clocks,
relocations, other channels, Idle and source Actions stay exact. Six left turns
and four right turns remain required. No tangent adjustment is included.

`scripts/trex/periodic_endpoint_v1.py` prepares a separate packet candidate and
measures every original source quarter: 866 rows, scalar 0.0001, original local
source-basis 0.00002, and world error 2. It also checks the full finite quiet hold
and existing independent reader. Scoped endpoint representation and the complete
world result are recorded separately. The full job remains fail-closed if any
world bound fails; its new packets are study artifacts, not installed assets.

An independent read-only primary-LUT/Float32 FK prediction already gives
2.9333888759561177 world error at unchanged FIVE_GUN frame 0. This is a preserved
negative prediction, not actual native CPU evidence. Endpoint correction cannot
repair an unchanged starting pose. Both old and candidate LUT body errors are
reported separately, including the candidate perturbation. The next body gate
is a real native33 neutral matrix/direct-point smoke, before a full native866
run or any inverse-bind/regrid candidate. The original 139-pose negative, original
source43/35 weights/three Actions, old packets and all frozen fit records remain.

The root-owned command is stored in
`artifacts/trex/periodic-endpoint-ready-v1/readiness.json`. No native33, constructor,
cache, physical fighter, install or GPU result is inferred from this study.
