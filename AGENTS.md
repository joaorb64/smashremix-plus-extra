# Consolidated character development

Use this `smashremix-plus-extra` checkout for Gengar, Boris, Skellington, and
NFL Blitz. Their packages are `extra_characters/Gengar`, `Boris`, `Skellington`,
and `Blitz`; `_NFLBlitz` contains the older source research tools.
See `docs/character-consolidation.md` for provenance and entry points.

## Priority queue and delegation

When asked to work the character priority queue, read `CHARACTER_PRIORITIES.md`,
`docs/agent-coordination.md`, and `docs/agent-worklog.md` first. Use one coordinator
and at most two active workers initially. Delegation to subagents is authorized
for independent queued tasks with disjoint file ownership. The coordinator owns
shared files, task state, integration, and commits. Preserve user priority order;
do not infer new feature requests from archived plans.

The durable runner is planned, not installed. Until resource handling is hardened,
the coordinator alone dispatches heavy jobs, one at a time, using one existing
resource wrapper. Do not nest the two legacy wrappers, and do not run simultaneous
builds for different characters: their generated outputs are shared. No file or
instruction alone starts background work. Preserve the user's manual emulator
session and record manual validation as pending until results are provided.

## Character integrity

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
