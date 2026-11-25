# Jack Skellington character plan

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

The next implementation deliverable is the **fitted, exportable Jack starter**.
There is no animation work for the user until that concrete file is ready.
