#!/usr/bin/env python3
"""Canonical rigid partition of the Stadium Gengar mesh for Smash 64.

Smash's display-object hierarchy transforms whole triangles, not individual
vertices.  Continuous source regions therefore become one rigid island.  The
four welded limb attachment loops are capped on both sides so posing a limb
can never expose the background through Gengar's body.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


SOURCE_TO_RUNTIME = {
    **{source: 1 for source in (1, 2, 3, 4, 20, 21, 36)},
    **{source: 3 for source in range(30, 36)},
    **{source: 11 for source in range(24, 30)},
    **{source: 15 for source in range(15, 20)},
    **{source: 25 for source in range(5, 10)},
    **{source: 19 for source in range(10, 15)},
}
EXPECTED_SOURCE_TRIANGLES = 680
EXPECTED_CUT_EDGES = {(1, 3): 8, (1, 11): 8, (1, 19): 14, (1, 25): 12}


@dataclass(frozen=True)
class Triangle:
    owner: int
    material: int
    corners: tuple[tuple[float, ...], ...]
    cap: bool = False


def _position(corner):
    return tuple(round(value, 6) for value in corner[1:4])


def _normal(a, b, c):
    ab = tuple(b[i] - a[i] for i in range(3))
    ac = tuple(c[i] - a[i] for i in range(3))
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    length = math.sqrt(sum(value * value for value in cross)) or 1.0
    return tuple(value / length for value in cross)


def load_partition(smd: Path) -> tuple[list[Triangle], dict]:
    lines = smd.read_text(encoding="utf-8").splitlines()
    cursor = lines.index("triangles") + 1
    source = []
    while lines[cursor] != "end":
        material = int(lines[cursor].removeprefix("Texture_").removesuffix(".png"))
        corners, owners = [], []
        for row in lines[cursor + 1:cursor + 4]:
            fields = row.split()
            source_joint = int(fields[0])
            if source_joint not in SOURCE_TO_RUNTIME:
                raise RuntimeError(f"unmapped Stadium source bone {source_joint}")
            owner = SOURCE_TO_RUNTIME[source_joint]
            owners.append(owner)
            corners.append((owner, *(float(value) for value in fields[1:9])))
        triangle_owner = Counter(owners).most_common(1)[0][0]
        # Runtime ownership is per triangle.  Record that same truth in every
        # corner so Blender cannot silently preview unsupported skinning.
        corners = [((triangle_owner,) + corner[1:]) for corner in corners]
        source.append(Triangle(triangle_owner, material, tuple(corners)))
        cursor += 4
    if len(source) != EXPECTED_SOURCE_TRIANGLES:
        raise RuntimeError(f"expected {EXPECTED_SOURCE_TRIANGLES} source triangles, found {len(source)}")

    edges = defaultdict(list)
    for triangle_index, triangle in enumerate(source):
        positions = [_position(corner) for corner in triangle.corners]
        for start, end in ((0, 1), (1, 2), (2, 0)):
            key = tuple(sorted((positions[start], positions[end])))
            edges[key].append((triangle_index, triangle.owner, start, end))

    cut_edges = defaultdict(list)
    for edge, incidence in edges.items():
        owners = tuple(sorted({item[1] for item in incidence}))
        if len(owners) == 2:
            cut_edges[owners].append((edge, incidence))
    actual = {pair: len(items) for pair, items in cut_edges.items()}
    if actual != EXPECTED_CUT_EDGES:
        raise RuntimeError(f"unexpected rigid cut topology: {actual}")

    caps = []
    cut_centroids = {}
    for pair, boundary in sorted(cut_edges.items()):
        loop_positions = sorted({position for edge, _incidence in boundary for position in edge})
        centroid = tuple(sum(position[axis] for position in loop_positions) / len(loop_positions)
                         for axis in range(3))
        cut_centroids[pair] = centroid
        for owner in pair:
            for _edge, incidence in boundary:
                adjacent = next(item for item in incidence if item[1] == owner)
                triangle_index, _owner, start, end = adjacent
                triangle = source[triangle_index]
                # Reverse the adjacent surface edge to close this island with
                # consistent winding. Endpoint UVs/material preserve a quiet,
                # local attachment patch instead of a bright debug surface.
                first = triangle.corners[end]
                second = triangle.corners[start]
                normal = _normal(first[1:4], second[1:4], centroid)
                uv = ((first[7] + second[7]) * 0.5, (first[8] + second[8]) * 0.5)
                center = (owner, *centroid, *normal, *uv)
                caps.append(Triangle(owner, triangle.material, (first, second, center), cap=True))

    all_triangles = source + caps
    stats = {
        "source_triangles": len(source),
        "cap_triangles": len(caps),
        "total_triangles": len(all_triangles),
        "cut_edges": actual,
        "cut_centroids": cut_centroids,
        "populated_joints": sorted({triangle.owner for triangle in all_triangles}),
    }
    return all_triangles, stats
