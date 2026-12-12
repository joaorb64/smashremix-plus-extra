# Character consolidation — November 25, 2026

All four active character projects live in `C:/Users/jack/smashremix-plus-extra`.
Continue development here. The previous checkouts remain intact as backups.

| Character | Package | Authored scene | Export and build entry point |
| --- | --- | --- | --- |
| Gengar | `extra_characters/Gengar` | `Gengar_Stadium2_Assets/gengar_ghost_polish.blend` | [Scoped build](../.codex/skills/develop-smash-remix-character/references/build.md) with `--single_character Gengar` |
| Boris | `extra_characters/Boris` | `boris.blend` | `scripts/build-boris.ps1` |
| Jack Skellington | `extra_characters/Skellington` | `skellington.blend` | `scripts/build-skellington.ps1` |
| NFL Blitz | `extra_characters/Blitz` | `blitz.blend` | `scripts/build-blitz.ps1` |

Run PowerShell scripts from this repository root. Boris, Skellington, and Blitz
build wrappers expect the existing locked environment at `.venv/Scripts/python.exe`.
Use `-SkipExport` to compile the committed matched package without re-exporting
its Blender scene. For Gengar, the scoped build compiles its installed package.
This checkout's ignored `.venv` junction reuses the existing
`smashremix-plus-extra-hIQ-FUNF` environment; no dependencies were installed.

## Preserved sources

- Gengar: current checkout at `8d72db0`, including the uncommitted Lick and ghost
  animation polish checkpointed as `95817f8`.
- Boris: `C:/Users/jack/smashremix-boris` at `793a494`, including its uncommitted
  weapon, upright firing, lifecycle, identity artwork, up-special, model,
  animation, tooling, tests, and documentation changes.
- Skellington: `C:/Users/jack/smashremix-skellington` at `95ba4b4`.
- Blitz: the managed `blitz-foundation/smashremix-plus-extra` worktree at `e011cea`,
  including `extra_characters/_NFLBlitz` research tools.
- The earlier `C:/Users/jack/smashremix-custom` integration at `83704a6` is also
  preserved. Its existing CSS heap allocation fix is included here. Its older
  character snapshots are superseded by the active sources above.

Original histories are available locally on `codex/preserved-boris-20261125`,
`codex/preserved-skellington-20261125`, `codex/preserved-custom-20261125`, and
`codex/blitz-foundation`. These local refs and the consolidation commits have
not been pushed. Original repository README files and development instructions
are retained under `docs/archive` as historical reference.

## Tool isolation

The three Falcon-based projects evolved different `scripts/humanoid` modules,
package defaults, export drivers, and test helpers. Boris retains its original
module names. Skellington's copies use `scripts/skellington_humanoid` and
`scripts/skellington_pipeline.py`; Blitz's copies use `scripts/blitz_humanoid`
and `scripts/blitz_pipeline.py`. Their imports, commands, and test helper names
follow those namespaces. Package models, animations, dependency lists, and
configuration are copied together without regeneration.

Skellington's second death-sound attribute support is included in the shared
character processor. Builds still use the pinned local Smash Remix submodule;
consolidation does not replace it with another checkout's submodule revision.

`character-import-manifest.json` records the source and destination hashes of
the imported files. Local inventory and verification evidence is retained in
`artifacts/consolidation-20261125`, outside source control. ROMs, build trees,
logs, source downloads, environments, and editor backups remain local.

## Consolidation validation

The combined offline suite ran 562 tests: 343 passed and 219 were skipped.
The skipped tests require explicitly supplied compiled-ROM evidence; no live
gameplay or new ROM build is claimed for this consolidation. Gengar's 141 tests
also passed separately before import. All imported file hashes, complete
source-controlled character packages, Python syntax, and canonical InputDelay
are checked against their source snapshots.
