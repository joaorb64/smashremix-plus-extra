---
name: develop-smash-remix-character
description: Build, patch, launch, and validate one Smash Remix +EXTRA character safely. Use for extra-character package work, scoped character builds, Project64 smoke tests, GoldenEditor model imports, fighter-ID discovery, resource-list hangs, or runtime model crash triage in this repository.
---

# Develop a Smash Remix character

Treat a build as compilation evidence, not gameplay evidence. Keep package
changes inside `extra_characters/<name>` unless the requested feature truly
requires shared runtime support.

## Workflow

1. Run `git status --short`. Preserve unrelated and untracked work.
2. Confirm `src/InputDelay.asm` matches `smashremix/src/InputDelay.asm` unless a
   test explicitly requires a temporary harness.
3. Read [references/build.md](references/build.md), then run:

   `powershell -ExecutionPolicy Bypass -File .codex/skills/develop-smash-remix-character/scripts/build-character.ps1 -Character <name>`

4. Use the fighter ID printed by that build. Never reuse an ID from an older
   build or document.
5. Read [references/emulator.md](references/emulator.md), restart Project64,
   and validate one gate at a time with screenshots between transitions.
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
