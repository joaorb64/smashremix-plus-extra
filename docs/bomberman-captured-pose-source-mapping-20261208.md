# Bomberman captured-pose source mapping

The installed275 package and lower-grab277 inputs remain unchanged. The private
source mapping now passes a separately reviewed Float32/geometry policy. The
15-degree body lean still fails visual contact review. A new torso90/neck15
fold is suitable for private packed feasibility, with native facing and actual
packed clearance still required before installation.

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

The named private policy keeps linear coefficients at2e-5, allows translation
max(2e-5,8 Float32 ULPs of parent/child world translation), and requires actual
transported286-triangle body/three sprite attachments within0.01 native units.
It is a reviewed numerical policy, not a general mathutils error theorem. The
initial geometry witness omitted TopN scaling; authorsV3/V4 explicitly apply
the observed1.1200000047683716 operator norm once. The original strict negative
receipts are preserved. No shared guard was changed.

V3 passes the mapping checks but stops at sparse-Idle asset comparison without
saving a source. V4 restores every original pose channel/action/slot/frame
before its complete asset comparisons; it does not hide object asset changes.
Actual44.1s passes all16 integer readbacks and three full asset checks, saves
source54 aa58c2fa, and preserves all53 original Actions/assets. The largest
transported candidate geometry error is0.000100831 native units. The saved-source
13-quarter/held-suffix sampler passes29.3s. These quarter samples are finite
readback, not an independent desired-quarter-curve or native packet proof.

Actual72-plate source/paired CPU review rejects the15-degree lean for contact:
helmets still merge. A separate actual mesh-surface study finds zero clearance
and surface crossings, rather than relying on projected bounding boxes.
Neck30 alone and torso90 alone also fail contact. The single composed torso90
plus neck15 study clears normal native samples6/7/17/20 with minimum0.629 units;
the inherited one-frame facing reset at18 still crosses40 helmet triangles.

The composed source54 f04228f8 passes44.3s, all16 integer readbacks and nine
protections. Its13-quarter sampler passes29.0s. The first renderer stops on
the unchanged baseline camera containment guard; the new renderer computes
one union camera per WORLD view for all seven baseline/candidate poses and
renders both sets under identical bounds. Actual33.1s passes93 plates/nine
boards. Root reviewed all nine plus full-size t6/t20/t18, b25c3c67. The strong
forward fold hides the face/torso early but reads as a bent captured victim in
paired normal hold. Proceed to private packed feasibility only. Preserve the
actual0.629-unit clearance; the usual2-unit codec budget is insufficient here.

A character-owned CaptureWait alignment wrapper remains source-only. It must
use real native alignment and pass matched compiled ABI/cache/negative controls;
no fixed-yaw or shared-engine workaround is accepted. These previews retain
the observed bad frame18 and do not demonstrate that proposed runtime fix.

Evidence is in artifacts/bomberman/captured-body-pitch-source-study-20261208-v1
and-v2, captured-body-scale-diagnosis-20261208-v1 and
captured-local-basis-diagnosis-20261208-v1. Positive and held studies are in
captured-body-pitch-source-study-20261208-v4 and
captured-torso90-neck15-source-and-paired-preview-20261208-v2. These are source
conversion and derived CPU mesh checks, not RSP/RDP/GPU or gameplay acceptance.
