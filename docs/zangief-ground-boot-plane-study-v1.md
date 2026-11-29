# Zangief whole-boot knee-plane feasibility study

The actual13-pose floor witness reproduces all old floors and TOTAL values.
At Run5 the selected source shin.R boot point is already at −6.287219 world
units, before packed-grid and codec differences produce −6.386686. Foot-owner
soles are positive. The measured problem therefore needs a source pose change;
a foot-only floor check or a codec-only adjustment cannot close it.

This limited read-only study uses the actual source30 scene at Brake15, Dash11,
Run5, WalkFast15 and WalkMiddle24. Each saved pose must reproduce the actual
witness floor. The unchanged original recipe is also reconstructed and compared
with the saved integer pose under the original 2e−5 source-basis guard.

The exact original right foot target and whole-foot orientation remain fixed.
Only the existing knee-circle degree of freedom is tested: rotate the measured
transported knee pole by 0, ±.025, ±.05, ±.10, ±.20 and ±.30 radians, then call
the unchanged `crouch_pose.solve_leg` with that explicit goal pole. The maximum
trial is 17.2 degrees. These are bounded experiments, not selected authored
angles, a per-frame repair, or evidence of an optimal solution. A rejected
original solver guard is recorded; no reach, flex, link or orientation bound
is relaxed. The zero-angle control must reproduce the original construction.

Every successful trial measures all12279 source corner points, the complete
geometry-defined boot regions and minima for every owner. All local bone bases
outside right thigh/shin/foot must remain bit-exact. Whole-foot matrices retain
the original 2e−5 guard. Root0/game4, pelvis1/game5, the other leg, hand/arm/body
acting, foot target, stride, timing, TransN and gameplay physics are unchanged.
All30 Actions, old23 exports, seven ground packets, assets and current43 files
are verified unchanged. The output includes lossless source clouds.

The source-only diagnostic does not save, key, export, render or execute native
code. It records whether any tested plane clears source floor zero without
choosing an angle. Root review of the limited result comes before a geometry-
derived per-frame rule or a fresh source branch. Five appended replacement
takes (source35, active30) remain tentative; slow walk/turn and all old30 Actions
would be preserved. Any later candidate still needs all1347 quarters, original
TOTAL/motion2, rigid.003, whole-body/whole-foot floor−2, phase support,14817
hurt rows,14 joins and complete source/packed visual review. All such positives
remain unset. Old source30 and its complete193-row floor failure stay intact.

Root command and immutable closure are stored in
`artifacts/zangief/ground-boot-plane-study-v1/readiness.json` and
`root-study-argv.json`. Run the single existing heavy-resource wrapper only.
