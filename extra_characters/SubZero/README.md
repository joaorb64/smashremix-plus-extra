# Sub-Zero — first ice-shot pass

The editable `subzero.blend` remains an **original temporary blue/black ninja**,
not a Mortal Kombat rip. Its native 26 rest rig, 860-triangle / 67,136-byte model
and 1,028-byte idle are preserved. Actual source candidates and their unavailable
archives remain recorded in `sources.json`.

## Neutral B

Ground and air Neutral B now use a package-owned ice projectile and original
cast/recovery Actions. The existing **real Freeze import** supplies frozen
status, input lock, ice block, mashing/thawing, later-hit handling, captured-target
exclusion, spawn reset and post-thaw immunity. Vanilla element5 alone does not
provide that behavior. No shared freeze code or resource checks were weakened.

First tuning:44-frame cast, release 16, 8 damage, fixed 60 knockback, speed 75 and
60-frame projectile life. Existing Freeze gives 48 frames at 0% before mashing,
scales with percent, caps at 250, and grants 60-frame thaw immunity. These are
reversible balance defaults. Other attacks, throws and specials remain inherited.

Saved Actions `SUBZERO_ICE_SHOT_GROUND` / `SUBZERO_ICE_SHOT_AIR` span 0–44 at 60 Hz,
nonlooping, with `ICE_RELEASE` at 16. Ground/air transitions retain event/frame
progress. Release is consumed before allocation; no persistent owner/target
pointer is stored. Native stage/shield/clash removal, reflection and absorption
remain authoritative. Authentic Sub-Zero voices have not been added.

The first preview exposed accumulated poses and is rejected. Corrected source
solves with animation detached, then keys cached poses, checking endpoints,
evaluated poses and grounded foot placement. Current GIFs:

- `artifacts/subzero/previews/20261125-232211/subzero-ice-shot-ground.gif`
- `artifacts/subzero/previews/20261125-232211/subzero-ice-shot-air.gif`

They show saved skeletal motion, not in-game projectile/freeze behavior. The
malformed 231823 GIFs are superseded.

## Build and evidence

```powershell
& .\scripts\build-subzero.ps1
```

Invoke directly from the current PowerShell host, using the existing locked
environment. The wrapper uses the existing shared lease, two threads and
below-normal priority, checks canonical InputDelay, and exports/builds a matched
source/model/main/animation/projectile/event/dependency set. `-SkipExport`
compiles existing matched inputs. Fresh source candidates preserve backups;
complete-set hash validation and rollback protect installation. Routine exports
read the scene. No dependencies are installed or emulator launched.

Sixteen package/data/install and captured-code MIPS checks passed in a separate
explicit invocation. Independent resource/boot auditing verified compiled cast
bindings and animation bytes, resident projectile, actual Freeze hooks/texture,
SHA/CIC-6103 and native boot prerequisites. That audit does not run or certify
the separate MIPS tests. See `docs/subzero-validation.md` for exact boundaries.

Current scoped candidate: `artifacts/subzero/builds/20261125-232308-459/ssb64asm_extra.z64`,
fighter `0x4D`, SHA-256
`65c62ef893b27b7a4081ab4aba9f49e974e5cf6164296960c4b072293e542340`.
The 220624 model-only ROM is superseded. Live selection, hit/freeze, shielding,
reflection, absorption, interruptions and lifecycle behavior remain unobserved.
Model replacement, slide, the broader moveset and polish are later passes.
