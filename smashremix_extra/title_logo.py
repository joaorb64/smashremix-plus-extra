"""Title screen logo: replace Smash Remix's logo with the "+Extra" one at build time.

File 0xA7 holds the title screen's sprites. Remix draws a black burst sprite (0x245C8)
behind the logo sprite (0x3DC88), both patched in Boot.asm. The 2-line logo does not fit
the new 3-line art, so the whole logo (burst included) is built as one RGBA16 sprite
appended to the file, linked into the file's relocation chain; the old burst sprite is
pointed at a tiny transparent sprite. Boot.asm's two offsets are patched to the new ones.
"""
import struct

from PIL import Image

from smashremix_extra.character.gen_victory_image import (
    STRIP_PAD, TMEM_BYTES, _swap_words, _to_rgba16)

FILE_ID = 0xA7
FILE_TBL_OFFSET = 36496        # file table "internal offset": head of the relocation chain
LOGO_SIZE = (224, 176)       # the sprite
LOGO_SCALE = 0.9             # the art inside it (keeps clear of the Press Start text)
BURST_SPRITE = 0x245C8         # Remix's black burst (I4), drawn behind the logo
LOGO_SPRITE = 0x3DC88          # the logo (RGBA32 176x120), its bitmaps at 0x3DAA8
LOGO_BITMAPS = 0x3DAA8
LOGO_DATA = 0x290A8            # start of the logo's pixel strips


def _burst_buffers(data: bytes) -> list[tuple[int, int]]:
    """(offset, size) of the old burst sprite's strip buffers."""
    n = struct.unpack_from(">h", data, BURST_SPRITE + 0x28)[0]
    bitmaps = struct.unpack_from(">H", data, BURST_SPRITE + 0x36)[0] * 4
    out = []
    for i in range(n):
        _, _, _, _, _, buf, rows, _ = struct.unpack_from(">hhhhHHhh", data, bitmaps + i * 16)
        # strips are 2576 bytes for 16 rows: 161 bytes a row
        out.append((buf * 4, rows * 161))
    return out


def _write_sprite16(data: bytearray, image: Image.Image) -> None:
    """Writes `image` as an RGBA16 sprite over the old logo's pixel data: strips from
    LOGO_DATA, bitmap structs at LOGO_BITMAPS and the Sprite header at LOGO_SPRITE (the
    relocation chain head and tail stay where they were)."""
    width, height = image.size
    row_texels = -(-width // 4) * 4
    row_bytes = row_texels * 2
    strip_rows = min(TMEM_BYTES // row_bytes, 2048 // row_texels)
    num_strips = -(-height // strip_rows)
    pixels = _to_rgba16(image, row_texels)
    pos = LOGO_DATA
    strips = []
    for i in range(num_strips):
        rows = min(strip_rows, height - i * strip_rows)
        data[pos:pos + 8] = STRIP_PAD
        pos += 8
        strips.append((pos, rows))
        for r in range(rows):
            y = i * strip_rows + r
            row = pixels[y * row_bytes:(y + 1) * row_bytes]
            data[pos:pos + row_bytes] = _swap_words(row) if r % 2 else row
            pos += row_bytes
    if pos > LOGO_BITMAPS or LOGO_BITMAPS + num_strips * 16 > LOGO_SPRITE:
        raise ValueError("title logo does not fit the old logo's space")
    for i, (buf, rows) in enumerate(strips):
        nxt = (LOGO_BITMAPS + (i + 1) * 16 + 8) // 4 if i + 1 < num_strips \
            else (LOGO_SPRITE + 0x34) // 4
        struct.pack_into(">hhhhHHhh", data, LOGO_BITMAPS + i * 16,
                         width, row_texels, 0, 0, nxt, buf // 4, rows, 0)
    # keep the old header's fields, change size / format
    struct.pack_into(">hh", data, LOGO_SPRITE + 4, width, height)
    struct.pack_into(">hhhhBB", data, LOGO_SPRITE + 0x28, num_strips, num_strips * 12 + 24,
                     strip_rows, strip_rows, 0, 2)        # RGBA, 16 bit
    struct.pack_into(">H", data, LOGO_SPRITE + 0x36, LOGO_BITMAPS // 4)


def logo_image(png_path: str) -> Image.Image:
    art = Image.open(png_path).convert("RGBA")
    # fit the art's aspect ratio into LOGO_SIZE * LOGO_SCALE, centred horizontally, top-aligned in the sprite
    box_w, box_h = LOGO_SIZE[0] * LOGO_SCALE, LOGO_SIZE[1] * LOGO_SCALE
    k = min(box_w / art.width, box_h / art.height)
    size = (round(art.width * k), round(art.height * k))
    art = art.resize(size, Image.LANCZOS)
    flat = Image.new("RGBA", size, (0, 0, 0, 255))
    flat.alpha_composite(art)               # edges blend into the black burst
    flat.putalpha(art.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    out = Image.new("RGBA", LOGO_SIZE, (0, 0, 0, 0))
    out.paste(flat, ((LOGO_SIZE[0] - size[0]) // 2, 0))   # shrinks towards the top
    return out


def build(file_data: bytes, png_path: str) -> bytes:
    """New file 0xA7 data: the +Extra logo in the logo sprite, the old burst blanked."""
    data = bytearray(file_data)
    for off, size in _burst_buffers(data):
        data[off:off + size] = bytes(size)       # intensity 0 = transparent
    _write_sprite16(data, logo_image(png_path))
    return bytes(data)
