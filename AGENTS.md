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
Keep the workflow simple: delegate independent character work to subagents with
disjoint writable files, using at most two workers initially. The parent agent
coordinates shared edits, heavy jobs, and commits. Run only one Blender/export/
build/expensive-test job at a time; use the existing resource helper, without
nesting wrappers. Different characters still share generated build outputs.

Do not make a new launcher, scheduler, or queue service a prerequisite for
character work. Keep short progress notes and commit stable checkpoints so a
new chat can resume. Preserve tentative ideas as tentative; clarify ambiguous
gameplay changes before implementing them. See `docs/agent-coordination.md`.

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
