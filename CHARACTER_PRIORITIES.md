December11 full29 R6 test checkpoint: Bomberman owned69/Wait-IDLE repair and
Zangief's native capture attachment fix are included. All79 stability checks,
126-fighter sizing,641-GC capture/release/cleanup and complete physical ROM proof
pass. See docs/near-completion-rom-r6-20261211.md. Hardware/full-match acceptance
remains open; Cu Chulainn/Scorpion private finishing work continues in two slots.

# Character priorities

These are Jack’s observations from playing. Keep his suggested fixes tentative where he was unsure. Reproduce crashes and possible stage corruption first. His latest finishing requests include Cú Chulainn’s idle, hurley, spear and appearance, and Achilles’s recovery and anger cues. [Current ownership](docs/agent-worklog.md) · [Local test build and known issue](README.md#local-playtest) · [New character briefs](NEW_CHARACTERS.md)

The December 9 playtest did not identify the exact ROM. A later test reproduced a specific Zangief grab fault on R5. See the [build note](docs/near-completion-rom-r5-20261211.md) for the R5 and R6 results. The dated observations below preserve what the player actually saw.

## Bomberman

December 16 R14 playtest

Jack clarified the wick sits straight on the tilted bomb. R14 rotates the complete shell and fuse. Running A slides, grounded and aerial Up B lead into his animated fall, and all three smashes have updated reach. [Playtest ROM](Playtest/EXTRA29-20261216R14-BOMBERMAN-SRAM96.z64) · [Move and build evidence](docs/bomberman-run-jet-and-bombs-20261216.md)

December 15 playtest follow-up

[R11](Playtest/EXTRA29-20261215R11-BOMBERMAN-SRAM96.z64) repairs the running-reversal crash and contains the larger planted bomb, the stage-clear dance and normal-speed aerial landings. R9's fall and double jump carry forward. [Build evidence](docs/bomberman-stage-clear-20261215.md)

[R8](Playtest/EXTRA29-20261213R8-BOMBERMAN-SRAM96.z64) fixes R7's exact null
translation crash path, seats grounded bombs, widens grabs and strengthens
throws, and adds the CSS pose/announcer. It passes79 full-roster checks,126
sizing,23 callbacks, the null guard and native impact/kick/timed-self-hit tests.
Live confirmation remains required. [R8 evidence](docs/bomberman-followup-20261213.md)

- [ ] **Playtest direct run reversals on R11.** Jack saw PC 800D8C58, address 0x1C. R9 reproduced it on the first opposite stick input. R11 restores the missing motion joint and its skid. Hold right until running, snap left, then snap right again.
- [ ] **Confirm R11 ground contact in a match.** Jack repeatedly saw a gap after placing Down B. R9 drew the bomb 46 units above the sampled floor. R11's larger mesh intersects the floor on its first full ring. Try a flat platform, then a sloped section.
- [ ] **Revisit the kick.** Jack reported that kicked bombs lose speed and
  explode too soon. Compare kick travel and the fuse time left on a freshly
  placed bomb with one that sat on the floor first.
- [ ] **Check the stage-clear dance in both places.** Select Bomberman, then taunt in a match. R11 uses the spin, soft landing, tilted helmet and happy eyes from Jack's reference.
- [ ] **Check recovery after down-air and neutral-air.** R9 could hold the landing for about 11.7 seconds. Both R11 landing routes return to idle after 12 ticks.
- [ ] **Playtest ordinary fall and the movement around it.** Jack described
  the descent as stock-looking. Check walking off a ledge, a regular jump,
  the double-jump flip, holding down to fall faster and touching down.
- [ ] **Check grab reach and throw feel.** Catch radius is65 instead of30;
  forward/back force is105/65 and110/70. Native catches at the wider spacing,
  damage, release, detachment and substantial travel pass in both directions.
  Live comfort and range still need a match check.
- [ ] **Review the character-select presentation.** Select pose4 now uses the
  owned taunt. R8 also binds a16kHz synthetic “Bomberman!” call as FGM`0x0609`;
  the compiled sample/book and non-silent decode pass. Listen for the actual
  mixed announcer and check the pose. This is not a recovered original recording.

- [ ] **Investigate possible explosion-related stage corruption.** Hyrule
  Castle appeared to glitch around bomb explosions. R7 native Castle impact and
  timed-fuse lifecycles complete without an item/stage memory fault. This does
  not render the N64 GPU; repeat the visible check on R8 before closing it.
- [x] **Make the bomb itself look about twice its current size.** R7 doubles
  the mesh radius30→60 at unchanged fuse/camera scale, with matching collision
  clearance. Thrown and grounded comparisons are reviewed.
- [x] **Fix kicked bombs passing through fighters.** Kicked bombs now detonate
  on fighter/shield contact and preserve their remaining fuse. The enlarged
  bomb's vertical kick reach is corrected too; the genuine native DownB source
  event and full-roster fighter-impact tests pass.
- **Neutral B progress.** R6 throws made contact; R7 preserves that path and
  applies one12-percent explosion hit on contact. Ground detonation and blast
  damage also pass native lifecycle checks.
- [x] **Give Bomberman a natural idle and smooth out his movement.** R7 adds
  an authored ready/breathing idle, coordinated ready-pose endpoints and modest
  dash/run speed reductions54→50 and44→40. Live preference remains Jack's check.
- [x] **Improve running and jumping fluidity.** Eleven movement clips are
  refined. All193 bound resources plus reference clips were rendered in the
  audit; loop and takeoff/landing joins were corrected and reviewed. Live feel
  remains open; see [the finishing evidence](docs/bomberman-fight-ready-20261212.md).

## Zangief

- [ ] **Reproduce and fix the reported gameplay crash.** December 9: the game
  crashed while playing Zangief; the user thinks Neutral B triggered it. Treat
  Neutral B as the first reproduction path, with the exact move/conditions
  still unconfirmed. Earlier offline move checks do not close this report.

## Dennis Rodman — NBA Hangtime

- [ ] **Correct the Hangtime likeness.** November 27 user feedback rejects
  the current look; use the attached green-haired Rodman screenshot, including
  its white uniform with broad red panels, athletic proportions and original
  photographed shading. [The source follow-up](docs/rodman-visual-correction.md)
  now has 238 original arcade body frames decoded in both Chicago palettes
  (476 PNGs), with original Rodman heads/flesh and white shoe colors. The local
  USA N64 ROM was located and identified read-only; its sprites were not decoded.
  November28: the revised photographic source and all eight source/packed
  movies passed offline review. The matched63-file candidate is installed with
  a complete62 backup; canonical-only export reproduces every byte. It preserves
  the rig, basketball moves and seventeen source references. Full1780 geometry
  and grounded sole checks pass without relaxed bounds. Fresh081437 now passes
  all34 distinct checks,15resources/12bindings, native10784-byte heap and boot.
  User likeness/gameplay acceptance remains pending.
  The source29 crouch Down/Wait/Up and low-hand DTilt now pass840 source/packed
  quarters with nine exact joins. All852 raw frames,16 GIFs and32 complete
  source/packed front/side boards are reviewed. Source29 native20/matched75
  wiring is in progress; the qualified63 package remains installed. Fresh V15
  entry40, stale4, AV3/effect5 controls and native243 smoke pass after the
  original landing-device boundary was isolated. The same-helper full1690
  replay reached its7200s limit after1252 passing rows;438 remain unproved.
  The owned tree and lease closed. A fresh same-helper full replay has a
  14400s bound and separate output prepared; no partial-row union is allowed.
  Full completion, matched75 install/repeat and fresh compiled/public
  qualification are pending.
  Neither smoke nor a partial replay qualifies75.

  December7: complete source33-V2 source/packed852 RAW frames and16 movies pass, but visual acting is held for high elbows and weak DownTilt body drive. An isolated lower-elbow V3 passes unchanged full840 and80 contacts, yet overfolds its guard; one intermediate V4 source study is underway. Canonical63 and native/install gates remain protected. See [the critical movie review](docs/rodman-defensive-movie-review-20261207.md).

  December8: the later source33-V7 closest-anchor study resolves the held
  transition acting and passes fresh full840/previews, two matched active20
  exports and native entry40. The later full1690 stopped on an incorrect
  floor/edge fixture classification; it does not qualify the character. The
  corrected native floor/edge closure now passes fresh focused40, entry40 and
  smoke243. A fresh complete1690 with that same closure remains pending;
  there is no current full replay job. Source29 evidence remains historical,
  and no partial-row union is used. Canonical63 remains unchanged;
  public75/compiled capacity and user likeness/gameplay acceptance are still pending. See
  [the current source33 gate](docs/rodman-source33-native20-20261208.md).

## Gengar

- [ ] **Clean up Down B Lick.** The main tongue is a good starting point, but
  an extra red structure appears from the middle of the face alongside it.
  Find and fix that visual problem while preserving the working part of Lick.
  November 26 offline correction: omitted the disconnected 16-triangle mouth
  cavity from the presentation display, retaining the exact 38 tongue triangles.
  All 145 checks and the scoped 165-resource build audit pass; the corrected
  packed-animation preview was inspected. User-run gameplay acceptance remains
  pending. See [Lick evidence](extra_characters/Gengar/LICK_STATUS.md).
- [ ] **Launch the opponent upward with Lick.** On November29 the user
  clarified that the opponent should move upward. A scoped90-degree launch
  correction is encoded, preserving Gengar's own momentum/jumps, damage12,
  base40, growth80 and the existing hit window. Exactly eight payload bytes
  and two receipt hashes change; all12 focused decoder/native-callback checks
  and all149 current Gengar tests pass. The fresh all28 stability ROM includes
  this change and passes59 matched controls; manual launch feel remains pending.
  See the active work log for the immutable build and emulator profile.
- [ ] **Make movement more fluid.** The kite-like, ghost-like changes helped,
  but Gengar still feels solid, blocky, and stiff. Investigate jump posing and
  leg bend/movement, turning and swiveling, direction changes, and transitions
  from stopped to running. These are possible places to improve the animation;
  the user has identified the feel problem, not its exact cause or solution.
  Preserve the successful floating/ghost direction.
  November 26 source pass adds restrained hip/knee/ankle arcs and separate
  trailing delays in 19 locomotion clips. Strict 161-clip audit and 18 focused
  checks pass; run/lift contact sheets were inspected. Physics and the other
  142 clips are unchanged. All 149 checks and the scoped 165-resource rebuild
  pass; user-run feel review remains pending;
  see [the pass notes](extra_characters/Gengar/FLUID_LEG_STATUS.md).
- [ ] **Explore punch-focused A moves.** Move away from the inherited Mewtwo
  A attacks toward punches. The visual inspiration is a blue/ice punch from
  one or both fists, as the user remembers from the anime. Exact move slots,
  which fist, and elemental behavior have not been decided.
  November26 exploration now has reviewed24-tick single-right and36-tick
  alternating-punch studies in an ignored editable copy. All184 existing
  Actions and262 protected source/package files remain exact. Actual paw
  clearance and fixed old/new views were checked after rejecting an earlier
  silhouette-obscured attempt. Native bindings and elements remain unchanged;
  see [motion studies](extra_characters/Gengar/PUNCH_PROPOSALS.md).

## NFL Blitz

December 11 playtest. Jack says Blitz is looking better and likes his running attack. Preserve that attack while exploring changes to the specials.

- [ ] **Give the Down B tackle a visible push-off.** In Jack’s description the feet drop and slide back, then the player travels forward so suddenly it looks like a teleport. Watch the grounded tackle from the side. The feet should plant and drive the player forward into the leap.
- [ ] **Check the frozen pose on down input.** Blitz appears to freeze in one pose when Jack presses down. Watch him enter, hold and release down to identify where the motion stalls.
- [ ] **Try a slightly lower jump and, separately, a slightly slower run.** Blitz’s vertical leap looks unnaturally high to Jack. Compare a shorter leap at match speed. The running-speed change is a tentative option.
- [ ] **Smooth the punch followed by an abrupt dip.** Jack saw this with Down A or rapid A presses. Try each input separately and watch which animation follows the punch to see whether the moves are paired correctly.
- [ ] **Explore alternatives to throwing footballs on Neutral B.** Jack has two ideas. One is a forward charge carrying the ball with a stiff arm. The other moves the current Down B tackle to Neutral B and gives Down B a defensive spin like the one in *NFL Blitz*. In that version, the spin works from a standstill, carries existing momentum when moving, deals zero damage and gives brief invulnerability. Move slots and timing are open.

- [ ] **Refine movement naturalness.** December 9: many animations look good,
  and the Down B spear tackle looks good in particular, but movement feels
  wonky/unnatural, including around that tackle. Review motion, transitions
  and movement timing together while preserving the successful animation
  direction. The exact source of the awkwardness is not yet identified;
  this is a refinement request, not a specified physics change.
  December 9 finishing pass now installs six appended movement takes: dash,
  braking, fall/special fall and both landing variants. The original86 Actions,
  successful tackle, physics, model and four uniforms remain protected. Full
  source/decoded review, a fresh83-output public export, all ten offline
  verification groups and twelve direct native status cases pass. Actual
  scheduled tackle entry/return is the next pass; live movement feel remains
  pending. See [the finishing checkpoint](docs/blitz-owned92-movement-checkpoint-20261209.md).
- [ ] Add alternate team jerseys/colors for the **Chicago Bears**, **Miami
  Dolphins**, **San Francisco 49ers**, and **Dallas Cowboys**.
  November 26 source pass installs the four exact pinned NFL Blitz 2000 arcade
  atlas sets, matching stock palettes and valid CSS/team routes. Front/side
  lineup inspected; 19 focused checks and all 29 source hashes pass. Geometry,
  rig and 86 Actions are preserved. Scoped build and all ten verification
  groups pass (77 resources and 18 captured gameplay checks);
  manual costume cycling remains pending. See [uniform notes](extra_characters/Blitz/UNIFORMS.md).

## Boris

- [ ] **Fix the twisting body on character select.** In the December 11 playtest,
  Jack saw Boris’s lower torso rotate the wrong way relative to his head.
  Watch the whole selection animation and check the hips, chest and head turn
  together naturally. Also check the previously reported final facing direction.

- [ ] **Revisit the regular A attacks.** Some attacks feel awkward after the
  Slapper work. Explore using more kicks for regular A moves; this is a
  direction to investigate, not a finalized replacement moveset.
  November 26 exploration produced reviewed front-kick and low-sweep motion
  proposals in an ignored scene copy. Installed gameplay/source are unchanged.
  The current jab dips almost as deeply as the low tilt; the front-kick option
  keeps its torso steadier. Slot/timing choice is pending; see
  [the proposals and exact preview paths](extra_characters/Boris/KICK_PROPOSALS.md).
- [ ] **Keep room for more playtest feedback.** Boris feels odd in other ways
  the user cannot yet identify. They want to play more before specifying those
  problems. Do not invent extra fixes from that observation.

## Jack Skellington

December 9: the user says Skellington is looking good overall and requests
minor movement/recovery refinements. Preserve what is working.

- [ ] **Slow his movement down a little.** He zooms around unnaturally fast.
  The user suspects inherited Captain Falcon speed, but that cause is unverified.
  Review the actual movement settings and make a modest speed reduction;
  no exact target speed was specified.
- [ ] **Make the jump feel more natural.** Its animation still feels stock
  and unnatural. Review the jump posing and motion in gameplay.
- [ ] **Review possible excessive jump height.** The user thinks he may jump
  a little too high, but is uncertain. Treat height as a tuning question for
  review rather than a confirmed requirement to reduce it by a fixed amount.
- [ ] **Separate grounded and airborne Up B vertical movement.** When started
  on the ground, Up B should stay grounded with no upward movement. When started
  in the air, it should move him upward for recovery. The user compares this
  ground/air distinction to Link's Up B; preserve that distinction without
  assuming the rest of Link's move is requested.

- [ ] **Explore a curled-hill entrance.** Inspired by the iconic shot the user
  associates with *Jack's Lament*: Skellington walks along the winding/spiral
  hill as it unfurls, then enters the fight. Investigate what can fit the game's
  entrance; the exact staging and feasibility are still open.
  November26 reviewed study has a60-tick unfurl/strut and exact current-entry
  endpoint, with two timed GIFs. All97 canonical files and65 original Actions
  remain exact. It is an uninstalled thin-ribbon prop study; steep-crest foot
  contact, final staging/native camera and separate-resource runtime work remain
  open. A further uninstalled v3 study now fixes the measured crest contact:
  exact leg IK and actual boot/surface support preserve all65Actions/97protected
  files, with negligible source residual and packed boot/hill clearance within
  the unchanged2native limit. All52 rendered frames/two GIFs and61-frame native
  body proof pass. A separate prop-buffer lifecycle prototype passes; native
  resource binding, display integration and camera staging remain subsequent
  gates. A diagonal option is being studied separately. See
  [entrance study and previews](extra_characters/Skellington/ENTRANCE_STUDY.md).
  Latest user feedback (forwarded November26): the study is getting close,
  but the hill curls backwards. Make it curl **forward** and disappear **down
  and inward**. Tentative staging: Jack begins near the top and takes one or
  two forward steps as the hill curls beneath him. Step count remains tentative.
  Review forward walking, curl and disappearance together in timed previews
  before any installation. Preserve the working fighter and all earlier studies.
  The fuller forward-curl option is now installed as a reversible matched
  candidate after full source and packed movie review. Capture
  `20261127-024946-026-Skellington` passes 59 data and 47 native checks,
  all 68 resources / 64 animations, exact native file loading and boot/CRC.
  Routine export reproduces all 104 captured inputs byte for byte. The original
  65 Actions, fighter scene/body/profile and menu ENTRY remain intact; the hill
  uses a separate saved scene and resource. Live GPU/camera and game-start
  acceptance remain pending. See [current evidence](docs/skellington-entry-validation.md).
- [x] **Check the current voice source.** The recorded attack, hurt, and KO
  clips are from *Kingdom Hearts* on PS2. The "Jack Skellington!" name call is
  synthetic Windows speech using Microsoft Mark. These are the sources recorded
  in [the package audio manifest](extra_characters/Skellington/audio_sources.json),
  rather than a movie audio extraction. No voice replacement was requested.

## Dr. Mundo

- [ ] **Use classic, pre-rework Mundo as the main costume.** Follow the user's
  four supplied November 26 reference images, especially the older model in
  photos 2 (left) and 4: exaggerated purple muscles, spiky black hair, a large
  goofy face and tongue, torn white clothing, dark shorts and chunky footwear.
  Local references: `artifacts/drmundo/classic-reference-20261126/`.
  Favor the older cartoony proportions and personality over the current modern
  League model. **Omit the syringe in his back.** Find suitable classic source
  mesh/textures before replacing the current actual-source model; preserve his
  native rig, authored Actions and matched exports.
  November 26: actual patch11.11 classic geometry/diffuse are installed after
  source/fitted front/side and posed review; the112 syringe faces are omitted.
  The accepted calibrated-rest-v4 model is5295 native triangles with a matched
  159-resource inherited bank and owned shield poses. Corrected boot trajectories
  and1800-pose shield hurt coverage pass. Fresh scoped runtime/build,168-resource,
  214-route and actual native allocation verification pass; live visual/gameplay
  acceptance remains pending. See
  [classic source review](extra_characters/DrMundo/CLASSIC_SOURCE.md).
  November28 fresh203135-063461 qualifies142 distinct offline checks,
  complete265 physical inputs,221 resources and both98-fighter51,488-byte heaps.
  All12 menu initializers/1032 body observations, air8, taunt6, HUD6 and boot
  pass. ROMbb2e7493/ID4D/CRC056DEBBC-A1561A47; live/GPU review is still pending.
- [ ] **Optional modern alternate costume.** Keep the current modern look as an
  alternate only if straightforward. Classic Mundo is the required main look;
  the alternate is a convenience, not a prerequisite.
- [ ] **Make the cleaver throw read as a natural one-arm throw.** User feedback:
  both arms moved, while the arm holding the cleaver did not make a convincing
  throwing action. Give that arm a readable windup, forward release and
  follow-through; keep the other arm's balance motion restrained. Review both
  ground and air animations and preserve projectile timing/mechanics unless a
  specific synchronization correction is needed. Live review remains manual.
  November 26 offline pass adds right-arm windup, elbow lead, wrist release and
  follow-through while keeping the free hand low. Both saved clips, inspected
  side/three-quarter previews, scoped build and captured move/resource checks
  pass; user-run feel/release review remains pending. See
  [the current candidate and evidence](docs/drmundo-validation.md).
- [ ] **Hide the held cleaver during projectile flight.** December 9: throwing
  creates a second cleaver while the original remains visible in Mundo's hand.
  Synchronize the held prop's visibility with release and its later return;
  review both ground and air throws so the duplicate is gone.
- [ ] **Animate the airborne cleaver's spin.** The thrown cleaver travels but
  appears stationary in orientation, without rotating or spinning. Give its
  flight readable rotation and review it together with the hand release.
- [ ] **Replace/rework the unclear Down B.** The user sees several seconds of
  strange animation with no apparent effect. Proposed replacement: a circular
  fire ring spinning around Mundo like a hula hoop, damaging nearby opponents
  while also damaging Mundo, inspired by his League move. Preserve this as a
  proposed direction; activation, duration, self-damage, damage ticks and
  balance are not specified. Clarify those choices before implementing them.
- [ ] **Check missing or ineffective Up B recovery.** The user recalls having
  no Up B, but was uncertain. Verify availability, visible action and recovery
  behavior before deciding what needs repair or replacement.
- [ ] **Review general animation naturalness.** Mundo still looks unnatural;
  additional animation refinement may be needed. The cleaver and special-move
  issues above are the concrete concerns from this playtest.

## Scorpion

December 11 playtest. Jack says Scorpion’s body looks better. Move quality is now his priority for this fighter.

- [ ] **Make grounded Neutral B reach Kirby.** The spear visibly travels over Kirby’s head and misses. Reproduce with the two fighters on level ground. Check the visible spear path, contact and pull against Kirby and a taller opponent.
- [ ] **Review the full moveset against Scorpion in Mortal Kombat.** Jack finds the attacks stiff and unlike the source game. Compare how Scorpion sets up, strikes and recovers across his normals, aerials and specials. Watch how each flows back into movement at match speed.

November 29 user playtest feedback:

- [ ] **Restore the missing lower legs.** The lower legs do not appear in
  character select or during gameplay. Treat this as a serious structural
  defect and verify the correction in both contexts.
- [ ] **Fix the head appearance.** The user reports that the head is messed
  up. Diagnose the visible structural problem and review the corrected head
  in character select and during gameplay.
- [ ] **Fix Neutral B spear hit behavior.** The move plays its animation but
  does not hit enemies or appear to do anything else. Diagnose the projectile
  and hit behavior and restore the intended spear hit/rope pull. Prior offline
  checks and builds do not resolve this reported gameplay failure; user-run
  opponent contact and pull verification remain required.

December 9 additional user playtest feedback:

- [ ] **Restore a visible idle pose and running animation.** The user reports
  no idle pose and no running animation. Verify actual in-game pose/bindings
  and transitions rather than assuming authored clips are displayed.
- [ ] **Investigate absent or very limited jumping motion.** Jumping did not
  read properly in the playtest. Establish whether this is missing animation,
  limited movement/recovery behavior, or both before choosing the correction.
- [ ] **Revisit the overall appearance.** Scorpion still looks badly wrong and
  needs substantial visual/animation work. Keep the earlier head/lower-leg
  defects open for comparison and verify the displayed fighter in gameplay;
  prior offline evidence does not establish user acceptance.

## Cú Chulainn

- [ ] **Give him a natural idle.** December11: the user sees an upright,
  unnatural standing pose. Verify the actual selected Idle resource, then add
  a grounded ready stance with restrained breathing and weight shifts. Review
  the loop and joins into attacks, movement and entrance in the game view.
- [ ] **Make the hurley bash a committed club swing.** The current motion feels
  timid. Use a clear wind-up, torso/hip drive, a substantial club/golf-like arc
  and follow-through. Keep the existing input and verify that the weapon path,
  contact timing and hit geometry agree with the new acting.
- [ ] **Improve readable character detail.** Refine face features, muscles and
  clothing using the selected source actor and textures, with front/side and
  game-scale review and the native resource budget retained.
- [ ] **Give the shield a stronger Gaelic design.** Explore the user's
  triquetra/triple-spiral ideas in reversible previews. These are design
  directions, not a settled exact motif or an instruction to change its move.
- [ ] **Smooth the spear throw.** The user says the existing move otherwise
  works: improve fluidity through preparation, release and recovery while
  preserving its current gameplay behavior. Check the spear/hand release and
  animation joins together.
- [ ] **Clarify Neutral B's function and distinguish it from neutral A.**
  December 9: the user cannot tell what Neutral B does. It appears similar to
  the A attack but with less reach, holds him in place, and may be chargeable.
  Verify whether charging actually exists, whether holding increases power,
  and how release works; then make the intended behavior and payoff readable.
  These are open playtest questions, not confirmed charge mechanics or an
  instruction to add charging. Review reach and presentation against neutral A
  after establishing the current behavior.

## Achilles

December 11 user playtest feedback:

- [ ] **Make Up B stronger.** The user wants a stronger Up B; the exact tuning
  target (recovery lift/reach, attack power, or both) remains unspecified.
- [ ] **Give his movement an overall fluidity pass.** He needs to move a little
  more smoothly. Review animation and transitions; no specific physics change
  was requested.
- [ ] **Add an idle animation.** Give him a readable authored idle in gameplay.
- [ ] **Make growing anger more expressive.** Preserve the red effect the user
  likes, but add more visible pulsing as he gets angrier. The current tint reads
  as merely hot rather than angry. Explore pulsing intensity and possibly color
  variation; the exact colors and rhythm are open, not a fixed palette change.
- [ ] **Clarify Neutral B and explore a stronger charge-up.** Its current
  behavior confuses the user. Make charging, release and payoff easier to read;
  charging up more is a tentative idea. Clarify whether that means a longer
  charge, more power or stronger presentation before changing its mechanics.

- [ ] **Give Down B's shield pose a stronger heroic stance.** December 9:
  the shielding pose looks too dainty. Refine its body/arm acting to feel more
  heroic and substantial while preserving the shield move's intended function.

## Sub-Zero

November 29 user playtest feedback:

- [ ] **Restore the missing lower legs.** The lower legs do not appear in
  character select or during gameplay. Treat this as a serious structural
  defect and verify the correction in both contexts.
- [ ] **Fix the head appearance.** The user reports that the head is messed
  up. Diagnose the visible structural problem and review the corrected head
  in character select and during gameplay.
