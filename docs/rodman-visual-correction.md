# Rodman: Hangtime visual correction

User direction received November 27, 2026: the current fighter does not look
like NBA Hangtime. The supplied screenshot is the visual target: green cropped
hair, a lean photographed athlete, white Chicago uniform with broad red side
panels/trim, and white basketball shoes. This is a visual fix request; preserve
the current basketball moves, native rig and all authored Actions.

## Original assets acquired and inspected

The current package's head images originate in Hangtime, but the body is newly
authored geometry with flat materials and newly drawn red jersey lettering.
The inspected `artifacts/rodman/preview/first-pass.png` shows disconnected
shoulders, straight narrow limbs, a boxy torso, prominent flat jersey panels
and a stretched head projection. A genuine head image alone does not make the
body match the photographed reference. The current visual is not accepted.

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
