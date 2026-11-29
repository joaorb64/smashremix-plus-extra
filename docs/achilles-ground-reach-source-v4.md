# Achilles V4 supported body drive

Prepared only, source55 ground branch. No V4 author/audit/render job has run.
Current86/source44/native43, held air studies and all ground V1/V2/V3 files
remain unchanged. V3 source53 and both old drive takes remain explicit references.

Actual read-only witness `089b66c9` reproduced the failed saved dash7.75 support
measurement. The right sole rises2.440971 world units; the source foot origin
rises2.446754, with only about-0.005783 from its orientation lever. The direct
recipe is worse at the same fractional time, so key interpolation is not the
sole cause. At integer8 the saved and direct poses both raise the right sole
3.127511. Their foot-head target error0.0089800 source metres equals the
unchanged own-leg .9998 reach-cap excess. V2 integer8 had0.844143 world sole
rise and0.0024256m head-target error. This is predominantly an unreachable
planted-foot target after pelvis pitch, not a quantizer-only failure or a large
foot-orientation change. Positive floor delta2.073503 at7.75 is allowed; the
only original gate breached there is stance-height>2.

V4 keeps V3 pelvis pitch, spine/neck and arm drive and the exact V2 independent
foot target trajectories. It adds a declared visual pelvis1/engine5 lowering,
computed from actual own thigh heads, target points and unchanged leg lengths.
For each foot with reachable horizontal distance, the minimum required lowering
is `max(0, head_z-target_z-sqrt(cap^2-horizontal_distance^2))`, where
`cap=.9998*own_leg_length` is the existing solver cap. The larger requirement
supports both feet. A small reserve is the lesser of that requirement and
`.001*own_leg_length*drive_envelope`; the correction must remain at most
`.014*own_leg_length` or authoring fails. No generic motion optimizer or longer
leg is introduced. An impossible horizontal/vertical case remains a blocker.

Actual witness geometry needs about0.01009m lowering including that reserve
at dash8. This is an analytic proposal, not a measured V4 source success. The
author records every actual integer correction, required component, reserve,
head-target error and maxima. The pelvis rotation/scale and all unrelated
source local bases must remain exact relative to the V3 recipe. Both own legs
are re-solved with the existing fixed-length solver and original ankle rules.
Root0/engine4, TopN/TransN, FP movement, slots, attributes, profile, art and physics
stay unchanged. This is an explicitly new body-pose translation choice.

The fresh scene appends two distinct DRIVE_REACH_V4 Actions to actual V3,
producing55 while preserving all53 prior Actions exactly. All52 unique prior
packet exports are source-reproduced before append, before save and after
reload. V2/V3 complete50 reference copies are stored separately from the active
50 set. The active set remains old43, five unchanged ground clips and two new
takes. The five must remain RAW-identical; both new packets must reexport
deterministically after saved-scene readback. No original file is overwritten.

The full strict1319-quarter/14-join audit retains its numerical computation and
all predicates: whole6695 source vertices, total/motion/hurt/stance<=2,
rigid<=0.003, floor>=-2 and source endpoint matrix<=0.00002, immutable-root and
pelvis-scale checks. The V3 negative is not reused as passing rows. An actual
fresh full pass is required before full source/packed front/side previews,
28 GIFs/1340 RAW images/96 boards and actual decoded-timeline review. Existing
camera, native-unlit renderer and timing algorithms remain unchanged.

Root-only source author, strict and preview templates are frozen in
`artifacts/achilles/ground-reach-preparation-v4/readiness.json`. All V4 actual
source/audit/movie/visual/native/install/public positive pins remain unset.
