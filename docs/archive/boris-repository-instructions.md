# Boris character project

This is the independent Boris repository. Work on branch `codex/boris-foundation`
unless a later task requests another branch. The reusable Humanoid checkpoint is
tagged `humanoid-foundation-checkpoint-2026-09-19` (commit `16aeaa2`) and remains
separately at `C:/Users/jack/smashremix-humanoid`. Do not edit that checkout as part
of Boris work.

- The authored source is `extra_characters/Boris/boris.blend`. Keep the rig's
  existing names/rest transforms; `HumanoidRig` is an intentional format name.
- `profile.json` owns the native skeleton contract. `animation_sources.json`
  binds Actions to the supported game slots. Generated model/animation binaries
  are exported together; do not hand-patch them.
- Build with `scripts/build-boris.ps1`. Dependencies come from the existing
  lock; routine builds must not install or upgrade packages.
- Keep gameplay integration in Boris's package/additions. Preserve native
  InputDelay. Do not introduce shared null checks to conceal missing resources.
- Run Python checks and the compiled-ROM checks with matching ROM/symbols.
  Report offline verification separately from live gameplay results.
- The user runs the emulator manually. Do not operate it.
- Keep ROMs, build artifacts, logs, incoming archives, virtual environments and
  Blender backups out of Git. Preserve useful local evidence.

See `extra_characters/Boris/README.md` and `docs/boris-validation.md`.
