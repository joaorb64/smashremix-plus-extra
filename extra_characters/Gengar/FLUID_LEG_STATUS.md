# Fluid leg motion follow-up

November 26, 2026. This pass follows the Lick surface checkpoint `1b74e3d`.
It addresses the concrete stiff-leg part of the user's movement feedback.
The previous forward-leaning ghost silhouette and floating physics remain.

The prior `kite()` pose held all six hip/knee/ankle angles constant throughout
glides, takeoff, airborne lifts and drift. The new pose overlay adds restrained
alternating knee tuck/release and small ankle/hip arcs at the existing gesture
keys. Knees remain bent throughout: neither foot becomes a running foot plant.
Takeoff and the five lifts gather the feet, then let them relax behind the
body. Braking, turning and hover landing receive small counter-motion.

Hip, knee and ankle samples have distinct trailing delays, with a small
left/right offset. Delay decreases with short gesture segments to avoid a
one-tick catch-up at the three-frame lift landmark. Existing key times,
endpoints, torso/arm motion and action joins stay exact.

Nineteen native animation clips change:

- `DASH`, `WALK_1/2/3`, `RUN`, `RUN_BRAKE`, `WALK_END`.
- `TURN`, `TURN_RUN`, `HOVER_JUMP`, `HOVER_LANDING`.
- `HOVER_FALL`, `FALL_SPECIAL`, `PLAT_DROP`, `FLIGHT_LIFT_1` through `5`.

The shared `LANDING` clip, idle, combat, specials, menu/entry gestures and all
other 142 clips stay byte-identical. The canonical model/source scenes, main
resource, six-jump physics/impulses, native helpers, movesets and corrected
Lick presentation are preserved. Only the six leg-joint streams change inside
each targeted binary. The editable derivative Action library is regenerated
from the same packed bank; original supplied Actions remain preserved.

## Offline checks

The strict pose-bank audit covers all 161 authored clips and 229 bindings.
Four additional decoded-motion checks inspect the nineteen changed clips:
rotation-only legs, finite restrained per-tick change, bent knees throughout,
constant bone lengths, exact loop seams and the original relaxed endpoints.
The largest leg change is 48 packed rotation units (about 5.37 degrees) per
tick, at the short hover landing. Rig ranges remain within the existing ABI.

`artifacts/gengar-fluid-legs-20261126/scope-audit.json` records exact changed/
unchanged clip sets and the independent native track comparison. Every torso,
arm, tongue, root and geometry-free helper stream remains byte-identical.
`before-hashes.json` preserves the starting package hashes.

Saved binary poses are rendered from side and three-quarter views, with the
same native textures and the corrected tongue visibility/surface selection.
These animation previews do not show gameplay physics or establish live feel.
The user runs the emulator manually; movement acceptance remains pending.

Next manual checks: stopped-to-run, direction changes, brake, takeoff, repeated
air lifts, drift and landing. Compare the foot follow-through at normal camera
scale, and confirm that the successful floating/ghost direction is retained.
The November 29 Lick clarification targets the opponent upward; its narrow
angle90 correction is tracked in [LICK_STATUS.md](LICK_STATUS.md). Gengar
self-motion and this leg pass stay unchanged. Elemental-punch choices remain
separate and unassigned.

## Scoped build verification

The refreshed animation inventory and all 149 Gengar tests pass. A fresh scoped
build independently verifies all 165 injected resources, compiled Lick/flight/
presentation callbacks, and final CIC6103 checksum `AD6D81F3 0E6D38CB`.
Current scoped fighter ID: `0x4D`.
Candidate: `artifacts/gengar-fluid-legs-20261126/Gengar-fluid-legs.z64`.
SHA-256: `2a08e2907fba8be6556cbc26bc1cd8956275e4e6a1c9c3d288575efec5c3d18e`.
Matching symbols, staged inputs, full proof and hashes are retained alongside
the candidate. This includes the previous Lick surface correction. The manual
movement checklist above remains pending; no emulator was operated.
