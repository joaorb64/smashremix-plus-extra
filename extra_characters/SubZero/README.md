# Sub-Zero first pass

This package starts with an **original temporary blue/black masked-ninja mesh**
on the native 26-joint Falcon-compatible rig. It is not represented as a ripped
Mortal Kombat model. The researched PSP Unchained model archive was unavailable
behind the source site's challenge; [sources.json](sources.json) records the
actual candidate pages and their status. Replace the approximation with a sourced
model when an accessible archive is available, keeping this rig/export contract.

The editable scene is `subzero.blend`, authored once by
`scripts/subzero/create_source.py`. Routine export reads the saved scene and
never reruns source creation over an existing file. The initial materials and
small portrait/stock art are original placeholders.

First source creation and offline export passed on November 25, 2026: 860
original triangles, 67,136-byte model, 2,000-byte main resource, and 1,028-byte
idle. All five targeted package/install tests pass. The source and complete
export set are hash-qualified in `export-manifest.json`; export logs remain
under ignored `artifacts/subzero/exports`. Scoped ROM assembly and captured
hash/CIC6103 checks pass; `docs/subzero-validation.md` records the exact candidate
and fighter ID. Manual selection/spawn/combat acceptance remains pending.

## Baseline and signature moves

- The first pass installs a matched native model/main pair and a breathing idle.
  Other movement, attacks, throws, and specials retain native Falcon behavior.
- Falcon punch/kick/entrance resources are explicitly registered for this fighter
  through its own package additions. Inherited voice attributes are muted.
- **Required next identity pass: Neutral B ice shot with actual projectile and
  freeze/hit behavior. It is not implemented by this baseline.** A blue Falcon
  Punch is not an ice shot. Classic slide, icy effects, and cryomancer fighting
  style belong to subsequent custom-move/animation passes.
- First export, assembly, spawn, combat, costume, and lifecycle results must be
  recorded before describing the fighter as gameplay-qualified. The user runs
  the emulator manually.

## Export and build

From the repository root, use the existing locked environment:

```powershell
& .\scripts\build-subzero.ps1
```

Invoke it directly from the current PowerShell host. The wrapper obtains the
existing heavy-resource lease, bounds threads, checks
canonical InputDelay, creates the scene only if missing, exports the matched
package, appends SubZero alone, assembles, and captures fresh ROM/symbol/log
evidence under ignored `artifacts/subzero/builds`. `-SkipExport` requires a
previously exported matched package. No dependencies are installed.

The three baseline export files are hash-checked before replacement, with
rollback on a failed installation. `profile.json` and `export-manifest.json`
record the native skeleton contract and exact source/output hashes.
