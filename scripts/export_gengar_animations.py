#!/usr/bin/env python3
"""Generate Gengar's ordered Model ABI v1 articulation qualification Taunt.

This is deliberately separate from the normal gameplay retargeting path.  The
package default visits only the right-arm contract poses.  Explicit modes can
produce the later right-leg gate or a transparent combined timeline, which
always completes the arm and returns to bind before beginning the leg. Joints
covered by Mewtwo's animation-lock mask receive explicit absolute bind tracks
even when they do not move, so the diagnostic never inherits ambient donor
state after action flag bit 0 releases those joints.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gengar_runtime_layout import (  # noqa: E402
    ANIMATIONS,
    BIND_LOCAL,
    JOINT_COUNT,
    MODEL_ROOT_TRANSFORM,
    QUALIFICATION_POSES,
)
from scripts.gengar_transform_contract import pack_rotation  # noqa: E402


OUTPUT = ANIMATIONS / "ARTICULATION_TEST.bin"
REPORT_ROOT = ROOT / "artifacts/gengar-model-v1/qualification"
DEFAULT_REPORT = REPORT_ROOT / "right_arm-taunt-timeline.json"

# 0x10101144 locks 3/11/19/23/25/29 unless action flag bit 0 is set.  The four
# visible roots and two reserved toe-tip joints stay explicit in this file.
ANIMATION_LOCK_JOINTS = (3, 11, 19, 23, 25, 29)
RIGHT_ARM_JOINTS = (3, 4, 5)
RIGHT_LEG_JOINTS = (25, 26, 27)

TRANSITION_FRAMES = 10
POSE_HOLD_FRAMES = 15
RETURN_FRAMES = 10
BIND_HOLD_FRAMES = 5
STAGE_SEPARATOR_FRAMES = 20


def command(opcode: int, flags: int, toggle: int = 0) -> bytes:
    return struct.pack(">H", (opcode << 11) | (flags << 1) | toggle)


def packed_values(items: tuple[int, ...]) -> bytes:
    if any(not -32768 <= value <= 32767 for value in items):
        raise RuntimeError(f"FigaTree value exceeds signed 16-bit range: {items}")
    return struct.pack(">" + "h" * len(items), *items)


def keyed_track(samples: list[tuple[int, ...]]) -> bytes:
    """Encode one absolute sample per 60 Hz frame, without a runtime loop."""
    if not samples or len({len(sample) for sample in samples}) != 1:
        raise ValueError("a track needs at least one consistently sized sample")
    flags = {3: 0x007, 6: 0x077, 9: 0x3F7}.get(len(samples[0]))
    if flags is None:
        raise ValueError(f"unsupported FigaTree sample width: {len(samples[0])}")
    payload = bytearray(command(10, flags) + packed_values(samples[0]))
    for sample in samples[1:]:
        payload += command(2, flags, 1) + struct.pack(">H", 1)
        payload += packed_values(sample)
    payload += b"\0\0"
    while len(payload) % 4:
        payload.append(0)
    return bytes(payload)


def tracked_joints(stages: tuple[str, ...]) -> tuple[int, ...]:
    targets: tuple[int, ...] = ()
    if "right_arm" in stages:
        targets += RIGHT_ARM_JOINTS
    if "right_leg" in stages:
        targets += RIGHT_LEG_JOINTS
    return tuple(sorted(set(ANIMATION_LOCK_JOINTS + targets)))


def bind_rotations(tracked: tuple[int, ...]) -> dict[int, tuple[float, float, float]]:
    return {joint: tuple(float(value) for value in BIND_LOCAL[joint][3:6])
            for joint in tracked}


def interpolate_pose(
    start: dict[int, tuple[float, float, float]],
    end: dict[int, tuple[float, float, float]],
    amount: float,
) -> dict[int, tuple[float, float, float]]:
    return {
        joint: tuple(start[joint][axis] + (end[joint][axis] - start[joint][axis]) * amount
                     for axis in range(3))
        for joint in start
    }


def contract_pose(
    rotations_degrees: dict[str, list[float]],
    tracked: tuple[int, ...],
    stage_targets: tuple[int, ...],
) -> dict[int, tuple[float, float, float]]:
    """Convert bind-relative contract degrees to absolute runtime Euler values."""
    pose = bind_rotations(tracked)
    unexpected = sorted(int(joint) for joint in rotations_degrees
                        if int(joint) not in stage_targets)
    if unexpected:
        raise RuntimeError(f"qualification pose targets non-right-side joints: {unexpected}")
    for text_joint, delta_degrees in rotations_degrees.items():
        joint = int(text_joint)
        if len(delta_degrees) != 3:
            raise RuntimeError(f"joint {joint} qualification rotation is not XYZ")
        pose[joint] = tuple(
            pose[joint][axis] + math.radians(float(delta_degrees[axis]))
            for axis in range(3)
        )
    return pose


def append_hold(
    frames: list[dict[int, tuple[float, float, float]]],
    pose: dict[int, tuple[float, float, float]],
    count: int,
) -> None:
    frames.extend({joint: values for joint, values in pose.items()} for _ in range(count))


def append_transition(
    frames: list[dict[int, tuple[float, float, float]]],
    start: dict[int, tuple[float, float, float]],
    end: dict[int, tuple[float, float, float]],
    count: int,
) -> None:
    frames.extend(interpolate_pose(start, end, step / count)
                  for step in range(1, count + 1))


def build_timeline(stages: tuple[str, ...]) -> tuple[
    list[dict[int, tuple[float, float, float]]],
    list[dict[str, object]],
    tuple[int, ...],
]:
    tracked = tracked_joints(stages)
    bind = bind_rotations(tracked)
    frames = [{joint: values for joint, values in bind.items()}]
    events: list[dict[str, object]] = []

    for stage_index, stage in enumerate(stages):
        poses = QUALIFICATION_POSES[stage]
        targets = RIGHT_ARM_JOINTS if stage == "right_arm" else RIGHT_LEG_JOINTS
        stage_start = len(frames) - 1
        append_hold(frames, bind, BIND_HOLD_FRAMES)
        for pose_spec in poses:
            pose = contract_pose(pose_spec["rotations_degrees"], tracked, targets)
            transition_start = len(frames) - 1
            append_transition(frames, bind, pose, TRANSITION_FRAMES)
            peak_start = len(frames) - 1
            append_hold(frames, pose, POSE_HOLD_FRAMES)
            peak_end = len(frames) - 1
            append_transition(frames, pose, bind, RETURN_FRAMES)
            bind_return = len(frames) - 1
            append_hold(frames, bind, BIND_HOLD_FRAMES)
            events.append({
                "stage": stage,
                "pose": pose_spec["name"],
                "transition_start_frame": transition_start,
                "peak_start_frame": peak_start,
                "peak_end_frame": peak_end,
                "bind_return_frame": bind_return,
                "rotations_degrees": pose_spec["rotations_degrees"],
            })
        events.append({
            "stage": stage,
            "stage_start_frame": stage_start,
            "stage_end_frame": len(frames) - 1,
        })
        if stage_index + 1 < len(stages):
            append_hold(frames, bind, STAGE_SEPARATOR_FRAMES)

    return frames, events, tracked


def validate_output(
    data: bytes,
    frame_count: int,
    stages: tuple[str, ...],
    events: list[dict[str, object]],
    tracked: tuple[int, ...],
) -> None:
    populated = [joint for joint in range(JOINT_COUNT)
                 if struct.unpack_from(">I", data, joint * 4)[0]]
    expected = [0, *tracked]
    if populated != expected:
        raise RuntimeError(f"diagnostic populated joints {populated}, expected {expected}")
    offsets = []
    for index, joint in enumerate(populated):
        word = struct.unpack_from(">I", data, joint * 4)[0]
        successor = word >> 16
        expected_successor = populated[index + 1] if index + 1 < len(populated) else 0xFFFF
        if successor != expected_successor:
            raise RuntimeError(
                f"joint {joint} links to {successor}, expected {expected_successor}")
        offset = (word & 0xFFFF) * 4
        if not JOINT_COUNT * 4 <= offset < len(data) or offset % 4:
            raise RuntimeError(f"joint {joint} has invalid track offset 0x{offset:X}")
        offsets.append(offset)
    if offsets != sorted(set(offsets)):
        raise RuntimeError("diagnostic track offsets are not strictly increasing")
    if stages == ("right_arm", "right_leg"):
        arm_end = max(event.get("stage_end_frame", -1) for event in events
                      if event.get("stage") == "right_arm")
        leg_start = min(event.get("stage_start_frame", frame_count) for event in events
                        if event.get("stage") == "right_leg")
        if arm_end >= leg_start:
            raise RuntimeError("right-leg qualification begins before the right arm has reset")


def validate_samples(
    samples: dict[int, list[tuple[int, ...]]],
    frames: list[dict[int, tuple[float, float, float]]],
    events: list[dict[str, object]],
    tracked: tuple[int, ...],
    neutral_only: tuple[int, ...],
) -> None:
    frame_count = len(frames)
    if set(samples) != {0, *tracked}:
        raise RuntimeError(f"unexpected diagnostic sample tracks: {sorted(samples)}")
    if any(len(track) != frame_count for track in samples.values()):
        raise RuntimeError("diagnostic tracks do not share one frame count")
    bind = {joint: tuple(pack_rotation(value) for value in BIND_LOCAL[joint][3:6])
            for joint in tracked}
    for joint in tracked:
        if samples[joint][0] != bind[joint] or samples[joint][-1] != bind[joint]:
            raise RuntimeError(f"joint {joint} does not begin and end at bind")
    for joint in neutral_only:
        if set(samples[joint]) != {bind[joint]}:
            raise RuntimeError(f"neutral compatibility joint {joint} moved")
    for event in events:
        if "pose" not in event:
            continue
        peak = int(event["peak_start_frame"])
        deltas = {int(joint): values
                  for joint, values in event["rotations_degrees"].items()}
        for joint in tracked:
            expected = tuple(pack_rotation(
                float(BIND_LOCAL[joint][3 + axis])
                + math.radians(float(deltas.get(joint, (0.0, 0.0, 0.0))[axis])))
                for axis in range(3))
            if samples[joint][peak] != expected:
                raise RuntimeError(
                    f"{event['stage']}/{event['pose']} joint {joint} misses its contract extreme")


def generate_qualification_animation(
    output: Path = OUTPUT,
    report_path: Path | None = DEFAULT_REPORT,
    stages: tuple[str, ...] = ("right_arm",),
) -> dict[str, object]:
    if not stages or any(stage not in ("right_arm", "right_leg") for stage in stages):
        raise ValueError(f"unsupported qualification stages: {stages}")
    if len(stages) == 2 and stages != ("right_arm", "right_leg"):
        raise ValueError("combined qualification must run right_arm before right_leg")

    frames, events, tracked = build_timeline(stages)
    samples = {
        0: [tuple(int(value) for value in MODEL_ROOT_TRANSFORM)] * len(frames),
    }
    for joint in tracked:
        samples[joint] = [tuple(pack_rotation(value) for value in frame[joint])
                          for frame in frames]

    targets = set(RIGHT_ARM_JOINTS if "right_arm" in stages else ()) | set(
        RIGHT_LEG_JOINTS if "right_leg" in stages else ())
    neutral_only = tuple(sorted(set(tracked) - targets))
    validate_samples(samples, frames, events, tracked, neutral_only)

    tracks = {joint: keyed_track(values) for joint, values in samples.items()}
    output_data = bytearray(JOINT_COUNT * 4)
    populated = sorted(tracks)
    for index, joint in enumerate(populated):
        successor = populated[index + 1] if index + 1 < len(populated) else 0xFFFF
        if len(output_data) // 4 > 0xFFFF:
            raise RuntimeError("qualification FigaTree pointer exceeds 16-bit word offset")
        struct.pack_into(">I", output_data, joint * 4,
                         (successor << 16) | (len(output_data) // 4))
        output_data += tracks[joint]

    data = bytes(output_data)
    validate_output(data, len(frames), stages, events, tracked)
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    result: dict[str, object] = {
        "animation": str(output),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "frames": len(frames),
        "fps": 60,
        "duration_seconds": len(frames) / 60,
        "stages": list(stages),
        "action_flag_required": "0x00000001",
        "animation_lock_mask": "0x10101144",
        "tracked_joints": [0, *tracked],
        "animation_lock_joints": list(ANIMATION_LOCK_JOINTS),
        "neutral_only_joints": list(neutral_only),
        "evidence_scope": "authored offline FigaTree timeline; not runtime capture",
        "runtime_qualified": False,
        "covered_runtime_gates": [],
        "contract_ranges_qualified": False,
        "arm_runtime_gate_required_before_leg_promotion": True,
        "events": events,
    }
    if report_path is not None:
        report_path = report_path.resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--stage", choices=("all", "right_arm", "right_leg"),
                        default="right_arm")
    parser.add_argument("--promote-after-arm-runtime-pass", action="store_true",
                        help="allow a leg/all stage to replace the package Taunt asset")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    stages = (("right_arm", "right_leg") if args.stage == "all" else (args.stage,))
    if (args.stage != "right_arm" and args.output.resolve() == OUTPUT.resolve()
            and not args.promote_after_arm_runtime_pass):
        raise RuntimeError(
            "refusing to replace the package arm gate before explicit arm runtime acceptance; "
            "write an ignored preview with --output, or pass "
            "--promote-after-arm-runtime-pass after that gate succeeds")
    report = args.report or REPORT_ROOT / f"{args.stage}-taunt-timeline.json"
    result = generate_qualification_animation(args.output, report, stages)
    print(f"wrote {result['animation']} ({result['bytes']} bytes; "
          f"{result['frames']} frames; sha256={result['sha256']})")
    print("stages=" + " -> ".join(result["stages"]))
    print("tracks=" + ",".join(str(joint) for joint in result["tracked_joints"]))


if __name__ == "__main__":
    main()
