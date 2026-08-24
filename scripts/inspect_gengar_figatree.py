#!/usr/bin/env python3
"""Print decoded FigaTree commands for Gengar animation research."""

import argparse
import struct
from pathlib import Path


def bounds(data: bytes, joint: int):
    offsets = [((int.from_bytes(data[i * 4:i * 4 + 4], "big") & 0xFFFF) * 4)
               if int.from_bytes(data[i * 4:i * 4 + 4], "big") else None for i in range(32)]
    start = offsets[joint]
    if start is None:
        return None
    return start, min((x for x in offsets if x is not None and x > start), default=len(data))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("joints", nargs="+", type=int)
    args = parser.parse_args()
    data = args.file.read_bytes()
    for joint in args.joints:
        limit = bounds(data, joint)
        print(f"joint {joint}: {limit}")
        if not limit:
            continue
        position, end = limit
        command_index = 0
        while position < end and command_index < 12:
            command = struct.unpack_from(">H", data, position)[0]
            opcode, flags, toggle = command >> 11, (command >> 1) & 0x3FF, command & 1
            position += 2
            if opcode == 0:
                print("  END")
                break
            duration = None
            if opcode in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14) and toggle:
                duration = struct.unpack_from(">h", data, position)[0]
                position += 2
            active = [i for i in reversed(range(10)) if flags & (1 << i)]
            values = []
            if opcode in (2, 3, 6, 7, 8, 9, 10):
                values = list(struct.unpack_from(">" + "h" * len(active), data, position))
                position += len(active) * 2
            elif opcode in (4, 5):
                values = list(struct.unpack_from(">" + "h" * (len(active) * 2), data, position))
                position += len(active) * 4
            elif opcode in (12, 13):
                values = [struct.unpack_from(">h", data, position)[0]]
                position += 2
            print(f"  op={opcode:2} flags=0x{flags:03X} duration={duration} active={active} values={values}")
            command_index += 1


if __name__ == "__main__":
    main()
