# NFL Blitz fighter: research and first authoring pass

Prepared November 22, 2026. This document preserves the initial research and
four-phase implementation plan. The active native fighter is now developed in
[`../Blitz`](../Blitz/README.md); its current validation and remaining asset
needs are tracked there. Live gameplay acceptance is still pending.

The recommended direction is an oversized Blitz defender: heavy shoulder pads,
short explosive movement, tackle-based attacks, a late-hit body drop, and a
football projectile. A quarterback throw and stiff arm fit the same character
even though they are offensive football moves.

## Open the results

Generated assets live locally in `artifacts/blitz/`, which the repository
already ignores. From the repository root:

| File | Contents |
| --- | --- |
| `artifacts/blitz/authoring/blitz_player_first_pass.blend` | Editable textured player, 15-bone source rig, nine Actions, hidden LOD collection |
| `artifacts/blitz/authoring/blitz_player_first_pass.glb` | Portable skinned model with all nine animations and embedded textures |
| `artifacts/blitz/authoring/previews/animation_contact_sheet.png` | All requested motion candidates plus idle and an alternate ground attack |
| `artifacts/blitz/authoring/previews/run.gif` | Running preview |
| `artifacts/blitz/authoring/authoring-report.json` | Geometry counts, source clips, frame counts and limitations |
| `artifacts/blitz/authoring/validation-report.json` | Source deformation and GLB validation |
| `artifacts/blitz/rom/rom-inventory.json` | Validated directory of the supplied ROM and extracted-file provenance |
| `artifacts/blitz/rom/native-animation-index.json` | 209 original N64 animation records; names remain unmapped |
| `artifacts/blitz/rom/textures/ball_1.png` | Football texture extracted from the supplied N64 ROM |
| `artifacts/blitz/falcon_reference/` | Exported Captain Falcon geometry, skeleton, base motions and importer manifest |

In Blender select `Blitz_SourceRig` and choose an Action in the Dope Sheet's
Action Editor. The named NLA tracks retain the clips but are muted so they do
not stack. `IDLE` is active on opening. The lower-detail collection is hidden.
The preview camera, lights and ground are presentation objects, not fighter
geometry. The uniform is a replaceable Chicago Bears home example; this does
not choose the final team, player, skin tone or jersey number.

This folder deliberately starts with `_`. The character appender skips such
folders; an incomplete `config.yaml` would otherwise enter normal builds. No
shared runtime files, active character packages or existing Gengar work were
changed for this pass.

## What we found and actually imported

The strongest source is the archived [Blitz 2000 arcade source tree](https://github.com/historicalsource/nflblitz2000/tree/89f840d58d152a2a9f230cb8d0cdffbd554c8ded).
It includes inspectable C mesh arrays, skeleton pivots, UVs, uniform atlases,
football geometry and original WIFF/WAN animation files. This is a different
game version from the supplied original NFL Blitz N64 ROM.

The first pass imports `plyr498.h`: **300 source vertices, 494 triangles,
15 rigidly skinned segments**. The file named `plyr266.h` imports as **279
triangles**, so its name is not being used as a measured polygon count.
Five material slots use three texture sources: skin/hands, face/shoes, and
the uniform atlas shared by jersey, legs/helmet, and sleeves/facemask.
UV reuse commands, reversed triangle winding and the 128-by-256 uniform atlas
are decoded explicitly. No generated bitmap artwork is needed.

The archived [wan2seq converter](https://github.com/historicalsource/midwayvideo/blob/1792293aaaea00a919b59e8c05716978e85b4333/tools/wan2seq/wan2seq.c)
documents the motion container. The importer reads the original matrices and
selected frames directly, normalizes their rotations, and preserves their
continuity. These are imported motions, not hand-animated approximations.
Horizontal root travel is removed for authoring; vertical travel is preserved.
The source root translations remain available in the WAN files for a later
movement pass. Playback at 30 fps is provisional: the game's animation scripts
control holds, skips and transition timing, which are not yet reproduced.

| Requested motion | Imported Action / source | Selected frames | Suggested Smash use | Remaining work |
| --- | --- | ---: | --- | --- |
| Running | `RUN` / `run` | 30 | Run cycle | Match stride to game speed; check loop seam and side-view readability |
| Tackle | `TACKLE` / `t_dshoul` | 100 | Running A: lower shoulder and charge | Audition the game's planted shoulder-charge motions; trim this dive candidate if appropriate |
| Spear tackle | `SPEAR_TACKLE` / `t_sprhed` | 60 | Down B | Trim to a committed lunge; tune movement, hit reach and recovery |
| Jump onto a grounded player | `GROUND_DROP` / `m_butdrp` | 200 | Down-air candidate | Candidate butt drop; adapt the late-hit idea to Smash and confirm preferred silhouette |
| Jump | `JUMP` / `hurdle` | 47 of 68 | Jump style reference | Hurdle candidate, not a complete Smash jump; split takeoff, ascent, fall and landing |
| Stiff arm | `STIFF_ARM` / `stifarm` | 32 | Neutral A | Pose for both facings; tune extended-hand hitbox and recovery |
| Throw the ball | `THROW_BALL` / `throw_sr` | 60 | Neutral special | Attach ball to hand; choose release frame; implement projectile and effects |

`IDLE` imports `breath` (98 frames). `GROUND_ELBOW_ALT` imports `m_elbdrp`
(205 frames), providing a second candidate for the grounded-player attack.
The current throw contains the body motion only: there is no held ball or
animated ball flight in the scene.

Other useful source leads:

- `models/medball2.sdl` and `models/phelm.sdl`: archived football/helmet geometry,
  downloaded but not imported into the current fighter mesh.
- [Spriters Resource's Special Edition page](https://www.spriters-resource.com/nintendo_64/nflblitzspecialedition/):
  helmets, team logos and menu art; it did not provide the rigged player kit.
- [NFLBlitzDataEditor.Core](https://github.com/DMGambone/NFLBlitzDataEditor.Core)
  and [NFL-Blitz-File-Editor](https://github.com/thompjake/NFL-Blitz-File-Editor):
  related format/reverse-engineering leads, not used as this model's importer.

Donor downloads and generated donor derivatives remain in ignored local
artifacts. `source/manifest.json` pins revisions and SHA-256 values; no
redistribution license is inferred from an archival repository's visibility.

## What the supplied ROM contributed

The original file was read without modification or upload. It is a 16 MiB,
big-endian `NFL BLITZ` ROM, game code `NBZE`, with SHA-256:

`1c37ed9d1d88122dd174b6258fa72b23b404b4c64a259592504392fa7e21e41e`

The inspector validates **1,557 filesystem entries** at ROM offset `0x124C50`:
1,532 LZO-compressed payloads and 25 raw payloads. Only ten selected files were
extracted, including football, hand, shoe, jersey and helmet graphics and
`GENSEQ.ani`. Five simple RGBA5551 texture payloads were converted to PNG;
palette-based textures remain raw rather than being decoded speculatively.

The original animation bank is 783,432 bytes and contains **209 contiguous,
bounds-checked records with 15 joints**: 177 with quaternion delta compression
and 32 uncompressed. The sequence names/IDs have not been mapped to this
specific N64 release. This is a concrete route toward using the original ROM's
motions later. The current Blender scene still uses the named arcade motions.
The N64 player mesh has not been located/imported; it is not identified as a
standalone file by this filesystem pass.

## Playable character implementation plan

Revised November 22, 2026 after inspecting the local Boris and Skellington
repositories, their actual exporters, native skeleton profiles, move code,
build wrappers and validation records. **This section is the implementation
specification; none of its future build gates has passed yet.**

The user's four-phase sequence now governs the work:

1. **Phase 1: playable foundation.** Complete the model, rig, package, build
   pipeline, locomotion and match lifecycle described below. Safe inherited
   combat moves are acceptable at this stage. The milestone is a selectable
   Blitz player that can finish a match.
2. **Phase 2: all moves.** After Phase 1 passes, continue directly into the full
   moveset, using the user's exact assignments below. Implement the remaining
   attacks as football moves too; do not stop after only the five named inputs.
3. **Phase 3: polish.** Improve all animations toward the source game's model
   animation, refine moves and balance, and finish every display asset to a
   high standard.
4. **Phase 4: user asset needs.** List anything still needed from the user,
   especially audio, separating required inputs from optional improvements.

Proceed from each completed phase into the next without a fresh routine
approval request. Preserve the phase gates and report actual blockers. This
request updates the plan; this documentation pass does not start a ROM build.

Use the existing arcade model and motion imports for version one. Exact
original-N64 mesh extraction and naming its 209 motion records remain a later
authenticity option, not a prerequisite for a playable fighter.

### Decisions from Boris and Skellington

Both characters use the same donor-derived **26-joint `HumanoidRig`** contract.
Their `profile.json` files preserve Captain Falcon's native hierarchy, rest
transforms, hidden parts and attachment metadata. Their donor ROM hashes match
the donor available in this checkout. We can reuse this foundation rather than
develop another native skeleton format.

| Reference | Reuse for Blitz | Required adaptation |
| --- | --- | --- |
| Skellington `scripts/humanoid/` | Rig validation, FigaTree encoding/decoding, rigid model serialization, RGBA16 surfaces | Extract the common format code; its current exporter requires Skellington's held/scary heads and is not a drop-in generic exporter |
| Skellington `scripts/humanoid_pipeline.py` and `scripts/build-skellington.ps1` | Staging, complete output validation, rollback, build lock, immutable ROM/symbol/hash capture | Create Blitz-owned entry points and output lists; remove Skellington-specific requirements |
| Skellington `import_model.py` and `prepare_textures.py` | Fit rigid source regions to native anatomical bones; clip geometry at texture-tile boundaries | Fit the 15 Blitz segments, keep helmet/pads, and prepare the Blitz atlases |
| Boris `import_locomotion.py` and `docs/boris-run-jump-plan.md` | Source ranges, output durations, run contacts and state-specific jump clips | Retarget Blitz Actions first; Boris's imported Actions already matched the target rig, ours do not |
| Skellington `native_motion.py` and `shield_pose.py` | Preserve native roll displacement and shield positioning when custom body poses are installed | Initially inherit these states unchanged; carry their hidden streams only when replacing their body motion |
| Skellington `SkellingtonHead.asm` / `projectile.py` and Boris's projectile code | Once-only release, hand-world placement, reflection, lifetime and original-owner cleanup | Use a football, a throwing hand, and no removable-head or weapon-selection machinery |
| Both packages' `falcon_runtime.asm` and `additions/falcon_runtime.yaml` | Fighter-scoped Falcon effect/resource/hand dispatch | Rename and validate each hook for Blitz; keep the donor's required resources resident |
| Boris polish audit and Skellington gameplay tuning | Actual hand/projectile height and short-opponent hit checks | Verify tackle, stiff arm and football against Kirby/Jigglypuff in both facings before balancing damage |

The reference checkouts stay read-only. Skellington's inspected HEAD is
`4dfba9bff80cd6fde2be7240374c587ee062a16e`; Boris's is
`793a494c4777cb5f5e5cb999fa664d1322354308`. Boris also has uncommitted exporter
work, so a HEAD hash alone does not identify every inspected file. Exact
read-time file hashes are recorded in
`artifacts/blitz/planning/reference-audit.json`. Both references still label
their skeleton profile `candidate`; this is reusable engineering evidence,
not an automatic live qualification of Blitz. Skellington's records include
user-accepted gameplay passes; Boris's inspected latest balance pass still
lists manual acceptance as pending.

### Target layout and source ownership

Implement in a dedicated Blitz checkout, proposed
`C:/Users/jack/smashremix-blitz`, branch `codex/blitz-foundation`, following the
independent Boris/Skellington pattern. No new checkout was created by this
planning pass. Seed it from the clean upstream base used by Skellington
(`62fef3b`) with native submodule `5e04fe7`, then port the audited foundation
modules deliberately. The current Gengar development checkout uses submodule
`c29554f`; do not change it or assume its character-specific additions are
available in the clean base. Preserve the existing dependency lock and use a
locked environment for routine builds.

The future active package is `extra_characters/Blitz`; `_NFLBlitz` remains the
research/source-format kit. Do not rename the research folder into an active
package before all required runtime files exist.

```text
extra_characters/Blitz/
  blitz.blend                 # saved native-rig source, packed textures, Actions
  profile.json                # donor skeleton and compatibility contract
  animation_sources.json      # exact Action/slot/range/duration/loop bindings
  melee.json                  # all A attacks, contact windows and tuning
  specials.json               # football throw, spear tackle and catch-leap recovery
  config.yaml                 # identity, file offsets, attributes, resources
  main.asm                    # native action routing
  BlitzMelee.asm
  BlitzFootball.asm
  BlitzDSP.asm
  BlitzUSP.asm
  BlitzVisuals.asm
  falcon_runtime.asm
  additions/falcon_runtime.yaml
  main.bin, character.bin, *_reqlist.txt, animations/, *_data.asm  # generated set
scripts/blitz/                # one-time fitting/retargeting plus Blitz generators
scripts/build-blitz.ps1        # ordinary export, install and scoped ROM build
artifacts/blitz/               # ignored provenance, stages, renders, ROMs, symbols
```

Routine builds read `blitz.blend`; they never rerun one-time import/retarget
scripts or overwrite authored edits. Model, motions and event data install as
one verified set. Required resources, unsupported channels and incomplete
output sets fail explicitly. Keep dependency lists and offsets paired with
their binaries; `0x3FFFC` is the no-resource-list sentinel where applicable.

### Phase 2 move assignments and first tuning values

Smash 64 has **neutral B, up B and down B, with no side-special input**. The
user's latest mapping supersedes the earlier forward-smash spear, down-B
body-drop and forward-tilt stiff-arm assignments.
Values below are initial design targets at 60 game ticks per second, not
measured game results. The source Actions must be edited to these event
timelines before export, and markers must generate their runtime constants.

| Input | Required behavior | Initial tuning target |
| --- | --- | --- |
| Run | Imported Blitz running cycle | Close the loop and set footstep markers; retain donor travel speed for the first integration build |
| Jump | Blitz takeoff/ascent pose, separate fall and landing | Retain native jump physics and squat timing first; never land because a source animation frame elapsed |
| Neutral A | Stiff arm | 24 ticks; active 7–10; 7 damage; one hit per target |
| Running A / dash attack | Lower the shoulder and charge, as in Blitz | 40 ticks; active 10–17; 12 damage; grounded driving posture and modest forward burst |
| Neutral B, ground/air | Throw a football | 48 ticks; show ball at 4, release at 18; 8 damage; initial 60-tick projectile lifetime |
| Down B, ground/air | Spear tackle | 52 ticks; active 16–23; 16 damage; forward lunge with clear recovery and safe ground/air transitions |
| Up B, ground/air | Jump upward to catch a pass, with an attacking catch pose | Launch at 8; rising contact 8–18 for 9 damage; then helpless fall and special landing |
| Down air, candidate | Jump onto the opponent / body drop | Preserve the earlier requested motion; falling attack and collision-driven landing recovery |

Spear and shoulder charge are distinct moves: down B dives forward to spear,
while running A lowers the shoulder and drives through the opponent. Both are
solo strikes initially, without synchronized victim choreography. Up B reads
as a leap for a high pass, with the arms reaching overhead; it functions as a
recovery without requiring a football, receiver target or successful catch.
Body drop remains a proposed down air rather than occupying down B. Hitting a
prone opponent only occurs when the native hurtbox rules permit it; no new
global grounded-target rule or invulnerability is part of this pass. Multiple
body-drop contact spheres share one hit group so they do not stack damage.

During Phase 1, uncovered attacks and ordinary damage, ledge, item and KO states
retain safe donor behavior. Phase 2 replaces the full combat moveset, including
the remaining normals and aerials. Phase 3 improves animation and presentation
across the entire fighter. Kirby's bespoke football copy, additional teams and
voice pack are tracked explicitly; do not silently claim them complete.

### Phase 1A — Build a complete native-rig baseline

Port the common rig/format code from the audited reference and create a
Blitz-specific package exporter, bindings and build wrapper. Extract Captain's
matched main/model/resources from the verified local donor. Initially use the
foundation mannequin or unmodified donor model to establish identity, ordinary
action inheritance and package additions before inserting the Blitz mesh.

Preserve the entire 26-joint profile. Generate the rig from that profile;
do not replace it with the existing 15-bone `Blitz_SourceRig`. Register the
scoped Falcon kick, punch, entry, entry-file and right-hand selectors. These
selectors contain explicit fighter checks; action inheritance alone previously
caused custom Falcon clones to select an invalid joint. Include the verified
effect resources and Tag Team preloads while inherited actions need them.

**Deliverable:** a buildable Blitz package, one-command wrapper, immutable ROM,
matching symbols and source/input hashes. **Gate:** donor reproduction,
resource/relocation and selector checks pass; ordinary actions remain intact.

### Phase 1B — Fit the player and convert its textures

Keep the first-pass source scene unchanged as reference. In a separate native
authoring scene, choose and record a neutral calibration pose and fit each
source region to `pelvis`, `spine`, `head`, upper arms, forearms, hands, thighs,
shins and feet. Keep the broad shoulder pads and helmet at approximately the
donor standing height for the initial fit. Adjust mesh vertices to the target
bones, preserving their names, hierarchy and rest transforms. Do not lengthen
the rig to match the imported player's proportions.

The three source atlases exceed the native exporter's per-surface 4 KiB TMEM
limit. Tile RGBA16 surfaces to at most 64×32, clip triangles crossing tile
boundaries, and remap UVs as Skellington does. The full source area is up to
20 such tiles before unused-tile pruning and deduplication; actual output
counts must be measured. Preserve binary cutout on the facemask without
turning the jersey or trousers transparent. Fit both original high/low meshes
or generate a documented low-detail fallback, with consistent part ownership.
Set a 256,000-byte working model budget and report measured headroom.

**Deliverable:** self-contained `blitz.blend`, native model binaries and a
model/texture report. **Gate:** mesh edit round trip, UV/pixel/native texture
parity, rigid weights, no degenerate triangles after quantization, expected
part/attachment data and model budget pass. A user-run smoke test must show the
Blitz mesh selecting, spawning, moving, taking damage, dying and respawning.

### Phase 1C — Bake and integrate locomotion

Implement a one-time rest-calibrated **15-to-26-bone retargeter**. Match semantic
limbs using source and target world transforms, then solve/bake target local
rotations. Source pelvis motion maps only to the profile's permitted pelvis
translation. Keep engine motion roots, item/accessory compatibility and bone
scale unchanged. Remove temporary constraints after baking. Validate multiple
frames across every limb rather than applying one guessed Euler-axis remap.

Preserve the original Blitz clips separately. Author `BLITZ_IDLE`, `BLITZ_RUN`
and a jump master on the native rig at 60 FPS. Make explicit source ranges and
output durations for squat, forward/backward ground jumps, forward/backward
aerial jumps, fall and landing, following Boris's integration. Add or retain
dash, brake, turn, walk and run-turn support, check seams, and bind exact game
states with the profile's custom-animation flags. Source 30-FPS preview timing
is not game timing. The engine owns travel, apex transitions and real landings.

Initially leave guard and rolls inherited. If replacing them later, carry the
native TransN/hidden shield streams and rebuild the separate shield pose file,
as Skellington does; a matching body Action alone is insufficient.

**Deliverable:** native-rig idle/run/jump family and required transitions.
**Gate:** Blender-to-decoded FigaTree pose parity, closed loops, zero accumulated
world travel, correct native state flags/durations and user-observed short/full
hops, double jumps, turns, slopes, fast fall and platform landings.

**Phase 1 completion:** the actual Blitz model is selectable and can finish a
stock match using its native-rig locomotion and safe inherited combat. Source,
package, ROM and matching symbols reproduce from the one-command build. Once
that gate passes, start Phase 2 immediately.

### Phase 2A — Implement stiff arm and the running shoulder charge

Bake `BLITZ_STIFF_ARM` and `BLITZ_SHOULDER_CHARGE` to the native rig.
Trim their long source follow-throughs and author recoveries returning to the
guard pose. Add `HIT_ON`, `HIT_OFF` and recovery markers. Generate native
moveset words from the saved Actions and `melee.json`, using verified hand,
shoulder or torso joints rather than guessed joint numbers.

Bind stiff arm to neutral A and shoulder charge to running A / dash attack.
Audition source moves such as `charge3p` and `rush_c` in their original animation
banks before choosing the charge choreography. Those named candidates have
not been imported by the first-pass kit. The current `t_dshoul` is a dive
candidate, so it must not become the final running charge merely because it
is already available. Preserve a low shoulder and driving footwork.
Keep native movement and
collision callbacks where possible; add a scoped impulse only where needed.
Do not include the original clip's root translation a second time. Clear
hitboxes on recovery, interruption and state changes.

**Deliverable:** neutral-A stiff arm and running shoulder charge with generated hit windows.
**Gate:** compiled native motion-event timing and both-facing contact tests
against short and tall fighters; hit, shield, whiff, interruption and landing
produce no stale hitbox or duplicate hit. Review low coverage before increasing
damage or adding invisible reach.

### Phase 2B — Implement neutral B and the football projectile

Import the archived ball mesh or make a small rigid ellipsoid with documented
UVs for the recovered `ball_1.png`. Fit its grip to `hand.R` and measure its
center/radius. The visible grip center and projectile spawn must agree in
world space for both facings and both ground/air Actions. Preserve the native
`item_light` compatibility bone rather than animating it to fake the grip.

Adapt the references' marker-driven release and native weapon lifecycle.
At `RELEASE`, construct one football and hide the held display. Handle repeated
and skipped action-frame updates without duplicate spawns. Start with one
active football per owner, reflection enabled, absorption disabled, shields
enabled, no repeated hits, and deletion on wall/floor/ceiling impact or expiry.
Block another throw while that owner's ball is active. Clear the original
owner's handle on deletion and destroy owned balls on KO/reset. Keep two Blitz
fighters' state independent, including reflection and ground/air transitions.

Choose the initial trajectory from the actual release pose and test short-body
coverage at close/mid range; do not copy Skellington's skull launch height or
Boris's muzzle offsets. Ball bounce, charge and multiple concurrent balls are
later additions after the basic throw is qualified.

**Deliverable:** grounded/air throw, hand display and physical football.
**Gate:** compiled constructor/release/cleanup/ownership/reflect tests, measured
spawn geometry, then user tests against short fighters, platforms, shields,
reflection, simultaneous fighters, interruption, KO and respawn.

### Phase 2C — Implement down-B spear and the upward catch attack

Bake `BLITZ_SPEAR_GROUND` and `BLITZ_SPEAR_AIR` from `t_sprhed`, with the head
and shoulder leading a committed forward dive. Drive displacement in gameplay
physics and keep phase continuity when leaving a ledge or landing. Define
startup, active lunge and recovery, clear contact on interruption, and prevent
repeated air activation from producing unlimited horizontal recovery. Do not
reuse the earlier body-drop down-special implementation proposal.

Author `BLITZ_CATCH_LEAP_GROUND` and `BLITZ_CATCH_LEAP_AIR` for Up B. Audition
the original jumping-catch/interception motions, including `c_jmp1` and
`c_jmpint` if present in the selected source bank, then bake an overhead reach
and upward attacking catch. Use Skellington's scoped launch/helpless/landing
structure as reference. A visible pass or ball at the apex may be added during
polish, but recovery must work independently of it. It is not Falcon's inherited
grab. Verify jump-use bookkeeping, ledge eligibility,
walls/ceilings, interruption, helpless fall and special landing. Do not mark the
fighter playable offstage until this recovery works.

**Deliverable:** down-B spear tackle and upward pass-catching attack/recovery.
**Gate:** ground/air transitions, repeated/skipped event frames, hit/whiff,
floor/ceiling/wall contact, offstage timeout and state cleanup pass offline;
the user can recover and finish a match without a stuck action.

### Phase 2D — Complete the remaining combat moveset

Create a move-coverage table for jabs, tilt angles, smash angles, all five
aerials and their landings, grabs/throws, get-up attacks and ledge attacks.
Assign football choreography to every combat slot, then implement and validate
each family. Choose remaining move designs to complement the user's five
specified inputs; do not remap those inputs to make room for another move.
The original jump-on-grounded-player motion is a down-air/body-drop candidate,
with `m_butdrp` and `m_elbdrp` available for audition. Collision owns landing,
and repeated body volumes share hit registration.

**Phase 2 completion:** all three specials, neutral A, running A and the
remaining combat slots have implemented move behavior with hitboxes, recovery,
interruptions and ground/air handling. The move inventory lists no accidental
Falcon combat fallback. Initial animation quality may be rough; Phase 3 refines
it. Run a full match and recovery check before entering polish.

### Phase 3 — Animation, gameplay and display polish

Review every animation against the original game's model animation: stance,
run cadence, heavy shoulder movement, jump/catch silhouette, tackle impact and
follow-through. Use side-by-side renders or captured references in both
facings. Improve the entire movement, combat, defense, damage and presentation
set, including transitions and small-camera readability. Use the original N64
motion bank where mapping it materially improves authenticity; preserve the
authored native rig contract while refining motion. Check loops, planted feet,
hand/ball alignment, clipping and recoveries after every substantive revision.

Refine move startup, active windows, damage, knockback, travel, projectile
trajectory, landing lag and hit effects based on test results. Preserve the
user's control assignments. Improve short-opponent coverage by fixing pose and
contact geometry first, with repeated hits, shield pressure, whiff punishment
and offstage recovery included in balance review.

Finish every display item: CSS portrait and selection flash, multiplayer and
single-player nameplates, HUD/stock icons, series emblem, results name/logo,
selection pose, entry, victory and losing presentation. Use consistent team
colors, clean alpha edges and readable lettering. Inspect icons at actual
in-game sizes and portraits at the real CSS scale; no placeholder image,
wrong-character asset or inconsistent name should remain. Fit hurtboxes,
shield and stage collision to the bulky model, verify held items and low
detail, and finish jersey digits and costume variants selected for the release.

Run meaningful source/profile/format tests, Blender deformation and texture
checks, complete-output rollback tests, and compiled-ROM checks against the
**same captured ROM and matching symbols**. Re-export in a fresh process and
require byte-identical generated outputs. Verify canonical InputDelay and
isolation from Captain and other fighters. Test Tag Team residency if supported.

Deliver `blitz.blend`, source/config/ASM, reproducible package, one-command
build, previews, immutable `Blitz.z64`, symbols/hash manifest and a short live
checklist. User-run acceptance covers both facings; all movement; all A/B moves;
shield, grab, item and ledge behavior; short opponents; interruption; two Blitz
fighters; KO/respawn; and a complete stock match. Offline passing checks and
observed gameplay remain separate entries in the validation record.

**Phase 3 completion:** a complete playable fighter with the specified moves,
source-faithful animation improvements, polished displays, and no known
crashing/stuck lifecycle path in the accepted checks. A build or Blender
preview by itself does not satisfy that definition. Record any audio or other
externally dependent finishing gaps for Phase 4.

### Phase 4 — List anything needed from the user

After the implementation and polish audit, deliver an itemized asset-needs
report. For each item, state what is missing, where it is used, the preferred
format, whether it blocks a final feature, and the current fallback. Inventory
the supplied ROM and existing assets first so the user is not asked to supply
material already available. Do not invent recordings or report speculative
needs as confirmed blockers.

Potential items to evaluate:

- **Audio:** an announcer name call for the final character name; Blitz-style
  effort, tackle, damage and KO vocals; distinctive whistle, pass, catch and
  impact sounds; taunt/victory lines; victory music. Request clean isolated
  originals, preferably lossless WAV, and preserve the originals before native
  conversion. List exact clips actually missing after the asset inventory.
- **Identity choices:** preferred team/uniform, jersey number, character name
  and skin tone if the working Bears example is not the desired final look.
- **Reference material:** a specific catch, spear or shoulder-charge example
  only if source animation choices remain ambiguous after inspecting the game.
- **Gameplay feedback:** action, spacing, opponent, facing and a precise
  description or short clip for any remaining live issue.

Separate required missing inputs from optional improvements and assets that
can be created without user help. This phase produces the concrete request
list; it does not assume the user has supplied those assets. Once supplied,
integrate them and rerun the affected polish/validation checks.

The immediate implementation batch remains **Phase 1A–1C**, ending at a
Blitz-model ROM that can finish a match. Continue into **Phase 2** when that
foundation is complete, then **Phase 3**, then the **Phase 4** needs report.
This planning update changed documentation only; it created no runtime package
or ROM.

## Reproduce the current pass

Run from the repository root in PowerShell. Python is accessed with `py -3`
on this machine; `python` currently resolves to the Windows Store alias.

```powershell
py -3 extra_characters/_NFLBlitz/tools/prepare_assets.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python extra_characters/_NFLBlitz/tools/build_authoring_scene.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python extra_characters/_NFLBlitz/tools/validate_authoring_scene.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --python-exit-code 1 --python extra_characters/_NFLBlitz/tools/render_run_preview.py
py -3 extra_characters/_NFLBlitz/tools/make_preview_sheet.py
```

The source downloader and format parsers use the standard library; the scene
builder uses Blender's bundled Python. GIF/sheet generation uses Pillow. The
ROM inspector needs `lzokay` only for compressed extracts. These optional
packages were installed locally into ignored artifacts, not system Python:

```powershell
py -3 -m pip install --target artifacts/blitz/python lzokay==2.1.0 pillow==13.0.0
py -3 extra_characters/_NFLBlitz/tools/inspect_rom.py 'C:\Users\jack\Desktop\everdrive_backup_08_14_2026\games\NFL Blitz (USA).z64' --extract GENSEQ.ani ball_1.wms hand.wms shoe.wms hed_player1.wms hed_player2.wms jer_1a.wms jer_1b.wms hel_beal.wms hel_bear.wms
```

To reproduce the optional donor reference, install `numpy==2.5.5` and
`pyyaml==6.0.4` into the same directory, set `PYTHONPATH` to that directory,
then run:

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'artifacts/blitz/python').Path
py -3 scripts/ssb64_model/ssb64_model.py export smashremix/roms/original.z64 CAPTAIN artifacts/blitz/falcon_reference --no-blend
```

The geometry check compared 13,500 deformed vertices at 45 sampled frames
across nine clips against the archived renderer's matrix hierarchy. Maximum
error was below 0.000001 Blender units. It also checked rigid weights, finite
UVs, all nine GLB animations, one 15-joint skin and all 15 meshes. This proves
the authoring conversion; Smash export, combat behavior and emulator results
remain untested.
