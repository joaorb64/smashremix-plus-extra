# Bomberman native Jet physics and state cleanup

Four fresh Man0 scenarios pass on the unchanged installed audio ROM751fe453,
fighter0x4D. Each runs70 actual native scheduler updates after its Jet entry.

| Scenario | Time | Result |
| --- | --- | --- |
| Ground Jet completion | 63.67s | Native launch, thrust, coast and SpecialFall |
| Jump-air Jet completion | 86.90s | Genuine airborne entry through native KneeBend/Jump |
| Ground Jet, airborne state replacement | 64.03s | Native Wait/Fall dispatcher restores normal body and callbacks |
| Jump-air Jet, airborne state replacement | 66.04s | Same cleanup from the actual airborne constructor path |

The initializer consumes jumps using the actual attribute maximum. Native source
flag1 at logical8 enters PHASE1. Its real physics callback returns neutral-input
vx0/vy32 before subsequent map processing. At source clock35, PHASE2 executes the
actual native air-physics path. That call is attributed through the pending
Jet-physics frame and its genuine caller PC/SP return, including tail calls.

For normal completion, the source END resets the animation clock at52; the
already-started custom update commits one native SpecialFall call. Its recorded
ABI is drift bits3F400000, a2=0, a3=1, stack arguments1/41900000/0. After that
constructor returns, no new Jet callback entry occurs, including later entries
in the same scheduler iteration. The normal body variant0 is restored.

The interruption cases invoke native800DEE54 once after the observed active
Jet clock10 opportunity. Real Wait/Fall state replacement restores body0,
clears the custom phase and replaces Jet callbacks. Legitimate inherited
velocity/jump state is preserved; no host writes repair fighter fields. This
proves an explicit state-replacement API, not a real damage interruption.

Position and velocity remain finite throughout. Native File guards remain intact.
Source clock, callback sequence and scheduler iteration are recorded separately.
The first pilot completed its native run but rejected lowercase hexadecimal
`c` against an uppercase string literal for source35. Its raw correct phase
stores are retained; numeric-word validation fixes that fixture-only error.
The final runs also close return observations before new entry observations and
mark exit after actual state-constructor return.

Evidence and frozen helper sources are under
`artifacts/bomberman/native-Jet-physics-20261207-v2` and its matching job folder.
No model, animation, runtime or ROM source correction was indicated or made.

This gate covers neutral-input native constructor/callback execution. Complete
landing and lag, directional recovery feel, actual damage interruption, physical
controller selection and GPU appearance remain separate acceptance. The native
visual-selector evidence is retained independently. Capture/hold/throws and
stock ownership remain the next integration boundaries; the queue continues.
