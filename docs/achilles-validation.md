# Achilles first-pass evidence

This is an offline native baseline using gamekorp's actual CC0 mesh/diffuse with
new spear/shield props. Native Captain gameplay/animation is inherited. Damage
strength/red anger, Down B reflection, Neutral B charging spear and Marth-like
spear A attacks are required next-pass work, not implemented behavior. No live
emulator test was performed.

## Source and native export

- Primary artist source:
  [gamekorp, Achilles Spartan Greek Warrior](https://opengameart.org/content/achilles-spartan-greek-warrior),
  CC0, published January 15, 2017. The package preserves the included license and
  credit. This is independent art, not a game/film extraction or historical claim.
- Actual ZIP acquired through its ordinary public attachment: 3,583,785B,
  SHA-256 `c0848c6b01331a1065b34185eb2063d7541953e39f5ee756300b63772d6b608e`.
- Archive has body OBJ 2768 vertices / 4848 triangles, one 2048x2048 diffuse, license
  and previews. No skeleton, weights or animations were supplied. The source
  preview weapons are not claimed as supplied archive meshes; spear and shield
  geometry are original here. Raw originals remain ignored under
  `artifacts/achilles/source/`, with fetcher and hashes in the owned script folder.
- OBJ SHA-256:
  `e171fbe0ac676bfda9ed5c409e4b7820f269f8da682047eae55088a9118adc3d`.
  Diffuse SHA-256:
  `a19707badf9bf5a21c392fa97986506b8bc212fc97d42c0f29f48eceadc9f117`.
- Explicit anatomy calibration fits the source to the unchanged native26
  contract. Per-region reduction and exact UV clipping onto 16 native 32x32 tiles
  preserve diffuse sampling. 49 triangles degenerate after native quantization
  were removed; body 2199 triangles plus 184 original prop triangles total 2383.
  Model 165,520B fits the 256,000B working budget; each RGBA16 tile 2048B fits TMEM.
- `extra_characters/Achilles/achilles.blend` is the packed editable source,
  274,689B. Source SHA-256:
  `629f1a29096b9b00ca2e5d126b26b84db2f448164da831c0af0af9648a7da555`.
  Character model SHA-256:
  `f315b7b4fec3b67ee05110e230e18991c0a05309b78c4559500cea52da2791c7`.
- Seven focused checks pass: valid native relocations/dependency chains,
  anatomical display streams/vertex-cache indices, shared variants, matched
  source/resource hashes, malformed OBJ rejection, original source counts/UV
  presence, and native tile hashes/size/opacity/TMEM budget.
- Detailed source/export evidence remains ignored in
  `artifacts/achilles/exports/20261125-223202-874080/`; the tracked package
  manifest retains only compact provenance, per-region counts and hashes.
- Source-only CPU preview: `artifacts/achilles/preview/first-pass.png`. Scene
  hash was unchanged by rendering. Parent inspected actual armor, helmet crest,
  tunic, sandals, spear and round shield as a readable rough first pass. Angular
  face/torso, joint seams and hand/weapon alignment remain visual review gates.
  This preview is not evidence of in-game rendering, hitboxes or motion.

## Scoped candidate

`scripts/build-achilles.ps1 -SkipExport` exited zero. Seven targeted tests passed
in 0.106 seconds; appender and assembler succeeded with fresh ROM/log/symbols.

- Current scoped fighter ID: `0x4D`. IDs vary with the selected fighter set.
- Captured ROM:
  `artifacts/achilles/builds/20261125-223257-153897/Achilles-baseline.z64`.
- ROM SHA-256:
  `e84c85fae2fe1bd4508b49ca9aa4219bd6c9e4894fa796a8031f0b7f87246251`.
- Matching symbols: the same folder's `symbols.log`, SHA-256
  `f80c9c0c871b5f160fa95b0c53b898661800975e7183103d7f58269b1a87f320`.
- CIC6103 independently recalculated header CRC: `000DC062 / 1A1AF6D5`.
- ROM/symbol/source-manifest hashes and canonical InputDelay bytes were
  independently verified. The same folder contains `build.json`,
  `verification.json` and unit/append/assembly logs.
- Blender, export, tests and build used the existing resource lease with at
  most two threads and below-normal priority. Heavy slot released after capture.

## Pending manual and custom gates

The user runs the emulator. Pending checks: selection/spawn, move/turn,
jump/fall/land, shield/hurt, jabs/tilts/smashes/aerials, inherited specials,
grabs/throws, costume selection, KO/respawn and a complete match. Props follow
their hand joints under inherited motions; spear hitboxes, charging behavior
and shield reflection do not exist yet. Native costume slots share the first
visual; final menu/stock/name art, announcer/voice/taunt and entrance/victory are
pending. No installs, emulator operation or changes to existing fighters were
performed.

Next implement damage-based strength and visible red anger, Down B reflection
and Neutral B charging spear with matching readable poses/events. Adapt the
Marth Melee A-attack feel to the spear and iterate throws/transitions/presentation.
