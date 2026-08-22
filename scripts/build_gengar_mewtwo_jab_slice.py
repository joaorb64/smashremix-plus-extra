#!/usr/bin/env python3
"""Build the disposable Phase 3B Gengar body/jab-arm Mewtwo-model slice."""

from __future__ import annotations

import argparse
import hashlib
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl  # noqa: E402


ROM = ROOT / "smashremix/roms/original.z64"
PACKAGE = ROOT / "extra_characters/Gengar"
SMD = PACKAGE / "Gengar_Stadium2_Assets/gengar.smd"
TEXTURE_DIR = SMD.parent
OUTPUT = PACKAGE / "character.bin"
COORDINATE_REPORT = ROOT / "artifacts/phase3b-coordinate-report.md"
MAIN = PACKAGE / "main.bin"
MAIN_SHA256 = "8306e10a1aa1619b6f28f78868e7b8887d8b918e990917f60bc883c31ee259b8"
CHARACTER_SHA256 = "cb44cf23a4dbd4bb3f2b2ead1d2ce7e2552a8703d4b46150f8745e97053c0c9f"
JAB_SHA256 = "8ccca28b8ce06b56d7f1778521dcf2f6d8730f2b92be651372d2e2837c338e2e"
CHARACTER_FILE_ID = 0xB7C
JAB_FILE_ID = 0xBEE
RELOCATION_HEAD = 0x0004
SENTINEL = 0x3FFFC
HIGH_DESC = 0x42D0
WRAPPERS = {1: 0x41E8, 11: 0x4238, 12: 0x4240, 13: 0x4248, 14: 0x4250}
EXPECTED_PARENTS = [
    "TopN", 0, 1, 2, 3, 4, 5, 2, 7, 8, 9, 2, 11, 12, 13, 1,
    15, 16, 17, 1, 19, 20, 21, 22, 23, 1, 25, 26, 27, 28, 29, 0,
]
ARM_SOURCE_JOINTS = {30, 31, 32, 33, 35}
ARM_CENTROID_MIN = -147.90000166666667
ARM_CENTROID_MAX = -101.55
SCALE = 5.0
FLAT_COLORS = {
    1: (128, 64, 176, 255),
    11: (255, 64, 64, 255),
    12: (255, 224, 32, 255),
    13: (32, 224, 255, 255),
    14: (255, 64, 224, 255),
}
ROUND_TRIP_TOLERANCE = 1.0


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def u32(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def align(data: bytearray, amount: int = 8) -> None:
    data.extend(bytes((-len(data)) % amount))


def relocation_chain(data: bytes | bytearray) -> list[int]:
    result, seen = [], set()
    cursor = RELOCATION_HEAD
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise RuntimeError(f"invalid relocation entry 0x{cursor:X}")
        result.append(cursor)
        seen.add(cursor)
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    return result


def parse_smd():
    lines = SMD.read_text(encoding="utf-8").splitlines()
    cursor = lines.index("triangles") + 1
    triangles = []
    while lines[cursor] != "end":
        material = int(lines[cursor].removeprefix("Texture_").removesuffix(".png"))
        corners = []
        for raw in lines[cursor + 1:cursor + 4]:
            fields = raw.split()
            if len(fields) != 9:
                raise RuntimeError(f"unexpected SMD vertex: {raw}")
            corners.append((int(fields[0]), *(float(value) for value in fields[1:])))
        triangles.append((material, corners))
        cursor += 4
    expected = Counter({0: 598, 1: 16, 2: 9, 3: 29, 4: 12, 5: 16})
    if len(triangles) != 680 or Counter(x[0] for x in triangles) != expected:
        raise RuntimeError("Stadium triangle/material contract changed")
    return triangles


def matmul(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)) for r in range(4))


def local_matrix(values):
    tx, ty, tz, rx, ry, rz, sx, sy, sz = values
    cx, sxn, cy, syn, cz, szn = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    rxm = ((1, 0, 0, 0), (0, cx, -sxn, 0), (0, sxn, cx, 0), (0, 0, 0, 1))
    rym = ((cy, 0, syn, 0), (0, 1, 0, 0), (-syn, 0, cy, 0), (0, 0, 0, 1))
    rzm = ((cz, -szn, 0, 0), (szn, cz, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    scale = ((sx, 0, 0, 0), (0, sy, 0, 0), (0, 0, sz, 0), (0, 0, 0, 1))
    translation = ((1, 0, 0, tx), (0, 1, 0, ty), (0, 0, 1, tz), (0, 0, 0, 1))
    return matmul(translation, matmul(rzm, matmul(rym, matmul(rxm, scale))))


def transform(matrix, vector, point=True):
    x, y, z = vector
    w = 1 if point else 0
    return tuple(sum(matrix[r][k] * (x, y, z, w)[k] for k in range(4)) for r in range(3))


def inverse_rigid(matrix):
    rotation_t = tuple(tuple(matrix[c][r] for c in range(3)) for r in range(3))
    t = tuple(matrix[r][3] for r in range(3))
    return tuple(
        tuple(rotation_t[r][c] for c in range(3)) + (-sum(rotation_t[r][c] * t[c] for c in range(3)),)
        for r in range(3)
    ) + ((0, 0, 0, 1),)


def bind_matrices(baseline: bytes):
    locals_, parents = [], []
    for index in range(32):
        offset = HIGH_DESC + index * 44
        depth = u32(baseline, offset) & 0xFFF
        parent = "TopN" if depth == 0 else next(
            i for i in range(index - 1, -1, -1)
            if (u32(baseline, HIGH_DESC + i * 44) & 0xFFF) == depth - 1
        )
        parents.append(parent)
        locals_.append(local_matrix(struct.unpack_from(">9f", baseline, offset + 8)))
    if parents != EXPECTED_PARENTS:
        raise RuntimeError("native parent order changed")
    world = []
    for index, parent in enumerate(parents):
        world.append(locals_[index] if parent == "TopN" else matmul(world[parent], locals_[index]))
    # Stadium vertices are authored in TopN/model space.  Keep part 0 unchanged,
    # but include its native bind translation when converting those vertices to
    # each destination joint's local space.  Removing part 0 here would cause the
    # runtime hierarchy to add Mewtwo's root offset a second time.
    return parents, world


def rgba16_texture(path: Path) -> bytes:
    image = Image.open(path).convert("RGBA")
    if image.size != (32, 32):
        raise RuntimeError(f"expected 32x32 texture: {path}")
    output = bytearray()
    for r, g, b, a in image.get_flattened_data():
        value = ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | (a >= 128)
        output.extend(value.to_bytes(2, "big"))
    return bytes(output)


def choose_owner(corners):
    if sum(corner[0] in ARM_SOURCE_JOINTS for corner in corners) < 2:
        return 1
    centroid_x = sum(-corner[1] * SCALE for corner in corners) / 3
    distance = (ARM_CENTROID_MAX - centroid_x) / (ARM_CENTROID_MAX - ARM_CENTROID_MIN)
    return 11 + min(3, max(0, int(distance * 4)))


def converted_corner(corner, inverse, bind):
    _joint, x, y, z, nx, ny, nz, u, v = corner
    point = transform(inverse, (-x * SCALE, z * SCALE, y * SCALE))
    normal = transform(inverse, (-nx, nz, ny), point=False)
    length = math.sqrt(sum(value * value for value in normal)) or 1.0
    normal = tuple(value / length for value in normal)
    xyz = tuple(max(-32768, min(32767, round(value))) for value in point)
    reconstructed = transform(bind, xyz)
    source = (-x * SCALE, z * SCALE, y * SCALE)
    error = max(abs(reconstructed[i] - source[i]) for i in range(3))
    st = (max(-32768, min(32767, round(u * 1024))), max(-32768, min(32767, round((1.0 - v) * 1024))))
    n = tuple(max(-127, min(127, round(value * 127))) for value in normal)
    packed = struct.pack(">hhhHhhbbbB", *xyz, 0, *st, *n, 255)
    return packed, source, point, xyz, reconstructed, error


def command(w0: int, w1: int) -> bytes:
    return struct.pack(">II", w0, w1)


def bounds(points):
    return tuple((min(point[axis] for point in points), max(point[axis] for point in points)) for axis in range(3))


def format_matrix(matrix):
    return "[" + "; ".join(", ".join(f"{value:.6f}" for value in row) for row in matrix) + "]"


def build_candidate(baseline: bytes, render_mode: str):
    parents, matrices = bind_matrices(baseline)
    triangles = parse_smd()
    owned = defaultdict(lambda: defaultdict(list))
    for material, corners in triangles:
        owned[choose_owner(corners)][material].append(corners)
    if sum(len(v) for materials in owned.values() for v in materials.values()) != 680:
        raise RuntimeError("triangle partition lost geometry")
    if sum(len(v) for v in owned[1].values()) != 630 or sum(
        len(v) for joint in (11, 12, 13, 14) for v in owned[joint].values()
    ) != 50:
        raise RuntimeError("expected deterministic 630-body/50-arm partition")

    data = bytearray(baseline)
    align(data)
    texture_offsets = {}
    if render_mode in ("purple", "textured"):
        texture_indices = range(6) if render_mode == "textured" else (0,)
        for index in texture_indices:
            texture_offsets[index] = len(data)
            data.extend(rgba16_texture(TEXTURE_DIR / f"Texture_{index}.png"))
    new_relocations = []
    display_offsets = {}
    coordinate_rows = {}

    for joint in (1, 11, 12, 13, 14):
        joint_textured = render_mode == "textured" or (render_mode == "purple" and joint == 1)
        inverse = inverse_rigid(matrices[joint])
        batches = []
        groups = [(material, owned[joint][material]) for material in range(6)]
        if not joint_textured:
            groups = [(0, [triangle for material in range(6) for triangle in owned[joint][material]])]
        elif render_mode == "purple":
            groups = [(0, [triangle for material in range(6) for triangle in owned[joint][material]])]
        source_points, exact_local_points, encoded_local_points, reconstructed_points = [], [], [], []
        max_error = 0.0
        for material, material_triangles in groups:
            for first in range(0, len(material_triangles), 10):
                group = material_triangles[first:first + 10]
                align(data)
                vertex_offset = len(data)
                for corners in group:
                    for corner in corners:
                        packed, source, local, encoded, reconstructed, error = converted_corner(
                            corner, inverse, matrices[joint]
                        )
                        data.extend(packed)
                        source_points.append(source)
                        exact_local_points.append(local)
                        encoded_local_points.append(encoded)
                        reconstructed_points.append(reconstructed)
                        max_error = max(max_error, error)
                batches.append((material, vertex_offset, len(group)))
        coordinate_rows[joint] = {
            "local_bind": local_matrix(struct.unpack_from(">9f", baseline, HIGH_DESC + joint * 44 + 8)),
            "cumulative_bind": matrices[joint],
            "inverse": inverse,
            "source_bounds": bounds(source_points),
            "local_bounds": bounds(encoded_local_points),
            "reconstructed_bounds": bounds(reconstructed_points),
            "max_error": max_error,
        }
        if max_error > ROUND_TRIP_TOLERANCE:
            raise RuntimeError(
                f"part {joint} bind round trip error {max_error:.6f} exceeds {ROUND_TRIP_TOLERANCE}"
            )

        align(data)
        display_offsets[joint] = len(data)
        dl = bytearray()
        dl.extend(command(0xE7000000, 0))
        # Every imported payload supplies its own unlit diagnostic/material
        # state; do not modulate Stadium texels by inherited fighter lights.
        dl.extend(command(0xD9FFFFFF, 0x00000001 if not joint_textured else 0x00000000))
        dl.extend(command(0xE3001001, 0x00008000))
        if not joint_textured:
            # Diagnostic-only foreground depth makes the imported partition
            # observable through preserved native descendant geometry.
            # Exact native fighter encodings (character+0xF228/0xF230).
            dl.extend(command(0xE2001E01, 0x00000001))  # G_ZS_PRIM
            dl.extend(command(0xE200001C, 0x00552078))  # opaque Z compare + update
            dl.extend(command(0xEE000000, 0x00000000))  # nearest primitive depth
            dl.extend(command(0xFCFFFFFF, 0xFFFDF6FB))
            color = FLAT_COLORS[joint]
            dl.extend(command(0xFA000000, int.from_bytes(bytes(color), "big")))
            dl.extend(command(0xD7000000, 0))
        else:
            dl.extend(command(0xFC119623, 0xFF2FFFFF))  # G_CC_DECALRGBA
            dl.extend(command(0xD7000002, 0xFFFFFFFF))
        current_material = None
        for material, vertex_offset, triangle_count in batches:
            if joint_textured and material != current_material:
                dl.extend(command(0xE7000000, 0))
                pointer_at = len(data) + len(dl) + 4
                dl.extend(command(0xFD100000, texture_offsets[material] // 4))
                new_relocations.append(pointer_at)
                dl.extend(command(0xE8000000, 0))
                dl.extend(command(0xF5100000, 0x07000000))
                dl.extend(command(0xE6000000, 0))
                dl.extend(command(0xF3000000, 0x073FF100))
                dl.extend(command(0xE7000000, 0))
                dl.extend(command(0xE8000000, 0))
                dl.extend(command(0xF5101000, 0))
                dl.extend(command(0xF2000000, 0x0007C07C))
                current_material = material
            vertex_count = triangle_count * 3
            pointer_at = len(data) + len(dl) + 4
            dl.extend(command(0x01000000 | (vertex_count << 12) | (vertex_count << 1), vertex_offset // 4))
            new_relocations.append(pointer_at)
            indexes = list(range(vertex_count))
            for triangle in range(0, triangle_count, 2):
                a = indexes[triangle * 3:triangle * 3 + 3]
                b = indexes[(triangle + 1) * 3:(triangle + 2) * 3]
                if len(b) < 3:
                    b = a
                packed = bytes([value * 2 for value in (*a, *b)])
                dl.extend(bytes([0x06, *packed[:3], 0, *packed[3:]]))
        dl.extend(command(0xE7000000, 0))
        if not joint_textured:
            dl.extend(command(0xE2001E01, 0x00000000))  # restore G_ZS_PIXEL
            dl.extend(command(0xD9FFFFFF, 0x00020005))  # zbuffer, shade-smooth, lighting
        else:
            dl.extend(command(0xD7000000, 0x00000000))  # texture off
            dl.extend(command(0xD9FFFFFF, 0x00020000))  # restore native lighting
        dl.extend(command(0xDF000000, 0))
        data.extend(dl)

    if len(data) >= SENTINEL:
        raise RuntimeError(f"candidate exceeds relocatable file bound: 0x{len(data):X}")

    # Retarget only the five proven native DObjDLLink display-list fields.
    for joint, wrapper in WRAPPERS.items():
        field = wrapper + 4
        data[field + 2:field + 4] = (display_offsets[joint] // 4).to_bytes(2, "big")

    chain = relocation_chain(baseline)
    if not new_relocations:
        raise RuntimeError("candidate contains no new relocated pointers")
    data[chain[-1]:chain[-1] + 2] = (new_relocations[0] // 4).to_bytes(2, "big")
    for index, offset in enumerate(new_relocations):
        following = new_relocations[index + 1] if index + 1 < len(new_relocations) else SENTINEL
        data[offset:offset + 2] = (following // 4).to_bytes(2, "big")

    audit_candidate(baseline, bytes(data), parents, display_offsets, new_relocations, chain[-1])
    return bytes(data), display_offsets, new_relocations, owned, coordinate_rows


def write_coordinate_report(rows, render_mode):
    lines = [
        "# Phase 3B coordinate-space audit",
        "",
        f"Render mode: `{render_mode}`  ",
        f"Round-trip tolerance: `{ROUND_TRIP_TOLERANCE}` model units",
        "",
    ]
    for joint in (1, 11, 12, 13, 14):
        row = rows[joint]
        lines.extend((
            f"## Part {joint}", "",
            f"- Local bind: `{format_matrix(row['local_bind'])}`",
            f"- Cumulative TopN/model-space bind (including unchanged part 0): `{format_matrix(row['cumulative_bind'])}`",
            f"- Inverse applied to imported vertices: `{format_matrix(row['inverse'])}`",
            f"- Imported model-space bounds: `{row['source_bounds']}`",
            f"- Encoded local-space bounds: `{row['local_bounds']}`",
            f"- Reconstructed model-space bounds: `{row['reconstructed_bounds']}`",
            f"- Maximum component round-trip error: `{row['max_error']:.6f}`", "",
        ))
    COORDINATE_REPORT.parent.mkdir(parents=True, exist_ok=True)
    COORDINATE_REPORT.write_text("\n".join(lines), encoding="utf-8")


def audit_candidate(baseline, candidate, parents, displays, new_relocations, old_tail):
    if sha256(MAIN.read_bytes()) != MAIN_SHA256:
        raise RuntimeError("main.bin is not the immutable Phase 2 baseline")
    if parents != EXPECTED_PARENTS or len(parents) != 32:
        raise RuntimeError("joint count/order changed")
    if u32(candidate, HIGH_DESC + 4) != u32(baseline, HIGH_DESC + 4):
        raise RuntimeError("part 0 changed or gained a display list")
    for index in range(32):
        start = HIGH_DESC + index * 44
        if candidate[start:start + 44] != baseline[start:start + 44]:
            raise RuntimeError(f"descriptor {index} changed")

    allowed = {old_tail, old_tail + 1}
    for wrapper in WRAPPERS.values():
        allowed.update((wrapper + 6, wrapper + 7))
    differences = {i for i, (a, b) in enumerate(zip(baseline, candidate)) if a != b}
    if not differences <= allowed:
        raise RuntimeError(f"unexpected baseline-byte changes: {sorted(differences - allowed)[:8]}")

    chain = relocation_chain(candidate)
    if chain[-len(new_relocations):] != new_relocations or len(chain) != len(relocation_chain(baseline)) + len(new_relocations):
        raise RuntimeError("relocation chain did not append cleanly")
    for offset in chain:
        target = int.from_bytes(candidate[offset + 2:offset + 4], "big") * 4
        if target >= len(candidate):
            raise RuntimeError(f"relocation target out of bounds at 0x{offset:X}")

    for joint, start in displays.items():
        cursor, commands = start, 0
        while True:
            if cursor + 8 > len(candidate):
                raise RuntimeError(f"part {joint} display list escapes candidate")
            opcode = candidate[cursor]
            if opcode == 0xDE:
                raise RuntimeError(f"part {joint} contains a display-list call")
            commands += 1
            cursor += 8
            if opcode == 0xDF:
                break
            if commands > 4096:
                raise RuntimeError(f"part {joint} display list does not terminate")
    if candidate[0:4] != baseline[0:4]:
        raise RuntimeError("resource metadata changed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--render-mode", choices=("flat", "purple", "textured"), default="flat")
    args = parser.parse_args()

    if sha256(MAIN.read_bytes()) != MAIN_SHA256:
        raise RuntimeError("main.bin is not the Phase 2 baseline")
    table = SSBtbl.fromROM(N64(ROM.read_bytes()))
    baseline = table[CHARACTER_FILE_ID].extract("data")
    jab = table[JAB_FILE_ID].extract("data")
    if sha256(baseline) != CHARACTER_SHA256 or sha256(jab) != JAB_SHA256:
        raise RuntimeError("native Phase 2 character/Jab 1 hashes do not match")

    candidate, displays, relocations, owned, coordinate_rows = build_candidate(baseline, args.render_mode)
    write_coordinate_report(coordinate_rows, args.render_mode)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(candidate)
    print(f"baseline character SHA-256 {sha256(baseline)}")
    print(f"native Jab 1 SHA-256      {sha256(jab)}")
    print(f"candidate bytes            0x{len(candidate):X}")
    print(f"candidate SHA-256          {sha256(candidate)}")
    print("display links              " + " ".join(f"{j}->0x{o:X}" for j, o in displays.items()))
    print(f"new relocations            {len(relocations)}")
    print("triangles                  " + " ".join(
        f"part{joint}={sum(len(v) for v in owned[joint].values())}" for joint in (1, 11, 12, 13, 14)
    ))
    for joint in (1, 11, 12, 13, 14):
        print(f"part {joint:>2} round-trip error     {coordinate_rows[joint]['max_error']:.6f}")
    print(f"coordinate report          {COORDINATE_REPORT}")
    print("STATIC AUDIT PASSED")


if __name__ == "__main__":
    main()
