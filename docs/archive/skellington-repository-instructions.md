# Skellington character project

This is the independent Skellington repository, branched from updated upstream
`main` at `62fef3b` with its pinned Smash Remix submodule `5e04fe7`. Its reusable rig
comes from Humanoid checkpoint `16aeaa2`. Work on `codex/skellington-foundation`. The user is named Jack;
call the character Skellington in explanations to avoid confusing them.

- Do not modify `C:/Users/jack/smashremix-boris` or
  `C:/Users/jack/smashremix-humanoid`. They are read-only references.
- The authored source is `extra_characters/Skellington/skellington.blend`.
  Preserve the native 26-joint `HumanoidRig` names, hierarchy and rest transforms.
- `profile.json` owns the skeleton contract. `animation_sources.json` binds
  Actions. Export model, animations and generated move data together.
- Use `scripts/build-skellington.ps1`. Reuse the existing dependency lock;
  routine builds must not install, upgrade or relock packages.
- Keep gameplay additions in Skellington's package; preserve native InputDelay.
  Do not hide missing resources with shared null checks.
- Report offline checks separately from user-run gameplay. Never operate the
  emulator; the user runs it manually.
- Keep ROMs, builds, logs, incoming archives, environments and Blender backups
  ignored. Preserve useful local evidence.
- Sub-agents are authorized for independent portions of the work. Give them
  disjoint file ownership and coordinate shared interface changes.
