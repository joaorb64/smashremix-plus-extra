# Rodman first-pass evidence

This is an offline native baseline with an original basketball body and genuine
NBA Hangtime photographed head derivatives. It has not been tested in the
emulator. Native Captain combat/animation remains inherited; basketball,
dunk/rebound/fire mechanics, taunt and final audio/presentation remain pending.

## Source and export

- Archived source is pinned to historicalsource/nba-hangtime revision
  `7748fbae7bd695bc2316f48f08a3e2b848842850`; source containers and seven supporting
  files retain byte hashes in `scripts/rodman/source-lock.json`. Re-running
  `scripts/rodman/fetch_sources.py` verified all ten existing originals. No new
  dependencies, external executable, arcade ROM or emulator were used.
- The bounded local decoder reproduced the previously inspected 25 original
  named head/color PNG records pixel for pixel. Original-size RGBA records,
  palette/dimension/offset metadata and hashes are preserved in the package.
- Applied original head views are RODCLR2/RODMAN3/RODMAN1. Their native texture
  derivatives use opaque silhouette extension and nearest resize to 32x64.
  Eight original hair colors are references; only green is currently applied.
- Body, clothing lettering/91, shoes and rigid fit are original work. Chicago
  assignment is verified in Hangtime PLYRAT.ASM; number 91 is independently
  verified by the Bulls' official history article linked in the package README.
  No Hangtime 3D mesh or source skeletal animation is claimed.
- `extra_characters/Rodman/rodman.blend` is a self-contained packed editable
  source on the verified unchanged native26 contract. It includes one offline
  diagnostic Action. Normal exports read this scene and verify no source change.
- Source scene 157,745B, model 111,296B, 1,744 triangles. Model texture payloads
  fit native per-texture TMEM limits; full per-triangle reports remain ignored.
- Scene SHA-256:
  `8e3396789f6abe86c513889054813461ba25acd8173c6bdee69c8cee69f163cb`
- Character model SHA-256:
  `dd0337151fe0ad71a6ef95aeb0c6aa4896726a568d3b2d710bf97ebfc4297170`
- Source export evidence: `artifacts/rodman/exports/20261125-222149-697608/`.
  Six targeted checks passed: native relocation/resource chain bounds,
  dependency counts, all anatomical display streams/vertex-cache indices,
  shared variants, matched source/resource hashes, preserved head pixel metadata,
  runtime texture bounds and malformed source rejection.
- Source-only CPU preview: `artifacts/rodman/preview/first-pass.png`. Rendering
  preserved the source scene hash. Lean body, photographed head, green hair,
  Bulls 91, shorts and shoes are readable; shoulder/hand anatomy, rigid seams,
  torso panel/lettering and side-head blending still need visual polish. This
  preview is not evidence of in-game rendering or movement.

## Candidate capture

`scripts/build-rodman.ps1 -SkipExport` exited zero. The six scoped tests passed
in 0.073 seconds; appender and assembler succeeded with fresh output/symbols.

- Current scoped fighter ID: `0x4D`. IDs vary with the selected fighter set.
- Captured ROM:
  `artifacts/rodman/builds/20261125-222254-897155/Rodman-baseline.z64`
- ROM SHA-256:
  `00a26f20b13300a37c1ee568c70909f5ccb03a3d0e8f4bf23bc80d94ca2f383e`
- Matching symbols: the same folder's `symbols.log`; SHA-256:
  `bcf09940dff3cbff90530b4fe48a0f668395379f36310cc898968c6864bd1f42`
- CIC6103 independently recalculated header CRC: `00044FB0 / A998724E`.
- Captured ROM/symbol/source-manifest hashes and canonical InputDelay bytes
  were independently verified. Evidence is the same folder's `build.json`,
  `verification.json`, unit/append/assembly logs and the matching package manifest.
- Shared heavy lease used for every Blender/export/test/build phase, at most
  two threads and below-normal priority. The slot was released after capture.

## Manual gates and next pass

User-operated checks remain pending: CSS selection/spawn, movement and turn,
jump/fall/landing, shielding/hurt, jabs/tilts/smashes/aerials, inherited specials,
grabs/throws, stock/KO/respawn, costume selection and a complete match. The six
current native costume slots share the first visual; eight hair options are
preserved references, not implemented costume variants. Names/stock/portrait,
announcer, actor/audio, taunt, entrance and victory need a presentation pass.

Next, refine the original body and photograph seams without losing the lean
athlete physique. Add real basketball handling and exaggerated dunk/rebound
poses with contact/release timing, then fire-style effects and taunt/audio.
Keep user input decisions reversible; no side-special exists in Smash 64.
