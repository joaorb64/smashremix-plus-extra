# Skellington movement / recovery finishing pass

This is a private, uninstalled candidate. The current qualified full29 ROM and
canonical Skellington package remain unchanged while visual/source work proceeds.

The measured horizontal settings are run65/dash70/air-max27, already separate
from Falcon. The private candidate uses60/65/25, about a7–8% reduction, retaining
gravity3, jump multiplier.9 and base jump21.6. Jump height remains a review
question, not a presumed reduction.

The old Up B launched both origins upward85 and consumed jumps even on ground.
The candidate latches origin in owned motion flag2 at FP+0x184 after native
status initialization. Ground origin receives no launch/air conversion or
jump consumption and completes via native Wait/Fall. Natural pre-marker floor
loss retains falling velocity, even if an action ID changes. Air origin retains
the existing launch, jump commitment, SpecialFall and special landing. Cleanup
clears all three owned motion flags. No shared runtime or allocation is added.

All105 physical inputs are copied/protected. Exactly config.yaml and
SkellingtonUSP.asm change. Fresh matched export reproduces all68 ordinary
outputs and the separate hill scene/actor/prop/runtime exactly, with no text
exceptions. Original65 Actions, model, rig, both source scenes, source markers
and hill entrance are preserved. Stage receipt4be2469954bf... is in
`artifacts/skellington/movement-recovery-private-20261209-v1`.

The private isolated build assembles in111.1s, discovers fighter0x4D and captures
ROM `5744b3024bd36a57aa55314288f183b35e7f187dbdb8741a251a7b57386f4ea8`.
Its legacy32 profile is scoped to this one-character diagnostic and is not a
full29 delivery. Shared ROM/output roots are preserved; original_extra output
is isolated in the scratch workspace's own roms directory.

All53 compiled cases pass:33 movement/runtime,5 humanoid/native-selector,
3 smash,6 back-throw and6 entry cases. The named successor retains all27 prior
ordinary cases, replacing only three superseded grounded-Up-B contracts and
adding six focused controls. No skips count. Exact68-resource/64-animation,
dependency-footer/HUD and boot audit passes too. These callback tests declare
their supplied FP and status/terrain/particle services; they do not claim a
real-Man physics trajectory. Native recursive File relocation/allocation is
executed by the separate entry test.

Two capture-only setup errors are preserved: the first run lacked the fresh
donor support directory; a second run lacked the entry reader's literal
Skellington.z64 alias. The actual matching donor and same-ROM hardlink complete
the capture. ROM, symbols, source and test code did not change. Unchanged passed
groups are under controls-r2; the failed entry group and resource audit pass
under controls-r3, whose qualification receipt records the exact group union.

Ground USP source still lifts both legs, so this runtime-only candidate is not
installed. Current packet trajectories and source contacts are being reviewed
before a planted ground-burst and four calmer jump-Action study. Original65 and
entry source authority remain protected; new motion source will be explicit.
Actual gameplay feel and hardware acceptance remain manual.
