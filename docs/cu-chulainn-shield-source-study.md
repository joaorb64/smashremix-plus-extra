# Cú Chulainn shield motion study

This is a source-only proposal for the user's ranked razor-shield sweep. No
gameplay slot, damage, element, reflector, status, input or physics behavior is
assigned. The qualified 42-file package remains unchanged.

The baseline is the actual saved source `d986d54b…`, with 27 Actions and 16
native clips. Installed canonical repeat `dea03248…` reproduces all 42 files;
qualification `2d53e06a…` records the actual 35 offline checks. The complete
Action ledger contains no owned shield-sweep clip. Existing spear, hurley,
sword, mounted and horse/source Actions remain editable references.

The existing `CuChulainnVisualShield` is rigidly owned by `forearm.L`. The
actual source front and side views from the accepted hurley source pass show
its green disc, gold rim and ornament. All shield vertices, faces, ownership,
UVs, colors and materials are preserved. No replacement prop is created.

Two reversible timing/arc defaults are prepared:

| Source study | Length at 60 Hz | Wind / first arc / return arc / recovery |
| --- | --- | --- |
| Compact | 36 ticks | 6 / 12 / 19 / 26 |
| Wider | 44 ticks | 8 / 16 / 24 / 34 |

These labels are motion landmarks, not contact or event windows. Both begin
and end at the owned Idle pose. Only the left upper arm and forearm change.
Root, pelvis, legs, feet, torso and the right-hand spear chain retain Idle
basis channels. Restrained world-axis shoulder rotations and a local forearm
bend avoid solving the previously measured degenerate left-arm Idle pole.
The wider arc is a comparison candidate, not an accepted improvement.

`author_shield_study_v1.py` will append two Actions in a fresh ignored source
copy. It records the actual source shield geometry and arm guide, verifies
keyed/evaluated matrices, saves and reloads the candidate, checks every original
asset and Action, and reexports all 16 protected native clips exactly. Two
unbound animation-format copies support the geometry audit; they do not add
resources, move data, Main/model changes or package bindings.

`audit_shield_study_v1.py` retains the existing numerical guards: TOTAL and
motion errors at most 2 native units, skin/rigid error at most .003, the existing
local codec bounds, absolute and relative soles/plant at most 2, root carry at
most .25 and quarter rotation below .5 radians. It independently pairs all 4,174
default actor/spear/shield faces and keeps the original twelve-clip body-region
exposure envelope. Planned totals are 322 quarter poses, 3,542 regional rows
and four Idle joins. Failure is retained as evidence; source-only status does
not waive these checks.

After an actual author and audit pass, full source and decoded geometry movies
cover all 82 integer samples from both front and side: four render jobs and
328 RAW frames. Two encoding jobs produce eight GIFs and sixteen complete
RAW/actual-decoded boards, with measured presentation durations and no extra
terminal hold. Offline source rendering and the native RGB/depth projection
remain separate from GPU, collision and gameplay acceptance.

The root-only commands and exact helper/input maps are in
`artifacts/cu_chulainn/shield-study-preparation-v1/readiness.json`. Actual source,
audit and visual positives remain unset until those jobs and full reviews run.
The CSS/full-roster chat owns shared outputs and the next build window; this
worker performed only source-code preparation, byte reads and prior-view
inspection. No Blender, export, render, native, install or process job ran.

The root subsequently executed the author: PASS19.9 seconds, source29
`0d9c1ce5`, author receipt `39a5db9b`, original27 Actions/all16 packets exact
after save/reload, current42 unchanged. Root author review is `36eb6a13`.

AuditV1 failed before quarter sampling because the actual existing binding
schema stores `loop` directly, without a `report` object. Named auditV2 changes
only that field access; its normalized AST and every numerical guard match V1.
The original failure is preserved. V2 then failed16.9 seconds at compact tick9.5:
local rotation error .004777758 exceeds the unchanged .00401 limit. Total
source/native1.704779, motion1.239504 and rigid-skin .00010054 were within their
limits at that row. Read-only per-joint diagnosis and source/export refinement
are next. No strict322 or movie acceptance is claimed; source29 remains an
ignored uninstalled candidate, with no gameplay binding.
