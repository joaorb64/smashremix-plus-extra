# NFL Blitz movement and transition pass

The resumed request is movement, transition and timing polish. The successful
NFL Blitz spear-tackle acting is protected. The source player mesh, native
26-joint rig, four uniforms, unrelated Actions, gameplay attributes and runtime
defaults remain the baseline. All work below is private; canonical Blitz has
not been installed or changed by this pass.

The read-only packed audit is
`artifacts/blitz/movement-polish-packed-audit-20261209-v1/packed-boundaries.json`
(SHA256 `86fe55033a8de4a2acc9f159e16f19fc61025c5a81e445b06d8709049cfbae11`).
It checks current strict26 linear packets, without opening Blender or running
an actor. Candidate endpoint comparisons found these model-space joint-origin
deltas:

| Candidate boundary | Maximum displacement, native model units |
| --- | ---: |
| Run0 to RunBrake0 | 257.12 |
| RunBrake end to Idle0 | 67.45 |
| Jump end to Fall0 | 188.41 |
| LandingSpecial end to Idle0 | 184.89 |
| Ground tackle end to Idle0 | 465.62 |
| Air tackle end to Fall0 | 728.17 |

These are authored endpoint diagnostics. They do not prove the engine enters
at those exact clocks, that an endpoint is published, a visible contact gap,
or actor travel/foot-slip. Run can enter a transition at multiple phases.

The first eight-Action private source/export run failed after 54.9 seconds.
The saved private scene retained all original 86 Actions and added eight.
Source tackle frames9–25, including 65 quarter observations, remained exactly
equal. Fresh baseline export matched the installed package. The candidate's
model/Main, uniforms, generated move data and 65 unrelated packets matched.
The strict active native-value check then refused the candidate: ground
`foot.L.rx` changed by3217 code units (approximately2π); air also selected the
other XYZ chart for `upper_arm.R`. Changing the entry changed the writer's
continuous-Euler history, although the protected source poses were identical.

The original failed helpers, scene and logs remain in
`artifacts/blitz/movement-polish-study-20261209-v1`. Its four final protections
passed: original package, helper bytes, locked original ROM and both InputDelay
files were unchanged. A saved trial scene is not a qualified matched set.

The bounded follow-up chart diagnosis is
`artifacts/blitz/movement-polish-tackle-chart-diagnosis-20261209-v1/chart-diagnosis.json`
(SHA256 `94567c556c9211c9ba1a212d9f060c581c2e2eb52869043a7d44d3653411804e`).
Backward prefix and forward suffix chart selection would retain a2π foot chart
difference at both ordinary entry/return poses, plus an alternate air-arm
chart. Physical orientation equality is insufficient for a potentially blended
native transition. No tolerance, parser, global writer or late-step rebase was
introduced to pass this negative.

The approved V2 checkpoint prepares six appended Actions: Dash, RunBrake,
Fall, FallSpecial, Landing and LandingSpecial. It retains all original86,
for a proposed92 saved Actions. Both tackle bindings and packets remain
raw-original. Run cadence, Walk, the four jump streams, durations, all gameplay
markers and runtime physics remain unchanged. The Fall proposal sustains the
existing Jump-end pose; it is explicitly provisional until source/decoded
movies and boot support observations have been critically reviewed.

The private job is `scripts/blitz/prepare_movement_polish_v2.py`, run by the
coordinator through the existing shared resource lease. It performs complete
baseline and candidate exports rather than copying previous model or animation
outputs. It requires only six packet changes and exact model/Main, all four
uniform outputs, generated move data and 67 unaffected packets. It saves source
and decoded quarter matrices, fixed-root observations and actual source/packed
boot-vertex heights for front/side review. TopN, actor physics, native floor and
hurtbox contacts are not simulated by those observations.

The next tackle pass needs the real native GObj body clocks, entry/return
states and transition behavior before choosing another source path. The current
compiled callback reads GObj+0x78, launches at9, brakes at26 and requests the
native return helper at clock46 or nonpositive animation time. Existing callback
tests use a declared Wait/Fall service boundary; these tests do not establish
the final published pose or native blending. Existing velocity, damage, hit
window and callback code are retained.

Before adoption, review complete source/decoded front and side playback and
boot support, then a scoped matched build and native movement/tackle checks.
Manual gameplay must still assess start/stop cadence, arbitrary-phase braking,
turn/run behavior, jump/air-jump/landing transitions, and ground/air spear entry
and recovery in both facings, including landing and ledge departure. CPU media
and offline checks do not establish live feel or emulator/GPU acceptance.

## Executed V2 and next acting pass

The six-slot V2 source/export job passes in 77.6 seconds, with 92 saved Actions,
all original 86 records protected, 83 fresh outputs and 67 unchanged packets.
Both tackle packets stay raw-identical. Outer receipt SHA is
`ee3d5636d7f64909e60592641c30737e1e3737e3f4e7ad3cdc0f06deec15a1e3`.
The private scoped build also succeeds: ID0x4D, ROM
`a247adc02a6afd2db2a30bfed3944195dbc2179213d031b963f45a4db31b1197`.
It is not delivered or installed.

All 12 full source/decoded front/side movies and boards complete in 495.3 seconds;
focused worst-quarter media completes in 75.2 seconds. Root reviewed every full
integer board. Dash and brake can proceed to native checking, but the held Fall
is rejected as final polish: its frozen asymmetric jump-end kick reads stiff.
Landing inherits that awkward initial pose. The same worker is preparing a
restrained fall-ready settle and matching landing entry while preserving the
useful V2 dash/brake and every other packet. No export success is substituted
for this visual verdict.

Quarter transport differences remain measured, not silently accepted under a
new tolerance: the current V2 maxima are approximately 9.95 native units for
Dash and 17.34 for Landing, with 17.52 including packed vertices. Focused quarter
boards and the actual native SetStatus/initial-animation step observation are
separate gates. Normal-play movement and tackle timing remain manual acceptance.
