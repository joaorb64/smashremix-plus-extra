# Bomberman captured-pose source mapping

The private15-degree captured-body lean is not authored or selected yet.
The installed275 package and lower-grab277 inputs remain unchanged. Every
recorded source diagnostic retains all seven input-protection checks.

The first author attempt09ac0c2b stops before Action creation/save: its
uniform-only pose reader rejects joint03. Four-clock read-only witness70a1d947
passes18.4s (dded180b), confirming that actual native body scale is unit at all
four clocks. Blender scale deviations near one are numerical. However, actual
exported full matrices differ by210 to2245 native units, so removing that reader
guard alone would have accepted a broken inverse.

Author0358ff50 evaluates the dependency graph after each parent assignment and
uses the real GameSpace exporter readback. This removes the large stale-parent
error, but the first baseline still fails the unchanged2e-5 whole-matrix cap:
joint02 translation differs4.291534e-5. No Action or scene is saved.

A focused local-basis witness f9b260e5 derives
B=inv(Rb) Rp inv(Cp) A L inv(A) Cb in Float64, verifies actual inheritance and
decomposes into source channels without forcing scale. It completes18.6s
(507a836d), with four maximum exported errors1.90735e-5,3.24249e-5,2.09808e-5,
and1.81198e-5. Maximum channel-decomposition residual is4.74978e-6. Two clocks
still fail the old whole-matrix cap, and the receipt explicitly says so.

The next review will separate linear-transform accuracy from native-unit
translation precision and measure transported selected-body geometry. A revised
private metric needs an explicit geometry budget and a numerical explanation;
no shared guard or old failure will be relabeled as passing. Only then may the
single authored pose proceed to source/paired visual review, packets and build.

Evidence is in artifacts/bomberman/captured-body-pitch-source-study-20261208-v1
and-v2, captured-body-scale-diagnosis-20261208-v1 and
captured-local-basis-diagnosis-20261208-v1. These are source conversion checks,
not native contact, GPU or gameplay acceptance.
