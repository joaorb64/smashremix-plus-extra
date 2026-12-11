---
name: develop-smash-remix-character
description: Create, build, and refine Smash Remix +EXTRA characters in this repository. Use for new fighter packages, source model research/import, moves and animation work, motion-quality review, scoped builds, fighter-ID discovery, resource-list hangs, or runtime model triage.
---

# Develop a Smash Remix character

Treat a build as compilation evidence, not gameplay evidence. Keep package
changes inside `extra_characters/<name>` unless the requested feature truly
requires shared runtime support.

## Choose the work

For a new fighter, read [the new-character checklist](references/new-character.md).
Use `NEW_CHARACTERS.md` for the user's character ideas and current build pass;
use `CHARACTER_PRIORITIES.md` for fixes to existing fighters. Start with source
research and a functional first pass, then iterate on moves, animation, and
presentation. A complete moveset design is not required before beginning.

Delegate independent work with disjoint file ownership, following repository
coordination rules. Keep short checkpoints in `docs/agent-worklog.md`.

## Review motion quality

Use the dedicated [motion quality pass](references/motion-quality.md) during
animation refinement and before calling a fighter polished. It covers every
move family, everyday movement, and transitions. Review changed groups as work
progresses, then account for the whole fighter. Independently identify weak
acting and refine clear problems within the authorized scope. Record inspected
actions, evidence, artistic verdicts and gaps; sampled or technically valid
animations do not clear unreviewed motion. Keep gameplay acceptance separate.

## Build and verification

1. Run `git status --short`. Preserve unrelated and untracked work.
2. Confirm `src/InputDelay.asm` matches `smashremix/src/InputDelay.asm` unless a
   test explicitly requires a temporary harness.
3. Read [references/build.md](references/build.md). Use the package's scoped
   build path with the existing locked environment and shared resource lease.
   Routine builds must not install or upgrade dependencies.
4. Use the fighter ID printed by that build. Never reuse an ID from an older
   build or document.
5. The user runs Project64 manually. Supply the exact candidate, current fighter
   ID, matching evidence, and a short gameplay checklist. Record live results
   separately from offline/build checks; continue independent offline work while
   manual acceptance is pending. Read [references/emulator.md](references/emulator.md)
   only when needed and apply the repository's manual-operation rule.
6. Restore temporary harness changes from the canonical file, rebuild, and
   verify the clean ROM before reporting completion.

## Decision points

- For a build hang or package-injection problem, read
  [references/build.md](references/build.md).
- For emulator control or live action testing, read
  [references/emulator.md](references/emulator.md).
- For GoldenEditor import work, read
  [references/goldeneditor.md](references/goldeneditor.md).
- For relocation, skeleton, or hidden-part faults, read
  [references/runtime-triage.md](references/runtime-triage.md).

## Integrity rules

- Keep `main.bin`, `character.bin`, dependency lists, and config offsets as a
  matched set.
- Use `0x3FFFC` for a binary with no resource list. An offset of zero can loop
  forever when zero points back to itself.
- Do not solve malformed character data by weakening shared runtime checks.
- Do not claim a custom model or move works without a live emulator result.
- Do not commit ROMs, logs, screenshots, generated build trees, editor
  backups, or experimental donor assets.
