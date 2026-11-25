# Scorpion first-pass validation

November 25, 2026. The installed mesh is an original proxy, not a downloaded
Mortal Kombat source mesh. It uses the unchanged verified native26 skeleton.

## Passed

- Authored `extra_characters/Scorpion/scorpion.blend` with original mask,
  shoulder panels, tabard, shin guards, eye band, and a packed gold cloth tile.
- Exported a matched main/model pair: 1,112 rigid triangles, 75,624-byte model.
- Re-exported the saved scene without regenerating or saving over it.
- Installed both resources, dependency lists, and source manifest through the
  existing rollback-safe installer with Scorpion's explicit package destination.
- Four package checks passed in 0.007 seconds: internal/external relocation and
  dependency-list consistency, terminated/cache-valid anatomical display streams,
  visual-variant pointer ranges, and scene/resource/profile hash agreement.
- Native canonical InputDelay was preserved. No emulator was operated.

Scene SHA-256: `b60011793acb1e5d77d3c12aebaeb246901448c168b071a2b58a2c7118c1dc84`.
Model SHA-256: `742734313e2dfd92a1d9fb2b79a4398f5fb15bd3dbb84a9a9e3ac77c7e6b8a74`.

## Build attempt

The fresh export/unit/append stages passed under the shared heavy lease.
Assembly failed at `src/CharEnvColor.asm:1041`, which references
`Character.id.GENGAR` even though the scoped build includes only Scorpion.
This is a shared-source integration blocker, not a failed model relocation
check. Shared source edits belong to the parent agent; this worker did not
modify them.

Evidence: `artifacts/scorpion/builds/20261125-214559-910825/` contains export,
unit, append and assembler logs. Its unit log records all four checks passing.
The earlier appender failure from an inappropriate raw `announcer_fgm` value
was fixed in Scorpion's configuration before this fresh attempt.

No successful ROM or usable current fighter ID is claimed from the failed
assembly. After resolving the shared Gengar-presence dependency, rerun
`scripts/build-scorpion.ps1 -SkipExport` and preserve a fresh matching ROM,
symbols, current fighter ID and hashes before another character build.

## Remaining acceptance

- A successful scoped assembly, final CRC verification, and captured candidate.
- User-run selection, spawn, locomotion, shield, hurt and inherited-combat checks.
- Source-preview and runtime visual acceptance of the deliberately temporary proxy.
- Mandatory Neutral B spear/rope pull and iconic callout; these are unimplemented.
- Scorpion-specific moves, animation and presentation refinement.
