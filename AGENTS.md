# Character development

Build fighters two people can pick up and recognize in a match on the same N64. A character should move like itself from selection through the next round. Give Jack a specific build to try and tell him what the evidence covers.

## Pick up the work

Use [new character briefs](NEW_CHARACTERS.md) for concepts, [playtest priorities](CHARACTER_PRIORITIES.md) for existing-fighter fixes, and the current pointer at the top of [the work log](docs/agent-worklog.md) for ownership and the next action. Follow Jack’s latest priority. Preserve tentative ideas as options. Start clear work with reversible defaults while a gameplay decision or manual check is pending.

Follow the [new fighter workflow](.codex/skills/develop-smash-remix-character/references/new-character.md) from real source assets through a functional fighter, custom moves, refinement and presentation. Use supplied meshes and textures. Inspect source and fitted front and side views. A missing selected source remains a source blocker.

Review [motion quality](.codex/skills/develop-smash-remix-character/references/motion-quality.md) across combat, locomotion, presentation and transitions. Watch the motion, identify weak acting independently, and recheck changes. Record the version, actions covered, artistic verdict and unreviewed actions. Separate offline checks from Jack’s manual emulator and hardware results.

## Share this checkout

Keep [Jack’s playtest page](Playtest/README.md) current at natural stopping points. Once a day, offer the latest qualified full-roster ROM in that folder or carry forward the previous pick. The [daily checkpoint handoff](docs/agent-coordination.md#daily-playtest-checkpoint) covers promotion and manual results.

- One coordinator checks existing workers and jobs before starting. Keep at most two active workers across all descendants. One worker owns each fighter’s entire matched source and export set. The coordinator handles shared edits, heavy jobs, review and commits.
- Serialize Blender, exports, builds and expensive tests through the existing `scripts/heavy_resource.py` lease, at most two threads and below-normal priority. Build outputs are shared. Use a single wrapper per job. [Ownership and interrupted jobs](docs/agent-coordination.md)
- Review the result, save a stable checkpoint and refill a free slot with the next actionable pass. Continue until the requested work is complete, Jack stops the run or all remaining work needs outside input. Record short progress notes and preview paths. Work can proceed on other fighters while gameplay acceptance is pending.
- Preserve each fighter’s scene, rig, profile and bindings. Export model, animation and moves together. Boris uses `scripts/humanoid` and `scripts/humanoid_pipeline.py`. Skellington and Blitz use their corresponding `skellington_humanoid` / `skellington_pipeline.py` and `blitz_humanoid` / `blitz_pipeline.py`. [Package locations and provenance](docs/character-consolidation.md)
- Scope changes to the fighter unless shared support is required. Use the locked dependencies and canonical `src/InputDelay.asm`. Repair malformed resources at their source. Preserve unrelated work, other jobs, backup checkouts and local evidence. Keep ROMs, generated builds, environments, logs, renders, incoming archives, experimental donor assets and Blender backups out of Git.
