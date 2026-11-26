# Character priorities

User notes from November 25, 2026. These are grouped by character, not a newly
invented ranking across characters. Keep exploratory ideas open rather than
turning every suggestion into a fixed specification.

## Gengar

- [ ] **Clean up Down B Lick.** The main tongue is a good starting point, but
  an extra red structure appears from the middle of the face alongside it.
  Find and fix that visual problem while preserving the working part of Lick.
  November 26 offline correction: omitted the disconnected 16-triangle mouth
  cavity from the presentation display, retaining the exact 38 tongue triangles.
  All 145 checks and the scoped 165-resource build audit pass; the corrected
  packed-animation preview was inspected. User-run gameplay acceptance remains
  pending. See [Lick evidence](extra_characters/Gengar/LICK_STATUS.md).
- [ ] **Explore upward movement from Lick.** The user would like the move to
  "knock him up in the air." Clarify whether this means launching the opponent
  upward or lifting Gengar himself before changing physics or knockback.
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

## NFL Blitz

- [ ] Add alternate team jerseys/colors for the **Chicago Bears**, **Miami
  Dolphins**, **San Francisco 49ers**, and **Dallas Cowboys**.
  November 26 source pass installs the four exact pinned NFL Blitz 2000 arcade
  atlas sets, matching stock palettes and valid CSS/team routes. Front/side
  lineup inspected; 19 focused checks and all 29 source hashes pass. Geometry,
  rig and 86 Actions are preserved. Full scoped build/validation is underway;
  manual costume cycling remains pending. See [uniform notes](extra_characters/Blitz/UNIFORMS.md).

## Boris

- [ ] **Revisit the regular A attacks.** Some attacks feel awkward after the
  Slapper work. Explore using more kicks for regular A moves; this is a
  direction to investigate, not a finalized replacement moveset.
- [ ] **Keep room for more playtest feedback.** Boris feels odd in other ways
  the user cannot yet identify. They want to play more before specifying those
  problems. Do not invent extra fixes from that observation.

## Jack Skellington

The user likes the character as he is. Preserve what is working.

- [ ] **Explore a curled-hill entrance.** Inspired by the iconic shot the user
  associates with *Jack's Lament*: Skellington walks along the winding/spiral
  hill as it unfurls, then enters the fight. Investigate what can fit the game's
  entrance; the exact staging and feasibility are still open.
- [x] **Check the current voice source.** The recorded attack, hurt, and KO
  clips are from *Kingdom Hearts* on PS2. The "Jack Skellington!" name call is
  synthetic Windows speech using Microsoft Mark. These are the sources recorded
  in [the package audio manifest](extra_characters/Skellington/audio_sources.json),
  rather than a movie audio extraction. No voice replacement was requested.

## Working style

Keep it simple. Delegate independent tasks to subagents, coordinate expensive
programs so they take turns, and save progress in [the work log](docs/agent-worklog.md).
Use [the short coordination rules](docs/agent-coordination.md). A new chat should
be able to pick up these files when the current context gets large. The user
runs the emulator manually. No new launcher or scheduling project is needed
before starting character work.
