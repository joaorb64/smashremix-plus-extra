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


from scripts.gengar_runtime_layout import (
    EXPECTED_CUT_EDGES, EXPECTED_SOURCE_TRIANGLES, LEG_LENGTH_SCALE,
    SOURCE_TO_RUNTIME,
)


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


def _edges(triangles):
    edges = defaultdict(list)
    for triangle_index, triangle in enumerate(triangles):
        positions = [_position(corner) for corner in triangle.corners]
        for start, end in ((0, 1), (1, 2), (2, 0)):
            key = tuple(sorted((positions[start], positions[end])))
            edges[key].append((triangle_index, triangle.owner, start, end))
    return edges


def articulate_limbs(source: list[Triangle]) -> list[Triangle]:
    """Assign intentional rigid anatomy using Gengar-space geometry only."""
    # Preserve every triangle touching a torso/limb socket on the proximal
    # owner. This keeps central hips with the body and prevents a lower segment
    # from bypassing its parent in the visible adjacency graph.
    socket_triangles = set()
    for _edge, incidence in _edges(source).items():
        owners = {item[1] for item in incidence}
        if 1 in owners and owners & {3, 11, 19, 25}:
            socket_triangles.update(item[0] for item in incidence if item[1] != 1)
    def clip(corners, threshold, keep_above):
        result = []
        for start, end in zip(corners, corners[1:] + corners[:1]):
            start_in = (start[3] >= threshold) == keep_above
            end_in = (end[3] >= threshold) == keep_above
            if start_in:
                result.append(start)
            if start_in != end_in:
                amount = (threshold - start[3]) / (end[3] - start[3])
                values = tuple(start[i] + (end[i] - start[i]) * amount
                               for i in range(1, len(start)))
                result.append((start[0], *values))
        return result

    def triangles_for(owner, material, polygon):
        return [Triangle(owner, material, tuple(
            (owner, *corner[1:]) for corner in (polygon[0], polygon[i], polygon[i + 1])))
            for i in range(1, len(polygon) - 1)]

    def split_at(triangle, threshold, above_owner, below_owner):
        above = clip(list(triangle.corners), threshold, True)
        below = clip(list(triangle.corners), threshold, False)
        return (triangles_for(above_owner, triangle.material, above) +
                triangles_for(below_owner, triangle.material, below))

    result = []
    for index, triangle in enumerate(source):
        owner = triangle.owner
        x = sum(corner[1] for corner in triangle.corners) / 3.0
        z = sum(corner[3] for corner in triangle.corners) / 3.0
        if index in socket_triangles:
            pass
        elif owner in (3, 11):
            distance = abs(x)
            root = owner
            owner = root if distance < 24.5 else root + 1 if distance < 27.5 else root + 2
        elif owner in (19, 25):
            # Cut triangles at the anatomical planes. Centroid classification
            # left most visible foot triangles owned by the rotating shin.
            # Exact clipping ensures no lower-leg geometry extends below the
            # ankle and gives both rigid islands the same closed boundary.
            root = owner
            knee_split = split_at(triangle, 6.5, root, root + 1)
            for piece in knee_split:
                if piece.owner == root:
                    result.append(piece)
                else:
                    result.extend(split_at(piece, 1.0, root + 1, root + 2))
            continue
        corners = tuple((owner, *corner[1:]) for corner in triangle.corners)
        result.append(Triangle(owner, triangle.material, corners))
    return result


def lengthen_legs(source: list[Triangle]) -> list[Triangle]:
    """Extend both legs below fixed hip loops without opening their seams."""
    original_edges = _edges(source)
    hip_vertices = {}
    for root in (19, 25):
        positions = {
            position
            for edge, incidence in original_edges.items()
            if {item[1] for item in incidence} == {1, root}
            for position in edge
        }
        if not positions:
            raise RuntimeError(f"missing body/leg hip boundary for joint {root}")
        hip_vertices[root] = positions
    anchors = {root: sum(position[2] for position in positions) / len(positions)
               for root, positions in hip_vertices.items()}
    leg_root = {19: 19, 25: 25}
    transformed = []
    for triangle in source:
        root = leg_root.get(triangle.owner)
        if root is None:
            transformed.append(triangle)
            continue
        corners = []
        for corner in triangle.corners:
            owner, x, y, z, nx, ny, nz, u, v = corner
            if _position(corner) not in hip_vertices[root]:
                z = anchors[root] + (z - anchors[root]) * LEG_LENGTH_SCALE
                # Inverse-transpose correction for a Z-only scale.
                normal_length = math.sqrt(nx * nx + ny * ny + (nz / LEG_LENGTH_SCALE) ** 2) or 1.0
                nx, ny, nz = (nx / normal_length, ny / normal_length,
                              (nz / LEG_LENGTH_SCALE) / normal_length)
            corners.append((owner, x, y, z, nx, ny, nz, u, v))
        transformed.append(Triangle(triangle.owner, triangle.material, tuple(corners)))
    return transformed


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

    source = lengthen_legs(source)
    source = articulate_limbs(source)

    edges = _edges(source)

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
