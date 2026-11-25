# Zangief first pass

The source is the **actual acquired Zangief OBJ and BMP skins** from
[CadNav model 22670](https://www.cadnav.com/3d-models/model-22670.html), reduced
and fitted to the verified native 26-joint Falcon-compatible skeleton. This
is a source conversion, not an original placeholder wrestler. The original
game revision and original ripper are unverified; do not assign a guessed
Street Fighter title to the asset. Credit: **CadNav.com**. The original readme
and archive remain in ignored source storage; hashes are recorded in
`scripts/zangief/source-lock.json`.

`zangief.blend` owns the fitted mesh, four packed reduced skins, native rig,
and first idle Action. `scripts/zangief/create_source.py` explicitly performs
one-time source reduction/fitting and refuses to overwrite an existing scene.
Routine exports read the saved source without rerunning decimation.

## Current gameplay scope

This first pass retains native basic combat and movement while qualifying
the model and native resource ownership. **Spinning Piledriver and Double
Lariat are required signature moves for the next custom-move pass.** Inherited
Falcon throws or punch are not represented as completed Zangief moves.
Presentation and heavy-wrestler movement/balance need later refinement.
The six costume slots currently share the acquired skin. Battle voice clips
are muted and the announcer remains the generic extra-character placeholder;
no Street Fighter audio has been imported or represented as complete.

## Recorded first-pass evidence

The 2026-11-25 source/export pass reduced 14,526 acquired triangles to 1,670
and added 224 native joint seam caps: **1,894 exported triangles**. The four
64×32 RGBA16 skins consume 4 KiB each. `character.bin` is 125,728 bytes,
`main.bin` is 2,000 bytes, and the owned idle is 1,100 bytes. The 211,486-byte
editable scene has SHA-256
`d1fc7c7480b474b3776e7ef20684b8920d89d3a1a97807655e74b1c90d6cd2bf`.
The source hash remained unchanged through export and preview rendering.

Six focused source/package checks pass, covering source hashes/UV parsing,
the complete matched export set, the native 26-joint contract and pointer
chains, the stock icon CI4 palette budget, and refusal of corrupt staged
outputs. Export logs and face/body previews are in
`artifacts/zangief/exports/20261125-221335-053538`.
The preview is recognizable but facial geometry, skin detail and joint shaping
need another refinement pass.

The first appender attempt stopped before assembly because the rendered stock
icon exceeded its CI4 palette. The owned identity helper now quantizes that
icon to fifteen opaque entries plus transparency and its native-budget check
passes. The corrected scoped build passed, as did an independent captured-ROM
SHA-256, CIC-6103, native boot-loader and DMA-contract audit. Fighter ID is
`0x4D`; no live boot or gameplay was observed. See
`docs/zangief-validation.md` for the exact candidate and manual gates.

Captured ROM: `artifacts/zangief/builds/20261125-221648-983/ssb64asm_extra.z64`.
SHA-256: `1790b9bb01975df3f63eacd98f30fd8bbd243e85bf516daaf58585752115ada1`.
The user operates the emulator manually.

## Rebuild

From the repository root, use the existing locked environment:

```powershell
& .\scripts\build-zangief.ps1
```

The build entry point uses the existing shared heavy lease and two-thread
limits. `-SkipExport` compiles the existing matched package. A new source build
requires the locally acquired OBJ at its recorded source path and the prepared
small skins. No dependencies are installed. Model/main/idle exports install
as a hash-checked set with rollback; ROMs, symbols, and detailed logs remain
under ignored `artifacts/zangief`.
Invoke the wrapper directly in the current PowerShell host; its resource-guard
relaunch preserves that host rather than assuming Windows PowerShell modules.

The initial portrait/stock image is rendered from the actual fitted source,
with a preview in the export evidence directory. It is basic first-pass art,
not a claim that presentation polish or gameplay acceptance is complete.
