"""Read Blitz's C mesh arrays and WIFF/WAN animation containers.

Format interpretation follows the archived model renderer, makefiles and
wan2seq source. Inputs are data; they are never evaluated as Python or C.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

NAMES = ["pelvis", "torso", "upper_arm.R", "forearm.R", "hand.R",
         "upper_arm.L", "forearm.L", "hand.L", "head",
         "thigh.R", "shin.R", "foot.R", "thigh.L", "shin.L", "foot.L"]
PARTS = ["pelvis", "torso", "rtuarm", "rtlarm", "rthand", "lfuarm", "lflarm",
         "lfhand", "head", "rtthigh", "rtcalf", "rtfoot", "lfthigh", "lfcalf", "lffoot"]
PARENTS = [-1, 0, 1, 2, 3, 1, 5, 6, 1, 0, 9, 10, 0, 12, 13]
TRANSLATION_SCALE = 0.12898  # anim/MAKEFILE's wan2seq scale


def numeric_rows(text: str, declaration: str) -> list[list[float]]:
    match = re.search(declaration + r"\s*=\s*\{(.*?)\};", text, re.S)
    if not match:
        raise ValueError(f"Missing array: {declaration}")
    return [[float(n.rstrip("fF")) for n in re.findall(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?[fF]?", row)]
            for row in re.findall(r"\{([^{}]+)\}", match.group(1))]


def read_model(path: Path, variant: str = "498") -> list[dict]:
    text = path.read_text()
    result = []
    for joint, part in enumerate(PARTS):
        prefix = f"{part}_obj{variant}"
        vertices = numeric_rows(text, rf"VERTEX {prefix}_vtx\[\]")
        texture_coords = numeric_rows(text, rf"ST {prefix}_st\[\]")
        commands = numeric_rows(text, rf"TRI {prefix}_tris\[\]")
        # The renderer retains UVs on each vertex when a corner's index is 255.
        uv_cache: dict[int, tuple[float, float]] = {}
        texture = None
        faces, uvs, materials = [], [], []
        for row in commands:
            v0, v1, v2, t0, t1, t2, command = map(int, row)
            if command == -20:  # terminator, not a triangle
                break
            if command >= 0:
                if command % 4:
                    raise ValueError("Unexpected texture index stride")
                texture = command // 4
            if texture is None or not 0 <= texture < 5:
                raise ValueError("Triangle precedes texture selection")
            indices = [v0 // 3, v1 // 3, v2 // 3]
            if any(v % 3 for v in [v0, v1, v2]):
                raise ValueError("Unexpected vertex index stride")
            face_uvs = []
            for v, t in zip(indices, [t0, t1, t2]):
                if not 0 <= v < len(vertices):
                    raise ValueError("Vertex index outside array")
                if t != 255:
                    s, y = texture_coords[t]
                    uv_cache[v] = (s / 256.0, 1.0 - y / 256.0)
                if v not in uv_cache:
                    raise ValueError("UV reuse before first definition")
                face_uvs.append(uv_cache[v])
            # The original renderer draws v3, v2, v1.
            faces.append(indices[::-1])
            uvs.append(face_uvs[::-1])
            materials.append(texture)
        result.append({"name": part, "joint": joint, "vertices": vertices,
                       "faces": faces, "uvs": uvs, "materials": materials})
    return result


def read_skeleton(path: Path) -> list[tuple[float, float, float]]:
    text = path.read_text().split("SNODE fbplyr_skel[]", 1)[1].split("};", 1)[0]
    matches = re.findall(r"\{\s*([-\d.]+)f,\s*([-\d.]+)f,\s*([-\d.]+)f", text)
    points = [tuple(map(float, row)) for row in matches]
    if len(points) != 15:
        raise ValueError(f"Expected 15 skeleton pivots, found {len(points)}")
    return points


def read_wan(path: Path) -> list[dict]:
    data = path.read_bytes()
    if data[:4] != b"WIFF" or struct.unpack_from(">I", data, 4)[0] + 8 != len(data):
        raise ValueError(f"Invalid WIFF header: {path}")
    cursor, result = 8, []
    while cursor < len(data):
        tag, size, number, reference = struct.unpack_from(">4sIII", data, cursor)
        end = cursor + 8 + size
        if size < 8 or end > len(data):
            raise ValueError("Chunk escapes WIFF container")
        if tag == b"3AN ":
            name = data[cursor+16:cursor+36].split(b"\0")[0].decode("ascii")
            flags, joints = struct.unpack_from("<II", data, cursor+36)
            if joints != 15:
                raise ValueError(f"Unsupported joint count: {joints}")
            pos, count, frame_flags, translations, matrices = cursor+84, None, None, None, {}
            while pos < end:
                track = struct.unpack_from("<i", data, pos)[0]
                pos += 4
                if track == 0:
                    break
                n = struct.unpack_from("<I", data, pos)[0]
                pos += 4
                if count is not None and count != n:
                    raise ValueError(f"Mismatched track counts: {name}")
                count = n
                stride = 4 if track == -1 else 12 if track == -2 else 48
                if pos + n * stride > end:
                    raise ValueError("Track escapes animation chunk")
                if track == -1:
                    frame_flags = list(struct.unpack_from(f"<{n}I", data, pos))
                elif track == -2:
                    translations = [struct.unpack_from("<3f", data, pos+i*12) for i in range(n)]
                elif 1 <= track <= 15:
                    # Each record holds an unused XYZ offset followed by a 3x3 rotation.
                    matrices[track-1] = [struct.unpack_from("<9f", data, pos+i*48+12) for i in range(n)]
                else:
                    raise ValueError(f"Unknown animation track {track}")
                pos += n * stride
            if pos != end or frame_flags is None or translations is None or len(matrices) != 15:
                raise ValueError(f"Incomplete animation: {name}")
            selected = [i for i, flag in enumerate(frame_flags) if flag & 0x4000]
            result.append({"name": name.split(".")[0].lower(), "file": path.name,
                           "enabled": bool(flags & 0x4000), "raw_frames": count,
                           "selected_frames": selected, "translations": translations,
                           "matrices": matrices, "number": number})
        cursor = (end + 1) & ~1
    if cursor != len(data):
        raise ValueError("Invalid WIFF alignment")
    return result
