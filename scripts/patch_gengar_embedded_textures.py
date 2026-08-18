"""Patch Gengar's eyes/tongue inside the runtime-verified model container."""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
BASELINE_SHA256 = "4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa"
CI8_SIZE = 32 * 32
TONGUE_TEXTURES = (0xEC68, 0xF0A0)
EYE_TEXTURE = 0xF4D8
TABLE_HEAD = 0x5474
SENTINEL = 0x3FFFC
# Captain's special model part 0x0C is fully resident in character.bin and
# already owns real variants. Extra references 0 and 1 are command variants
# 0 and 1 respectively. Reusing that native table gives open/closed states
# without invalid model-part indices or a new main.bin layout.
OPEN_PART = 0xCA68
CLOSED_PART = 0xCE48
EYE_BLOCK = (0x6338, 0x6408)
EYE_VERTICES = (0x4A48, 0x4E28)
EYE_VERTEX_COPY = 0x4F48
EYE_SCALE = 1.0
EYE_DEPTH_OFFSET = -12.0


def relocation_chain(data: bytes | bytearray) -> list[int]:
    result = []
    seen = set()
    cursor = TABLE_HEAD
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise RuntimeError(f"invalid relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return result


def noop_triangles(data: bytearray, offsets) -> None:
    for offset in offsets:
        if data[offset] not in (0x05, 0x06):
            raise RuntimeError(f"expected triangle command at 0x{offset:X}")
        data[offset : offset + 8] = bytes.fromhex("E700000000000000")


def install_eye_part(data: bytearray, start: int, *, closed: bool) -> list[int]:
    if not closed:
        # Open eyes live in body Part00 so CSS panels which do not execute the
        # P1 menu command (notably CPU panels) can never expose a face hole.
        # Variant 0 therefore means "no eyelid overlay".
        data[start : start + 0xF0] = bytes.fromhex("DF00000000000000") + bytes(0xE8)
        return []

    # A compact standalone part: geometry mode, texture LUT, combiner, then
    # the proven eye material/geometry block and an explicit end command.
    header = bytes.fromhex(
        # Clear front/back culling before setting lighting. Part 0x0C's
        # inherited transform has opposite winding from root Part00.
        "D9FFCFFF00020000"
        "E300100100008000"
        "FC127E05FF17F3FF"
    )
    payload_start = start + len(header)
    payload = bytes(data[EYE_BLOCK[0] : EYE_BLOCK[1]])
    replacement = header + payload + bytes.fromhex("DF00000000000000")
    if len(replacement) != 0xF0:
        raise RuntimeError(f"eye part is 0x{len(replacement):X}, expected 0xF0")
    data[start : start + 0xF0] = replacement

    delta = payload_start - EYE_BLOCK[0]
    pointer_offsets = [source + delta for source in (0x6364, 0x6394, 0x63B4, 0x63CC)]
    data[pointer_offsets[2] + 2 : pointer_offsets[2] + 4] = (EYE_VERTEX_COPY // 4).to_bytes(2, "big")
    data[pointer_offsets[3] + 2 : pointer_offsets[3] + 4] = ((EYE_VERTEX_COPY + 0x200) // 4).to_bytes(2, "big")

    # The first source triangle samples only the texture's edge. The complete
    # symmetric eye fans follow the second vertex load and are remapped below.
    first_eye = 0x63B8 + delta
    data[first_eye : first_eye + 8] = bytes.fromhex("E700000000000000")
    # Reuse retired tongue image storage for a dark-purple closed-lid
    # texture. Keep the corrected eye geometry and UVs as an overlay.
    data[pointer_offsets[0] + 2 : pointer_offsets[0] + 4] = (0xF070 // 4).to_bytes(2, "big")
    data[pointer_offsets[1] + 2 : pointer_offsets[1] + 4] = (0xEC68 // 4).to_bytes(2, "big")
    palette_load = 0x6370 + delta
    data[palette_load : palette_load + 8] = bytes.fromhex("F000000005040000")
    return pointer_offsets


def main() -> None:
    data = bytearray(CHARACTER.read_bytes())
    digest = hashlib.sha256(data).hexdigest()
    if digest != BASELINE_SHA256:
        raise RuntimeError(f"expected verified baseline character.bin, found {digest}")

    # Remove the two tongue materials at the geometry level. This keeps their
    # texture storage available for the closed-lid image without drawing it in
    # the mouth.
    noop_triangles(data, range(0x61E8, 0x6210, 8))
    noop_triangles(data, range(0x62A0, 0x62D8, 8))
    noop_triangles(data, range(0x62E8, 0x6328, 8))

    # Preserve the original authored CI8 eye artwork and palette. GoldenEditor
    # inverted its V orientation, so reverse the rows and enlarge that exact
    # artwork without altering the original mesh UVs.
    authored_eye = bytes(data[EYE_TEXTURE : EYE_TEXTURE + CI8_SIZE])
    oriented_eye = b"".join(
        authored_eye[y * 32 : (y + 1) * 32] for y in reversed(range(32))
    )
    background = 23
    meaningful = [
        (i % 32, i // 32) for i, value in enumerate(oriented_eye) if value not in (background, 0)
    ]
    left, right = min(x for x, _ in meaningful), max(x for x, _ in meaningful)
    top, bottom = min(y for _, y in meaningful), max(y for _, y in meaningful)
    source_width, source_height = right - left + 1, bottom - top + 1
    target_width = 28
    target_height = round(source_height * target_width / source_width)
    target_left = (32 - target_width) // 2
    target_top = (32 - target_height) // 2
    enlarged_eye = bytearray([background] * CI8_SIZE)
    for y in range(target_height):
        source_y = top + min(source_height - 1, y * source_height // target_height)
        for x in range(target_width):
            source_x = left + min(source_width - 1, x * source_width // target_width)
            enlarged_eye[(target_top + y) * 32 + target_left + x] = oriented_eye[source_y * 32 + source_x]
    data[EYE_TEXTURE : EYE_TEXTURE + CI8_SIZE] = enlarged_eye

    # Free the contiguous high-resolution placeholder vertex bank, then copy
    # and compensate the eye vertices without changing the body/teeth copy.
    for part in range(1, 26):
        noop_triangles(data, (0x64F8 + (part - 1) * 0xF0 + 0xD0,))
    eye_vertices = bytearray(data[EYE_VERTICES[0] : EYE_VERTICES[1]])
    if len(eye_vertices) != 62 * 16:
        raise RuntimeError("unexpected eye vertex span")
    for vertex_index, offset in enumerate(range(0, len(eye_vertices), 16)):
        for component in range(3):
            position = offset + component * 2
            value = int.from_bytes(eye_vertices[position : position + 2], "big", signed=True)
            # Eye triangles use vertices 29..43. Once split from body Part00,
            # move only those polygons slightly outward along their authored
            # normals so the body depth buffer cannot occlude them.
            normal = int.from_bytes(
                eye_vertices[offset + 12 + component : offset + 13 + component],
                "big",
                signed=True,
            )
            depth = EYE_DEPTH_OFFSET * normal / 127.0 if 29 <= vertex_index <= 43 else 0.0
            eye_vertices[position : position + 2] = round(value * EYE_SCALE + depth).to_bytes(
                2, "big", signed=True
            )
    data[EYE_VERTEX_COPY : EYE_VERTEX_COPY + len(eye_vertices)] = eye_vertices
    # Part00 deliberately retains the baseline vertices, normals, and UVs.

    # Replace two retired tongue-palette entries with near-black and dark
    # Gengar purple, then draw narrow lids on a purple face-colored fill.
    data[0xF070 + 15 * 2 : 0xF070 + 15 * 2 + 2] = bytes.fromhex("18C7")
    data[0xF070 + 16 * 2 : 0xF070 + 16 * 2 + 2] = bytes.fromhex("288F")
    closed = bytearray([16] * CI8_SIZE)
    for x in range(4, 15):
        y = 12 + (x - 4) // 4
        closed[y * 32 + x] = 15
        closed[(y + 1) * 32 + x] = 15
    for x in range(17, 28):
        y = 14 - (x - 17) // 4
        closed[y * 32 + x] = 15
        closed[(y + 1) * 32 + x] = 15
    data[TONGUE_TEXTURES[0] : TONGUE_TEXTURES[0] + CI8_SIZE] = closed
    data[TONGUE_TEXTURES[1] : TONGUE_TEXTURES[1] + CI8_SIZE] = bytes(CI8_SIZE)

    original_chain = relocation_chain(data)
    # The placeholder rooms each had three pointer words. Their commands are
    # replaced wholesale, so remove those relocation entries and splice the
    # four pointer words used by each copied eye renderer.
    replacement_ranges = (
        range(OPEN_PART, OPEN_PART + 0xF0),
        range(CLOSED_PART, CLOSED_PART + 0xF0),
    )
    retained = [
        offset
        for offset in original_chain
        if not any(offset in replaced for replaced in replacement_ranges)
    ]
    added = install_eye_part(data, OPEN_PART, closed=False)
    added.extend(install_eye_part(data, CLOSED_PART, closed=True))
    chain = retained + added
    if chain[0] != TABLE_HEAD or len(chain) != len(set(chain)):
        raise RuntimeError("invalid reconstructed relocation chain")
    for index, offset in enumerate(chain):
        next_offset = chain[index + 1] if index + 1 < len(chain) else SENTINEL
        data[offset : offset + 2] = (next_offset // 4).to_bytes(2, "big")

    if len(relocation_chain(data)) != len(chain):
        raise RuntimeError("relocation chain did not round-trip")

    CHARACTER.write_bytes(data)
    print(f"patched {CHARACTER}")
    print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
