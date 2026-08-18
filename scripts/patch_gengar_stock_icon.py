"""Install Gengar's 16x16 CI4 stock icon in the verified character container."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SOURCE = ROOT / "extra_characters/Gengar/stock_icon.png"
SOURCE = PACKAGE_SOURCE
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
MAIN = ROOT / "extra_characters/Gengar/main.bin"
EXPECTED_CHARACTER_SHA256 = {
    "cd8da768fa24fe76d584dcf909f016eff080c5754bc8f2d7829d26a884513c2e",
    "2d5065e8367c3ea39530f20aeee6804cc0c00af5908ac3df70b16660605e1cc3",
}
EXPECTED_MAIN_SHA256 = {
    "242d411a5f22f6ac689dd9e39114d75f22b08309919b6debb724fd5f50621368",
    "1e017db4fcfc5261cdcb3b2ab4fcdb04b301d10407412410f413f89f96577085",
}

# Captain's embedded stock sprite is a shared 16x16 CI4 texture with one
# 16-color RGBA5551 palette per costume. Gengar keeps the existing footer and
# relocation records and replaces only that texture/palette payload.
TEXTURE_OFFSET = 0x11188
PALETTE_OFFSETS = (
    0x111D8, 0x11200, 0x11228, 0x11250, 0x11278, 0x112A0,
)

# ftSprites + 0x08 is the large emblem drawn behind the damage percentage.
# It is a cross-file resource pointer into character.bin.
PERCENT_HUD_POINTER_OFFSET = 0x3A8
CHARACTER_TABLE_HEAD = 0x5474
RELOCATION_SENTINEL = 0x3FFFC
BASE_CHARACTER_SIZE = 0x114B0
POKEBALL_TEXTURE_SOURCE = 0x9A58
POKEBALL_IMAGE_SOURCE = 0x9BD8
POKEBALL_END_SOURCE = 0x9C40
PIKACHU_CHARACTER_FILE_ID = 0x155


def relocation_chain(data: bytes | bytearray) -> list[int]:
    chain = []
    cursor = CHARACTER_TABLE_HEAD
    seen = set()
    while cursor != RELOCATION_SENTINEL:
        if cursor in seen or cursor + 4 > len(data):
            raise RuntimeError(f"invalid character relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        chain.append(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return chain


def install_pokeball(data: bytearray) -> int:
    sys.path.insert(0, str(ROOT / "smashremix/scripts"))
    from SSB import N64, SSBtbl

    rom = N64((ROOT / "smashremix/roms/original.z64").read_bytes())
    pikachu = SSBtbl.fromROM(rom)[PIKACHU_CHARACTER_FILE_ID].extract("data")
    texture = pikachu[POKEBALL_TEXTURE_SOURCE:POKEBALL_IMAGE_SOURCE]
    image_and_footer = pikachu[POKEBALL_IMAGE_SOURCE:POKEBALL_END_SOURCE]

    if len(data) == BASE_CHARACTER_SIZE:
        texture_offset = len(data)
        image_offset = texture_offset + len(texture)
        footer_offset = image_offset + 0x10
        data.extend(texture + image_and_footer)

        image_texture_pointer = image_offset + 0x08
        footer_image_pointer = footer_offset + 0x34
        data[image_texture_pointer + 2 : image_texture_pointer + 4] = (
            texture_offset // 4
        ).to_bytes(2, "big")
        data[footer_image_pointer + 2 : footer_image_pointer + 4] = (
            image_offset // 4
        ).to_bytes(2, "big")

        chain = relocation_chain(data[:BASE_CHARACTER_SIZE])
        chain.extend((image_texture_pointer, footer_image_pointer))
        for index, pointer in enumerate(chain):
            following = chain[index + 1] if index + 1 < len(chain) else RELOCATION_SENTINEL
            data[pointer : pointer + 2] = (following // 4).to_bytes(2, "big")
        return footer_offset

    expected_size = BASE_CHARACTER_SIZE + len(texture) + len(image_and_footer)
    if len(data) != expected_size:
        raise RuntimeError(f"unexpected patched character size 0x{len(data):X}")
    texture_offset = BASE_CHARACTER_SIZE
    image_offset = texture_offset + len(texture)
    footer_offset = image_offset + 0x10
    chain = relocation_chain(data)
    data[texture_offset:image_offset] = texture
    data[image_offset:footer_offset + 0x58] = image_and_footer
    data[image_offset + 0x0A : image_offset + 0x0C] = (texture_offset // 4).to_bytes(2, "big")
    data[footer_offset + 0x36 : footer_offset + 0x38] = (image_offset // 4).to_bytes(2, "big")
    for index, pointer in enumerate(chain):
        following = chain[index + 1] if index + 1 < len(chain) else RELOCATION_SENTINEL
        data[pointer : pointer + 2] = (following // 4).to_bytes(2, "big")
    return footer_offset


def rgba5551(pixel: tuple[int, int, int, int]) -> bytes:
    r, g, b, a = pixel
    value = ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (a != 0)
    return value.to_bytes(2, "big")


def main() -> None:
    image = Image.open(SOURCE).convert("RGBA")
    if image.size != (16, 16):
        raise RuntimeError(f"stock icon must be 16x16, found {image.size}")

    # The source is authored at 16x16, while Smash's stock sprite stores an
    # 8x16 CI4 texture and displays its first 8x10 texels. Preserve hard pixel
    # edges with nearest-neighbor scaling and leave the unused six rows clear.
    stock_image = image.resize((8, 10), Image.Resampling.NEAREST)
    pixels = list(stock_image.get_flattened_data())
    colors = list(dict.fromkeys(pixels))
    transparent = (0, 0, 0, 0)
    if transparent not in colors:
        colors.append(transparent)
    if len(colors) > 16:
        raise RuntimeError(f"CI4 stock icon supports at most 16 colors, found {len(colors)}")
    colors.extend([(0, 0, 0, 0)] * (16 - len(colors)))
    indexes = {color: index for index, color in enumerate(colors)}

    rows = []
    transparent_index = indexes[transparent]
    for y in range(16):
        row = bytearray()
        row_pixels = pixels[y * 8 : (y + 1) * 8] if y < 10 else [transparent] * 8
        for x in range(0, 8, 2):
            row.append((indexes[row_pixels[x]] << 4) | indexes[row_pixels[x + 1]])
        rows.append(row)
    texture = b"".join(rows) + bytes([transparent_index << 4 | transparent_index] * 64)
    palette = b"".join(rgba5551(color) for color in colors)

    data = bytearray(CHARACTER.read_bytes())
    digest = hashlib.sha256(data).hexdigest()
    if digest not in EXPECTED_CHARACTER_SHA256:
        raise RuntimeError(f"expected verified Gengar character.bin, found {digest}")

    data[TEXTURE_OFFSET : TEXTURE_OFFSET + len(texture)] = texture
    for offset in set(PALETTE_OFFSETS):
        data[offset : offset + len(palette)] = palette

    pokeball_footer = install_pokeball(data)

    main_data = bytearray(MAIN.read_bytes())
    main_digest = hashlib.sha256(main_data).hexdigest()
    if main_digest not in EXPECTED_MAIN_SHA256:
        raise RuntimeError(f"expected verified Gengar main.bin, found {main_digest}")
    # Preserve the resource-list link in the upper half and retarget the
    # actual emblem pointer in the lower half to the appended Poké Ball.
    main_data[PERCENT_HUD_POINTER_OFFSET + 2 : PERCENT_HUD_POINTER_OFFSET + 4] = (
        pokeball_footer // 4
    ).to_bytes(2, "big")

    CHARACTER.write_bytes(data)
    MAIN.write_bytes(main_data)
    print(f"used {PACKAGE_SOURCE}")
    print(f"patched {CHARACTER}")
    print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")
    print(f"main SHA-256: {hashlib.sha256(main_data).hexdigest()}")


if __name__ == "__main__":
    main()
