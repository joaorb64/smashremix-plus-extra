"""Character sprites: extra_characters/<Char>/sprites/<name>.png -> SSB64 (libultra) Sprites for code.

Each PNG becomes, in the build's main.asm (inside the character's scope):

    <Char>.sprites.<name>.sprite     Sprite (sp.h), ready for lbCommonMakeSObjForGObj (0x800CCFDC)
    <Char>.sprites.<name>.WIDTH / HEIGHT

The texture format is RGBA5551, or the one in the file name: <name>.<format>.png (still <name> in asm).
"Tint" is the sprite's own red / green / blue (SObj+0x28), which code can change.

    rgba16   15-bit colour, alpha on/off (>= 128)           2 bytes a pixel, not tinted
    rgba32   full colour and alpha                          4 bytes, not tinted
    ci4/ci8  rgba16 colours from a palette of 16 / 256      1/2 / 1 byte + palette, not tinted
             (too many colours is an error: reduce them in the PNG). Each has its own palette: swapping
             bitmaps between two of them also needs the same colours, or a swap of sprite.LUT.
    ia4      grey (3 bits), alpha on/off                    1/2 byte, tinted
    ia8      grey and alpha, 4 bits each                    1 byte, tinted
    ia16     grey and alpha, 8 bits each                    2 bytes, tinted
    i4/i8    a mask in the tint colour, each pixel's alpha  1/2 / 1 byte
             is the PNG's brightness x alpha. sprite.alpha is ignored.

For ia*, white is the tint, black is the SObj's environment colour (SObj+0x80), greys blend the two.

Textures are split into TMEM-sized strips (one Bitmap each). attr = SP_TEXSHUF | SP_TRANSPARENT, like the
game's HUD sprites: the game loads a strip as one block, so odd rows are stored with their 32-bit words
swapped (TMEM interleave), as hud_icons._swap_odd_rows undoes. The data lives in the character's code
(RAM), so its pointers are absolute: no file, no relocation.
"""
import os
import re

from PIL import Image

TMEM_BYTES = 4096                               # half of it holds the palette of a ci sprite

RGBA, CI, IA, I = 0, 2, 3, 4                    # bmfmt


def _grey(r, g, b):
    return (r * 299 + g * 587 + b * 114) // 1000


def _rgba5551(r, g, b, a):
    return ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (1 if a >= 128 else 0)


# name: (bmfmt, bits a texel, RGBA -> texel; None = palette index)
FORMATS = {
    "rgba16": (RGBA, 16, _rgba5551),
    "rgba32": (RGBA, 32, lambda r, g, b, a: (r << 24) | (g << 16) | (b << 8) | a),
    "ci4": (CI, 4, None),
    "ci8": (CI, 8, None),
    "ia4": (IA, 4, lambda r, g, b, a: ((_grey(r, g, b) >> 5) << 1) | (1 if a >= 128 else 0)),
    "ia8": (IA, 8, lambda r, g, b, a: ((_grey(r, g, b) >> 4) << 4) | (a >> 4)),
    "ia16": (IA, 16, lambda r, g, b, a: (_grey(r, g, b) << 8) | a),
    "i4": (I, 4, lambda r, g, b, a: (_grey(r, g, b) * a // 255) >> 4),
    "i8": (I, 8, lambda r, g, b, a: _grey(r, g, b) * a // 255),
}


def _words(values, bits):
    """Texels of a row (a multiple of 64 bits) -> (asm data op, its values as hex)."""
    if bits == 4:
        values = [(values[i] << 4) | values[i + 1] for i in range(0, len(values), 2)]
        bits = 8
    op = {8: "db", 16: "dh", 32: "dw"}[bits]
    return op, ", ".join(f"0x{v:0{bits // 4}X}" for v in values)


def sprite_asm(name, png_path, fmt="rgba16"):
    bmfmt, bits, convert = FORMATS[fmt]
    img = Image.open(png_path).convert("RGBA")
    w, h = img.size
    px = img.load()

    palette = []
    if bmfmt == CI:
        colour = {(x, y): _rgba5551(*px[x, y]) for y in range(h) for x in range(w)}
        colour = {k: v if v & 1 else 0 for k, v in colour.items()}      # one entry for all clear pixels
        palette = sorted(set(colour.values()) | {0})                    # (0 also pads the rows)
        if len(palette) > 1 << bits:
            raise ValueError(f"{png_path}: {len(palette)} colours (with transparent), {fmt} holds {1 << bits}")
        index = {v: i for i, v in enumerate(palette)}

        def pixel(x, y):
            return index[colour[x, y]]
    else:
        def pixel(x, y):
            return convert(*px[x, y])

    # texels in a TMEM word (32-bit ones are split over both halves of TMEM: 4 a word too)
    group = 4 if bits == 32 else 64 // bits
    w_img = (w + group - 1) & ~(group - 1)      # rows of whole words
    row_bytes = w_img * bits // 8
    limit = TMEM_BYTES // 2 if bmfmt == CI else TMEM_BYTES
    if row_bytes > limit:
        raise ValueError(f"{png_path}: too wide for {fmt}, at most {limit * 8 // bits} pixels")
    strip = min(h, limit // row_bytes)
    # the game works out a 4-bit row's TMEM size from width / 2, rounded down: keep that width even
    bitmap_w = w + (w & 1) if bits == 4 else w

    rows = []
    for y in range(h):
        texels = [pixel(x, y) if x < w else 0 for x in range(w_img)]
        if (y % strip) % 2:                     # SP_TEXSHUF: odd rows (of each strip, as loaded into TMEM)
            half = group // 2
            for i in range(0, w_img, group):    # have their 32-bit words swapped in each 64-bit pair
                texels[i:i + group] = texels[i + half:i + group] + texels[i:i + half]
        op, values = _words(texels, bits)
        rows.append(f"            {op} {values}")
    bitmaps = []
    for y0 in range(0, h, strip):
        n = min(strip, h - y0)
        bitmaps.append(f"            dh {bitmap_w}, {w_img}, 0, 0\n"
                       f"            dw texture + {y0 * row_bytes}\n"
                       f"            dh {n}, 0")

    n_tlut, lut, tlut = 0, "0", ""
    if bmfmt == CI:
        n_tlut, lut = 1 << bits, "palette"
        entries = palette + [0] * (n_tlut - len(palette))
        tlut = ("\n            OS.align(8)\n            palette:\n"
                + "\n".join(f"            dh {_words(entries[i:i + 16], 16)[1]}" for i in range(0, n_tlut, 16)))

    return f"""        // {os.path.basename(png_path)}: {w}x{h} {fmt}, {len(bitmaps)} strip(s)
        scope {name} {{
            constant WIDTH({w})
            constant HEIGHT({h})
            OS.align(8)
            texture:
{chr(10).join(rows)}{tlut}
            OS.align(8)
            bitmaps:
{chr(10).join(bitmaps)}
            OS.align(8)
            sprite:
            dh 0, 0, WIDTH, HEIGHT          // x, y, width, height
            float32 1.0, 1.0                // scalex, scaley
            dh 0, 0, 0x0201, 0              // expx, expy, attr (SP_TEXSHUF | SP_TRANSPARENT), zdepth
            db 0xFF, 0xFF, 0xFF, 0xFF       // red, green, blue, alpha
            dh 0, {n_tlut}                         // startTLUT, nTLUT
            dw {lut}                            // LUT
            dh 0, 0, {len(bitmaps)}, 0      // istart, istep, nbitmaps, ndisplist
            dh {strip}, {strip}             // bmheight, bmHreal
            db {bmfmt}, {[4, 8, 16, 32].index(bits)}, 0, 0                   // bmfmt, bmsiz
            dw bitmaps                      // bitmap
            dw 0, 0                         // rsp_dl, rsp_dl_next
            dh 0, 0                         // frac_s, frac_t
        }}
"""


def build(original_path, output_path):
    """Writes output_path/sprites.asm for original_path/sprites/*.png; returns True if there is one."""
    folder = os.path.join(original_path, "sprites")
    if not os.path.isdir(folder):
        return False
    pngs = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
    if not pngs:
        return False
    parts = []
    for f in pngs:
        name, fmt = os.path.splitext(f)[0], "rgba16"
        base, dot, suffix = name.rpartition(".")
        if dot and suffix.lower() in FORMATS:
            name, fmt = base, suffix.lower()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError(f"sprites/{f}: the file name must be a valid asm identifier")
        parts.append(sprite_asm(name, os.path.join(folder, f), fmt))
    with open(os.path.join(output_path, "sprites.asm"), "w", encoding="utf-8") as out:
        out.write("    // Sprites, auto generated from sprites/*.png (smashremix_extra/character/sprites.py)\n")
        out.write("    scope sprites {\n" + "\n".join(parts) + "    }\n")
    return True
