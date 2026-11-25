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

## Captured build

Scoped append and assembly pass after making the pinned source's optional
Gengar integrations conditional on package selection. A fresh Scorpion-only
candidate and matching symbols/logs are captured at
`artifacts/scorpion/builds/20261125-220057-406977/`.

- Candidate: `Scorpion-baseline.z64`.
- Fighter ID for this exact build: `0x4D`.
- ROM SHA-256: `4526b2cb92930c1326c35af669b9b17f2b5ad497f6d0240f5ce62e34bfdc6e4a`.
- Symbol SHA-256: `00624e4d4527934ce0b45716d02d2c2cb21c383382c6136dc9df99868a99ca05`.
- The final captured payload's CIC6103 header checksum was independently
  recomputed and matches. See local `checksum-verification.json`; the CRC
  tool's console output can show its input header, so the capture is authoritative.

Earlier failed attempts and their logs remain in ignored artifacts. No ROM,
logs, screenshots, or runtime acceptance have been added to source control.

## Remaining acceptance

- User-run selection, spawn, locomotion, shield, hurt and inherited-combat checks.
- Source-preview and runtime visual acceptance of the deliberately temporary proxy.
- Mandatory Neutral B spear/rope pull and iconic callout; these are unimplemented.
- Scorpion-specific moves, animation and presentation refinement.
