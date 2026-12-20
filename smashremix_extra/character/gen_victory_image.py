import struct

from smashremix_extra import cache as _cache

from PIL import Image

# 1P victory ("clear") image: two files (top/bottom), each a Sprite covering
# 300x110 screen pixels, stored as RGBA16 (5-5-5-1) in strips of bitmaps.
# The game reads the Sprite header at a fixed offset (clear_sprite_offset()).
# Half size: the sprite holds 150x55 pixels and is drawn with scale 2.0.
WIDTH = 300
HALF_HEIGHT = 110
STRIP_HEIGHT32 = 3  # RGBA32 (rgba16_clear_images off): rows per bitmap
RGBA32_SPRITE_OFFSET = 0x20718
STRIP_PAD = bytes.fromhex("DF00000000000000")  # precedes every strip
TMEM_BYTES = 4096
SPLASH_FILE_IDS = (0x95E, 0x95F)  # 1P splash (bottom, top): same layout


# Original RGBA32 layout (what Remix ships), kept for rgba16_clear_images: false
_FINGERPRINT = _cache.fingerprint(__file__)


def _swap_qwords(row: bytes) -> bytes:
    # RGBA32 TMEM interleave: odd rows have each pair of 8-byte words swapped
    return b"".join(row[i + 8:i + 16] + row[i:i + 8] for i in range(0, len(row), 16))


def _build_sprite32(image: Image.Image) -> tuple[bytes, int]:
    """Returns (file bytes, offset of first reloc pointer)."""
    pixels = image.tobytes()
    row_size = WIDTH * 4
    num_strips = -(-HALF_HEIGHT // STRIP_HEIGHT32)

    data = bytearray()
    strips = []  # (buffer offset, height)
    for i in range(num_strips):
        height = min(STRIP_HEIGHT32, HALF_HEIGHT - i * STRIP_HEIGHT32)
        data += STRIP_PAD
        strips.append((len(data), height))
        for r in range(height):
            y = i * STRIP_HEIGHT32 + r
            row = pixels[y * row_size:(y + 1) * row_size]
            data += _swap_qwords(row) if r % 2 else row

    bitmaps_offset = len(data)
    sprite_offset = bitmaps_offset + num_strips * 0x10
    bitmap_ptr_offset = sprite_offset + 0x34

    # Bitmap structs; buf pointers form the reloc chain
    for i, (buf, height) in enumerate(strips):
        if i + 1 < num_strips:
            next_reloc = (bitmaps_offset + (i + 1) * 0x10 + 8) // 4
        else:
            next_reloc = bitmap_ptr_offset // 4
        data += struct.pack(">hhhhHHhh", WIDTH, WIDTH, 0, 0,
                            next_reloc, buf // 4, height, 0)

    # Sprite struct
    data += struct.pack(
        ">hhhhffhhHhBBBBhhIhhhhhhBBxxHHIIhh",
        0, 0, WIDTH, HALF_HEIGHT,     # x, y, width, height
        1.0, 1.0,                     # scalex, scaley
        0, 0,                         # expx, expy
        0x0220, 0x1234,               # attr, zdepth
        0xFF, 0xFF, 0xFF, 0xFF,       # rgba
        0, 0, 0,                      # startTLUT, nTLUT, LUT
        0, 1,                         # istart, istep
        num_strips, 0x1D4,            # nbitmaps, ndisplist
        STRIP_HEIGHT32, STRIP_HEIGHT32,   # bmheight, bmHreal
        0, 3,                         # bmfmt (RGBA), bmsiz (32b)
        0xFFFF, bitmaps_offset // 4,  # bitmap (end of reloc chain)
        0, 0,                         # rsp_dl, rsp_dl_next
        0, 0,                         # frac_s, frac_t
    )
    data += bytes(-len(data) % 8)

    return bytes(data), bitmaps_offset + 8


def _layout(half: bool) -> dict:
    scale = 2 if half else 1
    width = WIDTH // scale
    height = HALF_HEIGHT // scale
    row_texels = -(-width // 4) * 4         # LoadBlock rows: whole 8-byte words
    row_bytes = row_texels * 2
    strip_rows = min(TMEM_BYTES // row_bytes, 2048 // row_texels)
    num_strips = -(-height // strip_rows)
    bitmaps_offset = num_strips * len(STRIP_PAD) + height * row_bytes
    return dict(scale=scale, width=width, height=height, row_texels=row_texels,
                row_bytes=row_bytes, strip_rows=strip_rows, num_strips=num_strips,
                bitmaps_offset=bitmaps_offset,
                sprite_offset=bitmaps_offset + num_strips * 0x10)


def clear_sprite_offset(half: bool = False, rgba32: bool = False) -> int:
    """Offset of the Sprite header inside every clear image file."""
    return RGBA32_SPRITE_OFFSET if rgba32 else _layout(half)["sprite_offset"]


def _swap_words(row: bytes) -> bytes:
    # RGBA16 TMEM interleave: odd rows have the two 4-byte halves of every
    # 8-byte word swapped
    return b"".join(row[i + 4:i + 8] + row[i:i + 4] for i in range(0, len(row), 8))


def _to_rgba16(image: Image.Image, row_texels: int) -> bytes:
    """RGBA32 -> big-endian RGBA5551 rows, padded to row_texels."""
    width, height = image.size
    out = bytearray()
    pad = bytes((row_texels - width) * 2)
    px = image.tobytes()
    for y in range(height):
        row = bytearray()
        base = y * width * 4
        for x in range(width):
            r, g, b, a = px[base + x * 4:base + x * 4 + 4]
            if a < 128:
                v = 0  # transparent: no colour, compresses better
            else:
                v = ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | 1
            row += v.to_bytes(2, "big")
        out += row + pad
    return bytes(out)


def _downscale(image: Image.Image, width: int, height: int) -> Image.Image:
    """Lanczos + a light unsharp mask: the sprite is drawn at 2x with bilinear
    filtering, which softens it again, so edges are kept a bit crisper."""
    from PIL import ImageFilter
    small = image.resize((width, height), Image.LANCZOS)
    alpha = small.getchannel("A")
    sharp = small.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.0, percent=90, threshold=1))
    sharp.putalpha(alpha)
    return sharp


def _build_sprite(image: Image.Image, half: bool = False,
                  rgba32: bool = False) -> tuple[bytes, int]:
    """image: the 300x110 half of the clear image. Returns (file bytes, offset of
    first reloc pointer)."""
    if rgba32:
        return _build_sprite32(image)
    lay = _layout(half)
    width, height = lay["width"], lay["height"]
    if half:
        image = _downscale(image, width, height)
    pixels = _to_rgba16(image, lay["row_texels"])
    row_bytes, strip_rows = lay["row_bytes"], lay["strip_rows"]
    num_strips = lay["num_strips"]

    data = bytearray()
    strips = []  # (buffer offset, height)
    for i in range(num_strips):
        rows = min(strip_rows, height - i * strip_rows)
        data += STRIP_PAD
        strips.append((len(data), rows))
        for r in range(rows):
            y = i * strip_rows + r
            row = pixels[y * row_bytes:(y + 1) * row_bytes]
            data += _swap_words(row) if r % 2 else row

    bitmaps_offset = lay["bitmaps_offset"]
    assert len(data) == bitmaps_offset
    sprite_offset = lay["sprite_offset"]
    bitmap_ptr_offset = sprite_offset + 0x34

    # Bitmap structs; buf pointers form the reloc chain
    for i, (buf, rows) in enumerate(strips):
        if i + 1 < num_strips:
            next_reloc = (bitmaps_offset + (i + 1) * 0x10 + 8) // 4
        else:
            next_reloc = bitmap_ptr_offset // 4
        data += struct.pack(">hhhhHHhh", width, lay["row_texels"], 0, 0,
                            next_reloc, buf // 4, rows, 0)

    # Sprite struct
    data += struct.pack(
        ">hhhhffhhHhBBBBhhIhhhhhhBBxxHHIIhh",
        0, 0, width, height,          # x, y, width, height
        float(lay["scale"]), float(lay["scale"]),  # scalex, scaley
        0, 0,                         # expx, expy
        0x0220, 0x1234,               # attr, zdepth
        0xFF, 0xFF, 0xFF, 0xFF,       # rgba
        0, 0, 0,                      # startTLUT, nTLUT, LUT
        0, 1,                         # istart, istep
        num_strips, num_strips * 12 + 24,  # nbitmaps, ndisplist
        strip_rows, strip_rows,       # bmheight, bmHreal
        0, 2,                         # bmfmt (RGBA), bmsiz (16b)
        0xFFFF, bitmaps_offset // 4,  # bitmap (end of reloc chain)
        0, 0,                         # rsp_dl, rsp_dl_next
        0, 0,                         # frac_s, frac_t
    )
    assert len(data) == sprite_offset + 0x44
    data += bytes(-len(data) % 8)

    return bytes(data), bitmaps_offset + 8


def decode_clear_sprite(raw: bytes) -> Image.Image:
    """Reads a clear image file in the ORIGINAL RGBA32 layout (3-row strips)
    back into a 300x110 image."""
    row_size = WIDTH * 4
    px = bytearray()
    off = 0
    for i in range(-(-HALF_HEIGHT // 3)):
        off += len(STRIP_PAD)
        for r in range(min(3, HALF_HEIGHT - i * 3)):
            row = raw[off:off + row_size]
            off += row_size
            if r % 2:
                row = b"".join(row[j + 8:j + 16] + row[j:j + 8]
                               for j in range(0, len(row), 16))
            px += row
    return Image.frombytes("RGBA", (WIDTH, HALF_HEIGHT), bytes(px))


@_cache.cached_outputs("victory-images", ("top_path", "bottom_path"), ("png_path",))
def generate_victory_images(png_path: str, top_path: str, bottom_path: str,
                            half: bool = False, rgba32: bool = False) -> int:
    """
    Splits a 300x220 1P clear image into top/bottom Sprite files.
    Returns the internal file table offset (same for both files).
    """
    image = Image.open(png_path).convert("RGBA")
    if image.size != (WIDTH, HALF_HEIGHT * 2):
        raise ValueError(
            f"{png_path} must be {WIDTH}x{HALF_HEIGHT * 2}, got {image.width}x{image.height}")

    reloc_offset = None
    for path, top in ((top_path, 0), (bottom_path, HALF_HEIGHT)):
        part = image.crop((0, top, WIDTH, top + HALF_HEIGHT))
        data, reloc_offset = _build_sprite(part, half, rgba32)
        with open(path, "wb") as f:
            f.write(data)

    return reloc_offset


def generate_blank_victory_image(path: str, half: bool = False, rgba32: bool = False) -> int:
    """Writes a fully transparent victory image sprite (same layout as the
    generated ones, compresses to about 1 KB). Returns the file table offset."""
    data, reloc_offset = _build_sprite(
        Image.new("RGBA", (WIDTH, HALF_HEIGHT), (0, 0, 0, 0)), half, rgba32)
    with open(path, "wb") as f:
        f.write(data)
    return reloc_offset


def remix_victory_image_ids(file_asm_path: str) -> list[int]:
    """File ids of every 1P clear image Remix ships: the 12 vanilla ones
    (MNCongra*, 0xAA-0xC1) and the *_VICTORY_IMAGE_TOP/BOTTOM files in File.asm,
    which includes the default one used by characters without their own."""
    import re
    ids = set(range(0xAA, 0xC2))
    pattern = re.compile(
        r"constant\s+\w*VICTORY_IMAGE_(?:TOP|BOTTOM)\s*\(\s*(0x[0-9A-Fa-f]+)\s*\)")
    with open(file_asm_path, encoding="utf-8") as f:
        for match in pattern.finditer(f.read()):
            ids.add(int(match.group(1), 16))
    return sorted(ids)


def build_clear_sprite(raw: bytes, half: bool = False) -> tuple[bytes, int]:
    """decode_clear_sprite + _build_sprite (RGBA16) for a Remix clear image file, cached on disk."""
    import json
    from smashremix_extra import cache
    packed = cache.memo_bytes(
        "clear-sprite", ("clear-sprite", _FINGERPRINT, bytes(raw), half),
        lambda: (lambda r: r[1].to_bytes(4, "big") + r[0])(_build_sprite(decode_clear_sprite(raw), half)))
    return packed[4:], int.from_bytes(packed[:4], "big")

