"""Correct Stadium 2 Gengar's scale, grounding, and facing on CSS."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHARACTER = ROOT / "extra_characters/Gengar/character.bin"
EXPECTED_SHA256 = "2eaa2bacdda07e3d81fedda840821aee14d0a10933b7a36d2620c523591b2a34"
SCALE = 1.65
GROUND_OFFSET = -400


def rounded(value: float) -> int:
    return int(value + 0.5) if value >= 0 else int(value - 0.5)


def main() -> None:
    data = bytearray(CHARACTER.read_bytes())
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise RuntimeError(f"unexpected Gengar character.bin SHA-256: {digest}")

    patched = 0
    # GoldenEditor emitted the contiguous Stadium stream as 16-byte N64 Vtx
    # records at offset 8 mod 16.
    for offset in range(0x68, 0x4F39, 16):
        x, y, z, flag = struct.unpack_from(">hhhH", data, offset)
        if flag != 0:
            raise RuntimeError(f"invalid Stadium Vtx flag at 0x{offset:X}: {flag}")

        # GoldenEditor space is Y-up. The entire contiguous Stadium Vtx stream
        # must receive the same transform; leaving even the extra seam vertices
        # unrotated stretches the textured eyes/mouth toward the model's back.
        struct.pack_into(
            ">hhh",
            data,
            offset,
            rounded(-x * SCALE),
            rounded(y * SCALE) + GROUND_OFFSET,
            rounded(-z * SCALE),
        )
        patched += 1

    if patched != 1262:
        raise RuntimeError(f"expected 1262 Stadium vertices, found {patched}")
    CHARACTER.write_bytes(data)
    print(f"adjusted {patched} Gengar CSS vertices")
    print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
