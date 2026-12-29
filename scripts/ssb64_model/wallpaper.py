"""A stage's background picture: MPGroundData.wallpaper, a Sprite (RSP sprite library) in its own
file (a stage folder: background.bin), drawn behind everything by the game."""
import struct

from PIL import Image

FIELD = 0x48                    # MPGroundData.wallpaper (Sprite *)


def decode_sprite(d, o):
    """A Sprite (w, h, bitmap strips; decomp PR/sp.h) at o, its pointers relocated as
    low-halfword word offsets -> RGBA image."""
    w, h = struct.unpack_from('>hh', d, o + 4)
    nbitmaps = struct.unpack_from('>h', d, o + 0x28)[0]
    fmt, siz = d[o + 0x30], d[o + 0x31]
    bitmaps = struct.unpack_from('>H', d, o + 0x36)[0] * 4
    lut = struct.unpack_from('>H', d, o + 0x22)[0] * 4                 # (CI: the palette)
    bpp = 4 << siz
    im = Image.new('RGBA', (w, h))
    y = 0
    for i in range(nbitmaps):
        b = bitmaps + 0x10 * i
        stride = struct.unpack_from('>h', d, b + 2)[0]
        buf = struct.unpack_from('>H', d, b + 0xA)[0] * 4
        rows = struct.unpack_from('>h', d, b + 0xC)[0]
        row_bytes = stride * bpp // 8
        for r in range(min(rows, h - y)):
            row = bytearray(d[buf + r * row_bytes:buf + (r + 1) * row_bytes])
            if r % 2:                       # odd rows are stored as TMEM loads them: words swapped
                half = 8 if siz == 3 else 4
                for k in range(0, len(row) - 2 * half + 1, 2 * half):
                    row[k:k + 2 * half] = row[k + half:k + 2 * half] + row[k:k + half]
            px = []
            for x in range(min(w, stride)):
                if siz == 3:
                    px.append(tuple(row[4 * x:4 * x + 4]))
                    continue
                if siz == 2:
                    v = row[2 * x] << 8 | row[2 * x + 1]
                else:
                    c = row[x] if siz == 1 else (row[x // 2] >> (0 if x % 2 else 4)) & 15
                    if fmt != 2:
                        g = c if siz == 1 else c * 17
                        px.append((g, g, g, 255))
                        continue
                    v = struct.unpack_from('>H', d, lut + 2 * c)[0]
                px.append(((v >> 11) * 255 // 31, (v >> 6 & 31) * 255 // 31, (v >> 1 & 31) * 255 // 31, 255))
            line = Image.new('RGBA', (len(px), 1))
            line.putdata(px)
            im.paste(line, (0, y + r))
        y += rows
    return im
