# Consolidated character development

Use this `smashremix-plus-extra` checkout for Gengar, Boris, Skellington,
NFL Blitz, and new fighters in `NEW_CHARACTERS.md`. The existing packages are
`extra_characters/Gengar`, `Boris`, `Skellington`, and `Blitz`; `_NFLBlitz`
contains the older source research tools.
See `docs/character-consolidation.md` for provenance and entry points.

## Priority queue and delegation

Read `NEW_CHARACTERS.md`, `CHARACTER_PRIORITIES.md`, and `docs/agent-worklog.md`
when continuing work. New characters follow the reusable checklist in
`.codex/skills/develop-smash-remix-character/references/new-character.md`:
search for source assets first, establish a functional fighter, add moves and
animations, refine them in passes, then finish presentation. Start clear first-pass
work without waiting for a complete moveset specification. Use reversible
defaults and record placeholders; keep existing-fighter fix requests separate.
Keep the workflow simple: one coordinator delegates independent character work
with disjoint ownership to at most two active workers in total, including any
descendant agents. This is a rolling pool: when a worker finishes, review its
result, save a stable checkpoint, and give the free slot the next actionable
task. Do not stop after one pair or ask the user to start each round. Continue
through successive character passes until all actionable requested work is done,
the user stops the run, or only genuinely blocked/manual-acceptance work remains.
One worker owns a character's entire matched source/export set at a time.
The coordinator handles shared edits, heavy jobs, and commits. Run only one Blender/export/
build/expensive-test job at a time; use the existing resource helper, without
nesting wrappers. Different characters still share generated build outputs.

Do not make a new launcher, scheduler, or queue service a prerequisite for
character work. Keep short progress notes and commit stable checkpoints so a
new chat can resume. Preserve tentative ideas as tentative; clarify ambiguous
gameplay changes before implementing them. See `docs/agent-coordination.md`.
Before starting or resuming, check the work log and existing worker/job ownership
so another coordinator or a still-running job is not duplicated. Missing manual
gameplay acceptance does not stop independent offline work. A build alone does
not complete a character's pending moves, visual review, animation or polish.

## Motion quality review

Treat motion quality as a dedicated development pass across the entire fighter:
combat, locomotion, presentation, and transitions. Follow
`.codex/skills/develop-smash-remix-character/references/motion-quality.md`.
Independently inspect for fluidity, natural or deliberately stylized movement,
weight, appeal, and polished, intentional acting; do not wait for the user to
identify each weak move. Record coverage and an artistic verdict separately
from technical checks. A sample does not clear a moveset; unreviewed actions
remain unreviewed. Repeat the relevant review after animation changes.

## Character integrity

- Use the user's selected source meshes and textures when supplied. A blocked
  download is a source-acquisition blocker, not a reason to substitute a
  procedural body. Inspect source and fitted front/side previews before
  advancing the visual pass. Passing builds do not establish visual quality.
- Preserve unrelated and untracked work. Keep package changes scoped to their
  character unless shared support is required.
- Preserve each package's authored Blender scene, native rig contract, profile,
  and animation bindings. Export model, animation, and move data as a matched set.
- Boris uses `scripts/humanoid` and `scripts/humanoid_pipeline.py`.
  Skellington uses `scripts/skellington_humanoid` and `scripts/skellington_pipeline.py`.
  Blitz uses `scripts/blitz_humanoid` and `scripts/blitz_pipeline.py`.
  These are distinct character-specific implementations; do not overwrite one
  with another's defaults or export logic.
- Use existing locked dependencies. Routine builds must not install, upgrade,
  or relock packages. Preserve canonical `src/InputDelay.asm`.
- Run heavy work through `scripts/heavy_resource.py`, using the shared resource
  lease, at most two threads, and below-normal priority. Preserve other chats' jobs.
- The user operates the emulator manually. Report offline/build evidence
  separately from live gameplay. Do not hide missing resources with shared checks.
- Keep ROMs, generated builds, environments, logs, renders, incoming archives,
  experimental donor assets, and Blender backups out of Git. Preserve useful
  local evidence.
- The former separate checkouts are backups. Do not modify or remove them as
  part of ordinary character development here.
