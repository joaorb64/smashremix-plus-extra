"""Title screen logo: replace Smash Remix's logo with the "+Extra" one at build time.

File 0xA7 holds the title screen's sprites. Remix draws a black burst sprite (0x245C8)
behind the logo sprite (0x3DC88), both patched in Boot.asm. The 2-line logo does not fit
the new 3-line art, so the whole logo (burst included) is one RGBA32 sprite (the title
screen draws it SP_TRANSPARENT, so the edges blend), cropped to the art and written over
the old logo's pixels plus the burst's buffers: every burst bitmap is pointed at one blank
buffer. The game centres the sprite on its position, so Boot.asm's y depends on the height
(boot_y). File size and sprite offsets are unchanged.
"""
import struct

from PIL import Image

from smashremix_extra.character.gen_victory_image import (
    STRIP_PAD, TMEM_BYTES, _swap_qwords)

FILE_ID = 0xA7
FILE_TBL_OFFSET = 36496        # file table "internal offset": head of the relocation chain
LOGO_BOX = (224, 176)        # the art fits in this times LOGO_SCALE
LOGO_SCALE = 0.8             # keeps clear of the Press Start text
LOGO_TOP = 24                # screen y of the sprite's top edge
BURST_SPRITE = 0x245C8         # Remix's black burst (I4), drawn behind the logo
LOGO_SPRITE = 0x3DC88          # the logo (RGBA32 176x120), its bitmaps at 0x3DAA8
LOGO_BITMAPS = 0x3DAA8
LOGO_DATA = 0x290A8            # start of the logo's pixel strips


def _share_burst_buffer(data: bytearray) -> tuple[int, int]:
    """Points every strip of the old burst sprite at its first buffer, blanked
    (intensity 0 = transparent). Returns the (start, end) of the other buffers."""
    n = struct.unpack_from(">h", data, BURST_SPRITE + 0x28)[0]
    bitmaps = struct.unpack_from(">H", data, BURST_SPRITE + 0x36)[0] * 4
    bufs = []
    for i in range(n):
        buf, rows = struct.unpack_from(">Hh", data, bitmaps + i * 16 + 10)
        # strips are 2576 bytes for 16 rows: 161 bytes a row
        bufs.append((buf * 4, rows * 161))
        struct.pack_into(">H", data, bitmaps + i * 16 + 10, bufs[0][0] // 4)
    first, size = bufs[0]
    data[first:first + size] = bytes(size)
    return bufs[1][0] - len(STRIP_PAD), bufs[-1][0] + bufs[-1][1]


def _write_sprite32(data: bytearray, image: Image.Image) -> None:
    """Writes `image` as an RGBA32 sprite: strips over the burst's spare buffers and the
    old logo's pixel data, bitmap structs at LOGO_BITMAPS and the Sprite header at
    LOGO_SPRITE (the relocation chain head and tail stay where they were)."""
    width, height = image.size
    row_texels = -(-width // 4) * 4         # _swap_qwords works on 16 bytes
    row_bytes = row_texels * 4
    strip_rows = TMEM_BYTES // row_bytes
    num_strips = -(-height // strip_rows)
    canvas = Image.new("RGBA", (row_texels, height), (0, 0, 0, 0))
    canvas.paste(image, (0, 0))
    pixels = canvas.tobytes()
    regions = [list(_share_burst_buffer(data)), [LOGO_DATA, LOGO_BITMAPS]]
    strips = []
    for i in range(num_strips):
        rows = min(strip_rows, height - i * strip_rows)
        size = len(STRIP_PAD) + rows * row_bytes
        region = next((r for r in regions if r[1] - r[0] >= size), None)
        if region is None:
            raise ValueError("title logo does not fit: lower LOGO_SCALE")
        pos = region[0]
        region[0] += size
        data[pos:pos + len(STRIP_PAD)] = STRIP_PAD
        pos += len(STRIP_PAD)
        strips.append((pos, rows))
        for r in range(rows):
            y = i * strip_rows + r
            row = pixels[y * row_bytes:(y + 1) * row_bytes]
            data[pos:pos + row_bytes] = _swap_qwords(row) if r % 2 else row
            pos += row_bytes
    if LOGO_BITMAPS + num_strips * 16 > LOGO_SPRITE:
        raise ValueError("title logo has too many strips: lower LOGO_SCALE")
    for i, (buf, rows) in enumerate(strips):
        nxt = (LOGO_BITMAPS + (i + 1) * 16 + 8) // 4 if i + 1 < num_strips \
            else (LOGO_SPRITE + 0x34) // 4
        struct.pack_into(">hhhhHHhh", data, LOGO_BITMAPS + i * 16,
                         width, row_texels, 0, 0, nxt, buf // 4, rows, 0)
    # keep the old header's fields, change size / format
    struct.pack_into(">hh", data, LOGO_SPRITE + 4, width, height)
    struct.pack_into(">hhhhBB", data, LOGO_SPRITE + 0x28, num_strips, num_strips * 12 + 24,
                     strip_rows, strip_rows, 0, 3)        # RGBA, 32 bit
    struct.pack_into(">H", data, LOGO_SPRITE + 0x36, LOGO_BITMAPS // 4)


def logo_image(png_path: str) -> Image.Image:
    """The art scaled into LOGO_BOX * LOGO_SCALE, with even sides."""
    art = Image.open(png_path).convert("RGBA")
    k = min(LOGO_BOX[0] * LOGO_SCALE / art.width, LOGO_BOX[1] * LOGO_SCALE / art.height)
    size = (round(art.width * k), round(art.height * k))
    art = art.resize(size, Image.LANCZOS)   # Pillow premultiplies alpha: no fringes
    out = Image.new("RGBA", (size[0] + size[0] % 2, size[1] + size[1] % 2), (0, 0, 0, 0))
    out.paste(art, (0, 0))
    return out


def boot_y(png_path: str) -> int:
    """Boot.asm y (the sprite's centre) that puts its top edge at LOGO_TOP."""
    return LOGO_TOP + logo_image(png_path).height // 2


def build(file_data: bytes, png_path: str) -> bytes:
    """New file 0xA7 data: the +Extra logo in the logo sprite, the old burst blanked."""
    data = bytearray(file_data)
    _write_sprite32(data, logo_image(png_path))
    return bytes(data)
