"""Build Boris's self-contained projectile families from declared native data.

The resource contains independent WPAttributes and shared immutable F3DEX geometry.
There are no copied projectile binaries, texture allocations or dependencies.
Internal relocation head is byte 0; external resource head is 0x3FFFC.
WPAttributes packing follows scripts/projectile_bin_generator.py and the
native ssb-decomp-re/src/wp/wptypes.h definition. Graphics setup follows the
same shaded display-list commands as humanoid/model.py.
"""
from __future__ import annotations

import struct

from scripts.humanoid.profile import chain, target


HITBOX = dict(size=50, angle=361, knockback_scale=15, damage=3, element=0,
              knockback_weight=0, shield_damage=0, attack_count=1,
              can_setoff=1, sfx=28, priority=1, can_rehit_item=0,
              can_rehit_fighter=0, can_hop=0, can_reflect=1, can_absorb=0,
              can_shield=1, unused_0x2F_b6=0, unused_0x2F_b7=0,
              knockback_base=10)


def attribute_offsets(weapons):
    return {weapon["key"]: index * 64 for index, weapon in enumerate(weapons)}


def projectile_geometry(config):
    """Opaque native colored geometry, independent of collision radius."""
    shape = config["appearance"]
    x, y = shape["length"] // 2, shape["width"] // 2
    core, edge = shape["core_color"], shape["edge_color"]
    vertices = [(-x, -y, 0, edge), (x, -y, 0, core),
                (x, y, 0, core), (-x, y, 0, edge)]
    triangles = [(0, 1, 2), (0, 2, 3)]
    if config["kind"] == "laser":
        # Blue outer strips and a thin white core, crossed for depth/facing.
        vertices = [(-x, -y, 0, edge), (x, -y, 0, edge),
                    (x, y, 0, edge), (-x, y, 0, edge),
                    (-x, -max(1, y // 3), 1, core), (x, -max(1, y // 3), 1, core),
                    (x, max(1, y // 3), 1, core), (-x, max(1, y // 3), 1, core),
                    (-x, 0, -y, edge), (x, 0, -y, edge),
                    (x, 0, y, core), (-x, 0, y, core)]
        triangles += [(4, 5, 6), (4, 6, 7), (8, 9, 10), (8, 10, 11)]
    elif config["kind"] == "rocket":
        # Gray body, tapered nose and tail fins. Blast is a native effect.
        vertices = [(sx, sy, sz, core if sx > 0 else edge)
                    for sx in (-x, x // 2) for sy, sz in ((-y, -y), (y, -y), (y, y), (-y, y))]
        vertices.append((x, 0, 0, core))
        triangles = [(0, 2, 1), (0, 3, 2)]
        for i in range(4):
            j = (i + 1) % 4
            triangles.extend(((i, j, j + 4), (i, j + 4, i + 4), (i + 4, j + 4, 8)))
        for sy, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            first = len(vertices)
            vertices.extend(((-x, sy * y, sz * y, edge),
                             (-x, sy * y * 2, sz * y * 2, edge),
                             (0, sy * y, sz * y, core)))
            triangles.append((first, first + 1, first + 2))
    elif config["kind"] == "knife":
        # Broad blade in the gameplay XY plane: handle up, tip down at launch.
        # Z bevels catch a readable silver edge without rotating edge-on. Native
        # drawing disables culling; clockwise Z rotation supplies the tumble.
        length, width = shape["length"], shape["width"]
        half_length, half_width = length // 2, width // 2
        guard_y = max(4, length // 9)
        blade_half = max(2, width // 3)
        handle_half = max(2, width // 5)
        bevel = max(1, width // 12)
        vertices = [(0, -half_length, 0, core),
                    (-blade_half, guard_y - 2, 0, edge),
                    (blade_half, guard_y - 2, 0, core),
                    (0, guard_y, bevel, core), (0, -length // 3, bevel, core),
                    (0, guard_y, -bevel, edge), (0, -length // 3, -bevel, edge)]
        triangles = [(1, 4, 3), (1, 0, 4), (3, 4, 2), (2, 4, 0),
                     (1, 5, 6), (1, 6, 0), (5, 2, 6), (2, 0, 6)]
        gold, dark = (175, 137, 35, 255), (40, 29, 17, 255)
        def panel(left, right, bottom, top, depth, color):
            start = len(vertices)
            vertices.extend(((left, bottom, depth, color), (right, bottom, depth, color),
                             (right, top, depth, color), (left, top, depth, color)))
            triangles.extend(((start, start + 1, start + 2), (start, start + 2, start + 3)))
        panel(-half_width, half_width, guard_y, guard_y + 3, 0, gold)
        panel(-handle_half, handle_half, guard_y + 3, half_length, 0, dark)
        panel(-handle_half, handle_half, half_length - 3, half_length, 1, gold)
        for fraction in (.45, .65):
            band_y = guard_y + round((half_length - guard_y) * fraction)
            panel(-handle_half, handle_half, band_y, band_y + 2, 1, gold)
    packed = [struct.pack(">hhhHhhBBBB", vx, vy, vz, 0, 0, 0, *color)
              for vx, vy, vz, color in vertices]
    if not triangles or len(packed) > 30:
        raise ValueError("Projectile geometry must fit a native vertex batch")
    return packed, triangles


def build_projectile(weapons=None) -> bytes:
    """Return independent attributes and deduplicated family geometry."""
    if weapons is None:
        from scripts.boris.weapons import load_weapons
        weapons = load_weapons()
    from scripts.boris.weapons import validate_registry, projectile_config
    validate_registry({"weapons": weapons})
    data = bytearray(64 * len(weapons))
    # IDO allocates these MSB-first bitfields in four separate 32-bit words;
    # the angle field leaves six padding bits in word zero. Keep this builder
    # stdlib-only so the same source runs inside Blender's Python runtime.
    layout = (
        (("size", 16), ("angle", 10)),
        (("knockback_scale", 10), ("damage", 8), ("element", 4), ("knockback_weight", 10)),
        (("shield_damage", 8), ("attack_count", 2), ("can_setoff", 1), ("sfx", 10),
         ("priority", 3), ("can_rehit_item", 1), ("can_rehit_fighter", 1),
         ("can_hop", 1), ("can_reflect", 1), ("can_absorb", 1), ("can_shield", 1),
         ("unused_0x2F_b6", 1)),
        (("unused_0x2F_b7", 1), ("knockback_base", 10)),
    )
    offsets = attribute_offsets(weapons)
    for weapon in weapons:
        offset = offsets[weapon["key"]]
        struct.pack_into(">hhhh", data, offset + 0x1C, 12, 0, -12, 30)
        config = projectile_config(weapon)
        hitbox = dict(HITBOX, damage=weapon["damage"], size=config["radius"],
                      angle=config["angle"], knockback_scale=config["knockback_scale"],
                      knockback_base=config["knockback_base"], can_absorb=int(config["kind"] == "laser"))
        words = []
        for fields in layout:
            word, width = 0, 0
            for name, bits in fields:
                value = hitbox[name]
                if not 0 <= value < (1 << bits):
                    raise ValueError(f"Invalid projectile {name}: {value}")
                word = (word << bits) | value
                width += bits
            words.append(word << (32 - width))
        data[offset + 0x24:offset + 0x34] = struct.pack(">4I", *words)

    geometry, pointers = {}, {}
    for weapon in weapons:
        packed, triangles = projectile_geometry(projectile_config(weapon))
        signature = (tuple(packed), tuple(triangles))
        if signature not in geometry:
            vertices = len(data)
            data.extend(b"".join(packed))
            display = len(data)
            commands = [(0xE7000000, 0), (0xD7000000, 0),
                        (0xD9FDF9FF, 0x00000005), (0xFCFFFFFF, 0xFFFE793C),
                        (0x01000000 | (len(packed) << 12) | (len(packed) << 1), 0)]
            for index in range(0, len(triangles), 2):
                def indices(triangle):
                    a, b, c = triangle
                    return (a * 2 << 16) | (b * 2 << 8) | c * 2
                if index + 1 < len(triangles):
                    commands.append((0x06000000 | indices(triangles[index]), indices(triangles[index + 1])))
                else:
                    commands.append((0x05000000 | indices(triangles[index]), 0))
            commands += [(0xE7000000, 0), (0xD9FFFFFF, 0x00020000), (0xDF000000, 0)]
            for first, second in commands:
                data.extend(struct.pack(">II", first, second))
            pointers[display + 4 * 8 + 4] = vertices
            geometry[signature] = display
        pointers[offsets[weapon["key"]]] = geometry[signature]
    relocation_fields = sorted(pointers)
    for index, field in enumerate(relocation_fields):
        following = relocation_fields[index + 1] // 4 if index + 1 < len(relocation_fields) else 0xFFFF
        struct.pack_into(">HH", data, field, following, pointers[field] // 4)
    assert chain(data, 0) == relocation_fields
    assert all(target(data, field) == destination for field, destination in pointers.items())
    return bytes(data)
