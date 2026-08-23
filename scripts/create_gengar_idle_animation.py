#!/usr/bin/env python3
"""Create Gengar's aligned idle animation from the native Mewtwo idle."""

from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from SSB import N64, SSBtbl  # noqa: E402


ROM = ROOT / "smashremix/roms/original.z64"
OUTPUT = ROOT / "extra_characters/Gengar/animations/IDLE.bin"
SOURCE_FILE_ID = 0xB7E
SOURCE_SHA256 = "9c6f8ad3212bc6f12750cae3bcd54e1d4fd468c76a1bc330314e3d2fb3397781"


def main() -> None:
    data = bytearray(SSBtbl.fromROM(N64(ROM.read_bytes()))[SOURCE_FILE_ID].extract("data"))
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        raise RuntimeError(f"unexpected Mewtwo idle SHA-256: {digest}")

    # Joint 1 owns Gengar's complete rigid body. Mewtwo's idle animates that
    # joint at roughly +50 degrees around Y, which presents Gengar toward the
    # camera in one direction and away from it in the other. Preserve every
    # other component of the native animation and zero only this joint's RotY.
    track_start = (struct.unpack_from(">I", data, 4)[0] & 0xFFFF) * 4
    track_end = (struct.unpack_from(">I", data, 8)[0] & 0xFFFF) * 4
    position = track_start
    patched = 0
    while position < track_end:
        command = struct.unpack_from(">H", data, position)[0]
        opcode = command >> 11
        flags = (command >> 1) & 0x3FF
        toggle = command & 1
        position += 2
        if opcode == 0:
            break
        if opcode in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14) and toggle:
            position += 2

        active = [index for index in range(10) if flags & (1 << index)]
        if opcode in (2, 3, 6, 7, 8, 9, 10):
            if 1 in active:
                value_offset = position + active.index(1) * 2
                struct.pack_into(">h", data, value_offset, 0)
                patched += 1
            position += len(active) * 2
        elif opcode in (4, 5):
            if 1 in active:
                value_offset = position + active.index(1) * 4
                struct.pack_into(">hh", data, value_offset, 0, 0)
                patched += 1
            position += len(active) * 4
        elif opcode in (12, 13):
            position += 2

    if patched != 31:
        raise RuntimeError(f"expected 31 joint-1 RotY events, patched {patched}")

    OUTPUT.write_bytes(data)
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(data)} bytes, {patched} RotY events)")
    print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
