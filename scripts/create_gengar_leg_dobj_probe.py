#!/usr/bin/env python3
"""Create the user-operated taunt probe for Gengar's leg DObj controls.

The torso and hip tracks are constant. Four non-overlapping pulses animate the
left knee, left ankle, right knee, and right ankle, making runtime ownership
and inheritance observable without changing gameplay code.
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_runtime_layout import ANIMATIONS, JOINT_COUNT, MODEL_ROOT_TRANSFORM
from scripts.gengar_transform_contract import BODY_BASELINE_PACKED_TRANSLATION, pack_rotation

OUTPUT = ANIMATIONS / "ARTICULATION_TEST.bin"
REPORT = Path("artifacts/agent-workflow/gengar-leg-dobj-probe.json")
FRAME_COUNT = 241
PULSES = ((20, 0, 30, 75), (21, 2, 85, 130),
          (26, 0, 140, 185), (27, 2, 195, 240))
BIND_ROTATION = {20: (0, 0, 0), 21: (0, 0, pack_rotation(0.08726646)),
                 26: (0, 0, 0), 27: (0, 0, pack_rotation(0.08726646))}


def command(opcode, flags, toggle=0):
    return struct.pack(">H", opcode << 11 | flags << 1 | toggle)


def pack(values): return struct.pack(">" + "h" * len(values), *values)


def pulse(frame, start, end):
    middle = (start + end) / 2
    if not start <= frame <= end: return 0.0
    return (frame-start)/(middle-start) if frame <= middle else (end-frame)/(end-middle)


def track(samples):
    flags = {3: 0x007, 6: 0x077, 9: 0x3F7}[len(samples[0])]
    data = bytearray(command(10, flags) + pack(samples[0]))
    for sample in samples[1:]:
        data += command(2, flags, 1) + struct.pack(">H", 1) + pack(sample)
    data += b"\0\0"
    while len(data) % 4: data.append(0)
    return data


def main():
    tracks = {
        0: track([MODEL_ROOT_TRANSFORM] * FRAME_COUNT),
        1: track([(0, 0, 0, *BODY_BASELINE_PACKED_TRANSLATION)] * FRAME_COUNT),
    }
    for joint in (20, 21, 26, 27):
        samples = []
        for frame in range(FRAME_COUNT):
            values = list(BIND_ROTATION[joint])
            for candidate, axis, start, end in PULSES:
                if candidate == joint:
                    values[axis] += pack_rotation(0.65 * pulse(frame, start, end))
            samples.append(tuple(values))
        tracks[joint] = track(samples)
    output = bytearray(JOINT_COUNT * 4)
    for index, joint in enumerate(sorted(tracks)):
        successor = sorted(tracks)[index+1] if index+1 < len(tracks) else 0xFFFF
        struct.pack_into(">I", output, joint*4, successor << 16 | len(output)//4)
        output += tracks[joint]
    OUTPUT.write_bytes(output)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({
        "animation": str(OUTPUT), "frames": FRAME_COUNT,
        "invariant": "joints 1, 19, and 25 remain constant",
        "phases": [
            {"joint": j, "axis": a, "start": s, "peak": (s+e)//2, "end": e}
            for j, a, s, e in PULSES],
    }, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT} ({len(output)} bytes) and {REPORT}")


if __name__ == "__main__": main()
