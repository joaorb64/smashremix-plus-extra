#!/usr/bin/env python3
"""Audit Gengar model, texture, display-list, and animation costs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_gengar_articulated_model import build
from scripts.gengar_mesh_partition import load_partition
from scripts.gengar_runtime_layout import ANIMATIONS, CHARACTER, JOINT_COUNT, RUNTIME_TEXTURES, SMD

GENGAR_MAIN = ROOT / "extra_characters/Gengar/main.asm"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def animation_joints(data: bytes) -> list[int]:
    if len(data) < JOINT_COUNT * 4:
        raise RuntimeError("animation is smaller than its FigaTree pointer table")
    return [joint for joint in range(JOINT_COUNT)
            if struct.unpack_from(">I", data, joint * 4)[0] != 0]


def report() -> dict:
    candidate, model = build()
    triangles, partition = load_partition(SMD)
    triangle_counts = Counter(triangle.owner for triangle in triangles)
    cap_counts = Counter(triangle.owner for triangle in triangles if triangle.cap)
    geometry = set(triangle_counts)
    animations = {}
    animated = set()
    for path in sorted(ANIMATIONS.glob("*.bin")):
        joints = animation_joints(path.read_bytes())
        animated.update(joints)
        animations[path.name] = {
            "bytes": path.stat().st_size, "sha256": sha256(path), "joints": joints,
        }
    texture_files = sorted(path for path in RUNTIME_TEXTURES.iterdir()
                           if path.suffix == ".ci" or path.name.endswith(".palette.rgba16"))
    return {
        "character": {
            "bytes": len(candidate), "sha256": hashlib.sha256(candidate).hexdigest(),
            "matches_disk": CHARACTER.exists() and candidate == CHARACTER.read_bytes(),
        },
        "model": {
            "source_triangles": partition["source_triangles"],
            "cap_triangles": partition["cap_triangles"],
            "diagnostic_triangles": partition.get("diagnostic_triangles", 0),
            "total_triangles": partition["total_triangles"],
            "populated_joints": sorted(geometry),
            "triangles_per_joint": {str(j): triangle_counts[j] for j in sorted(geometry)},
            "vertices_per_joint": {str(j): triangle_counts[j] * 3 for j in sorted(geometry)},
            "caps_per_joint": {str(j): cap_counts[j] for j in sorted(cap_counts)},
            "display_list_bytes_per_joint": {
                str(j): model["display_bytes"][j] for j in sorted(model["display_bytes"])
            },
            "cut_edges": {f"{a}-{b}": count for (a, b), count in partition["cut_edges"].items()},
        },
        "textures": {
            "bytes": sum(path.stat().st_size for path in texture_files),
            "files": {path.name: path.stat().st_size for path in texture_files},
        },
        "animations": animations,
        "animated_bones_without_geometry": sorted(animated - geometry - {0}),
        "geometry_joints_without_exported_animation": sorted(geometry - animated),
        "native_mewtwo_animation_references": sorted(set(
            re.findall(r"File\.(MTWO_[A-Z0-9_]+)", GENGAR_MAIN.read_text(encoding="utf-8"))
        )),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, help="also write the report as JSON")
    args = parser.parse_args()
    result = report()
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    print(rendered, end="")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()
