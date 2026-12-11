# New character development

Use this checklist for a character in [NEW_CHARACTERS.md](../../../../NEW_CHARACTERS.md). Follow
`AGENTS.md`, preserve the user's concept, and record tentative ideas as tentative.
The goal is a recognizable functional candidate, repeated gameplay and animation
refinement, then presentation polish and the user's fix priorities.

## Find and preserve source assets

- [ ] Search the web for the named character and game first. Prefer
  [The Models Resource](https://models.spriters-resource.com/) and relevant game
  model archives; inspect the asset page and download contents before choosing.
- [ ] Check available local source-game ROMs, asset kits, and established
  extraction tools when an archive is missing or incomplete. Keep source-game
  extraction separate from the native Smash donor used for runtime compatibility.
- [ ] Inventory mesh, UVs, textures, rig, motions, props, and available audio.
  Inspect what the archive actually contains rather than assuming a model
  download also supplies a usable rig or animations.
- [ ] Record source URL or local input, game/platform/version, asset author or
  ripper, archive/file hashes, extraction method, and any missing pieces. Preserve
  originals separately from fitted assets and credit the actual source variant.
- [ ] If the exact asset is unavailable, investigate another game appearance,
  a simpler compatible model, direct extraction, or an authored replacement.
  Keep missing optional audio/art on a follow-up list so baseline work continues.
  Clarify a fallback that changes the user's intended character or gameplay.

## Establish the functional baseline

- [ ] Create a character-owned package in `extra_characters/<name>` and choose
  a native donor whose body and engine behavior fit the design. Reuse the Boris,
  Skellington, or Blitz approach where appropriate; do not assume every model
  belongs on their 26-joint humanoid contract.
- [ ] Extract a matched native donor pair using [build.md](build.md). Establish
  the skeleton/ABI contract before fitting the mesh (`profile.json` in the
  humanoid workflow). Preserve required hidden and compatibility joints.
- [ ] Fit the mesh, textures/skin, scale, orientation, attachment points, and
  native-compatible rig. Keep an editable, self-contained authored `.blend`.
  Check geometry/texture budgets before investing in detailed animations.
- [ ] Give the character its own bindings and export entry point. Adapt existing
  code deliberately: package paths, resource IDs, offsets, bone roles, costume
  counts, and gameplay defaults must belong to this character.
- [ ] Export model, animations, generated move/event data, dependency lists,
  and config offsets as one validated set. Install the complete set together;
  do not hand-patch generated binaries or weaken shared runtime checks.
- [ ] Build a minimal candidate with idle, locomotion, jump/fall/landing,
  shield/hurt compatibility, and inherited basic combat clearly identified.
  Verify the fresh build's fighter ID, resource chains, and matching ROM/symbols.
- [ ] Supply the baseline for the user's manual selection, spawn, movement,
  and basic-combat test. Record unobserved runtime gates as pending; continue
  independent offline work without claiming the model is gameplay-qualified.

## Develop custom moves and major animations

- [ ] Turn the user's move ideas into a short input/behavior list. Cover neutral,
  up, and down specials on ground/air; Smash 64 has no side-special input.
  Prioritize the character's iconic mechanics, moves, taunts, and sounds.
  Explicit signature requests (such as Scorpion's Neutral B spear/callout or
  Sub-Zero's ice shot) are requirements; mark them pending until implemented.
  Clarify contradictory or ambiguous user requirements. For unspecified details,
  choose sensible reversible first-pass defaults, record them, and refine after
  the user plays; a complete move design is not a prerequisite for baseline work.
- [ ] Build the first custom mechanics and matching poses together: movement,
  startup, contact/release markers, hitboxes/projectiles, recovery, and return
  to normal states. Retain useful source motions as editable reference Actions.
- [ ] Replace inherited A attacks and grabs/throws in coherent small groups,
  with appropriate aerial/landing and victim/release behavior. Major movement
  transitions should support the character's silhouette and acting style.
- [ ] Repeat focused passes over specials, A attacks, and throws: mechanic
  correctness, timing, pose/readability, transitions, then balance and feel.
  Check relevant interruption, landing/floor-loss, respawn, and costume cleanup.
- [ ] Re-export the matched package after source changes. Use meaningful offline
  checks and packed-pose previews; keep rendered appearance, compiled behavior,
  and the user's observed gameplay results distinct.

## Review motion quality across the fighter

- [ ] Run the dedicated [motion quality pass](motion-quality.md) over combat,
  everyday movement, presentation, and the transitions between actions. Review
  changed groups during development and cover the full reachable kit before
  calling its motion polished. Include inherited motions and fallbacks.
- [ ] Record each action or justified group as unreviewed, needs work, or
  acceptable offline, with version-matched evidence and a specific artistic
  judgment. Identify fluidity, weight, appeal and acting problems independently;
  do not leave discovery of obvious weak motion to the user.
- [ ] Refine clear problems in coherent groups, re-export the matched package,
  and re-review affected actions and transitions. Preserve intended mechanics
  and character style. Keep missing gameplay/context evidence explicit.

## Polish identity and presentation

- [ ] Finish name/nameplate, stock icon, portrait/flash, costume colors, and
  required menu/single-player art. Check readability at actual display sizes.
- [ ] Add an appropriate announcer/name call, action/impact/KO sounds, and taunt.
  Record audio provenance; distinguish game/movie recordings, reused lines,
  and synthetic speech. Label a temporary fallback instead of implying final audio.
- [ ] Author entrance, selection reaction, victory poses, and losing presentation.
  Match props, expressions, visibility, effects, and sound timing to the Actions.
  Treat elaborate scene ideas as feasibility work before committing to a design.
  Apply the motion quality pass to these new Actions as well.

## Checkpoint and hand off

- [ ] Delegate independent work with disjoint ownership and at most two active
  workers across the entire tree. Refill each free slot with the next actionable
  task; do not end after one pair. The parent handles shared files, review,
  heavy-job turns, and commits. Keep one writer per matched character source/export set.
  Serialize Blender/export/build/expensive tests through the existing resource
  helper without nested wrappers; all characters share generated build outputs.
- [ ] Commit stable source checkpoints after useful passes. Keep ROMs, logs,
  renders, incoming archives, build trees, and editor backups in ignored storage.
  Leave short progress, evidence paths, pending gates, and the next action in
  `docs/agent-worklog.md` so another chat can resume.
- [ ] Give the user the exact candidate ROM/hash and a short manual checklist.
  The user operates Project64; compilation and previews do not establish live
  acceptance. Preserve canonical InputDelay and identify the current fighter ID.
- [ ] Add the user's resulting fixes to `CHARACTER_PRIORITIES.md`, preserving
  uncertain suggestions as uncertain, and repeat targeted refinement passes.
