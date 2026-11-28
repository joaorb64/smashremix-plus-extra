# NBA Hangtime — Dennis Rodman source scout

November 27 follow-up: the user rejected the current body's Hangtime likeness.
[Original body frames and exact Chicago palettes are now decoded and reviewed](rodman-visual-correction.md),
and the user's N64 ROM was found and identified read-only. The new exports are
from the archived arcade source, not a ROM extraction or 3D model. The earlier
source scout below is historical; the fighter's visual correction is pending.

Inspected 2026-11-25. This is source research for a later fighter pass; it does
not add a Rodman package or establish final move inputs.

## Actual Hangtime source obtained

The strongest starting point found is the archived original
[NBA Hangtime source tree](https://github.com/historicalsource/nba-hangtime/tree/7748fbae7bd695bc2316f48f08a3e2b848842850),
pinned to revision `7748fbae7bd695bc2316f48f08a3e2b848842850`.
It contains Midway image containers, image load lists and game assembly. The
exact shipping arcade revision of every archived file is not established. Do
not describe these files as the SNES or Nintendo 64 port, or as a 3D mesh.

- [SRC/PLYRAT.ASM, lines 728–741](https://github.com/historicalsource/nba-hangtime/blob/7748fbae7bd695bc2316f48f08a3e2b848842850/SRC/PLYRAT.ASM#L728-L741)
  places Rodman in the Chicago table and associates his head/flesh with the
  Chicago primary/alternate uniform and trim palettes.
- [IMG/BBMUG.LOD, lines 45–57](https://github.com/historicalsource/nba-hangtime/blob/7748fbae7bd695bc2316f48f08a3e2b848842850/IMG/BBMUG.LOD#L45-L57)
  assigns seventeen Rodman head frames (`RODMAN0` through `RODMAN16`) and eight
  color records (`RODCLR1` through `RODCLR8`) to `HDS9.IMG`. A bounded local
  decode and visual inspection verified the head views and blue, green, black,
  orange, pink, red, white and yellow hair samples. `RODMAN0` is a tiny blank
  record; the other sixteen named head records contain the photographed views.
- [SRC/PLYRDSEQ.ASM](https://github.com/historicalsource/nba-hangtime/blob/7748fbae7bd695bc2316f48f08a3e2b848842850/SRC/PLYRDSEQ.ASM#L94-L141)
  and [SRC/PLYRDSQ2.ASM](https://github.com/historicalsource/nba-hangtime/blob/7748fbae7bd695bc2316f48f08a3e2b848842850/SRC/PLYRDSQ2.ASM)
  provide original basketball/dunk sequences, including alley-oop elevation,
  ball-slam timing and landing frames. These are useful animation references;
  they are not native Smash skeletal animations or Rodman-exclusive actions.

The 1,921-entry recursive tree has no `.obj`, `.fbx`, `.blend`, `.dae`, `.3ds`,
`.smd` or `.lwo` model file. Its photographed sprite/head assets can guide an
original native-compatible body, texture and basketball animation pass. A
different game's Rodman mesh would need its own exact source and attribution.

Three small source containers were downloaded without running external code:

| Original path | Bytes | SHA-256 |
| --- | ---: | --- |
| `IMG/HDS9.IMG` | 177,064 | `394ab4687dd717e0bf8f21c0d96dd19c48bc8d1ab6611d402d50f5b5ff069875` |
| `IMG/ARC/DUNKS.IMG` | 466,732 | `b1a72bee45e19cecbd85be65801f8c453ae745fd8f509b6a4cd68cae724d82b9` |
| `IMG/ARC/NDUNKS5.IMG` | 305,406 | `3e6589db1efdfb23b9e9d34e21f359aed5be4db4ff1770de06b7f6bc4da7cfb1` |

Local containers, seven supporting text files, tree metadata and a provenance
manifest are in ignored `artifacts/rodman/source/`. The 25 Rodman head/color
records are decoded there as individual PNGs and
`rodman-head-reference-sheet.png`; `head-extract.json` records the source hash,
record dimensions, palette names and extraction method. No arcade ROM was
downloaded or emulator launched. The two dunk containers remain undecoded.

## Other sources and practical next step

[Asure's Midway IMG tool](https://github.com/Asure/midway-imgtool) documents the
same IMG/LOD asset flow and includes source code. It requires a DOS environment
for its GUI; it was inspected, not installed or executed. The head decode used
only existing Python/Pillow and bounded reads of the IMG header, image indices
and XRGB1555 palettes. The published
[tinktinp IMG layout](https://github.com/tinktinp/img-viewer/blob/623108ee0dda83b3a794b01f2d074ffb22702382/packages/image-viewer/src/parse-image-header.ts)
was inspected as the format reference; no downloaded executable, JavaScript or
dependency was run. This took under one second and used no heavy resource.

Next, retain those genuine head textures as references or presentation assets,
decode a small dunk reference sheet, and author or source a suitable body. A
head-textured original 3D body is a reasonable first-pass adaptation only if its
new geometry is labeled honestly. Keep any decoder and exported references
under the Rodman namespace.

The [Spriters Resource Hangtime page](https://www.spriters-resource.com/snes/nbahangtime/)
is specifically the SNES version and was not verified to contain a complete
Rodman player sheet. No Models Resource Rodman download was verified in this
bounded search.

A [CGTrader Rodman Bulls model by 3dddpassion](https://www.cgtrader.com/3d-models/character/man/t-pose-rigged-dennis-rodman-chicago-bulls-79211b78-83ea-464f-97fb-4671fdaff828)
lists rigged Blender/FBX/OBJ geometry, approximately 45,000 polygons, behind a
paid purchase. It is a modern independent model, not an acquired Hangtime
asset; no purchase or download was made. Its vendor sample endpoint timed out.

Preserve the requested Hangtime identity: the verified Chicago uniform/head
sources, basketball handling and exaggerated dunk actions. Select individual
move bindings during the fighter pass after inspecting the source frames.
