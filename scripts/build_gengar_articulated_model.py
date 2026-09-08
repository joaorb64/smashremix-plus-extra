#!/usr/bin/env python3
"""Build the complete Stadium Gengar mesh on Mewtwo's 32-joint hierarchy.

The native Mewtwo hierarchy and gameplay metadata remain structurally intact;
only visual bind translations are retargeted to Stadium pivots. Each populated
part gets a self-contained display list, local-space vertices, and generated
RGBA16 textures. No GoldenEditor session is required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl  # noqa: E402
from scripts.gengar_mesh_partition import load_partition  # noqa: E402
from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT, refuse_frozen_output_write, refuse_unpaired_canonical_output_write,
)
from scripts.gengar_model_geometry import (  # noqa: E402
    converted, inverse_affine, local_matrix, matmul, transform,
)
from scripts.gengar_runtime_layout import (  # noqa: E402
    BIND_LOCAL, CHARACTER as OUTPUT, CHARACTER_FILE_ID as BASE_FILE_ID,
    DESCRIPTOR_OFFSET as HIGH_DESC, DESCRIPTOR_STRIDE, JOINT_COUNT,
    LOW_DESCRIPTOR_OFFSET as LOW_DESC, MATERIALS,
    PACKAGE, PARENTS as EXPECTED_PARENTS,
    RUNTIME_TEXTURES as TEXTURES, SMD,
)

ROM = ROOT / "smashremix/roms/original.z64"
RELOCATION_HEAD = 0x0004
SENTINEL = 0x3FFFC
MAX_ERROR = 1.0


def sha256(data: bytes | bytearray) -> str:
    return hashlib.sha256(data).hexdigest()


def u32(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def target(data: bytes | bytearray, field: int) -> int:
    return (u32(data, field) & 0xFFFF) * 4


def align(data: bytearray, amount: int = 8) -> None:
    data.extend(bytes((-len(data)) % amount))


def chain(data: bytes | bytearray, head: int) -> list[int]:
    result, seen, cursor = [], set(), head
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise RuntimeError(f"invalid relocation field 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return result


def descriptor_parents(data: bytes | bytearray, head: int) -> tuple[int | None, ...]:
    parents = []
    for index in range(JOINT_COUNT):
        offset = head + index * DESCRIPTOR_STRIDE
        depth = u32(data, offset) & 0xFFF
        parent = None if depth == 0 else next(
            prior for prior in range(index - 1, -1, -1)
            if (u32(data, head + prior * DESCRIPTOR_STRIDE) & 0xFFF) == depth - 1
        )
        parents.append(parent)
    return tuple(parents)


def descriptor_bind_values(data: bytes | bytearray, head: int) -> tuple[tuple[float, ...], ...]:
    return tuple(
        struct.unpack_from(">9f", data, head + index * DESCRIPTOR_STRIDE + 8)
        for index in range(JOINT_COUNT)
    )


def apply_contract_bind(data: bytearray) -> None:
    """Install the manifest bind in both descriptors without altering topology."""
    for head in (HIGH_DESC, LOW_DESC):
        if descriptor_parents(data, head) != EXPECTED_PARENTS:
            raise RuntimeError(f"Mewtwo hierarchy changed at descriptor 0x{head:X}")
        for index, values in enumerate(BIND_LOCAL):
            struct.pack_into(">9f", data, head + index * DESCRIPTOR_STRIDE + 8, *values)
    high = descriptor_bind_values(data, HIGH_DESC)
    low = descriptor_bind_values(data, LOW_DESC)
    if high != low or high != tuple(tuple(values) for values in BIND_LOCAL):
        raise RuntimeError("contract bind did not round-trip through both descriptors")


def bind_matrices(data: bytes | bytearray):
    local, world = [], []
    if descriptor_parents(data, HIGH_DESC) != EXPECTED_PARENTS:
        raise RuntimeError("Mewtwo high-detail hierarchy changed")
    if descriptor_parents(data, LOW_DESC) != EXPECTED_PARENTS:
        raise RuntimeError("Mewtwo low-detail hierarchy changed")
    for index, values in enumerate(descriptor_bind_values(data, HIGH_DESC)):
        parent = EXPECTED_PARENTS[index]
        matrix = local_matrix(values)
        local.append(matrix)
        world.append(matrix if parent is None else matmul(world[parent], matrix))
    return world


def parse_smd():
    owned = defaultdict(lambda: defaultdict(list))
    triangles, partition = load_partition(SMD)
    for triangle in triangles:
        owned[triangle.owner][triangle.material].append(triangle.corners)
    return owned, partition


def command(w0, w1):
    return struct.pack(">II", w0, w1)


def wrappers(data: bytes, joint: int):
    result = []
    for head in (HIGH_DESC, LOW_DESC):
        pointer = target(data, head + joint * 44 + 4)
        if pointer:
            result.append(pointer)
    return result


def build(*, hide_generated: bool = False, flat: bool = False) -> tuple[bytes, dict]:
    table = SSBtbl.fromROM(N64(ROM.read_bytes()))
    baseline = table[BASE_FILE_ID].extract("data")
    donor = CONTRACT["provenance"]["runtime_donor"]
    if len(baseline) != donor["bytes"] or sha256(baseline) != donor["sha256"]:
        raise RuntimeError(
            f"Mewtwo donor resource 0x{BASE_FILE_ID:X} does not match the pinned contract")
    baseline = bytearray(baseline)
    owned, partition = parse_smd()
    apply_contract_bind(baseline)
    baseline = bytes(baseline)
    binds = bind_matrices(baseline)
    populated = sorted(owned)

    original_fields = chain(baseline, RELOCATION_HEAD)
    data = bytearray(baseline)
    texture_info = {}
    for material_contract in MATERIALS:
        material = material_contract["id"]
        metadata = json.loads((TEXTURES / f"Texture_{material}.json").read_text(encoding="ascii"))
        bits, colors = metadata["bits"], metadata["colors"]
        indexes = (TEXTURES / f"Texture_{material}.ci").read_bytes()
        palette = (TEXTURES / f"Texture_{material}.palette.rgba16").read_bytes()
        expected_bits = int(material_contract["n64_format"].removeprefix("CI"))
        if bits != expected_bits or colors != material_contract["palette_colors"]:
            raise RuntimeError(f"texture {material} metadata differs from the model contract")
        if bits not in (4, 8) or len(indexes) != (512 if bits == 4 else 1024) or len(palette) != colors * 2:
            raise RuntimeError(f"invalid generated indexed texture {material}")
        align(data)
        index_offset = len(data)
        data.extend(indexes)
        align(data)
        palette_offset = len(data)
        data.extend(palette)
        texture_info[material] = (bits, colors, index_offset, palette_offset)

    native_displays = set()
    for head in (HIGH_DESC, LOW_DESC):
        for index in range(JOINT_COUNT):
            wrapper = target(baseline, head + index * 44 + 4)
            if wrapper:
                native_displays.add(target(baseline, wrapper + 4))
    for display in native_displays:
        data[display:display + 8] = command(0xDF000000, 0)

    new_fields, displays, display_bytes, errors = [], {}, {}, {}
    for joint in populated:
        inverse = inverse_affine(binds[joint])
        batches = []
        max_error = 0.0
        for material in range(len(MATERIALS)):
            triangles = owned[joint][material]
            for first in range(0, len(triangles), 10):
                group = triangles[first:first + 10]
                align(data)
                vertex_start = len(data)
                for triangle in group:
                    for corner in triangle:
                        packed, error = converted(corner, inverse, binds[joint])
                        data.extend(packed)
                        max_error = max(max_error, error)
                batches.append((material, vertex_start, len(group)))
        if max_error > MAX_ERROR:
            raise RuntimeError(f"joint {joint} round-trip error {max_error}")
        errors[joint] = max_error
        align(data)
        # The tongue is present on the normal Mewtwo-compatible joint 15, but
        # it should not render in Gengar's default pose. Install a tiny ended
        # display list for that joint and place the real tongue display exactly
        # one command later. Gengar's forward-air runtime hook can then toggle
        # the live DObjDLLink without changing the skeleton or model hierarchy.
        if joint == 15:
            displays[joint] = len(data)
            data.extend(command(0xDF000000, 0))
        else:
            displays[joint] = len(data)
        if flat:
            colors = ((128, 64, 176, 255), (180, 90, 220, 255), (105, 45, 145, 255))
            color = colors[joint % len(colors)]
            data.extend(command(0xE7000000, 0))
            data.extend(command(0xD9FFFFFF, 0x00000001))
            data.extend(command(0xE3001001, 0x00008000))
            data.extend(command(0xE2001E01, 0x00000001))
            data.extend(command(0xE200001C, 0x00552078))
            data.extend(command(0xEE000000, 0))
            data.extend(command(0xFCFFFFFF, 0xFFFDF6FB))
            data.extend(command(0xFA000000, int.from_bytes(bytes(color), "big")))
            data.extend(command(0xD7000000, 0))
        else:
            data.extend(command(0xE7000000, 0))
            data.extend(command(0xDB0A0000, 0xFFFFFF00))
            data.extend(command(0xDB0A0004, 0xFFFFFF00))
            data.extend(command(0xDB0A0018, 0x4C4C4C00))
            data.extend(command(0xDB0A001C, 0x4C4C4C00))
            data.extend(command(0xD9FFFFFF, 0x00020000))
            data.extend(command(0xE3001001, 0x00008000))
            data.extend(command(0xFC127E05, 0xFF17F3FF))
            data.extend(command(0xE7000000, 0))
            data.extend(command(0xFA000000, 0xFFFFFFFF))
            data.extend(command(0xD7000002, 0xFFFFFFFF))
        active_material = None
        for material, vertex_start, triangle_count in batches:
            if not flat and material != active_material:
                bits, colors, index_offset, palette_offset = texture_info[material]
                data.extend(command(0xE8000000, 0))
                data.extend(command(0xF5000100, 0x05000000))
                data.extend(command(0xF5500000, 0x07014050))
                data.extend(command(0xF5400400 if bits == 4 else 0xF5480800, 0x00094250))
                palette_field = len(data) + 4
                data.extend(command(0xFD100000, palette_offset // 4))
                new_fields.append(palette_field)
                data.extend(command(0xE6000000, 0))
                data.extend(command(0xF0000000, 0x05000000 | ((colors - 1) << 14)))
                data.extend(command(0xE7000000, 0))
                data.extend(command(0xD7000002, 0xFFFFFFFF))
                data.extend(command(0xF2000000, 0x0007C07C))
                texture_field = len(data) + 4
                data.extend(command(0xFD500000, index_offset // 4))
                new_fields.append(texture_field)
                data.extend(command(0xE6000000, 0))
                data.extend(command(0xF3000000, 0x070FF400 if bits == 4 else 0x071FF200))
                data.extend(command(0xE7000000, 0))
                active_material = material
            count = triangle_count * 3
            field = len(data) + 4
            data.extend(command(0x01000000 | (count << 12) | (count << 1), vertex_start // 4))
            new_fields.append(field)
            for triangle in range(0, triangle_count, 2):
                a = tuple(value * 2 for value in range(triangle * 3, triangle * 3 + 3))
                if triangle + 1 < triangle_count:
                    b = tuple(value * 2 for value in range((triangle + 1) * 3, (triangle + 2) * 3))
                    data.extend(bytes((0x06, *a, 0, *b)))
                else:
                    data.extend(bytes((0x05, *a, 0, 0, 0, 0)))
        data.extend(command(0xE7000000, 0))
        if flat:
            data.extend(command(0xE2001E01, 0))
            data.extend(command(0xD9FFFFFF, 0x00020005))
        else:
            data.extend(command(0xD7000000, 0))
            data.extend(command(0xD9FFFFFF, 0x00020000))
        data.extend(command(0xDF000000, 0))
        display_bytes[joint] = len(data) - displays[joint]
        installed_display = min(native_displays) if hide_generated else displays[joint]
        installed_wrappers = wrappers(baseline, joint)
        # Some native hierarchy joints (notably Mewtwo joint 25) are transform
        # nodes without a DObj wrapper. A populated Gengar island still needs
        # a wrapper in both descriptors or its generated display is orphaned.
        for head in (HIGH_DESC, LOW_DESC):
            descriptor_field = head + joint * 44 + 4
            if target(baseline, descriptor_field):
                continue
            align(data)
            wrapper = len(data)
            data.extend(bytes(8))
            data[descriptor_field + 2:descriptor_field + 4] = (wrapper // 4).to_bytes(2, "big")
            new_fields.append(descriptor_field)
            new_fields.append(wrapper + 4)
            installed_wrappers.append(wrapper)
        if len(installed_wrappers) != 2:
            raise RuntimeError(
                f"joint {joint} has {len(installed_wrappers)} installed wrappers, expected 2")
        for wrapper in installed_wrappers:
            data[wrapper + 6:wrapper + 8] = (installed_display // 4).to_bytes(2, "big")

    if len(data) >= SENTINEL:
        raise RuntimeError(f"articulated resource 0x{len(data):X} exceeds relocation bound")
    fields = original_fields + new_fields
    if len(fields) != len(set(fields)):
        raise RuntimeError("duplicate relocation field")
    for index, field in enumerate(fields):
        following = fields[index + 1] if index + 1 < len(fields) else SENTINEL
        data[field:field + 2] = (following // 4).to_bytes(2, "big")
    if chain(data, RELOCATION_HEAD) != fields:
        raise RuntimeError("relocation chain failed to round-trip")
    for field in fields:
        if target(data, field) >= len(data):
            raise RuntimeError(f"pointer escapes candidate at 0x{field:X}")
    return bytes(data), {
        "populated": populated, "displays": displays, "display_bytes": display_bytes,
        "errors": errors,
        "triangles": {joint: sum(len(v) for v in owned[joint].values()) for joint in populated},
        "partition": partition,
        "relocations": len(fields), "native_displays_hidden": len(native_displays),
        "tongue_hidden_display": displays.get(15),
        "tongue_visible_display": (displays.get(15) + 8) if 15 in displays else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--hide-generated", action="store_true",
                        help="diagnostic: retain the candidate closure but install terminated displays")
    parser.add_argument("--flat", action="store_true",
                        help="diagnostic: render all articulated parts with self-contained primitive colors")
    args = parser.parse_args()
    refuse_frozen_output_write(args.output, "character")
    refuse_unpaired_canonical_output_write(args.output, "character")
    candidate, info = build(hide_generated=args.hide_generated, flat=args.flat)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(candidate)
    print(f"wrote {args.output} bytes=0x{len(candidate):X} sha256={sha256(candidate)}")
    print(f"populated runtime joints: {info['populated']}")
    print(f"triangles: {info['triangles']}")
    partition = info["partition"]
    print(
        "partition: "
        f"surface={partition['source_triangles']} caps={partition['cap_triangles']} "
        f"total={partition['total_triangles']} cut_edges={partition['cut_edges']}"
    )
    print(f"maximum errors: {info['errors']}")
    print(f"relocations: {info['relocations']}; native displays hidden: {info['native_displays_hidden']}")
    print(f"tongue displays: hidden=0x{info['tongue_hidden_display']:X} "
          f"visible=0x{info['tongue_visible_display']:X}")
    print("STATIC ARTICULATED MODEL AUDIT PASSED")


if __name__ == "__main__":
    main()
