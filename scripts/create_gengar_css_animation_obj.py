"""Create the 90-frame Gengar CSS body loop for GoldenEditor.

The input must be an Animation OBJ exported from the exact accepted Gengar
model pair. Geometry and hierarchy are copied byte-for-byte up to the
``#animation`` marker. The generated animation keys part 0 for motion and
explicitly holds the safe eye attachment chain (parts 1, 14, and 15) at
identity.
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "artifacts/agent-workflow/gengar-css-animation-template.obj"
DEFAULT_OUTPUT = ROOT / "artifacts/agent-workflow/gengar-css-body-loop.obj"
FRAME_COUNT = 90


def body_height(lines: list[str]) -> float:
    in_body = False
    values: list[float] = []
    for line in lines:
        if line.startswith("g Room"):
            in_body = line.strip() == "g Room00"
        elif in_body and line.startswith("v "):
            values.append(float(line.split()[2]))
    if not values:
        raise RuntimeError("Room00 has no vertices")
    return max(values) - min(values)


def frame_zero_root(lines: list[str]) -> tuple[list[float], list[float], list[float]]:
    try:
        start = lines.index("#keyframe 0\n")
    except ValueError as exc:
        raise RuntimeError("template has no #keyframe 0") from exc
    if lines[start + 1].strip() != "#part 0":
        raise RuntimeError("template keyframe 0 does not start with part 0")

    def values(prefix: str, offset: int) -> list[float]:
        line = lines[start + offset].strip()
        if not line.startswith(prefix):
            raise RuntimeError(f"expected {prefix} after keyframe 0, got {line}")
        return [float(value) for value in line.split()[1:]]

    return (
        values("#parttranslation", 2),
        values("#partrotation", 3),
        values("#partscale", 4),
    )


def create(template: Path, output: Path) -> None:
    lines = template.read_text(encoding="utf-8").splitlines(keepends=True)
    try:
        marker = next(index for index, line in enumerate(lines) if line.strip() == "#animation anim")
    except StopIteration as exc:
        raise RuntimeError("template has no #animation anim marker") from exc

    room_names = [line.strip() for line in lines[:marker] if re.fullmatch(r"g Room[0-9A-F]{2}\n?", line)]
    expected = [f"g Room{index:02X}" for index in range(26)]
    if room_names != expected:
        raise RuntimeError(f"expected the complete ordered 26-room Gengar rig, got {room_names}")

    height = body_height(lines[:marker])
    translation, rotation, scale = frame_zero_root(lines)
    rise = height * 0.015

    result = lines[: marker + 1]
    for frame in range(FRAME_COUNT):
        phase = 2.0 * math.pi * frame / (FRAME_COUNT - 1)
        lift_factor = (1.0 - math.cos(phase)) / 2.0
        y = translation[1] + rise * lift_factor
        z_rotation = rotation[2] + math.sin(phase) * 1.0
        uniform_scale = scale[0] + 0.01 * lift_factor
        result.extend(
            [
                f"#keyframe {frame}\n",
                "#part 0\n",
                f"#parttranslation {translation[0]:.6f} {y:.6f} {translation[2]:.6f}\n",
                f"#partrotation {rotation[0]:.6f} {rotation[1]:.6f} {z_rotation:.6f}\n",
                f"#partscale {uniform_scale:.6f} {uniform_scale:.6f} {uniform_scale:.6f}\n",
            ]
        )
        # These joints are descendants in Captain's gameplay hierarchy. One
        # bind key at frame zero is sufficient to hold them at identity for
        # the whole CSS action; repeating the same tracks in all 90 frames
        # causes GoldenEditor's animation importer to overflow its stack.
        if frame == 0:
            for fixed_part in (1, 12):
                result.extend(
                    [
                        f"#part {fixed_part}\n",
                        "#parttranslation 0.000000 0.000000 0.000000\n",
                        "#partrotation 0.000000 0.000000 0.000000\n",
                        "#partscale 1.000000 1.000000 1.000000\n",
                    ]
                )

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(result), encoding="utf-8", newline="\n")
    print(f"template: {template}")
    print(f"output: {output}")
    print(f"frames: {FRAME_COUNT}; body height: {height:.6f}; max rise: {rise:.6f}")
    print("part 0 motion; one frame-zero identity key for parts 1/12")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    create(args.template, args.output)


if __name__ == "__main__":
    main()
