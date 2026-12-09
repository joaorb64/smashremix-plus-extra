"""Character sprites: extra_characters/<Char>/sprites/<name>.png -> SSB64 (libultra) Sprites for code.

Each PNG becomes, in the build's main.asm (inside the character's scope):

    <Char>.sprites.<name>.sprite     Sprite (sp.h), ready for lbCommonMakeSObjForGObj (0x800CCFDC)
    <Char>.sprites.<name>.WIDTH / HEIGHT

RGBA5551 texture (alpha >= 128 is opaque), split into TMEM-sized strips (one Bitmap each).
attr = SP_TEXSHUF | SP_TRANSPARENT, like the game's HUD sprites: SP_TEXSHUF textures store odd rows
with their 32-bit words swapped (TMEM interleave), as hud_icons._swap_odd_rows undoes. The data lives in the
character's code (RAM), so its pointers are absolute: no file, no relocation.
"""
import os
import re

from PIL import Image

TMEM_BYTES = 4096


def _rgba5551(r, g, b, a):
    return ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (1 if a >= 128 else 0)


def sprite_asm(name, png_path):
    img = Image.open(png_path).convert("RGBA")
    w, h = img.size
    w_img = (w + 3) & ~3                        # 16-bit texels: rows of 8 bytes in TMEM
    strip = max(1, min(h, TMEM_BYTES // (w_img * 2)))
    px = img.load()
    rows = []
    for y in range(h):
        words = [_rgba5551(*px[x, y]) if x < w else 0 for x in range(w_img)]
        if (y % strip) % 2:                     # SP_TEXSHUF: odd rows (of each strip, as loaded into TMEM)
            for i in range(0, w_img, 4):        # have their 32-bit words swapped in each 64-bit pair
                words[i:i + 4] = words[i + 2:i + 4] + words[i:i + 2]
        rows.append("            dh " + ", ".join(f"0x{v:04X}" for v in words))
    bitmaps = []
    for i, y0 in enumerate(range(0, h, strip)):
        n = min(strip, h - y0)
        bitmaps.append(f"            dh WIDTH, {w_img}, 0, 0\n"
                       f"            dw texture + {y0 * w_img * 2}\n"
                       f"            dh {n}, 0")
    return f"""        // {os.path.basename(png_path)}: {w}x{h} RGBA5551, {len(bitmaps)} strip(s)
        scope {name} {{
            constant WIDTH({w})
            constant HEIGHT({h})
            OS.align(8)
            texture:
{chr(10).join(rows)}
            OS.align(8)
            bitmaps:
{chr(10).join(bitmaps)}
            OS.align(8)
            sprite:
            dh 0, 0, WIDTH, HEIGHT          // x, y, width, height
            float32 1.0, 1.0                // scalex, scaley
            dh 0, 0, 0x0201, 0              // expx, expy, attr (SP_TEXSHUF | SP_TRANSPARENT), zdepth
            db 0xFF, 0xFF, 0xFF, 0xFF       // red, green, blue, alpha
            dh 0, 0                         // startTLUT, nTLUT
            dw 0                            // LUT
            dh 0, 0, {len(bitmaps)}, 0      // istart, istep, nbitmaps, ndisplist
            dh {strip}, {strip}             // bmheight, bmHreal
            db 0, 2, 0, 0                   // bmfmt RGBA, bmsiz 16b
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
        name = os.path.splitext(f)[0]
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError(f"sprites/{f}: the file name must be a valid asm identifier")
        parts.append(sprite_asm(name, os.path.join(folder, f)))
    with open(os.path.join(output_path, "sprites.asm"), "w", encoding="utf-8") as out:
        out.write("    // Sprites, auto generated from sprites/*.png (smashremix_extra/character/sprites.py)\n")
        out.write("    scope sprites {\n" + "\n".join(parts) + "    }\n")
    return True
