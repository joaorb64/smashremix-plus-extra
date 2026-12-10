# Jack / Blitz baseline native pixel review

The near-completion queue begins with Jack Skellington and NFL Blitz. Before
changing their movement, root captured both from the unchanged qualified full29
SRAM96 ROM `fddb18d7dfc2d6bd48c54416056a33dee9e86b315d81b9d10a157da9db2e431b`.
All initially assigned package hashes match that ROM's input receipt.

`scripts/native_fighter_frame_capture.py` adapts the existing read-only native
CSS fixture without modifying the stricter ninja diagnostic. It requires the
matching ROM/symbol/build receipt, exact compiled processed model, and package
hashes from that build. Native Boot recalculates animation sizing. Constructor,
pose updates, native video/light setup, display submission and complete per-part
triangle checks execute. ROM/VPK, particle registration, audio, controller and
scheduler/device boundaries remain explicit; this is not live gameplay.

An isolated existing GLideN64 copy renders four captured native tasks per
fighter: selected/unselected and both render contexts. It changes no source,
pose, material or model commands. Its scheduler boundary resolves segmentF to
the native configured framebuffer. Root inspected all eight readbacks. Heads,
bodies, legs and feet are present in every frame; no new body-visibility repair
is indicated by these views. Jack's thin black limbs remain his source design.
Blitz's default Bears uniform is visible. Other uniforms/moves need their own
normal-play acceptance, and these frames do not close movement feedback.

Evidence: `artifacts/near-completion-queue-20261209-r1/baseline-native`, including
native full-RAM/task metadata, per-part GBI traces, GPU logs and PNG readbacks.
The one bounded existing-lease job exits zero in 202.4 seconds. User emulators,
saves and configuration were not operated or modified. Existing locked tools
are reused; no dependency install or scheduler was added.

The current movement/recovery source passes will be compared with this baseline.
