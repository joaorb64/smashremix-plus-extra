# Gengar recolors

## Current implementation

Gengar has eight costume IDs:

| ID | Name | Body color |
|---:|---|---|
| 0 | Standard | Brightened purple (`#805889`) |
| 1 | Game Boy | Near-black (`#100D16`) with lavender warm accents |
| 2 | Pink | `#B93682` |
| 3 | Red | `#8F2433` |
| 4 | Blue | `#294D8C` |
| 5 | Yellow | `#C89C24` |
| 6 | Slimer | Ghostbusters-style green (`#58B928`) |
| 7 | White | `#CBC4D2` |

This first pass is palette-only. It does not change geometry, UVs, texture
indexes, or normal smoothing. The builder does rotate the 1,262 preserved
Stadium vertex normals 180 degrees around Y so they match the presentation
rotation already applied to the vertex positions. The colors are starting
points and can be tuned later in the generator.

## Why Gengar needs a custom path

The active Stadium model is one rigid raw display list on fighter part 1. Its
six CI textures refer directly to palettes embedded in `character.bin`; they
are not connected to Smash 64's normal material-costume animation tables.
Changing normal costume metadata alone can therefore change the costume ID and
shade without changing Gengar's body.

`scripts/build_gengar_recolors.py` preserves costume 0 and appends seven copies
of the body command stream. Geometry and texture-index data remain shared, but
each copy points to its own small recolored palette payloads. The generated
resource grows from `0x29990` to `0x319F8` bytes and remains below the
`0x3FFFC` relocation sentinel.

At runtime, `Gengar.apply_costume_` selects the matching command stream through
part 1's `DObjDLLink`. The relocated resource base is cached per player, so
mirror matches can show independent costumes. The shared costume selector
performs its normal material update first and invokes the Gengar helper only
for Gengar. Gengar's CSS maximum costume ID is explicitly set to 7 because
+EXTRA fighter IDs are assigned dynamically.

## Controls and defaults

On the character-select screen, C-left and C-right cycle costume IDs. C-up and
C-down continue to change the normal lighter/darker shade.

The direct defaults are standard, blue, Slimer green, and Game Boy. Team
defaults are red, blue, and Slimer green; the optional yellow team uses the
yellow costume.

## Regenerating and tuning

Edit the RGB values in `COSTUMES` in `scripts/build_gengar_recolors.py`, then
run:

```powershell
python scripts/build_gengar_recolors.py
```

The script accepts either the verified original resource or its own generated
output, rebuilds deterministically, reconstructs the relocation chain, checks
all relocated targets, and verifies that every costume display list terminates.
After regeneration, use the focused build and Project64 workflow documented in
`.codex/skills/develop-smash-remix-character/`.

## Verified baseline

- Focused fighter ID: `0x4D` (IDs are build-dependent)
- Generated `character.bin` SHA-256:
  `c0368d89f5fcc3f19489900494c1642191c5d0b0449f093318cfc454a17e8b44`
- Clean focused ROM SHA-256:
  `a1266001b1e05d0a9a3f8908f36ab6696431c267ab8321c6a43583a4f03230f8`
- Build result: passed
- Live result: costume cycling displayed different palette colors without an
  error or crash.
