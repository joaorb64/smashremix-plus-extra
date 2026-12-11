"""Serialize rigid Blender triangles into a matched native model/main pair.

Retain donor gameplay/material data and replace declared visual references.
No native display bytes are overwritten and no byte-offset search is used.
Relocation words are rebuilt from their validated structural pointer fields.
"""
from __future__ import annotations

from collections import defaultdict
import math
import struct

from .profile import chain, target, sha256, SENTINEL
from .textures import pack_uv, texture_commands, validate_texture


def command(a, b=0):
    return struct.pack(">II", a, b)


def packed_vertex_batches(triangles):
    """Yield first-use cache vertices and ordered triangle indices, at most 30.

    Call separately for each material/surface. The complete native vertex is
    the key: identical positions at UV/color seams must remain distinct.
    """
    vertices, indices = {}, []
    for triangle in triangles:
        if len(triangle) != 3 or any(len(vertex) != 16 for vertex in triangle):
            raise ValueError("Cache packing requires three complete 16-byte vertices")
        additional = set(triangle) - vertices.keys()
        if len(vertices) + len(additional) > 30:
            yield tuple(vertices), tuple(indices)
            vertices, indices = {}, []
        for vertex in triangle:
            if vertex not in vertices:
                vertices[vertex] = len(vertices)
        indices.append(tuple(vertices[vertex] for vertex in triangle))
    if indices:
        yield tuple(vertices), tuple(indices)


def build_model(profile, native_main, native_model, triangles):
    """Triangles: {joint, vertices:[local_xyz*3], color:[rgba bytes]}.

    Textured triangles also contain ``texture`` (RGBA16 surface contract) and
    three normalized, per-corner ``uv`` pairs. Vertices share a cache entry only
    when their complete packed representation is identical within one surface.

    Local coordinates are in runtime units. The caller obtains them from the
    editable mesh and the profile bind matrices, never a procedural duplicate.
    """
    for name, data in (("main", native_main), ("character", native_model)):
        if sha256(data) != profile["donor"][name]["sha256"]:
            raise ValueError(f"{name} donor differs from the skeleton profile")
    by_joint = defaultdict(list)
    gun_triangles = defaultdict(list)
    flash_triangles = defaultdict(list)
    hand_triangles = defaultdict(list)
    prop_triangles = defaultdict(list)
    hand_scales, class_scales = {}, {}
    textures = {}
    body_textures = set()
    for triangle in triangles:
        owner = triangle["joint"]
        if not isinstance(owner, int) or not 0 <= owner < len(profile["joints"]):
            raise ValueError("Triangle has an invalid owner")
        role = triangle.get("role")
        if role not in (None, "weapon", "weapon_flash", "hand_variant", "special_prop"):
            raise ValueError("Triangle has an unsupported attachment role")
        if role in ("weapon", "weapon_flash", "special_prop") and profile["joints"][owner]["name"] != "hand.R":
            raise ValueError("Weapon, muzzle flash and special-prop geometry must be rigidly owned by hand.R")
        weapon_id = triangle.get("weapon_id")
        if role in ("weapon", "weapon_flash") and (not isinstance(weapon_id, str) or not weapon_id):
            raise ValueError("Weapon geometry requires its registry identity")
        prop_id = triangle.get("prop_id")
        if role == "special_prop" and (not isinstance(prop_id, str) or not prop_id):
            raise ValueError("Special-prop geometry requires its registry identity")
        if role != "special_prop" and prop_id is not None:
            raise ValueError("Only special-prop geometry can carry a prop identity")
        if role == "special_prop" and weapon_id is not None:
            raise ValueError("Special-prop geometry cannot carry a weapon identity")
        if role in (None, "hand_variant") and weapon_id is not None:
            raise ValueError("Normal body geometry cannot carry a weapon identity")
        variant_id = triangle.get("hand_variant_id")
        if role == "hand_variant":
            valid = {f"slapper_{scale}x_{side}": f"hand.{side.upper()}"
                     for scale in (2, 4) for side in ("l", "r")}
            if valid.get(variant_id) != profile["joints"][owner]["name"]:
                raise ValueError("Hand variant identity must match its rigid hand owner")
            scale = triangle.get("hand_scale")
            if type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0:
                raise ValueError("Hand variant requires a finite positive hand_scale")
            size_class = int(variant_id.split("_")[1][0])
            if (variant_id in hand_scales and hand_scales[variant_id] != scale or
                    size_class in class_scales and class_scales[size_class] != scale):
                raise ValueError("Every triangle and both sides of a hand class must agree on actual hand scale")
            hand_scales[variant_id] = class_scales[size_class] = scale
        elif variant_id is not None or "hand_scale" in triangle:
            raise ValueError("Only hand variant geometry can carry hand identity or scale metadata")
        if role == "weapon_flash" and (triangle.get("texture") is not None or
                                       tuple(triangle["color"][-1:]) != (255,)):
            raise ValueError("Weapon muzzle flash requires opaque, untextured solid colors")
        if triangle.get("texture") is not None:
            texture = triangle["texture"]
            key = validate_texture(texture)
            textures[key] = texture
            if role is None:
                body_textures.add(key)
            if len(triangle.get("uv", ())) != 3:
                raise ValueError("Textured triangle requires three UV coordinates")
        if role == "weapon":
            gun_triangles[weapon_id].append(triangle)
        elif role == "weapon_flash":
            flash_triangles[weapon_id].append(triangle)
        elif role == "special_prop":
            prop_triangles[prop_id].append(triangle)
        elif role == "hand_variant":
            hand_triangles[variant_id].append(triangle)
        else:
            by_joint[owner].append(triangle)
    hand = next(joint["index"] for joint in profile["joints"] if joint["name"] == "hand.R")
    if (gun_triangles or prop_triangles) and hand not in by_joint:
        raise ValueError("Weapon needs normal hand.R geometry to preserve its hand display")
    if set(flash_triangles) - set(gun_triangles):
        raise ValueError("Each muzzle flash requires its separate gun geometry")
    data, main = bytearray(native_model), bytearray(native_main)
    fields = chain(data, profile["donor"]["character"]["table_head"])
    pointers = {field: target(data, field) for field in fields}

    def align():
        data.extend(bytes((-len(data)) % 8))

    align()
    empty = len(data)
    data.extend(command(0xDF000000))  # gSPEndDisplayList
    texture_offsets, image_offsets = {}, {}
    def append_textures(keys):
        for key in sorted(keys):
            image_key = (key[0], key[1], key[-1])
            if image_key not in image_offsets:
                align()
                image_offsets[image_key] = len(data)
                data.extend(textures[key]["rgba16"])
            texture_offsets[key] = image_offsets[image_key]

    append_textures(body_textures)
    displays, packed_triangles = {}, []
    attachment_displays, attachments, hand_variants, special_props = {}, {}, {}, {}
    maximum_error = 0.0
    groups = [(owner, owned, None, None) for owner, owned in sorted(by_joint.items())]
    for weapon_id in gun_triangles:
        groups.append((hand, gun_triangles[weapon_id], "weapon", weapon_id))
        if flash_triangles[weapon_id]:
            groups.append((hand, flash_triangles[weapon_id], "weapon_flash", weapon_id))
    for variant_id, owned in sorted(hand_triangles.items()):
        owner = owned[0]["joint"]
        if owner not in by_joint:
            raise ValueError("Hand variant requires its original body hand display")
        groups.append((owner, owned, "hand_variant", variant_id))
    for prop_id, owned in sorted(prop_triangles.items()):
        groups.append((hand, owned, "special_prop", prop_id))
    for owner, owned, role, weapon_id in groups:
        if role in ("weapon", "hand_variant", "special_prop"):
            # Append attachment assets after all ordinary body data, retaining
            # normal display offsets and every native form's default target.
            append_textures({validate_texture(t["texture"]) for t in owned if t.get("texture") is not None}
                            - set(texture_offsets))
        batches = []
        # A small fixed vertex-cache batch is a format limit, not a mesh limit.
        # Group by surface without depending on Blender material slot order.
        by_color = defaultdict(list)
        for triangle in owned:
            surface = validate_texture(triangle["texture"]) if triangle.get("texture") is not None else ()
            by_color[(tuple(triangle["color"]), surface)].append(triangle)
        for (color, surface), colored in sorted(by_color.items()):
            if len(color) != 4 or any(not isinstance(v, int) or not 0 <= v <= 255 for v in color):
                raise ValueError("Material color must contain four bytes")
            surface_triangles = []
            for triangle in colored:
                packed = []
                native_vertices = []
                if len(triangle["vertices"]) != 3:
                    raise ValueError("Model export requires triangles")
                packed_uv = []
                for corner, xyz in enumerate(triangle["vertices"]):
                    if len(xyz) != 3 or not all(math.isfinite(v) for v in xyz):
                        raise ValueError("Vertex position is nonfinite")
                    position = tuple(round(v) for v in xyz)
                    if any(not -32768 <= v <= 32767 for v in position):
                        raise ValueError("Vertex exceeds native signed-16 range")
                    maximum_error = max(maximum_error, math.dist(position, xyz))
                    packed.append(position)
                    st = pack_uv(triangle["uv"][corner], textures[surface]) if surface else (0, 0)
                    packed_uv.append(st)
                    native_vertices.append(struct.pack(">hhhHhhBBBB", *position, 0, *st, *color))
                a, b, c = packed
                u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
                cross = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                if not any(cross):
                    raise ValueError(f"Triangle on joint {owner} ({weapon_id or 'body'}, {role}) "
                                     f"collapses after quantization: {triangle['vertices']} -> {packed}")
                record = {"joint": owner, "vertices": packed, "color": color}
                if role:
                    record["role"] = role
                    record[{"hand_variant": "hand_variant_id", "special_prop": "prop_id"}.get(role, "weapon_id")] = weapon_id
                if surface:
                    record.update(texture_sha256=surface[-1], uv=packed_uv)
                packed_triangles.append(record)
                surface_triangles.append(native_vertices)
            for vertices, indices in packed_vertex_batches(surface_triangles):
                align()
                vertices_offset = len(data)
                data.extend(b"".join(vertices))
                batches.append((surface, vertices_offset, len(vertices), indices))
        align()
        if role == "hand_variant":
            hand_variants[weapon_id] = {"joint": owner, "display_offset": len(data),
                "normal_display_offset": displays[owner], "triangles": len(owned),
                "size_class": int(weapon_id.split("_")[1][0]), "scale": hand_scales[weapon_id]}
        elif role:
            attachment_displays[weapon_id, role] = len(data)
        else:
            displays[owner] = len(data)
        data.extend(command(0xE7000000))  # pipe sync
        data.extend(command(0xD7000000))  # texture off
        # The crossed flash planes must render from both sides. Restore the
        # native backface-culling state at exit; ordinary geometry is unchanged.
        clear_mode = 0xD9FDF9FF if role == "weapon_flash" else 0xD9FDFFFF
        data.extend(command(clear_mode, 0x00000005))  # clear lighting; Z buffer and vertex shade
        data.extend(command(0xFCFFFFFF, 0xFFFE793C))  # G_CC_SHADE, both cycles; preserve engine primitive color
        if any(surface for surface, _, _, _ in batches):
            data.extend(command(0xE2001E01, 0))  # establish opaque state before a leading flat batch
        active_surface = ()
        for surface, vertices_offset, count, indices in batches:
            if surface != active_surface:
                data.extend(command(0xE7000000))
                if surface:
                    data.extend(command(0xD9F1FFFF, 0x00000005))  # explicit UVs, no native texgen or lighting
                    data.extend(command(0xFC121824, 0xFF33FFFF))  # texture RGBA times vertex RGBA, both cycles
                    for first, second in texture_commands(textures[surface], texture_offsets[surface]):
                        if first >> 24 == 0xFD:
                            field = len(data) + 4
                            pointers[field] = texture_offsets[surface]
                            fields.append(field)
                        data.extend(command(first, second))
                else:
                    data.extend(command(0xD7000000))
                    data.extend(command(0xE2001E01, 0))  # opaque flat surface after a cutout
                    data.extend(command(0xFCFFFFFF, 0xFFFE793C))
                active_surface = surface
            field = len(data) + 4
            n = count
            data.extend(command(0x01000000 | n << 12 | n << 1, vertices_offset // 4))
            pointers[field] = vertices_offset
            fields.append(field)
            for a, b, c in indices:
                data.extend(bytes((0x05, 2*a, 2*b, 2*c, 0, 0, 0, 0)))
        data.extend(command(0xE7000000))
        if any(surface for surface, _, _, _ in batches):
            data.extend(command(0xD7000000))
            data.extend(command(0xE2001E01, 0))  # Render.asm's native cutout cleanup
            data.extend(command(0xE3001201, 0x2000))  # native bilinear filtering
        if role == "weapon_flash":
            data.extend(command(0xD9FFFDFF, 0x00020400))  # clear front cull; restore back cull and lighting
        else:
            data.extend(command(0xD9FFFFFF, 0x00020000))  # restore native lighting
        data.extend(command(0xDF000000))

        if role in ("weapon", "weapon_flash", "special_prop"):
            # Finish the attachment-only wrapper before adding flash vertices, so
            # adding/editing a flash never shifts any pre-existing display.
            align()
            combined_display = len(data)
            destinations = [displays[hand], attachment_displays[weapon_id, "special_prop" if role == "special_prop" else "weapon"]]
            if role == "weapon_flash":
                destinations.append(attachment_displays[weapon_id, role])
            for destination in destinations:
                field = len(data) + 4
                data.extend(command(0xDE000000, destination // 4))  # gSPDisplayList
                pointers[field] = destination
                fields.append(field)
            data.extend(command(0xDF000000))
            if role == "special_prop":
                points = [vertex for triangle in owned for vertex in triangle["vertices"]]
                special_props[weapon_id] = {"joint": hand, "display_offset": combined_display,
                                        "prop_display_offset": attachment_displays[weapon_id, role],
                                        "normal_display_offset": displays[hand],
                                        "triangles": len(owned),
                                        "bounds": {"min": [min(p[k] for p in points) for k in range(3)],
                                                   "max": [max(p[k] for p in points) for k in range(3)]}}
            elif role == "weapon":
                attachments[weapon_id] = {"joint": hand, "display_offset": combined_display,
                                        "weapon_display_offset": attachment_displays[weapon_id, role],
                                        "normal_display_offset": displays[hand],
                                        "triangles": len(owned)}
            elif role == "weapon_flash":
                attachments[weapon_id].update(
                    flash_display_offset=combined_display,
                    flash_geometry_display_offset=attachment_displays[weapon_id, role],
                    flash_triangles=len(owned))

    descriptor = profile["descriptor"]
    for detail in ("high_offset", "low_offset"):
        for joint in profile["joints"]:
            offset = descriptor[detail] + joint["index"] * descriptor["stride_bytes"]
            bind = joint["bind_local"]
            struct.pack_into(">9f", data, offset + 8, *bind["translation"],
                             *bind["rotation_radians"], *bind["scale"])
            field = offset + 4
            if field in pointers or joint["index"] in displays:
                if field not in pointers:
                    fields.append(field)
                pointers[field] = displays.get(joint["index"], empty)

    if len(data) >= SENTINEL or len(fields) != len(set(fields)):
        raise ValueError("Model exceeds relocation address space or duplicates fields")
    for visual in (*profile["visuals"]["model_variants"],
                   *profile["visuals"]["electric_skeleton_displays"]):
        field = visual["field"]
        destination = displays.get(visual["joint"], empty)
        struct.pack_into(">H", main, field + 2, destination // 4)

    if len(data) >= SENTINEL or len(fields) != len(set(fields)):
        raise ValueError("Model exceeds relocation address space or duplicates fields")
    for index, field in enumerate(fields):
        following = fields[index + 1] if index + 1 < len(fields) else SENTINEL
        destination = pointers[field]
        if destination % 4 or not 0 <= destination < len(data):
            raise ValueError("Model pointer is outside the resource")
        struct.pack_into(">HH", data, field, following // 4, destination // 4)
    if chain(data, fields[0]) != fields:
        raise ValueError("Generated model relocation chain differs")
    # The same external fields still reference the same native resource IDs.
    for name, blob in (("main", main), ("character", data)):
        if chain(blob, profile["donor"][name]["resource_head"]) != chain(
                native_main if name == "main" else native_model,
                profile["donor"][name]["resource_head"]):
            raise ValueError("Export changed an external dependency chain")
    return bytes(main), bytes(data), {
        "triangles": len(triangles), "joints_with_geometry": sorted(by_joint),
        "model_bytes": len(data), "max_local_quantization_error": maximum_error,
        "display_offsets": displays, "main_sha256": sha256(main),
        "character_sha256": sha256(data), "packed_triangles": packed_triangles,
        "attachments": attachments,
        "hand_variants": hand_variants,
        "special_props": special_props,
        "textures": [{"width": key[0], "height": key[1], "sha256": key[2],
                      "offset": offset, "bytes": key[0] * key[1] * 2, "format": "RGBA16"}
                     for key, offset in sorted(image_offsets.items())],
    }
