# Dr. Mundo validation

## Classic main costume — current installation

The reviewed classic patch11.11 source is installed as the main look, without
the back syringe. The matched191-file set uses the accepted calibrated-rest-v4
scene/model,159 inherited motion/menu resources, five owned clips, corrected
native shield poses, source-derived body coverage and native identity art.
The original six editable Action curves/markers/timing and26-joint native ABI
are preserved; rest transforms deliberately follow measured classic anatomy.
Corrected native boot trajectories pass within0.135244 units across159 assets;
1800 actual shield aiming poses pass hurtbox coverage with2-unit minimum margin.
Fresh saved-source export/build and captured runtime/heap checks pass. Current
scoped candidate is
`artifacts/drmundo/builds/20261126-175026-843514/DrMundo-bonesaw-dosage.z64`,
fighter **0x4D**, SHA256
`0b2e45419fcef43ccbaa20c69344464b4c84f5015cca70ac28e6caa98715c065`.
Matching symbols SHA256
`9fc58bb5d0bdc7bc30e43f5bb79a23af664e854a39b5857262504e1f490481b6`;
recalculated CIC6103 CRC `FD893F64 / 69AF5BCF`.

All25 source/package/data checks and ten compiled callbacks pass; the captured
callback run also repeats three data checks. Independent verification matches
all168 processed resources, all164 registered animations,214 actual motion/menu
routes, nine own-shield references and eleven hurtbox descriptors. It reproduces
the stock-icon HUD transformation directly from source inputs:234440→234720B,
excluding only native dependency relocation words from the full body comparison.
Actual native weapon construction runs from junk transform memory for both
facings and confirms scale1, damage10, radius288 and owned file6 residency.
Actual native SetupFileSize/AllocFighter/AnimMalloc scan all78 fighters and
allocate51488B for both motion and menu heaps. Native boot/DMA/CRC checks pass.
`build.json`, `verification.json`, `classic-runtime.json`, `animation-heap.json`,
captured `File.asm`, processed package and matching symbols retain the evidence.

The first classic assembly failed missing expansion braces on generated array
origins. The successful second ROM then exposed two verifier assumptions about
normal HUD processing; those fixtures were corrected and all gates rerun on
the same unchanged ROM/symbols. Failed evidence is retained; no guard was widened.
Canonical InputDelay remains byte-identical. Manual checks: selection/respawn,
both-facing ground/air throws, hit/miss/shield/reflection, dosage interruption,
walking/running/crouching, shield aiming and light/heavy items.
No live emulator result is claimed. Further custom attacks, acting and audio
remain pending. See [source details](../extra_characters/DrMundo/CLASSIC_SOURCE.md).

## Historical modern one-arm cleaver throw — November 26

The user's feedback was that both arms moved while the cleaver arm failed to
read as a throw. The ground/air Actions now have a raised right-arm windup,
elbow-led forward drive, wrist release and downward follow-through, supported
by a small torso coil. The free hand stays low. Release remains tick14 and
recovery tick46; projectile and regeneration mechanics are preserved.

The guarded refinement changes only the two throw binaries and saved scene,
plus the matched manifest. Body/main, textures, mesh/UV/weights, native rest
rig, diagnostic, idle, both dosage clips, bonesaw and move data are preserved.
Saved source SHA-256:
`beceb7bc930006bb07e95ac2a8d490c52a3242cb9b930f9463498038900cc28b`.
Authoring/preservation evidence:
`artifacts/drmundo/exports/20261126-150134-859941/authoring/throw-refinement.json`
and `artifacts/drmundo/throw-pass-20261126/preservation.json`.
The throwing hand moves up to1.030m from rest, the free hand only0.050m;
grounded foot drift stays under0.018m. Endpoints match exactly and maximum
keyed-matrix error is2.69e-7.

Current scoped capture:
`artifacts/drmundo/builds/20261126-150256-934486/DrMundo-bonesaw-dosage.z64`.
The build exited0; fresh logs identify **DrMundo ID0x4D**. ROM SHA-256:
`52eee6d6f8b131f45fa6652917dbf1efb8373247d30a00e6efc4d7825b7329ae`.
Matching `symbols.log` SHA-256:
`3ad33222ddd918d69fc1af687464d11fe1c1bdd7e8ccaa93a8de758928ed8fbc`.
Recalculated CIC6103 CRC: `001572B4 / F5D510E0`.
Ten source/package/data checks and ten captured compiled callback checks pass
(the standalone callback run also repeats three data checks). The independent
captured-ROM audit verifies all eight injected resources against the captured
processed package, boot/DMA prerequisites and ROM/symbol/source hashes.
Canonical InputDelay matches. Export, previews, build and audit used the shared
lease with at most two threads and below-normal priority.

Inspected previews: `artifacts/drmundo/throw-pass-20261126/ground-side.gif`
(24 frames) and `air-three-quarter.gif` (13 frames), with matching contact
sheets and source-hashed manifests. Windup, release and follow-through were
also inspected as individual side frames. These show the current modern
model; **the requested classic cartoony main costume, without the back syringe,
is a pending source/model priority**. The modern alternate remains optional.
The user's four reference images are preserved in
`artifacts/drmundo/classic-reference-20261126/`.

Live acceptance is pending: check ground/air Neutral B from both facings for
throw readability and release synchronization, then hit/miss/shield/reflection
and interruption. No emulator was operated. Earlier throw previews/builds
below are historical and superseded by this candidate.

## Signature mechanics and saved Actions — initial November 26 pass

The actual Riot body/model resource remains byte-identical to the baseline:
2,130triangles /169,816bytes, SHA-256
`738a773ba364546ba7885bd9113739f293937420bde4e89b11493250d9df57ec`.
The native26 rest rig, mesh/UV ownership and existing articulation diagnostic
were compared before/after authoring and preserved. The saved scene now also
contains an owned96tick idle and four nonlooping ground/air signature Actions.
Current source SHA-256:
`a4810afb92550327cd909b804c9dcdf757411a8dd5d5891ff5102bf9ddb46c9b`.

Reversible Smash choices follow [Riot's Dr. Mundo ability identity](https://www.leagueoflegends.com/en-sg/champions/drmundo/):

- **Neutral B / Infected Bonesaw:**46tick throw, release14,10damage,
  normal hitstun,65native-units/tick horizontal speed,70tick finite lifetime.
  The native physical weapon shields/reflects and cannot be absorbed. It uses
  117 actual fitted Riot Weapon faces, sampled original diffuse vertex colors,
  and real internal relocation/vertex/display streams. Export rotates the
  fitted fighter-model forward axis into weapon-world X and centers the blade;
  native hit/map extents enclose its actual vertices. Both initial facings and
  native reflection orient the asymmetric blade in the visible world XY plane.
  A separate movement
  slow is not implemented. The source bonesaw stays visible in the hand during
  flight as a first-pass regenerating-weapon choice; the hand/body is not hidden.
- **Down B / Maximum Dosage:** vulnerable180tick medicine/flex channel,
  healing1percentage point at30/60/90/120/150, at most5 per channel and never
  below0. Air gravity/drift remain native. No immunity, armor or persistent
  regeneration is added. The chemical/flex acting is original; no syringe,
  source-game motion or full League ultimate behavior is claimed.
- Action markers generate runtime timing. Consumed events survive floor loss
  and landing, repeat/hitlag frames do not heal/fire twice, and skipped frames
  consume bounded milestones. Initial frame0 remains valid; terminal0 after
  positive playback and negative EOF both finish. Interruption clears scratch
  state; saved callbacks reject later unrelated actions before spawning/healing.

Authoring evidence: `artifacts/drmundo/exports/20261126-141724-925214/authoring/authoring.json`.
All start/end matrices match exactly, maximum keyed-matrix error is1.35e-7,
and grounded foot drift is under0.018metres. Final saved-scene re-export
`artifacts/drmundo/exports/20261126-143054-899645/` preserved body/main/scene and
all five Action binaries while correcting only the projectile and its manifest.
The full generated-file map hashes the matched set; text resource hashes
normalize LF so Git checkout conversion cannot invalidate them. Ten source/
package/data checks pass, including independently decoded native projectile
axes, centering and collision bounds. The final standalone captured-ROM run
passes all13checks: three data checks and ten compiled callback checks.

Earlier signature captures `20261126-141838-056884` and
`20261126-142435-645846` passed compilation and their then-current callbacks,
but are **superseded** by lifecycle or projectile-axis/orientation corrections.
Use the final capture below. No emulator was operated.

## Historical initial signature build and manual acceptance

Final scoped capture: `artifacts/drmundo/builds/20261126-143131-811863/`.
Build exited0 in109.5seconds; fresh appender/assembler output identifies
**DrMundo ID0x4D** for this selected fighter set.

- ROM: `DrMundo-bonesaw-dosage.z64`; SHA-256:
  `d6c9386a975f1efd7abc4dadecd3b025ac6e5373e201cf2b204adc72e2f8a22c`.
- Matching symbols: `symbols.log`; SHA-256:
  `3ad33222ddd918d69fc1af687464d11fe1c1bdd7e8ccaa93a8de758928ed8fbc`.
- Independently recalculated CIC6103 header CRC: `001630B4 / D5564817`.
- Captured ROM/symbol/source-manifest hashes, boot/native DMA and eight actual
  injected resources were independently checked against the staged package.
- `unit.stderr.log` records ten source/package/data checks passed, with the
  ten compiled checks deliberately deferred to the matching ROM/symbol pair.
  `callbacks.stderr.log` then records all13standalone checks passed. The
  callback tests cover initial/terminal frames, bounded repeat/skipped events,
  heal floor, interruption/reentry, stale callbacks, kinetic transitions,
  constructor failure/ABI/both facings, native reflection and finite lifetime.

The lease serialized each export/render/build with at most two threads and
below-normal priority. Canonical InputDelay remains unchanged. This candidate
is offline/build-qualified; live selection, rendering and gameplay acceptance
remain manual. See the remaining-gates list at the end of this note.

Read-only signature previews under `artifacts/drmundo/previews/signatures/`:

- `mundo-bonesaw.gif` and matching `.sheet.png`:46tick saved throwing Action,
  sampled every2ticks. No flying projectile is composited into this actor clip.
- `mundo-dosage.gif` and matching `.sheet.png`:180tick saved medicine/flex
  Action, sampled every6ticks. This clip does not simulate percentage healing.
- `bonesaw-native-views.png` and `.json`: actual native projectile triangles
  decoded independently into worldXY/ZY views. Native bounds are
  `(-115,-36,-8)` to `(116,36,7)`, with117 faces. Actual bonesaw SHA-256:
  `28e477018cfbd8e26c5a24cb3eb1c1de533f8447170a5bbf2e9336b46a141c28`.

The motion sheets and projectile views were inspected. They show saved skeletal
animation and source appearance, not collision, healing behavior or live
gameplay. Existing angular clothing, rigid seams and asymmetric lower-leg
fitting remain visual-refinement work.

## Historical November 25 baseline

November 25, 2026. Actual Riot League of Legends 15.8 source geometry and diffuse
textures were fitted to the unchanged native26 skeleton. No procedural fighter
proxy or original source-game animation is claimed.

## Source and model checks

- Pinned source SKN: 985,472 bytes, 16,153 vertices, 24,052 total source triangles.
- Source visibility data retains BodyNormal, Body, Weapon and Bag; hidden Ult,
  tongue, clipboard and capacitor alternatives are excluded from the baseline.
- Reduced 15,506 visible source triangles to 2,130 native triangles after native
  UV-tile clipping and quantization-degenerate removal.
- Final character resource: 169,816 bytes, below the 256,000-byte working budget.
- Original diffuse pixels are represented by 20 packed 32x32 tiles, derived from
  the pinned body and weapon atlases. The raw source images remain untouched.
- Six targeted tests passed: source pin/format/weight/owner coverage, malformed
  input rejection, resource/dependency chains, anatomical vertex streams,
  visual variant pointers, and complete source/export hash agreement.
- The source SKL reference returned 404; the first-pass native fit uses an
  explicit recorded influence/anatomy map and limb calibration. It does not
  claim the original bone names or full source rig.

Canonical scene SHA-256:
`d883969510abd64d731250f0d65a27b672044433a888a2dffb16c343ab67aa60`.

Model SHA-256:
`738a773ba364546ba7885bd9113739f293937420bde4e89b11493250d9df57ec`.

Import/export evidence: `artifacts/drmundo/exports/20261125-220913-820476/`.
The CPU source preview `artifacts/drmundo/preview/first-pass.png` was inspected;
it shows the imported purple face/body, torn outfit, and bonesaw. Previewing
left the canonical source hash unchanged. It is not live gameplay evidence.

## Historical baseline build and acceptance

The scoped build completed successfully, including a fresh append and assembly.
The captured unit log records all six targeted tests passing in 0.222 seconds.
Current single-character build fighter ID: `0x4D`.

Candidate:
`artifacts/drmundo/builds/20261125-221028-750154/DrMundo-baseline.z64`.

ROM SHA-256:
`1881951f0d3f4b90612c13457907f7ff0b39413056ca0370179536ac78e35557`.

Matching symbols:
`artifacts/drmundo/builds/20261125-221028-750154/symbols.log`.

Symbols SHA-256:
`60f17241e1bbfbb8ca17b3aca317505f3009d0e07dd27fd125c0572432d991c5`.

The captured SHA hashes, recorded source-manifest hash, CIC6103 header checksum,
and canonical InputDelay match were independently checked and recorded in that
build's `verification.json`. The matching append/assembler logs and build.json
remain alongside the capture outside Git. No emulator was operated.

Remaining: user-run selection/spawn/movement/combat and articulation checks;
ground/air bonesaw hit/miss/shield/reflection/lifetime, interrupted throws and
medicine channels, percent0/1/high-damage healing, floor loss/landing, KO,
respawn and costume checks. Further passes include anatomy/rigid seams/feet/
clothing, weapon-grip/visibility polish, separate cleaver slow, Heart Zapper,
Blunt Force Trauma, custom up special, attacks/throws/locomotion, acting/taunt,
audio, identity art and presentation. Donor combat outside the two replaced
specials remains baseline behavior. Compilation and previews do not establish
manual gameplay acceptance.
