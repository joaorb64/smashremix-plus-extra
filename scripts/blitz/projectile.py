"""Native WPAttributes for Blitz's independently authored football geometry.

The serializer owns relocation pointers. Bounds are projectile-local after
centering; the held mesh remains in hand-local coordinates in the source scene.
"""
from __future__ import annotations

import math
import struct

FOOTBALL_HITBOX = dict(size=80, angle=35, knockback_scale=75, damage=9, element=0,
    knockback_weight=0, shield_damage=0, attack_count=1, can_setoff=1, sfx=28,
    priority=1, can_rehit_item=0, can_rehit_fighter=0, can_hop=0, can_reflect=1,
    can_absorb=0, can_shield=1, unused_0x2F_b6=0, unused_0x2F_b7=0, knockback_base=30)
LAYOUT = (
    (("size", 16), ("angle", 10)),
    (("knockback_scale", 10), ("damage", 8), ("element", 4), ("knockback_weight", 10)),
    (("shield_damage", 8), ("attack_count", 2), ("can_setoff", 1), ("sfx", 10),
     ("priority", 3), ("can_rehit_item", 1), ("can_rehit_fighter", 1),
     ("can_hop", 1), ("can_reflect", 1), ("can_absorb", 1), ("can_shield", 1),
     ("unused_0x2F_b6", 1)),
    (("unused_0x2F_b7", 1), ("knockback_base", 10)),
)


def build_attributes(display_offset: int, bounds: dict | None = None) -> tuple[bytes, dict[int, int]]:
    if type(display_offset) is not int or display_offset % 8 or not 0 <= display_offset < 0x3FFFC:
        raise ValueError('Football display must be an aligned model-relative offset')
    center, radius = [0, 0, 0], FOOTBALL_HITBOX['size'] // 2
    if bounds is not None:
        low, high = bounds.get('min'), bounds.get('max')
        if (not isinstance(low, (tuple, list)) or not isinstance(high, (tuple, list))
                or len(low) != 3 or len(high) != 3
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in (*low, *high))
                or any(a > b for a, b in zip(low, high))):
            raise ValueError('Football collision bounds must be finite and ordered')
        center = [round((a + b) / 2) for a, b in zip(low, high)]
        radius = max(25, math.ceil(max(b - a for a, b in zip(low, high)) / 2) + 4)
    if any(not -32768 <= value <= 32767 for value in (*center, center[1] + radius, center[1] - radius, radius)):
        raise ValueError('Football bounds exceed native signed coordinates')
    data = bytearray(64)
    struct.pack_into('>6h', data, 0x10, *center, *center)
    struct.pack_into('>hhhh', data, 0x1C, center[1] + radius, center[1], center[1] - radius, radius)
    # wpManagerMakeWeapon converts native attribute diameter to attack radius.
    hitbox = dict(FOOTBALL_HITBOX, size=radius * 2)
    words = []
    for fields in LAYOUT:
        word, width = 0, 0
        for name, bits in fields:
            value = hitbox[name]
            if not 0 <= value < 1 << bits:
                raise ValueError(f'Football field {name} exceeds native bit width')
            word, width = (word << bits) | value, width + bits
        words.append(word << (32 - width))
    struct.pack_into('>4I', data, 0x24, *words)
    return bytes(data), {0: display_offset}
