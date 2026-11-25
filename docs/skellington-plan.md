# Jack Skellington character plan

Current status, 2026-11-22: the model, first PC animation pass, Mac handoff,
returned animation integration and playable ROM delivery are complete. The
user's live test accepted the first pass. The gameplay follow-up gives the
skull a descending, bouncing trajectory, lets Fright reach shorter opponents,
and reduces ordinary jump height slightly. See the
[tuning record](skellington-gameplay-tuning-2026-11-22.md). No Mac work is needed.
The user accepted the bouncing-head gameplay pass. The next phase is the
presentation and animation polish plan below. This document schedules that
work; it does not claim the polish assets are implemented.

## Polish audit and ownership, 2026-11-22

The current baseline is commit `a3efa34`, with 48 authored gameplay Actions
covering 53 game states. The menu animation table is separate: its 15 records
are still copied from Captain. Ordinary jumps are custom first-pass motion;
Up B's helpless fall and special landing are genuine inherited gaps.

There is no Mac-only technical dependency. Codex can author draft poses,
prepare the Blender handoff, create/render small graphics, convert audio,
integrate Actions, export and build on this PC. The user can own expressive
animation on the Mac as a creative preference and performs live emulator
acceptance. A new announcer performance needs a chosen/supplied recording.

| Priority / area | Current state | Work and ownership |
| --- | --- | --- |
| First: select portrait/name/framing | Custom 32x32 portrait and Skellington nameplates; inherited menu framing and pose | Codex improves portrait readability, menu zoom/framing and name layout. User reviews the look. |
| First: select model pose | Captain menu pose 1; gameplay Idle does not replace it | User may author a confident theatrical pose; Codex prepares/binds the menu Action. A standing pose can be derived from victory. |
| First: stock lives icon | Falcon helmet, 8x10 | Codex makes a readable skull icon and handles costume palettes. No user artwork required. |
| First: emblem | Falcon HUD emblem; generic Smash menu/results emblem | Codex creates consistent variants from one simple symbol. Proposed direction: bat-bow-tie silhouette. User chooses the final design. |
| First: jump/fall/landing | Custom first-pass jumps share similar posing; backward double jump duplicates forward jump; fall has very little movement | User's highest-value animation batch: anticipation, loose limb follow-through, distinct double jump, falling motion and landing. Codex derives direction variants, preserves timing/physics and integrates. |
| First: post-Up-B motion | Inherited helpless fall and special landing | Include these in the airborne animation batch; Codex supplies supported named Actions first. |
| Second: match entrance | Inherited entry Actions, controller and Falcon vehicle/effect descriptor | User may animate materialization/straightening/bow. Codex replaces entry dispatch and pairs it with a small verified smoke/flame effect. Animation and effect are changed together. |
| Second: victory/results/loss | Inherited menu victory, clap and preview records; custom results name already exists | User may author one victory and a restrained clap/defeat idle. Codex reuses the victory across three slots initially and binds other menu previews. |
| Second: announcer name | Generic Bonus Character call | Recommend spoken Jack Skellington, retaining Skellington in tight UI. User chooses/supplies/records a clean name call. Codex trims, normalizes, encodes, wires CSS/results calls and adjusts call timing. |
| Second: voice and effects | No custom voice pack; native donor fallbacks remain | Codex inventories attack/pain/KO/cheer cues and replaces recognizable Falcon audio with suitable neutral resources. User can supply a small optional voice selection. Victory music is an optional separate choice. |
| Third: crouch/defense/ledge | Inherited crouch, shield, rolls, teeter, ledge catch/hang/climb | Codex blocks out and derives related poses; user refines distinctive movement. Prioritize commonly seen states. |
| Third: reactions/recovery/grabs/items | Inherited hurt/tumble, tech/get-up, grab/hold/back throw and item states | Codex integrates a small set of master reactions and derived variants. User animation is optional. Forward throw is already custom; Smash 64 has forward/back throws. |
| Optional: costumes/teams | Six configured slots without authored Skellington variants | Codex first verifies readable team colors and uses modest material/tint variants. User picks palette direction. Measure against the remaining 8 KiB model budget. |
| Optional: extended presentation | No custom clear-screen art, biography or themed fanfare | Add only if wanted after the core presentation and frequent states are complete. |

### Work sequence

1. **Prepare a concrete handoff and identity previews on PC.** Extend only the
   required Action/menu bindings, add clearly named supported starter Actions,
   and provide a compact action sheet with existing timing/marker requirements.
   Supply the ready-to-open `.blend` and preview helper. Produce portrait,
   stock-icon and emblem candidates in parallel. The user should not need to
   invent slots, set up a rig, edit assembly or build the ROM on the Mac.
2. **User's first animation batch: airborne movement.** Polish jump, double
   jump, fall and landing, including the post-Up-B fall/landing. Codex derives
   forward/back and landing variants where practical. Preserve the accepted
   launch physics, jump-squat timing, special move events and bouncing skull.
3. **User's second animation batch: personality.** Entrance, one victory and a
   simple loss/clap; derive a select pose from the same style. Use head-attached
   gestures initially so menu presentation needs no new detachment system.
   The user supplies the chosen name-call recording alongside this batch.
4. **Codex integrates presentation and support motion.** Finish menu/HUD/name
   audio, entrance controller/effect, crouch/shield/roll/ledge essentials and
   then common reactions/get-ups/grab/item poses. Reuse master clips and engine
   behavior instead of commissioning every native state individually.
5. **Qualify one coherent polish ROM.** Export source assets together, check
   menu and gameplay resource bindings, sound/icon formats and model budget,
   and run matching-ROM regressions. The user checks select, entrance, stocks,
   announcer, results, aerial transitions and common defensive/recovery states
   in the emulator. Preserve the accepted gameplay feel. Defer optional extras
   until this pass is accepted.

The user's external deliverables are the animation `.blend` for the batches
they choose to own and a chosen name-call recording. Voice clips and costume
art direction are optional. Codex can draft any animation batch the user does
not want to author. No new gameplay or asset framework is part of this plan.

Read-only audit evidence is retained locally in ignored
`artifacts/skellington/polish-audit/`: `presentation.json`,
`animation-audit.json` and `animation-notes.md`. No emulator was operated and no
character assets or gameplay were changed during planning.

The original proposal below is retained as history; its old paths, character
names, timings and handoff assumptions are superseded by the current
[authoring guide](../extra_characters/Skellington/README.md) and
[return integration record](skellington-animation-return-2026-11-21.md).

Implementation update, 2026-11-21: the user authorized a complete first animation
pass on this PC and requested a separate repository based on today's main
checkout. Work is now in `C:/Users/jack/smashremix-skellington`, branch
`codex/skellington-foundation`, based directly on updated upstream `main`
`62fef3b` and its pinned submodule `5e04fe7`. An initial trial of the main checkout's
Gengar merge/submodule was excluded because of unconditional Gengar dependencies.
Only the rig/export foundation
is carried from checkpoint `16aeaa2`; the older base/path/handoff assumptions
below are historical. The source ZIP has been downloaded and inspected.

Prepared 2026-11-21. Planning only; Boris's authored source, gameplay code and
generated package are unchanged. No ROM was built or emulator operated.

## What Boris establishes

Boris's successful sequence was: fit the imported mesh to the existing native
rig, save a self-contained `.blend`, author ordinary Actions on that rig, append
returned Actions into the canonical source, then export model and animations
together. `scripts/boris/import_goldeneye.py`, `import_locomotion.py` and
`import_taunt.py` record those operations. `profile.json` owns the skeleton;
`animation_sources.json` assigns Actions to game slots. Action pose markers
provide move-event timing instead of duplicating it manually in assembly.

**Blender is available on this PC.** A read-only check with the installed
Blender 5.2.0 LTS opened `boris.blend`, exported its 60-tick idle and rendered a
CPU preview. It found the expected 26 bones and a 60 FPS scene; the source hash
was unchanged. Evidence is in ignored `artifacts/jack/planning/`. This proves
headless preparation/export/rendering, not an interactive animation session.
The reviewed workflow has no documented Mac-only dependency.

The [requested Jack asset](https://models.spriters-resource.com/playstation_2/kh2/asset/284121/)
lists OBJ/MTL, SMD, two PNGs and a readme. Direct download encountered the site's
verification page. Geometry counts, image dimensions, SMD contents and credits
inside the archive are therefore still to inspect; the listing alone does not
establish a usable rig or animations.

## 1. Establish an independent Jack starting point

Implementation should use a separate `C:/Users/jack/smashremix-jack` checkout on
`codex/jack-foundation`, based on `humanoid-foundation-checkpoint-2026-09-19`
(`16aeaa2`). Read the tag from this repository; leave the separate Humanoid
checkout and Boris's current uncommitted work intact. This planning document
remains on Boris's prescribed branch.

Carry over the needed, proven model/texture/export fixes from Boris. The current
`scripts/humanoid` directory is partly Boris-specific: bindings and package
export require his weapons, Slapper hands, voice and keyboard. Give Jack a small
package/export entry point and reuse the format code; copying the whole Boris
package or building a general character framework would add unnecessary work.
Keep the existing dependency lock and package-local gameplay additions.

Obtain the source ZIP through the normal download flow, preserve it locally,
record its hash/credits, and inspect the actual mesh, textures and SMD. If the
site still requires interaction, the only input needed is the downloaded ZIP.
Use the OBJ for the initial import; consider SMD data only if inspection shows
it helps. Do not require an SMD importer add-on just to begin.

**Output:** independent Jack package skeleton, source audit and one-command
`scripts/build-jack.ps1` entry point using the existing locked tools.

## 2. Build the mesh before requesting animation

Create `extra_characters/Jack/jack.blend` around the proven 26-joint
`HumanoidRig`, preserving its names, hierarchy and rest transforms. Fit Jack's
thin limbs and suit around those pivots, split and cap rigid joint sections,
and retain the source UV appearance. The PS2 skeleton is reference material;
it is not automatically the game skeleton. Check Jack's silhouette early so
fitting him to this rig does not produce a stocky mannequin.

Reduce geometry only where required by measured output size. Convert or split
textures into supported RGBA16 tiles, each at most 4 KiB; preserve readable
pinstripes, face and bow tie. Pack all images into the `.blend`. Require one
full-weight bone owner per triangle. Start with the existing 256,000-byte model
working budget and measure again with the head alternatives included.

Prepare a reusable normal head display, a held/projectile use of that head, and
one enlarged scary head. The scary version can use an edited static face map.
Use simple display substitutions, following Boris's hand/weapon precedent.
Animated bone scale, shape keys and keyed visibility are unsupported, so do
not ask the animator to implement enlargement or detachment through those.

Export idle and a diagnostic articulation Action, inspect front/side/game-view
renders, and build a basic Jack test ROM. Check shoulders, elbows, knees, coat
tails and bow tie through bends. The user's manual check establishes whether
the silhouette and joints look acceptable in game before detailed animation.

**Output:** fitted `jack.blend`, packed textures, diagnostic previews and an
exportable basic fighter. Settle mesh/rig issues here before the handoff.

## 3. Prove the moves with simple placeholder poses

Use the following as initial authoring windows at 60 ticks/second, not final
balance. Markers in the saved Actions will own the eventual event timing.

| Move | Animation brief and initial timing | Game implementation |
| --- | --- | --- |
| Neutral B: Head Toss | Reach to neck; present head in hand at tick 6; throw at 14; head reappears at 15; finish around 36. | Reuse the head geometry for a single thrown projectile. Swap neck/held displays during the take-and-throw window. Head returns independently of projectile lifetime. Reuse verified projectile spawn, collision and cleanup patterns; begin with simple forward travel. |
| Up B: Pumpkin Burst | Crouch/wind up for 8 ticks, burst upward, extend into a rising pose, recover by about 38. Active flame/contact window roughly 8–22. | One upward impulse, modest steering, one ordinary attack window and existing fire effects. Then native helpless fall/special landing. Physics owns travel; the Action supplies the pose. |
| Down B: Fright | Lean forward, draw back slightly, present the enlarged scary head at 15, strike during 15–22, return to normal by 30; finish around 48. | Swap to a fixed larger head and use a head-relative hitbox aligned to the visible face. One damaging/knockback hit per target. Ordinary fighter hurtboxes stay active. |
| Signature forward throw: Wrap and Spin | Fold long arms around the held opponent, turn through a full-body spin, release around 26, recover by about 48. | Use native grab/capture/throw ownership and release damage. Prove the held-opponent attachment and release position first. Create the wrap through shoulder/elbow poses; no stretchy arms or extra bones. |

Ground and air specials can share source motion, with separate game bindings
and a few pose adjustments where needed. Reuse existing fire/sound resources
after verifying Jack owns/preloads their dependencies. Initial damage, hitbox
reach and recovery height should be modest starting values tuned against the
actual exported poses and donor behavior, rather than invented precise physics.

Head presentation must reset on interruption, landing, death and action changes;
hitlag must not spawn the projectile twice. The head's visual disappearance
must not remove Jack's hurtbox. Give the projectile normal shield/impact,
expiry and owner-cleanup behavior using the existing mechanisms. Scope it to
one active head per Jack initially. Fright needs no fear status, stun system or
camera sequence. Up B needs no grab, bounce/reset or second phase attack.

Keep other throw directions on verified native behavior for the first version;
the requested custom throw is the forward throw. No side special is needed for
the Smash 64 control scheme.

**Output:** rough but working specials/forward throw. Resolve engine constraints
before asking for polished animations, especially the held opponent during spin.

## 4. Send a concrete Blender animation handoff

Deliver `jack-animation-starter.zip` containing the fitted `.blend`, front/side
references and a short action/marker sheet. The file should already contain
named placeholder Actions, useful starting poses and the three head displays
for preview. The user opens this file directly; no importing or rig setup is
required. Supply separate preview helpers for the head swaps and trajectory so
the animator need not key unsupported visibility or world travel.

Use two return batches:

1. **Character motion and signature moves:** `JACK_IDLE`, `JACK_WALK`,
   `JACK_RUN`, a full editable jump sequence, `JACK_HEAD_TOSS`,
   `JACK_PUMPKIN_BURST`, `JACK_FRIGHT`, and `JACK_THROW_F`. Mark takeoff/apex/land,
   projectile release/head return, launch, hit windows and throw release.
   Ground/air and jump-state clips can be derived from these Actions.
2. **A attacks:** punch jabs, dash attack, forward/up/down tilts, three smashes
   and all five aerials, with short landing poses where needed. Mix long kicks
   with sweeping punches. Begin with one forward-tilt/smash source and derive
   angle variants where the native action table requires them. Add dash/stop/
   turn joins from the accepted locomotion. Get-up and ledge attacks may retain
   native motion initially; list them explicitly as inherited in the handoff.

All Actions use the supplied rig at 60 FPS. Animate bone rotation and allowed
pelvis movement, keep world travel in the game, close loops at their endpoints,
and retain marker names. Preserve rig/rest/object transforms and the hidden
compatibility bones. Bake any authoring constraints before return. Save named
Actions with fake users so Blender retains them.

Return a `.blend` with the finished Actions. Import only the requested Actions
into the canonical source, as Boris's locomotion/taunt imports did, checking
the matching rig and preserving existing meshes/materials/accepted Actions.
Bind and export them through `animation_sources.json`. Marker changes update
generated move timing; the animator does not edit assembly or generated binaries.

**Mac contingency:** the same starter `.blend` and short instructions work on
the Mac using matching Blender 5.2.x. The PC can handle fitting, export and build.
If a particular local Blender operation fails later, transfer the fitted source
and exact authoring script for that operation, then continue from the returned
file. Do not move the ROM build or introduce a second asset pipeline merely to
animate on the Mac.

## 5. Integrate, validate and deliver

Build after each returned batch, exporting the model, animations and generated
move data together. Keep native InputDelay, normal fighter lifecycle and
package-local resource repairs. Give Jack his own displayed name and a simple
portrait derived from the finished model; bespoke voices, extra costumes and
additional effects can wait.

Run focused Python format/contract checks, Blender rig/pose/export checks, and
compiled-ROM checks against the captured ROM's matching symbols. Check head
display restoration in both facings, projectile release/cleanup, Up B ground/air
transitions and ledges, Fright reach, and throw attachment/release with different
opponent sizes. Check the broader ordinary fighter lifecycle as well. Use
rendered previews to fit hitboxes to punches, feet and the enlarged head.

Deliver the editable source, reproducible package/build command, previews and
an immutable ROM/symbol pair with hashes and a short manual checklist. The user
runs the emulator and checks feel, readability, recovery and interruptions.
Report offline verification separately from those live results.

The starter, returned animation integration and bouncing-head gameplay pass are
complete. The [PC performance and voice pass](skellington-performance-2026-11-22.md)
takes over the animations and announcer work previously assigned to the user.
It provides the current editable source and ROM without requiring Mac work.
The [earlier polish handoff](skellington-polish-2026-11-22.md) remains a historical
animation-kit checkpoint.
