# Gengar movement finishing pass

The current pass reviews stopped-to-run, braking, direction changes, hover
jump/lifts and landing. The selected Stadium2 body and six textures, ghost
silhouette, Lick, original source scenes, native32 rig and physics are protected.
Punch/elemental choices are outside this pass. Canonical Gengar remains unchanged.

## Current source and limits

The package has511 physical files, including existing local Blender backups.
Its current pose book has161 clips and229 bindings. The editable library is
`Gengar_Stadium2_Assets/gengar_ghost_polish.blend`
(`6f78bf9047001251570772eb5a2196a62e9eaec3f3df05849b3d365ef796c95c`).
The supplied original animation scene and mesh research remain separate.

The library was sampled from the packed bank at sparse integer landmarks and
keyed with linear quaternion/location/scale interpolation. Actual saved Action
evaluation between those keys must be distinguished from both the source pose
vocabulary and decoded packed animation. No current actual-Action comparison
or new native transition timing has passed yet.

The existing Run-side and Lift1 three-quarter summary boards retain the
recognizable original ghost. Run-side samples largely hide the small hands and
feet inside the body, a readability concern requiring motion review. Those old
views do not cover front/side stop/run, braking, turning, jump/landing joins or
the actual saved-source-versus-packed interpolation.

Current bindings reuse `LANDING` for JumpSquat and several attack landings;
movement landing uses `HOVER_LANDING`. A future correction must not alter the
shared combat landing unintentionally. `TURN_RUN` has an actual TransN-prefix
flag, and the aerial lifts use native smooth-yaw/real jump-count behavior.
Common-model endpoint gaps alone cannot prove a native direction-change,
takeoff, floor or timing defect.

## Preserved observer negatives

Root executed the first three read-only host observers under the shared lease.
All failed before transition measurements, with all package/helper protections
true. They establish fixture/API corrections, not source defects:

- V1: `Actual32-joint native rig required`; receipt
  `b93e77e88d08a9e217bcccf1df819c13c91958d491c30e69dec554ed1ef98ab1`.
- V2: `'tuple' object has no attribute 'tris'`; receipt
  `36aa6b6d44f913884470deec5271de02058584621cbd045ef4a69531d75c88f7`.
- V3: `Actual fixed model triangle domain differs`; receipt
  `17b65970c6ab31eea53adba6d606b5ade17c08a101313b984fdccf4d53e9ff5c`.

The static model has33 descriptors: the fixed32 authored bones and the named
heavy-item descriptor32/engine36, explicitly **outside** the fixed32 array.
Its RAW descriptor and following true sentinel are identical in both detail
heads. Actual focused motion order excludes auxiliary36; TurnRun adds only its
declared structural prefix. All33 descriptors remain in static model decoding.

`model_files.decode_model` returns `(Geometry, vertex_cache)`, not Geometry
alone. Each Tri retains its drawing joint and three five-field VTX-load corners;
corner ownership can differ from the drawing joint. V3 unpacks and validates
that exact API, preserves all1424 triangles before the existing tongue15-only
movement filter, and converts an identical NumPy argmax report index to Python
int for JSON. No geometry or error threshold changes.

V3 reached its full-model count guard, but that count included the deliberately
hidden tongue. Static wrapper metadata confirms the original DF terminator at
155168 in both detail heads and the documented full tongue stream at+8. The
contract's1424 includes54 raw joint15 faces:16 cavity and38 tongue. Both are
hidden during movement, so the default route's expected count is1370.

New V4 decodes and asserts both precise domains, then requires full-minus54 to
equal default ordered triangles/corner owners/materials/tile/link records. It
does not drop arbitrary geometry or relax a count. Readiness and API/caller
traces are under `artifacts/gengar-finishing-movement-preparation-20261210-v1`.
Helper `scripts/gengar/audit_movement_transitions_v4.py` is
`1144467295d5b39feb77d9b1834179484ae85428871d0391407f521de6322dc7`.
Root's actual V4 passed: receipt
`001237f5034fd79d33ad5f68ce76d8bc07fb17ed386209571c309fb962cd6cf6`.
It measured2.56s inside the observer, with all three protections true. Independent
review rehashed all511 package files and the consumed helpers. Exact default1370
and full1424 histograms, ordered subtraction and all fixed32 corner owners pass.

The caller-relevant shared LANDING5→Jump0 gap is66.56 model units at the right
foot. Run phase16→Brake/TurnRun0 reaches42.31, Fall18→HoverLanding0 reaches52.17,
and Fall18→Lift2 reaches76.84. These are common-model phase diagnostics, not
native world/floor errors or proof every phase is eligible. V4 did not store the
specific Dash16→Run0 measurement; its exact Dash30 tail join cannot substitute
for that normal transition. Standing Turn12→Idle0 is exact in the local model,
while native TurnRun's clock12 facing/TransN publication is a separate event.

Critical review criteria and minimum follow-up frames are saved in
`independent-V4-critical-review.json`
(`d441d2ba3d052866b5d01ce14a847bd401ded7b825d74288f78790059e0c9c9a`).
The first20 saved-source/decoded smoke plates have now executed and were all
independently viewed. They pass input/package guards and silhouette
correspondence, but all are pale-white: the face/color texture lookup is not
established. No acting or source refinement is accepted from the numerical
audit or this incomplete presentation context.

## Caller and visibility interpretation

A bounded source-backed caller contract pins30 current package/helper/primary
files. Raw source Main and the ordinary processor establish Dash→Run threshold16
and JumpSquat length5; config changes other gameplay fields, so raw Main's jumps,
gravity and aerial speed are explicitly not presented as processed/native data.

The seven declared caller families cover stop→Dash/Run, phase-dependent Run
exits, standing/run turns, shared-LANDING JumpSquat→Jump, aerial lifts/Fall and
hover landing. They request new motion clock0 rather than retaining the previous
clip clock. Dash and standing Turn have an additional immediate native player
call; exact return/first-post-GC clocks still require matched observation.
The source-end Dash30 join is a tail diagnostic, not the ordinary threshold16
handoff. JumpSquat exits by its separate timer, not shared LANDING's end.

Owned TurnRun motion flags become ready at authored async12; native update then
flips LR and ground velocity. Its TransN carrier is excluded from common32 FK.
The standing Turn flag deadline remains inherited and must be read from matching
compiled data. Lift entry starts0, uses real jump charges/velocities and a native
12-step TopN yaw update; local source yaw is not that actual model turn.

All movement hides the entire joint15. FAIR and Lick are the separate visible
exceptions; Lick uses actual clock6≤t<26 while hits are12..19. The presentation
resource omits only the16 cavity draws when the tongue is shown. The original
cleanup and actor-owned render link publication remain unchanged.

The exact report is `caller-clock-visibility-contract-v1.json`
(`889490b480e37b648ded1892392a359ea28d404826bede6e0378501c5b8fc189`).
It is static caller evidence, not a new native timing or visual acceptance.

## Actual smoke review and disabled native metadata role

All five sampled poses preserve complete front silhouettes. At exactside,
Dash/TurnRun/Lift largely bury the small hands and feet against the body.
Idle0, Dash12, TurnRun12 and Landing2 saved/decoded images closely correspond;
Lift1clock1 has a modest visible interpolation difference. Its measured9.87994
bone-matrix difference is not a whole-surface error or a movement verdict.
Five poses do not qualify animation timing or follow-through.

The first invocations omitted `--texture-dir`. The old renderer permits a missing
image lookup and connects unlit emission only when it finds an image. This is a
code-supported explanation for the white renders; the run did not record an
image census. The separate review
`actual20-smoke-independent-review-v1.json` (`32a9d66d...`) holds color/face and
motion acceptance. A fresh four-command readiness adds only the explicit six
selected PNGs under `Gengar_Stadium2_Assets`, preserving helper/camera/pose math.
Those are selected source textures, not current native-palette/GPU evidence.
`assets/runtime_textures` contains CI/RGBA16 data, not PNGs.

The new `scripts/gengar/captured_native_context_v1.py` remains disabled with
`AUTHORITY_SHA=None`. Its explicit full29/Gengar role retains the actual parent
build receipt and distinguishes511 physical source inputs from505 tracked build
inputs. It prepares processed Main/model and all162 motion File readback
(161 authored clips plus retained ARTICULATION_TEST), typed32+aux setup and
actual BootDMA3C/symbol lookup. Its constructor adapter changes metadata only;
all75 original native engine `q.*` calls are AST-identical. No observer is
supplied or executed, and it confers no native clock/pose acceptance.

Root's corrected texture-explicit20 smoke now passes (cohort `e9fed433...`).
All20 color plates were independently viewed: purple, eyes and grin are readable,
both hands/feet and all body parts are complete frontally, and no red tongue or
cavity appears. Exactside remains a broad kite silhouette with largely obscured
hands/feet. The broad lateral arm pose needs actual cadence review. This accepts
only progression to the minimal160-frame source/decoded review, not final motion,
native palette, GPU or gameplay. The first white result stays preserved.

Captured-role V1's proposed authority format was incompatible with Root's actual
R3 record; it was never executed. V2 maps only that metadata boundary and pins
the earned `f5e8ec97...` authority for **readback only**. Its actual receipt
`1c60c1c46eaca782f1e90bb0181706b268ab01922df3d36a734f1441f1c3b025`
passes in6.2s: fighter `0x57`,8351 Files,162 current motion Files and234 main/menu
descriptors. Compiled Main/model match processed inputs, separately from raw
source hashes; processed squat5/dash16, six jumps, gravity1.9 and aerialX0.4 are
verified. All captured inputs remain exact. No native constructor or observer
executed, and the CLI refuses constructor mode. The disabled V2 snapshot is
preserved as `captured_native_context_v2-disabled-29b7.py` under ignored evidence.

## Next bounded review

The prepared paired preview uses the actual saved Actions and the independent
packed decoder on the original mesh/materials, with the same fixed Idle camera
in source and decoded modes. A small20-plate front/side smoke precedes fuller
motion review. It does not save the scene, generate an Action library, or claim
native TopN/facing/floor or GPU behavior. Decoder conversion keeps its existing
0.003 matrix guard; source/decoded differences are observations.

No source recipe is selected before the audit and paired views. Any subsequent
private authoring must preserve the complete observed source Action census and
all unrelated packets as a matched set. The current generator's `--output-dir`
redirects binaries only: its pose book, coverage ledger and Action metadata still
write canonical paths. It must not be used as an assumed isolated trial entry
point. The existing Gengar build wrapper compiles an existing package; it is not
a source regeneration proof.

Root owns all heavy launches, compiled/native follow-up and adoption. Passing
observer/export/build evidence remains separate from visual and manual gameplay
acceptance.

## Unit-scale jump startup study

The current native KneeBend update at clock5 enters Jump at0; its next ordinary
player reaches1. The measured source reset at this join motivated a private
startup correction. Direct API/update observation is separate from post-GC
draw timing. Current Dash and Knee witnesses pass6f3b3145 and2ee2eaf8.

Private V1 copied the LANDING5 squash into Jump. Its images improved the join,
but its changing body scale conflicts with the original rigid limb-length
checks. That study and its integer/fractional media are preserved and rejected
for public adoption; no test threshold was changed.

V2 keeps unit scale, carries the measured local tuck translation/rotation and
rejoins the original Jump at4. Source study8a511323 passes all four unchanged
fluid-leg tests. All original184 saved Actions remain, plus one new take:
185 total,162 named authored Actions,161 active clips and229 bindings. Only
Jump startup, its saved Action and matching source metadata change in the
private512-file role. All other packets, model, rig and physics remain exact.
The canonical511-file package remains unchanged.

Fresh integer preview3a1f000d passes112.8s: all160 source/decoded front/side
plates, with source/private/helper protection checks. Root viewed all four
complete40-pose boards and both full11-pose startup boards. The upright reset
is removed; a small unsquash residual remains at entry because unit scale is
preserved. This accepts progression through fractional/export/native gates,
not GPU, floor or gameplay acceptance. Review media170f1999 retains all RAWs
and a slowed old/V2 comparison. The true quarter-sample successor is running
separately; no V1 visual result is borrowed as V2 acceptance.

Actual V2 true-quarter preview4e536449 passes153.7s. All160 old/trial source
and typed-native16 plates are preserved with real source subframes and integer
parity. Root inspected all four complete40-pose boards (media2cdc2dfd): tuck
through gather is coherent and the small unit-scale residual is acceptable for
this bounded correction. Independent integer critical review464b88a0 agrees.
Full161 closed repeat, compiled/native qualification and public adoption remain.

## Complete private source, build and native startup qualification

Closed-repeat383cbe98 passes41.7s outer/33.74s inner: every161 active clip is
freshly generated, whole512 output is exact, all184 historical Action records
and the appended take are recomputed, validator161/229 and four unchanged
fluid-leg tests pass. The repeat reads owned inputs, with the six existing
editor backups retained separately from the future required source core.

Isolated scoped build9e688d99 passes220.8s, source/processed/generated-source
captures and all seven protection checks intact. Its actual fighter ID is0x4D
in98 entries, ROM411b50f45be8 and symbols d9859a5f. This is a private scoped
legacy32 build, not the full29 SRAM96 delivery. The assembler source domain
has its own8192 capture bound; the unchanged fighter-input bound is separate.
Version.txt is copied and both InputDelay copies remain exact.

Actual compiled readback90bfb4be passes17.5s:162 motion Files (161 active plus
the retained articulation diagnostic), Main/model, descriptors, complete512
source and generated/processed captures. The scoped BootDMA is2C, checked
against the actual boot word; it is not relabeled as R3's3C role.

Real native startup5b141d47/context696bcea5 passes85.4s. Knee's actual update
at5 entersJump0, then ordinary native animation players reach1/2/3/4. All160
joint/time local TRS rows are bit-exact to the captured candidate packet;
native initializer physics and TopN remain unchanged during those players.
All75 constructor CPU expressions remain original and all four input
protection checks pass. This is direct API/update evidence, not natural input,
last visible post-GC timing, native floor/RSP/GPU or gameplay acceptance.

Root's combined private qualification291a2c41 links these exact results and
both complete critical visual reviews. Canonical511 remains unchanged. Next
is a named owned-source506-required/six-optional contract, safe routine export
and normal build parity. A terminal-only legacy CLI refusal will prevent the
old command from resetting the new Jump when the owned marker is present;
legacy recipe/functions and all validator thresholds stay protected.

## Installed owned source and default export

The public source is now installed under marker40000f50: 506 required files,
with the six existing optional backups preserved locally. Complete185 saved
Action identities and historical184 records are retained. Required core and
physical512 repeat receipts11a0c8c5 and6f506fe0 pass. Normal scoped parity
eeab8be1 reproduces the qualified ROM411b50f4 and symbolsd9859a5f exactly.

An initial install trial correctly caught the stale jump hash in the runtime
report:148/149 tests passed, then the exact original511 tree was restored.
Independent read-only report regeneration4d9a2d6a changes only
package_animations.files.HOVER_JUMP.bin.sha256. All static model/contract/
geometry/material/output/evidence-scope fields remain exact. The final install
therefore changes five payloads plus its marker, not four. No test or runtime
threshold was relaxed.

Protected install a5a1b2fa passes all149 unchanged tests, complete canonical
full161 default export ffa104ed and20 normal current preview plates. Root
reviewed every saved-source/decoded front/side Idle0/Landing5/Jump0/2/4 plate:
the selected source and decoded startup agree. The small unit-scale entry
residual remains acceptable for the bounded crouch correction; full-jump arm
acting and side occlusion remain separate debt. Optional backups, all500
unchanged required payloads, helpers and both InputDelay copies are exact.

The normal scoped parity predates the report-only inventory refresh. Its504
non-publication payloads, including every native binary and assembly input,
match the installed source exactly. A fresh full29 build remains required;
R3 still excludes this startup. See the
[current owned export instructions](gengar-owned-source-export-20261210.md).
No natural-input, post-GC display, floor, GPU, hardware or full-match pass is
claimed by these source/export checks.
