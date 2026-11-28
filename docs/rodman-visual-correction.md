# Rodman: Hangtime visual correction

User direction received November 27, 2026: the current fighter does not look
like NBA Hangtime. The supplied screenshot is the visual target: green cropped
hair, a lean photographed athlete, white Chicago uniform with broad red side
panels/trim, and white basketball shoes. This is a visual fix request; preserve
the current basketball moves, native rig and all authored Actions.

The V9 candidate `d2a5df5f` now passes the complete unchanged1,780-quarter
source/native geometry audit: TOTAL1.580401, motion0.996147, rigid error0.0002495,
grounded absolute sole1.505242 and sole delta0.458098, with zero measured source
or native shoulder gap. It retains all17 V7 reference Actions, adds four active
source interpolation takes (21 total), and preserves all12 V7 native BINs. Four
of those native clips differ from the installed62-file fighter because of the
declared V7 grounded leg correction. Fractional source hand/foot paths now align
existing native interpolation; V7's zero upper-body world deviation claim applies
to V7 only. All188 source and188 actual packed frames,374 actual decoded frames
and16 boards have now passed independent/coordinator first-pass visual review.
The complete63-file layer is installed and now qualifies offline in fresh
capture081437-256159. User likeness, GPU output and gameplay acceptance remain
pending.

The prepared matched visual layer has63 physical files:10 declared overlays,
one compact `visual-source.json` record and52 unchanged predecessor files. The
overlays include four grounded BINs and active source bindings; all12 V7 BINs
and the complete original62-file kit history retain their own identities.
Detailed export/1,780-quarter diagnostics remain ignored; the contract pins a
9,752-byte summary of those actual receipts. First staging requires accepted
full source/packed movies and the actual eight-GIF encoding. Actual first-stage
source reexport passes8.9s; canonical-only repeat passes10.1s at
`artifacts/rodman/exports/20261128-074633-752087/package/`, reproducing all63 RAW
inputs from the saved21-Action source/model/ball/moves/twelve clips. All six
existing public kit data/negative controls pass20.3s. The existing scoped builder
and captured resource reader have a separate63 path. Actual fresh qualification
passes34 distinct named checks (15data/19native),15 resources/12 bindings,
98-fighter10,784-byte motion/menu heaps and boot. ROM
`8a1d928733cfdf2f65691957f6561209593c2347dfff992bd138678feea1e6b4`,
fighter0x4D, CRC **001BB3B4 / 12135971**; separate write-once receipt
`visual-qualification.json` SHA591fb47a13e12d0608ca34c6db33c5a6752c20627d8773a9e569d2c7e914fe75
preserves the complete62 backup and historical failure evidence. Root review `f390bf84` and independent worker
review `8affe762` retain their actual board hashes and first-pass/manual limits.

## Original assets acquired and inspected

Before correction, the package's head images originated in Hangtime, but its body was newly
authored geometry with flat materials and newly drawn red jersey lettering.
The inspected `artifacts/rodman/preview/first-pass.png` shows disconnected
shoulders, straight narrow limbs, a boxy torso, prominent flat jersey panels
and a stretched head projection. A genuine head image alone does not make the
body match the photographed reference. That earlier visual was rejected.

The pinned [original arcade source archive](https://github.com/historicalsource/nba-hangtime/tree/7748fbae7bd695bc2316f48f08a3e2b848842850)
provides usable original body art, without first reverse engineering the N64
port. The new six-file lock is `scripts/rodman/visual-source-lock.json`:

- `IMG/NBA_STN1.IMG`: 190 photographed body frames, including five directions
  of standing, defensive stance and dribbling.
- `IMG/NBA_RUN2.IMG`: 48 further stance/defensive motion frames.
- `IMG/HDS9.IMG`: Rodman head views, hair colors and the 53-color `RODMAN_F`
  flesh palette. These are the same pinned original head bytes acquired earlier.
- `IMG/ANEWP.IMG`: Chicago primary/alternate trim, uniform, swipe and vertical
  panel palettes. The alternate `CHIS` set is white with red panels/trim;
  the primary `CHIP` set is red with white panels/trim.
- `SRC/PLYR.ASM` and `IMG/BBPAL.LOD`: the original palette assembly order,
  thirteen white-shoe colors and source load-list provenance.

`scripts/rodman/extract_visual_reference.py` implements the bounded decode using
the existing Pillow environment. It checks the pinned size/SHA-256 of every
input and follows the actual source palette order: Rodman flesh, Chicago trim,
uniform, shoes, swipe and vertical panel. The first color in the latter palette
records is skipped exactly as in the source code. No arbitrary recoloring or
new uniform artwork is used. ANEWP's final three declared palette slots are
incomplete; the required named Chicago records are fully bounded and intact.

The body frames are shared player art colored with Rodman's assigned palettes,
not a claim of a Rodman-exclusive body scan. The heads remain separate source
sprites. No guessed head attachment or assembled gameplay frame is presented.

Local evidence, all ignored by Git:

- `artifacts/rodman/source-visual-20261127/decoded/hangtime-visual-reference.png`:
  five genuine green head views and twenty body views. White/red standing,
  defensive and dribble rows plus the red/white standing row were inspected.
- `artifacts/rodman/source-visual-20261127/decoded/`: 476 native-size body PNGs
  (238 source records in two Chicago palettes), with `extraction.json` recording
  each original offset, dimensions, anchor and decoded RGBA hash.
- `artifacts/rodman/source-visual-20261127/verification.json`: all 476 saved
  PNGs reloaded and matched their decoded RGBA hashes; filenames are unique.
  All 62 current Rodman package files remain byte-exact.

To recreate the references into ignored artifacts, downloading only the six
pinned files if absent:

```powershell
.venv/Scripts/python.exe scripts/rodman/extract_visual_reference.py --fetch --output artifacts/rodman/source-visual-20261127/decoded
```

## Local ROM

Found and read without modifying:
`C:/Users/jack/Desktop/everdrive_backup_08_14_2026/games/NBA Hangtime (USA).z64`.
The 12,582,912-byte big-endian ROM identifies itself as `NBA HANGTIME`, game
code `NXGE`, header CRC `4E69B487/FE18E290`, SHA-256
`6e1304d5bf8922a652f4063f9d26120ac8c3e9af2a5f8a4f4bc733cf003edf83`.

The N64 sprite format has not been decoded in this pass. These exported PNGs
come from the archived arcade source, not that ROM. No ROM was downloaded,
copied into the package, committed or launched. Exact equivalence between the
archived arcade assets and the shipping N64 version is not established.

## Next visual pass

The reversible V4 study now passes source authoring/save/readback and actual
native model export. All13 original Actions/12 clip BINs,26-joint rig, basketball
and current62 package inputs remain exact. Seventeen texture derivatives retain
original photographed colors; the skin crops use the original Rodman flesh
palette to exclude uniform texels. Torso depth, shoulder bridges, head/neck
seating and shoe volume were corrected after V3 front/side inspection.

Root reviewed all78 pass/dunk source poses and all78 actual decoded GIF frames
in `artifacts/rodman/visual-correction-20261128/source-v4/encoded-three-quarter-v1/`.
The source scene is `7d61970b`, author proof `45273ed5`. These are actor/held-ball
previews; actual physics/projectiles are not rendered. The candidate is still
uninstalled. Full actual packed movies, all12-clip source/native geometry,
whole-sole floor and moving shoulder-contact checks are next before any matched
visual overlay. Earlier failed path attempts and V3 views remain preserved.

Use the inspected white/red body sprites and green-haired Rodman views as the
reference set for a revised editable 3D candidate. Correct the shoulder joins,
torso silhouette, limb anatomy, skin shading, head proportions/UV projection,
white tank/shorts construction and broad red side panels. Match the original
shoes and uniform shading instead of enlarging flat lettering panels.

The acquired assets are 2D photographs/sprites, not a ready-to-import 3D model.
A 3D fighter must still be fitted/authored around the preserved rig, then
reviewed from front/side and in the existing Actions before a matched export.
The source scout has not installed that correction or made a gameplay claim.
An existing coordinator and two workers were already active; their character
ownership and heavy job were preserved, with no third worker or build started.

Detailed study evidence: the source [chest pass](../artifacts/rodman/visual-correction-20261128/source-v4/encoded-three-quarter-v1/rodman_pass_ground-three-quarter.gif)
and [rising dunk](../artifacts/rodman/visual-correction-20261128/source-v4/encoded-three-quarter-v1/rodman_dunk_ground-three-quarter.gif)
contain 35 and 43 ordinary samples, with no added terminal pause. The worker
independently reviewed every RAW and actual decoded frame; its receipt is
`source-v4/worker-full-source-review-v1.json` (`af75aa8a`).
The actual exported model has 1,992 body/224 held-ball triangles and 148,128
bytes, SHA-256 `cf55d1e221b0ed123460552a9a888c8a1ffc5c8292d1df5948eceed61045241b`.
Its receipt is `source-v4/native-export-v1/model-report.json`, SHA-256
`9a88d467147d69079d87fbb6217b34ff2232bd5a150e074262313d4ae00cb9dc`.
The complete later visual layer is planned as 63 files, preserving 57 physical
predecessor inputs and all kit behavior. Source photographs and an export do
not establish native GPU appearance or live acceptance.

The later actual packed V4 pass/dunk movies also received all78 RAW and78
decoded-frame reviews. The remaining measured problem is ground contact:
V6 keeps the improved source-photo body and lowers only the shoes, but the
complete12-clip envelope proves that another constant shoe shift cannot meet
the unchanged two-unit floor bound. Across1,059 genuinely grounded quarter
samples the original foot motion spans roughly0.61..7.17 native units; every
tested constant offset fails. The original general leg solver allowed up to
0.025metres of foot-head drift. Box-out and the three jabs stay planted.

The declared next V7 study retains all13 original editable Actions and adds
four leg-only grounded takes for Idle, ground pass, ground dunk and special
landing. Upper-body/hand/ball channels, physics, markers and the other eight
native clips remain protected. Dunk launch stays at7; its first air-leg pose
may blend back to the exact original air take by8, with that changed domain
reported explicitly. No new grounded take, expanded matched layer or floor
acceptance is claimed before actual source/native measurement and preview.

V7 subsequently passed source authoring/readback and native export with17
Actions. Its whole grounded sole envelope is0.48259..1.50525 native units,
and source shoulders stay connected. The complete1,780-quarter audit found
116 fractional pose discrepancies in ground/air pass and dunk, while every
integer pose in those four clips remains below two units. Grounding passes;
the next V8 study derives four active upper-arm interpolation takes while
retaining all17 V7 references, all integer matrices and all12 V7 BINs exactly.
V7's zero upper-body/hand world deviation is scoped to V7. V8 will report
its fractional source hand/world changes as alignment with existing native
playback, and requires another full audit and full-motion review.
