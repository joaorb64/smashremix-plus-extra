# Character work log

## Current state

- Date: November 25, 2026.
- Branch: codex/character-consolidation.
- Character consolidation: 60e548c. Gengar working checkpoint: 95817f8.
- Latest user correction: Scorpion and Sub-Zero procedural bodies are rejected.
  Visual replacement now takes priority over additional moves. Selected sources
  are MK4 N64 Scorpion (Models Resource asset 348275, BillyGaming964) and MKX
  Mobile Sub-Zero (Klassic; asset 296712, Ecelon). Preserve the committed move,
  audio, rig and Action work while fitting actual source geometry and textures.
- Both selected pages and their normal ZIP links were inspected. Both download
  requests returned Cloudflare HTTP 403. Local browser use is disabled; no
  challenge or setting was bypassed. A search of Downloads, Desktop and these
  characters' local artifacts found no matching source archive. No replacement
  mesh has been imported. Ignored download diagnostics are under
  artifacts/scorpion/source/models-resource-requested and
  artifacts/subzero/source/models-resource-requested. Obtain the two ZIPs, then
  inspect source-versus-fit front/side previews before accepting the visual pass.
- Existing-fighter feedback is recorded in CHARACTER_PRIORITIES.md. New fighter
  ideas and build passes go in the separate NEW_CHARACTERS.md list.
- Workflow: simple delegated tasks, disjoint file ownership, one heavy job at
  a time, and saved checkpoints. The earlier launcher/scheduler proposal is
  superseded by the user's preference.
- Latest continuation: user requested more development and watchable animation
  GIFs. First Scorpion spear/pull/callout and Sub-Zero ice-shot/freeze passes now
  have saved animations, compiled candidates and focused offline verification.
  Gengar/Blitz existing animations, both new casts and Scorpion's encoded voice
  have watchable previews; see docs/animation-previews.md. Heavy jobs took turns
  through the shared lease and are released. Gameplay acceptance is still manual.

## Latest completed step

Recorded eight new fighters in user order: Scorpion, Sub-Zero, Dr. Mundo,
NBA Hangtime Dennis Rodman, Zangief, Cú Chulainn, Achilles, and Ludwig von Mises.
Preserved the complete Cú Chulainn ranked table and design notes in
docs/cu-chulainn-concept.md. Achilles's damage-based strength/anger, spear charge,
shield reflection, and Marth-inspired A-attack direction are recorded.

Iconic moves/taunts/audio are required identity work. Scorpion's Neutral B must
be the spear pull with his signature callout; Sub-Zero must shoot ice. Pending
signature moves are not represented as completed donor defaults.

## Active first passes

- Scorpion: editable original temporary yellow/black ninja, 1,112 triangles,
  75,624-byte native model and preserved native26 rig. Ground/air Neutral B now
  uses saved 56-tick cast/retract Actions (release12/retract28), native spear/rope,
  bounded native-hitstun drag and a recorded callout. Seven source/resource
  checks, thirteen captured-ROM callback checks, native CRC/boot/resource/audio
  audit pass; see docs/scorpion-validation.md. Pull checks cover all four ports,
  both facings, near-vertical contacts, hitlag, interruption, newer hits/capture,
  KO/owner replacement, shields/stage/reflect/absorb and allocation failure.
  The original source archive remains challenged; no source rip is claimed.
  Manual gameplay, animation/rope alignment and feel remain pending.
- Sub-Zero: editable original temporary blue/black ninja, 860 triangles,
  67,136-byte native model and preserved breathing idle. The first custom Neutral
  B now has ground/air 44-tick casts, release at16, a resident native ice crystal
  projectile and real shared freeze/thaw integration. Sixteen focused package/
  data/install/compiled callback checks and captured ROM/CRC/residency audit pass;
  see docs/subzero-validation.md. Source archive remains challenged. Manual
  gameplay acceptance remains pending.
  Pinned `smashremix/src/Damage.asm` maps element 0x5 to NORMAL in its damage
  handler table and calls ice mostly unfinished/removed. Follow-up inspection
  found the existing shared `extra_imports/Freeze.asm` hook, which implements
  actual freeze/thaw, immunity, mash escape and cleanup. The ice projectile
  should use that existing contract, verify its scoped inclusion and threshold,
  and preserve lifecycle handling rather than duplicating the status system.
  Initial cast previews exposed Action evaluation accumulating during IK bake;
  authoring now solves detached poses before keying, checks identical endpoints
  and planted feet, and preserves geometry/rest rig/old idle. Accepted GIFs are
  in artifacts/subzero/previews/20261125-232211; earlier231823 GIFs superseded.
- Dr. Mundo: actual pinned League source SKN and four textures acquired via
  CommunityDragon, with material/visibility metadata. Reproducible fetch and
  identity manifest are in scripts/drmundo; sources remain in ignored artifacts.
  Editable actual-source conversion and matched native export are complete:
  2,130 triangles, 169,816-byte model. Six checks pass; the scoped ROM, source
  hashes and captured CIC6103 checksum are verified. See
  docs/drmundo-validation.md. Rough anatomy/seams/clothing, manual gameplay and
  custom bonesaw/regeneration/acting remain pending.
- Zangief: actual OBJ/MTL/BMP archive acquired and extracted from CadNav. Source
  page/readme and hashes retained; exact game/ripper remain unverified. Native
  conversion and idle are exported: 1,894 triangles, 125,728-byte model. Six
  checks and the captured scoped ROM/SHA/CIC6103/native-boot audit pass. See
  docs/zangief-validation.md. SPD/lariat and manual gameplay remain pending.
- Rodman: genuine original Hangtime heads and eight hair colors are decoded
  and inspected. Original basketball body with genuine head textures exported
  at 1,744 triangles, 111,296-byte model; editable packed scene is preserved.
  Six checks and scoped ROM/SHA/CIC6103/source checks pass; see
  docs/rodman-validation.md. No Hangtime 3D mesh is claimed. Manual gameplay,
  basketball mechanics and custom animations remain pending.
- Cú Chulainn: original Irish-warrior source, visual spear/shield bound to own
  native26 rig, matched model/main/idle exported. 1,416 triangles, 77,584-byte
  model; seven checks and scoped ROM/SHA/CIC6103/native-boot audit pass. See
  docs/cu-chulainn-validation.md. Visual props are not weapon mechanics; the
  ranked attacks, chariot Down B, visual refinement and manual gameplay remain
  pending.
- Achilles: actual gamekorp CC0 warrior body/texture fitted to native26, with
  authored spear/shield; 2,383 triangles, 165,520-byte model and packed editable
  scene. Seven checks and scoped ROM/SHA/CIC6103 checks pass; see
  docs/achilles-validation.md. Source has no rig/motions and is independent art,
  not a SMITE/Troy rip. Custom damage strength/anger, reflection, charging spear,
  A attacks and manual gameplay remain pending.
- Mises: original suited older figure follows the inspected historical portrait.
  The book is a reversible visual prop, with no invented canonical attack or
  taunt claimed. Parent profile review caught an oversized pointed nose; a
  guarded saved-scene edit shortened/blunted it while preserving body/book,
  rig and idle. Matched export and identity art were regenerated. Final model:
  1,249 triangles, 75,368 bytes; eight checks and the corrected scoped ROM/SHA/
  CIC6103/native-boot audit pass. See docs/mises-validation.md. The first capture
  is explicitly superseded; only the corrected candidate is the current build.
- Parent owns roster notes, shared integration, and commits. All eight new
  model baselines now have editable sources, matched native resources, focused
  offline checks and captured scoped builds. Heavy slots are released. No
  combined-roster ROM or live gameplay acceptance is claimed by these scoped
  builds. Each build's fighter ID applies only to its selected fighter set.
  Mises's appearance/model scout is saved in docs/mises-source-scout.md; one
  historical portrait acquired and inspected, no full-body mesh acquired.
  No site challenge or disabled browser
  setting is bypassed.

## Shared scoped-build repair

The pinned local Remix source assumes Gengar is present in recolor, costume,
charge-table and other native hooks. The appender now omits only recognized
Gengar table/recolor additions when his package is absent, disables comparison
loads with a non-fighter immediate while preserving instruction/delay slots,
and omits the Gengar-only costume callback. It never defines a fake fighter ID
or indexes a table with that immediate. Selected Gengar sources are preserved
exactly; unfamiliar optional references fail explicitly. Five focused checks
pass, including assembled dispatch and layout comparison. Both new scoped ROMs
build. The canonical submodule and existing fighter packages were not edited.

## Existing character notes

Recorded the Gengar Lick visual issue, upward-movement idea, movement polish,
and punch direction; four NFL Blitz team jerseys; Boris A-attack concerns and
kick idea; and Skellington's curled-hill entrance concept. An independent
read-only subagent checked that the notes preserve uncertain ideas and do not
invent extra specifications.

Checked extra_characters/Skellington/audio_sources.json: battle voice clips
come from Kingdom Hearts (PS2); the name announcement uses synthetic Microsoft
Mark speech. No voice replacement was requested.

The existing four character asset packages have not been changed by these new
first-pass packages and scoped-build repairs.

## Next action

Obtain the two exact user-selected model archives and replace Scorpion/Sub-Zero
proxy bodies first. Compare the source and fitted front/side views, preserve
saved animations and move work, and export model/animation/move data together.
Recheck the affected package and signature-special builds after replacement.
The eight model baselines and first two signature-special checkpoints are saved.
User-run Scorpion/Sub-Zero selection, ground/air Neutral B, contact/miss/shield,
interruption and lifecycle checks are next for live acceptance. Continue clear
offline work in parallel with feedback after the requested visual correction:
Dr. Mundo's bonesaw/regeneration pass follows in the custom-move order.
Preserve clear source/proxy labels and
distinguish pending iconic mechanics from inherited baseline behavior. Keep
expensive programs serialized. Existing-fighter fixes remain in their priority
file; Gengar's extra red Lick structure is a concrete visual bug, while who should
move upward needs clarification before that separate change.

For each implemented task, add changed files, verification, source commit,
remaining manual checks, and the next action here. Keep verbose logs and
build evidence under ignored artifacts.
