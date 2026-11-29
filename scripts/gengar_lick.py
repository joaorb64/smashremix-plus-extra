"""Gengar's package-owned down-special attack and tongue animation contract.

The base model stays byte-identical. This move adds a bounded, positive local-Z
stretch on the existing tongue; every authored action explicitly resets that
scale, so an interrupted lick cannot stretch a later forward-air.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import struct

PACKAGE = Path(__file__).resolve().parents[1] / "extra_characters/Gengar"
DURATION = 40
VISIBLE_BEGIN, VISIBLE_END = 6, 26
ACTIVE_BEGIN, ACTIVE_END = 12, 20
TONGUE_SCALE_MIN, TONGUE_SCALE_MAX = .125, 1.6
DAMAGE, ANGLE, BASE_KB, KB_SCALING = 12, 90, 40, 80
# User clarification: launch the opponent upward; Gengar keeps his own momentum.
# One collision group, four overlapping spheres along the existing mesh.
# Coordinates are in tongue-joint local units; its animation transforms both
# the visible tongue and each hitbox position. Radius remains in game units.
HITBOXES = ((0, -10, 35, 80), (0, -24, 125, 85),
            (0, -4, 220, 90), (0, 10, 310, 95))


def tongue_visible(stem, frame):
    return stem == "ATTACK_AIR_F" or (stem in ("DSPG", "DSPA") and VISIBLE_BEGIN <= frame < VISIBLE_END)


def hitbox(index, x, y, z, radius):
    """Encode the native 20-byte attack event (engine joint19 = model15)."""
    bone = 19
    words = (0x0C00 + (index << 7) + (bone >> 3),
             ((bone << 13) | (DAMAGE << 5)) & 0xFFFF,
             radius << 1, x & 0xFFFF, y & 0xFFFF, z & 0xFFFF,
             (ANGLE << 6) | (KB_SCALING >> 4),
             ((KB_SCALING << 12) | 3) & 0xFFFF,  # ground + air, no fixed KB
             (1 << 5) | (1 << 1),               # medium generic slap sound
             BASE_KB << 7)
    return struct.pack(">10H", *words)


def moveset():
    # Normal damage only: no Disable model swaps, stun effect, voices or GFX.
    return (struct.pack(">I", 0x08000000 | ACTIVE_BEGIN)
            + b"".join(hitbox(i, *sphere) for i, sphere in enumerate(HITBOXES))
            + struct.pack(">3I", 0x08000000 | ACTIVE_END, 0x18000000, 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PACKAGE / "moveset/LICK.bin")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = moveset()
    args.output.write_bytes(data)
    print(f"Lick: {len(data)} bytes, {DAMAGE}% damage, active {ACTIVE_BEGIN}..{ACTIVE_END - 1}, SHA256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
