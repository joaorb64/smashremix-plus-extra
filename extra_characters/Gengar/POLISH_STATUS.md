# Gengar ghost animation and flight implementation

This records the first pass, committed as `90b91b4`. The November 23
[flight posture follow-up](FLIGHT_POLISH_STATUS.md) refines its flight animation.

November 22, 2026. The implementation preserves the previously repaired model
ABI, Shadow Ball attachment and tongue cleanup. Audio remains pending by user
instruction. The emulator is deliberately left untouched; new gameplay and
appearance acceptance remain unperformed.

## Implemented

- Six total jumps: ground takeoff and five fresh-press air lifts. Each lift has
  its own action and animation. Native jump-count/reset rules remain in use;
  damage and animation changes do not create a second refillable counter.
- Private action slots `0xF0`–`0xF4` avoid the Shadow Ball/Teleport slots. The
  Gengar-only initializer preserves the ordinary native path for other fighters.
  Horizontal steering uses ordinary air physics; new lift actions have no
  animation-driven TransN displacement or Ness double-jump dependency.
- Diminishing upward impulses `64, 60, 52, 47, 40`, gravity `1.9`, terminal fall
  `36`, fast fall `60`, and maximum air speed `32`. This is a floatier starting
  point than Kirby. A simple apex-to-apex physics estimate gives about 30% more
  height and 42% more airtime; collision, input scheduling and balance need
  gameplay review. CPU recovery retains the existing recognized jump update.
- A pose vocabulary with body-led arcs, asymmetric arms, tucked/trailing feet,
  soft recoveries and sharp strike gestures. The authored bank covers movement,
  five lifts, normals, specials, defense, reactions, ledges, items, exceptional
  states, lifecycle and menu poses. Constrained actions retain native structural
  motion and attachment streams with bounded silhouette accents.
- Entry uses the supplied shadow-emergence gesture. Taunt uses the supplied
  laugh instead of the articulation diagnostic. Three victory gestures,
  loss/clap, continue and data-screen poses are included.
- Shadow Ball's auxiliary track is recomputed from each new packed body pose.
  Existing move command streams retain attack damage, hitbox/release windows
  and cancel behavior. Offline event poses are recorded for inspection; these
  cannot establish gameplay hitbox/silhouette alignment.
- Native-style 72×16 CSS and 48×12 single-player nameplates, eight articulated
  costume palettes and four eye expressions. Costume/expression state is per
  actor, including mirror matches. The presentation resource depends on the
  canonical geometry without modifying it or introducing a dependency cycle.
- Refreshed normal/flash 32×32 portraits from a transparent three-quarter hover
  render with the presentation resource's actual default costume colors.
- Removed grounded glide/jump dust and donor victory voices/effects. Turn-run
  control flags still fire on native frame 12, and the generic jump cue remains.
- Forward-air tongue reveal is owned by the per-fighter renderer and resets in
  all other actions. The engine rejects per-character callback edits of common
  aerial states; those ineffective edits and their unused helpers are removed.
  Private lift states supply their own real callbacks, and a direct
  hidden-to-visible-to-neutral-B transition is exercised in assembled code.

The baseline and original 166 animation files are preserved under
`assets/animation_sources`; unused files are outside the flat imported bank.
`ARTICULATION_TEST.bin` remains diagnostic provenance and is unbound in gameplay.
The canonical model, foundation Blender scene and model ABI pins are unchanged.

## Reproduction and evidence

Use the repository Python environment from the repository root. Heavy jobs use
`scripts/with_smashremix_resources.py`, the shared exclusive lease used by the
other character chats, BelowNormal priority and two threads. Do not run heavy
jobs or Project64 concurrently without coordination.

1. `python scripts/build_gengar_ghost_animations.py --quarantine-unused`
2. `python scripts/repair_gengar_special_attachments.py`
3. `python scripts/validate_gengar_ghost_animations.py`
4. `python scripts/build_gengar_presentation.py`, then
   `python scripts/build_gengar_main.py`.
5. Regenerate the runtime inventory with `scripts/report_gengar_runtime.py`.
6. Run the Gengar tests and the scoped build wrapper from the character skill.
   Use `pwsh -NoProfile -File
   .codex/skills/develop-smash-remix-character/scripts/build-character.ps1
   -Character Gengar` in this desktop environment; the older Windows PowerShell
   executable inherits an incompatible module path here.
7. Verify the exact ROM with `scripts/verify_gengar_build.py --symbol-log
   logfile.log --json PATH`. This checks injected resources, attributes, the
   actual jump hook, lift action/parameter tables and presentation dispatch.

`ghost-pose-book.json` is the editable pose/timing authority for the ghost bank;
the packed binaries are the playback authority. `animation-coverage.json`
records every installed binding and `animation-validation.json` records decoded
pose, event and attachment checks. `PRESENTATION.md` describes resource layout,
per-actor switching and deferred audio inputs.

`Gengar_Stadium2_Assets/gengar_ghost_polish.blend` contains all 161 named
`GENGAR_GHOST_*` editorial actions plus the supplied original actions. Its
sampled matrices match the packed playback across all 32 joints within 0.003.
The bridge uses native local channels relative to the rest transforms, retaining
rotation information even when a native helper has zero scale. It neither
approximates those helpers nor changes runtime assets to suit Blender. See
`ANIMATION_AUTHORING.md` for its role and regeneration workflow.

The complete Gengar suite passes **127 tests**, with no failures, errors or
skips. The offline animation gate covers **161 clips, 229 bindings and 42
hitbox/reuse event poses**. Assembled MIPS checks exercise five lifts and
exhaustion, fresh button/stick input, signed steering, the untouched non-Gengar
path, native protected entry/countdown/handoff, every relocated costume/face
variant, two simultaneous actors and render-wrapper register preservation.
`artifacts/gengar-polish-20261122/` holds the logs and test summary. These are
offline function and resource checks, not gameplay qualification.

The inspected pose sheet and six-sample hover loop are in that artifact
directory. They use the packed runtime poses and a fixed camera; the loop is a
sampled offline preview without gameplay physics, projectiles or effects.

## Built candidate

`artifacts/gengar-polish-20261122/Gengar-ghost-flight-candidate.z64`

SHA-256: `f83c7d34c034de9cd3fe3d2d842321eed976e84274bc2fd492d5880783fbaed6`.
The fresh scoped build reports fighter ID **0x4D**. Assembly completes without
warnings or ignored action edits. The root ROM is also this build until another
build overwrites it; use the archived filename/hash to identify this candidate.

The accompanying `built-package-proof.json` checks all **165** injected Gengar
resources byte-for-byte against the staged import payloads, including the HUD
footer in the model import. It also checks configured movement attributes, the
actual jump initializer patch, five private action/parameter records and lift
impulses, and the assembled per-fighter presentation dispatch. The logs,
assembler symbols, file IDs and final package hashes are archived together.
`src/InputDelay.asm` still matches the canonical source; no temporary gameplay
harness is present.

## Remaining acceptance

Live play must check lift/reset/exhaustion behavior through landing, ledge,
damage, respawn, walk-off and teleport; steering, CPU recovery and recovery
balance; both facings and ground/air move variants; silhouette/hitbox alignment;
entry timing/protection; mirror-match costumes/expressions; and heap/render
performance. Existing model qualification gates have not been promoted.

Additional shadow/wisp particles and translucent sorting are deferred until the
motion can be checked in gameplay. The existing stock icon is retained. The
announcer's “bonus character” call remains until audio integration; no audio
assets or recordings are requested in this implementation pass.
