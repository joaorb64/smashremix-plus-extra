"""Create the failed, superseded Captain-derived vertical-slice inputs.

This is intentionally narrower than the full Blender prototype.  It preserves
the accepted 26-part runtime hierarchy, assigns the complete Stadium left arm
to runtime part 4, assigns every other visible triangle to body part 1, and
keeps all remaining parts alive with microscopic keeper triangles.  The
diagnostic animation keys body part 1 and arm part 4, then returns both to the
bind pose on its final frame.

The script writes only ignored build artifacts. It is retained solely to
reproduce the abandoned Step 3 experiment and must not be used as a production
rig source for the structural-Mewtwo-clone direction. It never modifies the
active Gengar package or a ROM.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "extra_characters/Gengar/Gengar_Stadium2_Assets"
OUTPUT = ROOT / "build/gengar-one-arm-slice"
CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6),
    (2, 7), (7, 8), (2, 9), (9, 10), (10, 11), (11, 12),
    (12, 13), (1, 14), (1, 15), (15, 16), (16, 17),
    (17, 18), (18, 19), (1, 20), (20, 21), (21, 22),
    (22, 23), (23, 24), (0, 25),
)
ARM_SOURCE_JOINTS = {24, 25, 26, 27, 29}
FRAME_COUNT = 30
SCALE = 5.0


def parse_smd(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index("triangles") + 1
    triangles = []
    cursor = start
    while lines[cursor] != "end":
        material = lines[cursor]
        corners = []
        for raw in lines[cursor + 1:cursor + 4]:
            fields = raw.split()
            if len(fields) != 9:
                raise RuntimeError(f"unexpected SMD vertex: {raw}")
            corners.append((int(fields[0]), *(float(value) for value in fields[1:])))
        triangles.append((material, corners))
        cursor += 4
    return triangles


def convert_xyz(x: float, y: float, z: float, scale: float = SCALE):
    return -x * scale, z * scale, y * scale


def owner(corners) -> int:
    candidates = [4 if corner[0] in ARM_SOURCE_JOINTS else 1 for corner in corners]
    counts = Counter(candidates)
    return max(counts, key=lambda value: (counts[value], -candidates.index(value)))


def create_model_lines(triangles):
    lines = [
        "# Gengar disposable body/one-arm vertical slice",
        "#jointmode relative",
        "mtllib gengar_one_arm.mtl",
    ]
    for joint in range(26):
        lines.extend((f"#joint {joint}", "#jointposition 0.0 0.0 0.0"))
    lines.extend(f"#connection {parent} {child}" for parent, child in CONNECTIONS)

    by_owner = {index: [] for index in range(26)}
    for triangle in triangles:
        by_owner[owner(triangle[1])].append(triangle)

    vertex_index = 1
    vjoint = 1
    for joint in range(26):
        lines.append(f"g Room{joint:02X}")
        if by_owner[joint]:
            current_material = None
            for material, corners in by_owner[joint]:
                material_index = int(material.removeprefix("Texture_").removesuffix(".png"))
                if material != current_material:
                    lines.append(f"usemtl m{material_index}ClampSClampT")
                    current_material = material
                refs = []
                for _source_joint, x, y, z, nx, ny, nz, u, v in corners:
                    px, py, pz = convert_xyz(x, y, z)
                    qx, qy, qz = convert_xyz(nx, ny, nz, scale=1.0)
                    lines.extend((
                        f"v {px:.6f} {py:.6f} {pz:.6f}",
                        f"#joint {joint}", f"#vjoint {vjoint}",
                        f"vn {qx:.6f} {qy:.6f} {qz:.6f}",
                        f"vt {u:.6f} {1.0 - v:.6f} 0.0",
                    ))
                    refs.append(f"{vertex_index}/{vertex_index}/{vertex_index}")
                    vertex_index += 1
                    vjoint += 1
                lines.append("f " + " ".join(refs))
        else:
            # Keeper size matches the accepted baseline importer.
            lines.append("usemtl m0ClampSClampT")
            for x, y in ((0.0, 0.0), (2.0, 0.0), (0.0, 2.0)):
                lines.extend((
                    f"v {x:.6f} {y:.6f} 0.000000", f"#joint {joint}", f"#vjoint {vjoint}",
                    "vn 0.000000 0.000000 1.000000", "vt 0.000000 0.000000 0.0",
                ))
                vertex_index += 1
                vjoint += 1
            first = vertex_index - 3
            lines.append(
                f"f {first}/{first}/{first} {first + 1}/{first + 1}/{first + 1} "
                f"{first + 2}/{first + 2}/{first + 2}"
            )
    return lines, by_owner


def append_animation(lines: list[str]) -> None:
    lines.append("#animation anim")
    for frame in range(FRAME_COUNT):
        # Smooth finite out-and-back motion with exact neutral endpoints.
        phase = frame / (FRAME_COUNT - 1)
        envelope = 1.0 - abs(2.0 * phase - 1.0)
        lines.append(f"#keyframe {frame}")
        if frame == 0:
            for part in range(26):
                lines.extend((
                    f"#part {part}",
                    "#parttranslation 0.000000 0.000000 0.000000",
                    "#partrotation 0.000000 0.000000 0.000000",
                    "#partscale 1.000000 1.000000 1.000000",
                ))
        else:
            lines.extend((
                "#part 1",
                f"#parttranslation 0.000000 {8.0 * envelope:.6f} 0.000000",
                f"#partrotation 0.000000 0.000000 {4.0 * envelope:.6f}",
                "#partscale 1.000000 1.000000 1.000000",
                "#part 4",
                f"#parttranslation {70.0 * envelope:.6f} {42.0 * envelope:.6f} 0.000000",
                f"#partrotation 0.000000 0.000000 {-18.0 * envelope:.6f}",
                "#partscale 1.000000 1.000000 1.000000",
            ))


def main() -> None:
    triangles = parse_smd(SOURCE / "gengar.smd")
    if len(triangles) != 680:
        raise RuntimeError(f"expected 680 triangles, got {len(triangles)}")
    lines, by_owner = create_model_lines(triangles)
    if not by_owner[1] or not by_owner[4] or sum(map(len, by_owner.values())) != 680:
        raise RuntimeError("body/arm partition failed")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    model = OUTPUT / "gengar_one_arm_model.obj"
    animation = OUTPUT / "gengar_one_arm_diagnostic.obj"
    model.write_text("\n".join(lines) + "\n", encoding="ascii")
    animation_lines = list(lines)
    append_animation(animation_lines)
    animation.write_text("\n".join(animation_lines) + "\n", encoding="ascii")

    mtl = []
    for index in range(6):
        mtl.extend((
            f"newmtl m{index}ClampSClampT", "Ka 0 0 0", "Kd 1 1 1",
            "illum 0", "Ns 64", "d 1.000000", f"map_Kd Texture_{index}.png", "",
        ))
        (OUTPUT / f"Texture_{index}.png").write_bytes((SOURCE / f"Texture_{index}.png").read_bytes())
    (OUTPUT / "gengar_one_arm.mtl").write_text("\n".join(mtl), encoding="ascii")
    (OUTPUT / "textures.txt").write_text(
        "".join(f"Texture_{index}.png\n" for index in range(6)), encoding="ascii"
    )
    (OUTPUT / "special_textures.txt").write_text("", encoding="ascii")

    for path in (model, animation):
        print(f"{path} {path.stat().st_size} bytes sha256={hashlib.sha256(path.read_bytes()).hexdigest()}")
    print(f"body triangles={len(by_owner[1])}; arm triangles={len(by_owner[4])}; frames={FRAME_COUNT}")
    print("runtime joint order=0..25; animated parts=1,4; neutral final frame=29")


if __name__ == "__main__":
    main()
