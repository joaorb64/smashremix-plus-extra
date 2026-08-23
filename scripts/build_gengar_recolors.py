#!/usr/bin/env python3
"""Add eight deterministic recolors to the verified rigid Gengar resource.

The active Gengar body is a transplanted Stadium display list whose six CI
textures point directly at fixed palettes. This builder keeps the geometry,
texture indexes, UVs, and normals unchanged. It brightens costume 0 in place;
for costumes 1-7 it appends a copy of the display-list command stream plus
small recolored palette payloads. Runtime code in Gengar/main.asm selects the
appropriate display list on the per-fighter part-1 DObj.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
OUTPUT = CHARACTER

BASE_SHA256 = "f71304b466a9340f3782f0e717739de26f6b02bcdff2c051d0350fb13401fdc5"
GENERATED_SHA256 = "c0368d89f5fcc3f19489900494c1642191c5d0b0449f093318cfc454a17e8b44"
PALETTE_GENERATED_SHA256 = "44c4cb7f81ad112631e7def92609638decde4b3e94869d7092888f8cb906aa3d"
LEGACY_GENERATED_SHA256 = "fb78d13c1c7b6b5e9c50c534d7fd7764d79337eac380314846a8f0416c047cbd"
RELOCATION_HEAD = 0x0004
SENTINEL = 0x3FFFC
STANDARD_DL = 0x1D8D8
STANDARD_DL_END = 0x1E9D8

# Palette fields and targets in the active resource.  The counts come from
# the display list's gDPLoadTLUT commands and match the source PNG color counts.
PALETTES = (
    (0x1D954, 0x26EF0, 16),
    (0x1E58C, 0x27120, 16),
    (0x1E674, 0x27550, 17),
    (0x1E72C, 0x27988, 17),
    (0x1E844, 0x27DC0, 82),
    (0x1E91C, 0x28078, 16),
)

# Costume IDs 1-7. Costume 0 uses STANDARD_BODY_RGB below.
COSTUMES = (
    ("gameboy", 0x100D16),
    ("pink", 0xB93682),
    ("red", 0x8F2433),
    ("blue", 0x294D8C),
    ("yellow", 0xC89C24),
    ("slimer", 0x58B928),
    ("white", 0xCBC4D2),
)


def sha256(data: bytes | bytearray) -> str:
    return hashlib.sha256(data).hexdigest()


def target(data: bytes | bytearray, field: int) -> int:
    return (struct.unpack_from(">I", data, field)[0] & 0xFFFF) * 4


def chain(data: bytes | bytearray) -> list[int]:
    result: list[int] = []
    seen: set[int] = set()
    cursor = RELOCATION_HEAD
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise RuntimeError(f"invalid relocation field 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return result


def align(data: bytearray, amount: int = 8) -> None:
    data.extend(bytes((-len(data)) % amount))


def rgba5551(rgb: int) -> int:
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | 1


def rgba888(value: int) -> tuple[int, int, int, int]:
    r = ((value >> 11) & 0x1F) * 255 // 31
    g = ((value >> 6) & 0x1F) * 255 // 31
    b = ((value >> 1) & 0x1F) * 255 // 31
    return r, g, b, value & 1


STANDARD_PURPLE = rgba5551(0x5A3963)
STANDARD_BODY_RGB = 0x805889
GAMEBOY_ACCENT = rgba5551(0xB49AC8)


def recolor_palette(source: bytes, body_rgb: int, *, gameboy: bool) -> bytes:
    values = list(struct.unpack(f">{len(source) // 2}H", source))
    body = rgba5551(body_rgb)
    for index, value in enumerate(values):
        if value == STANDARD_PURPLE:
            values[index] = body
            continue
        if gameboy:
            r, g, b, alpha = rgba888(value)
            # Replace warm red/pink face accents with the limited lavender
            # accent while preserving black mouth detail and pale teeth.
            if alpha and r >= 120 and r > g * 1.45 and r > b * 1.25:
                values[index] = GAMEBOY_ACCENT
    return struct.pack(f">{len(values)}H", *values)


def body_vertex_offsets(source: bytes | bytearray) -> set[int]:
    offsets: set[int] = set()
    for command in range(STANDARD_DL, STANDARD_DL_END, 8):
        word0, word1 = struct.unpack_from(">II", source, command)
        if word0 >> 24 != 0x01:
            continue
        count = (word0 >> 12) & 0xFF
        vertex_offset = (word1 & 0xFFFF) * 4
        offsets.update(vertex_offset + index * 16 for index in range(count))
    if len(offsets) != 1262:
        raise RuntimeError(f"expected 1262 rigid body vertices, found {len(offsets)}")
    if min(offsets) < 0 or max(offsets) + 16 > len(source):
        raise RuntimeError("rigid body vertex range escapes character.bin")
    return offsets


def rotate_body_normals_y_180(data: bytearray) -> None:
    """Match normals to the 180-degree Y rotation previously applied to positions."""
    for offset in body_vertex_offsets(data):
        nx, ny, nz = struct.unpack_from(">bbb", data, offset + 12)
        if nx == -128 or nz == -128:
            raise RuntimeError(f"non-invertible signed normal at 0x{offset:X}")
        struct.pack_into(">bbb", data, offset + 12, -nx, ny, -nz)


def baseline(source: bytes) -> bytes:
    """Return the verified pre-recolor resource, accepting our generated file."""
    digest = sha256(source)
    if digest == BASE_SHA256:
        return source
    if digest not in (
        GENERATED_SHA256,
        PALETTE_GENERATED_SHA256,
        LEGACY_GENERATED_SHA256,
    ):
        raise RuntimeError(
            "expected the verified base or generated Gengar character.bin; "
            f"found {digest}"
        )

    data = bytearray(source[:0x29990])
    fields = chain(source)
    original_fields = [field for field in fields if field < len(data)]
    if not original_fields:
        raise RuntimeError("generated resource has no baseline relocation fields")
    data[original_fields[-1]:original_fields[-1] + 2] = (SENTINEL // 4).to_bytes(2, "big")
    if digest == GENERATED_SHA256:
        rotate_body_normals_y_180(data)
    bright_standard = rgba5551(STANDARD_BODY_RGB)
    for _, palette_offset, count in PALETTES:
        for offset in range(palette_offset, palette_offset + count * 2, 2):
            if int.from_bytes(data[offset:offset + 2], "big") == bright_standard:
                data[offset:offset + 2] = STANDARD_PURPLE.to_bytes(2, "big")
    candidate = bytes(data)
    if sha256(candidate) != BASE_SHA256:
        raise RuntimeError("could not reconstruct the verified recolor baseline")
    return candidate


def build(source: bytes) -> tuple[bytes, list[int]]:
    if sha256(source) != BASE_SHA256:
        raise RuntimeError(
            "expected the verified rigid Gengar character.bin; "
            f"found {sha256(source)}"
        )
    if source[STANDARD_DL_END - 8] != 0xDF:
        raise RuntimeError("standard Gengar display list no longer terminates as expected")

    original_chain = chain(source)
    original_fields = set(original_chain)
    source_pointer_fields = [
        command + 4
        for command in range(STANDARD_DL, STANDARD_DL_END, 8)
        if command + 4 in original_fields and source[command] in (0x01, 0xFD)
    ]
    if len(source_pointer_fields) != 57:
        raise RuntimeError(
            f"expected 57 body dependency pointers, found {len(source_pointer_fields)}"
        )
    palette_by_field = {field: (palette, count) for field, palette, count in PALETTES}
    if set(palette_by_field) - set(source_pointer_fields):
        raise RuntimeError("a known palette pointer is absent from the body display list")

    data = bytearray(source)
    rotate_body_normals_y_180(data)
    for _, palette_offset, count in PALETTES:
        source_palette = source[palette_offset:palette_offset + count * 2]
        data[palette_offset:palette_offset + count * 2] = recolor_palette(
            source_palette, STANDARD_BODY_RGB, gameboy=False
        )
    variant_offsets = [STANDARD_DL]
    new_fields: list[int] = []

    for costume_name, body_rgb in COSTUMES:
        align(data)
        variant_dl = len(data)
        variant_offsets.append(variant_dl)
        data.extend(source[STANDARD_DL:STANDARD_DL_END])

        field_map: dict[int, int] = {}
        for source_field in source_pointer_fields:
            copied_field = variant_dl + (source_field - STANDARD_DL)
            field_map[source_field] = copied_field
            new_fields.append(copied_field)

        for source_field, (palette_offset, count) in palette_by_field.items():
            align(data)
            new_palette = len(data)
            source_palette = source[palette_offset:palette_offset + count * 2]
            data.extend(
                recolor_palette(
                    source_palette,
                    body_rgb,
                    gameboy=(costume_name == "gameboy"),
                )
            )
            copied_field = field_map[source_field]
            data[copied_field + 2:copied_field + 4] = (new_palette // 4).to_bytes(2, "big")

    if len(data) >= SENTINEL:
        raise RuntimeError(
            f"recolor resource is 0x{len(data):X}, beyond 0x{SENTINEL:X} relocation limit"
        )

    full_fields = original_chain + new_fields
    for index, field in enumerate(full_fields):
        following = full_fields[index + 1] if index + 1 < len(full_fields) else SENTINEL
        data[field:field + 2] = (following // 4).to_bytes(2, "big")

    if chain(data) != full_fields:
        raise RuntimeError("recolor relocation chain did not round-trip")
    for field in full_fields:
        if target(data, field) >= len(data):
            raise RuntimeError(f"relocation target escapes resource at 0x{field:X}")
    for offset in variant_offsets:
        if data[offset:offset + 8] != source[STANDARD_DL:STANDARD_DL + 8]:
            raise RuntimeError(f"variant display list header changed at 0x{offset:X}")
        if data[offset + (STANDARD_DL_END - STANDARD_DL) - 8] != 0xDF:
            raise RuntimeError(f"variant display list is unterminated at 0x{offset:X}")

    return bytes(data), variant_offsets


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    candidate, offsets = build(baseline(CHARACTER.read_bytes()))
    args.output.write_bytes(candidate)
    print(f"recolored character bytes  0x{len(candidate):X}")
    print(f"recolored SHA-256          {sha256(candidate)}")
    for costume_id, offset in enumerate(offsets):
        name = "standard" if costume_id == 0 else COSTUMES[costume_id - 1][0]
        print(f"costume {costume_id}: {name:<8} display 0x{offset:X}")
    print("STATIC GENGAR RECOLOR AUDIT PASSED")


if __name__ == "__main__":
    main()
