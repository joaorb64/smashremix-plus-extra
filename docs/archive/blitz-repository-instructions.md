# Blitz character development

Work on `codex/blitz-foundation` in this managed worktree. The user authorized
Phases 1–4, subagents, autonomous continuation and coordination with other local
agents. Keep Boris, Skellington, Humanoid and the original Gengar checkout read-only.

- Canonical source: `extra_characters/Blitz/blitz.blend`; preserve the native
  26-joint HumanoidRig rest contract and immutable compatibility joints.
- Model, motions and generated event data export/install as one matched set.
- Routine builds use the existing dependency lock, without installation or upgrades.
- Run heavy work through `scripts/heavy_resource.py`, sharing the cross-chat
  `C:/Users/jack/.codex/resource-locks/smashremix-heavy.lock` lease. Use at most
  two threads and below-normal priority. Never terminate another chat's job.
- Coordinate Project64 separately; do not manipulate an emulator while another
  agent holds its lease. Preserve canonical InputDelay outside scoped diagnostics.
- Exact controls: neutral B football, up B upward attacking pass-catch, down B
  spear, neutral A stiff arm, running A grounded shoulder charge.
- Treat offline/build checks separately from live emulator evidence. Do not
  claim a model or move works in game without observing it there.
- Keep ROMs, generated build trees, environments, logs, renders, donor downloads
  and Blender backups ignored. Preserve useful local evidence.
- Subagents have disjoint file ownership coordinated by the parent agent.
