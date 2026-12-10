# Skellington movement and recovery feedback — private work

Canonical Skellington remains the original105-file package. No candidate in
this pass is installed. The installed forward-curl hill entrance, original
65-Action scene, rig, model, textures, jump-height settings and gravity are
protected. The separate new source layer is intended to retain all65 Actions
and append five explicitly selected movement takes.

The first private runtime stage passed in31.7s (`4be24699…`). It changes only
horizontal speeds65/70/27→60/65/25 and the owned Up B runtime. A ground-origin
latch survives prelaunch floor loss and an adversarial change to the air action;
ground-origin completion uses native Wait/Fall, while air-origin recovery keeps
the85 upward impulse and existing landing behavior. Jump multipliers/base height
and gravity are unchanged. These changes have not been adopted.

The isolated5744b302… ROM/11778db3… symbols passed53 compiled cases and68 exact
resource comparisons. This includes33 movement-feedback cases, the retained
humanoid/smash/back-throw cases, and six entrance cases. These execute compiled
callbacks with supplied fighter structures and declared service boundaries;
they do not establish a genuine player scheduler/terrain trajectory or manual
gameplay. Missing-donor and literal-ROM-alias harness failures were preserved;
the final controls use the same unchanged ROM, tests and actual fresh donor.

The baseline source review passed151.5s with60 source images/ten front/right
boards. Both worker and coordinator reviewed all ten. Ground Up B visibly lifts
both feet during its spin; current jump takes alternate broad knee/arm poses.
The next source study retains the useful upper-body spin, plants its ground
support, and tries one calmer jump gather/relax with delayed arm follow-through.
Jump height remains a review question, not a requested physics reduction.

## Preserved source-study negatives and attribution

- Source70 V1 (`author28933547…`, pose80ff186d…) stopped in11.2s at ground
  tick0/left foot: declared-target residual0.006454488m exceeded2e-5. No scene
  was saved and no new source/export acceptance was earned.
- The no-save tick0 witness (`bc637417…`) proved the returned Idle pose equals
  the live rig exactly. Both original ground0 and Idle0 feet already meet the
  target within1.2e-7m. All four targets are physically reachable and none is
  shortened by the solver's.985 policy. The nominal-Y solver nevertheless
  shifts each foot6.45449mm. This rules out the initial live-context and
  distance-clamp hypotheses.
- V2 uses actual rest child-origin vectors for only the new takes' explicit
  IK goals. Original solver/history and all bounds remain unchanged. IK
  construction completed; source/native geometry stopped at ground2.25 with
 3.225006 world units against the unchanged2-unit bound. Ten rows include the
  first refusal; the immutable-root error is zero, and source/decoded support
  still lies within±2. No source was saved. Actual negative: `fa7c928b…`.
- The single2.25 witness passed in26.8s (`aaedbd34…`), reproducing the exact
  failure and every generated68 byte. All104 integer endpoint-code checks
  agree. Worst corner1457 belongs to hand.R12. Its ideal unrounded endpoint
  native-LIN error is3.295557; rounded native TRS with float vertices gives
 3.068964; rounded vertices give3.225006. These are separate stage maxima,
  not an additive budget. Replacing only hand.R rotation with the actual
  source field reduces that corner's error to0.695461.
- A lightweight packed-channel comparison (`5e7a7b3e…`) proves all upper-body
  integer0..3 and fractional2.25 packed values are identical to the original
  ground packet. Only the six leg joints change in that prefix. This does
  not assert that the old and rebaked fractional source curves are identical;
  it identifies the preserved native upper-body path and isolates the
  measured source/native hand interpolation discrepancy.

V3 was a narrowly scoped compatibility experiment: only the new ground
take's hand.R rotation curves receive quarter keys mapped from ideal unrounded
native endpoint-LIN through the real source rest/parent basis. All integer
poses and all68 generated files must remain exactly V2. The full797 quarter
geometry observations,153 grounded-support observations, ten endpoint joins,
old65/assets integrity and save/reopen797 checks remain mandatory. There is no
CUB/F32 switch or bound relaxation. A later failure must be attributed before
expanding this correction. The actual V3 run preserved every generated68 byte
and advanced to ground7.25, then failed geometry7.732748 and right support
source−2.847343/native−2.557390. Thirty rows include that refusal; no scene was
saved. Negative receipt: `6b414235…`.

The complete refusal-map diagnostic then ran in38.8s (`e43c5c9f…`). It replays
the exact frozen V3 source construction and68 output bytes; reproduces the
first30 production rows; collects all797 geometry observations,153 grounded
support observations and ten joins; and saves only observed matrix/corner
arrays (`cde8367a…`). `diagnostic_completed` is true, `pass_all` is false, and
`source_saved` remains false. This is not a saved70 scene or a candidate proof.

| Take | Geometry failures | Largest world error | Support failures |
| --- | ---: | ---: | ---: |
| Ground Up B | 46/153 | 74.291373 | 28/153 |
| Jump | 29/141 | 20.118921 | — |
| Jump back | 33/161 | 26.335926 | — |
| Aerial jump | 28/201 | 27.485976 | — |
| Aerial jump back | 34/141 | 13.173015 | — |

All ten joins meet the original2e-5 basis bound. Ground integer foot targets
remain accurate near1.4e-7m at7/8, but at7.25 the source targets miss12.72mm
left/9.52mm right and the native foot heads miss4.30/3.09 world units. Source
ground support reaches−12.275/−12.970 world units; native reaches−6.088/−9.297.
The late ground errors primarily involve foot.L, whereas the four jump errors
primarily involve arms/hands. Correcting only source hand interpolation cannot
solve this native planted-support failure.

The actual cached local-rotation analysis (`d7b4a1cd…`,3.1s host-only) finds
every integer geometry/support observation within the bounds, and no native
Euler component step overπ. Physical local orientation changes nevertheless
reach0.932 radians per tick on ground and1.303/1.321/1.354/0.857 in the jumps.
The differences concern fractional authoring/native representation combined
with very rapid motion, rather than an established pointer, chart-wrap, or
storage defect. These diagnostics do not establish appealing decoded motion.

A single source-family proposal is under coordinator review: simplify only
the new ground take to an upright planted turn and one flame gesture, and give
the four new jumps one slower gather/coast/settle with wrist orientation carried
from their real endpoints. Keep the existing LIN encoder and all bounds for a
complete no-save797 feasibility pass first. No new family has been authored,
encoded, rendered or accepted at this checkpoint; the old65 and public hill
remain exact.

## Coherent V4 source and measured native representation

The approved V4 family ran in37s (`5aeb22dc…`). Ground now holds the actual
Idle pelvis height and leg subtrees under one upright full turn6..30. It
reaches the measured original flame posture at8, holds through23, and returns
to Idle38. Jumps use one modest gather/coast/settle and actual endpoint-carried
hand orientation. All153 ground support samples pass; the aerial jump passes
all201 geometry observations. Maximum native local orientation steps reduce
from1.30–1.35 radians/tick in the first normal/aerial families to0.259/0.232/
0.082 in normal/back/aerial V4. This is evidence of reduced abruptness, not
an aesthetic verdict.

The remaining39 V4 geometry refusals occur on hand-owned corners. A cached
six-hand-only rotation proxy (`98780a0f…`) fixes ground and aerial-back, but
does not fix the normal/back jumps. Exact ancestor attribution (`0151bf11…`)
identifies the corresponding forearm on every remaining22 row. The narrower
measured six-script proxy (`fd4dbb9c…`) covers the entire797 domain:

| Role | Only native rotation script(s) changed |
| --- | --- |
| Ground Up B | hand.R12 |
| Jump | forearm.L5, forearm.R11 |
| Jump back | forearm.L5, forearm.R11 |
| Aerial jump | None; entire packet stays exact |
| Aerial jump back | hand.L6 |

These target native16's existing initial STEP9/RATE3/CUB3(duration1)/finite END
grammar. Values/rates use signed16/512; the measured rate codes stay between
−352 and336, and no source XYZ chart is singular (minimum absolute cosY0.35187).
There is one analytic two-rate fit per interval, no saturation or parameter
search. Every integer nine-field code, nonrotation field and all other joint
scripts remain exact. Existing shared/default decoders and old tests remain
unchanged; the mixed grammar is an explicitly named opt-in.

Actual serialization then passed in4.0s (`29b8d864…`): all797 cached geometry
observations and153 support observations pass, with maximum1.568778 world
units. All31,200 independent generic integer/quarter/finite-END/eight-tick
suffix scalar samples exactly match the strict typed reader. This host screen
does not constitute native CPU execution or a saved source.

## Actual private V5 materialization

V5 now passes (`b84332ee…`) with saved source
`451fe751ab050130912dc2e70f24e20bba42aef3810f8afd04210bcb6f4afd41`.
All797 source poses are exactly V4; the source recipe was not changed to match
bad decoded paths. The six target arrays are derived fresh from the actual
scene/rest/parent transforms by the new opt-in producer, with no ignored cache
read in that producer. All68 baseline LIN references reproduce exactly.

All797 actual mixed-packet geometry observations,153 support observations and
ten joins pass, with maximum1.568757 world units. The source was saved/reopened;
all797 basis readbacks are exactly zero-error and a fresh full68 mixed export
repeats byte for byte. The five actual packets also match the host screen's
serialized bytes. The private package contains107 physical files and preserves
all original65 Actions, both original/hill scenes, model/Main, other58 clips,
rig, profile, markers and physics settings. It is not installed.

Paired source/decoded media is next, including earlier problematic quarter
clocks:47 poses per view,188 RAW inputs total and ten paired contact boards.
Full motion, actual native fractional SetStatus/PlayAnim, focused compiled
controls and the reproducible owned export remain separate pending gates.

The first source-front preview stopped in7.7s before producing an image. The
complete asset comparison used Python tuple/list equality across a JSON
boundary. Actual no-save witness `022c6fb7…` opens both preserved65 and saved70:
the only typed difference is `collections[0]` (tuple in memory, list in JSON).
Every complete serialized asset field matches in both scenes, canonical SHA
`e784aeedee8b6b48f243c4acfc66360b40186353d593827113b05eabce3efa07`.
All meshes, rig, bones, material names and eight packed-image hashes remain
exact; there was no path, geometry or image-data discrepancy. A new renderer
V3 compares the complete canonical JSON fingerprints, retaining every field.
The failed preview and V2 helper are preserved, and V3 uses a fresh output.
No source scene, metadata, profile or exporter changes accompany that fix.

Actual V3 contact media now passes:188 RAW images, ten paired boards and all
readsets exact (`bac1d9f5…`). The worker personally inspected every board and
five full-size keys; review `baced5a6…` accepts complete movies only. Ground
contacts show the upright turn and planted local support instead of the old
both-feet lift. Jump contacts show a restrained gather/settle and matching
source/typed silhouettes, including earlier problematic quarter clocks.
The preserved JumpSquat/Fall arm asymmetry and raised elbow are still visible.
Timing, long-arm follow-through and complete naturalness await all ordered
movies. Those contain812 RAW inputs, ten paired GIFs and44 RAW/actual-GIF-decode
board pages; GIF containers repeat separately from finite resource semantics.

## Complete offline acting review and native observer finding

The complete media actually passed:812 input RAW images, ten paired GIFs and
44 pages (22 paired RAW and22 actual GIF-decode pages), encoding SHA
`cc5e4a5a1e43483d29a901b614258ca1fb22d6019a515de5e77f80f253670e3a`.
The worker personally inspected every page and additional full-size keys;
review `5e6fca43e9efba961d9d616213fba2001f4c3164853a0d09efb830dc771118ba`
accepts this actor-local acting for owned export/integration, subject to the
remaining native and semantic gates. Root independently accepts all22 RAW
pages in review `622303211f7eb1660ee9f890d2768ecd7b8b2c008d735370a2456cd1f42c2feb`.
The grounded turn remains upright with level local boot support. The four
jumps use one gather/coast/settle instead of repeated broad pedaling; long-arm
returns are gradual. Inherited high/asymmetric elbow endpoints remain visible
but do not justify another unrelated pose rewrite in this pass. Source and
decoded progression agree; source lighting and decoded unlit highlights differ.

PIL readback verifies all ten actual GIF frame counts/durations and loop headers.
The displayed periods are650/600/680/850/600ms for Ground/Jump/Back/Air/AirBack,
including each final endpoint once. GIF loop0 repeats the container forever;
it is not native resource-loop evidence. Review used ordered RAW/decode pages
and verified timing, without claiming every GIF was personally watched in
real-time playback. No world trajectory, jump-height, effects or GPU acceptance
comes from these actor-local pictures.

The actual matching107 compile is ROM `fea27cae…`; its typed68-resource reader
and fresh full-load Demo smoke pass. The smoke's five quarter samples have
exact-zero local TRS error, actual native FTData animation size20064 and real
allocation/publication provenance (`81263b4c…`). The first full run then stops
after392.4s/358 exact-zero rows and two completed resources, before JumpBack
sampling. Receipt `222de408f48862bc05d96da2d6e2280bb114aac9567f3d11227b9345a2220192`
remains negative; its rows are not a full1914 qualification and will not be
unioned with a successor run.

Primary/native attribution identifies the extra36-byte allocation as material
palette track22: `gcAddAObjForMObj` at80008F44 obtains it through the shared
allocator (return80008F58), and `gcRemoveAObjFromMObj` at80008FB0 returns it
(return80008FDC). Four observed225→226→225 pairs reuse one address; the225
body tracks remain linked. It is not an extra body track or transform scratch.
A new observer-only successor records native material add/remove lifetimes,
separately accounts for empty material resets, and still requires225 linked
body tracks, at most one fully returned/reused palette object, exact real
malloc/free-list provenance, immutable packets, TRS/clock/EOF and destruction.
Its actual new smoke passes in59.1s with ten exact-zero rows: Ground0..1,
then JumpBack0..1. Receipt `271809f179acdb87b5861f7af8d27b19d8a91cafcc3850e7e502126cc847b34d`
records four real palette borrow/return pairs reusing one address, unique pool
225→226,225 live body tracks, and actual destructor active count0. All readsets
remain exact. Neither source/ROM nor any tolerance changes for this correction.
The fresh full1914 same-closure rerun remains a separate pending gate.

The current107 compiled movement33 also actually passes (no skips/failures),
receipt `1c6776884b77f9e64a7a1182a0881a3d09cfa3552fbc4c75acfe11af9948aaa4`.
Root's unchanged20 semantic cases also pass, completing53 current compiled
controls. The exact68-resource audit is `6bd7e5fa0003d5f48e4f4eaf6cafaca6d12087ceb808329c2f0db228e04f7cc1`.
These use the matching `fea27cae…` ROM and do not replace the full continuous
fractional parser gate or imply full Man/GPU/manual acceptance.

## Actual complete native gate and owned repeats

The fresh same-closure full run now passes in2009.7s, receipt
`aa1459c5f01b0da7a0ce3703588f1ab5a21dbefdc37497b7ec464d052e3a04eb`.
All1914 rows have exact-zero local TRS error across two fresh contexts and ten
resources. Each context consumes Ground185, Jump173, Back193, Air233 and
AirBack173 samples. Actual destruction takes225 linked body AObjs to0 in both
contexts; the separately observed native palette borrowing is returned/reused.
All native/source/code readsets remain exact. None of the358 rows in the old
negative was unioned into this result. Root's actual53-control aggregate is
`041527ffa4b6ea5f886a78ce2337668fe00704860699f1c5cbd2e811fa619074`.
The compact acyclic root authority is
`e7cb34c8b48aff0d4a15a730267b08efcae0b84532d0aa66ae01221129a07168`.
These are real full-load Demo/File/GC/parser/allocation observations, not full
Man, scene8Mi, multiplayer, GPU or manual recovery acceptance.

The named owned107 bridge and donor completed, but the first two fresh exports
failed before output because workspace CPython3.14 NumPy2.4.3 shadowed Blender's
Python3.13 bundled NumPy. The two new owned exporter headers alone were corrected
to retain the repository import path without prepending that incompatible venv
site-packages directory. No dependency, source, packet or native qualification
closure changed. Both failures remain local evidence. The fresh R3 pair now
passes in102.7s; both actual external receipts have SHA
`deb61b6ed6f427389a0e8719cbe2444044bd24552f67b7759da098cf084a216e`.
The producer freshly regenerates original65/full68, selected70/full68 and the
unchanged saved hill; the complete107 physical RAW ledger repeats exactly.
It records Blender's bundled NumPy2.3.4 module path/version. Routine repeat
consumes the owned scenes/profile/bindings, not the private study archive.

The installed105 hill also has a separate actual native battle-entry feasibility
pass in140.6s on delivered full29 ROM `86380710…`. Context receipt
`6cf28f3f45edca2d363e6b542d6a973f050fba88ee6da40c2519f8798edc234a`
and entry receipt
`8384794aee17db711669ac52c65ffe654a1f093d19317f0fa2573c42f4a58285`
record the real initializer,61 native GC updates,60 main/59 physics callbacks,
E0 clock0 through53/54 and Wait0A, and two hidden prepares returning0 without
changing Root4. Native Root4 kind75 and resident hill File6=7865 are observed.
No host FP/Root4/pose/clock repair is used. This closes the lifecycle feasibility
gap, while camera/video/visible Master submission/pixels/round-start remain
explicitly unaccepted. The old diagnostic File buffers overlap the configured
framebuffer range, so they cannot be borrowed for a later pixel claim. The next
bounded preparation uses actual VS task/video initialization before any actor
and the native VS File initializer for a later actor path.

## Remaining gates

The new normal export/build/preview routes are prepared and root-reviewed. The
standard default source export passed in build-r2; the following appender import
failed because that isolated workspace was incomplete. Its logs are preserved,
and the complete-workspace r3 retry is pending. No default-build/parity acceptance
comes from that partial run. The remaining actual standard build includes
whole-ROM/symbol comparison to the qualified `fea27cae…` / `11778db3…` capture,
current external report/donor provenance, all107 input protections, current53
semantic/resource checks, and actual binding-aware five-take preview routing.
Historical package/report.json remains RAW history, not the new mixed report.

Canonical105 is still the true install baseline, not the private runtime stage.
Only a protected later adoption may replace eight existing paths (config/runtime,
five packets and bindings), add two source-layer files, and retain97 old paths
exactly. No Jack107 adoption has occurred at this checkpoint. Full Man/GPU/manual
movement and recovery acceptance remain separate; no jump-height/gravity change
or hill source reauthoring was made in this pass.

The separate pre-actor VS video/task probe now passes, receipt
`df64cfa00b4377083d8ac9c926e971b1ac99929ad5c88b694122fdc36bd6e017`.
It observes24 returned native allocations, two real display/graphics contexts,
configured320x240 video and the native battle-light callback, then stops before
scene-start8018D228. Earlier V1/V2 observer failures remain preserved: the
compiled stage patch deliberately ends the arena at803903E0 below framebuffer0,
and native SYTaskFunction interleaves scene/task callback fields. V3 derives
the exact lower endpoint and checks that exact layout without writing either.
All six protections pass; fighter-list/camera pointers and controller bytes
remain zero. File/common loading, camera construction, visible Master output,
pixels and the90-tick natural round-start thread are still separate next gates.
