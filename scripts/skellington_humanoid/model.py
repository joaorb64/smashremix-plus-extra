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


def translation_matrix(xyz):
    """Native guMtxF2L layout: sixteen integer halves, then fractional halves."""
    values = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, *xyz, 1]
    fixed = [round(value * 65536) for value in values]
    if any(not -0x80000000 <= value <= 0x7FFFFFFF for value in fixed):
        raise ValueError('Projectile centering matrix exceeds native fixed-point range')
    return (struct.pack('>16H', *[(value >> 16) & 0xFFFF for value in fixed]) +
            struct.pack('>16H', *[value & 0xFFFF for value in fixed]))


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
    alternate_triangles = defaultdict(list)
    textures = {}
    body_textures = set()
    names = {joint['name']: joint['index'] for joint in profile['joints']}
    hand, head = names['hand.R'], names['head']
    for triangle in triangles:
        owner = triangle['joint']
        if type(owner) is not int or not 0 <= owner < len(profile['joints']):
            raise ValueError('Triangle has an invalid owner')
        role = triangle.get('role')
        if role not in (None, 'held_head', 'scare_head'):
            raise ValueError('Triangle has an unsupported Skellington role')
        if role and owner != {'held_head': hand, 'scare_head': head}[role]:
            raise ValueError('Head alternative has the wrong rigid owner')
        if triangle.get('texture') is not None:
            key = validate_texture(triangle['texture'])
            textures[key] = triangle['texture']
            if role is None:
                body_textures.add(key)
            if len(triangle.get('uv', ())) != 3:
                raise ValueError('Textured triangle requires three UV coordinates')
        (alternate_triangles[role] if role else by_joint[owner]).append(triangle)
    if alternate_triangles and (hand not in by_joint or head not in by_joint):
        raise ValueError('Head alternatives require original head and right hand displays')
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
    alternatives = {}
    maximum_error = 0.0
    groups = [(owner, owned, None, None) for owner, owned in sorted(by_joint.items())]
    for role, owned in sorted(alternate_triangles.items()):
        groups.append((owned[0]['joint'], owned, role, role))
    for owner, owned, role, variant_id in groups:
        if role:
            append_textures({validate_texture(t['texture']) for t in owned if t.get('texture') is not None}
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
                    raise ValueError(f"Triangle on joint {owner} ({variant_id or 'body'}, {role}) "
                                     f"collapses after quantization: {triangle['vertices']} -> {packed}")
                record = {"joint": owner, "vertices": packed, "color": color}
                if role:
                    record["role"] = role
                    record['variant'] = role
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
        if role:
            points = [point for triangle in owned for point in triangle['vertices']]
            alternatives[role] = dict(joint=owner, display_offset=len(data),
                geometry_display_offset=len(data), normal_display_offset=displays[owner],
                triangles=len(owned), bounds=dict(
                    min=[min(point[k] for point in points) for k in range(3)],
                    max=[max(point[k] for point in points) for k in range(3)]))
        else:
            displays[owner] = len(data)
        data.extend(command(0xE7000000))  # pipe sync
        data.extend(command(0xD7000000))  # texture off
        data.extend(command(0xD9FDFFFF, 0x00000005))  # unlit vertex shade, Z buffer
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
        data.extend(command(0xD9FFFFFF, 0x00020000))  # restore native lighting
        data.extend(command(0xDF000000))

        if role == 'held_head':
            align()
            alternatives[role]['display_offset'] = len(data)
            for destination in (displays[hand], alternatives[role]['geometry_display_offset']):
                field = len(data) + 4
                data.extend(command(0xDE000000, destination // 4))
                pointers[field] = destination
                fields.append(field)
            data.extend(command(0xDF000000))

    head_projectile_attributes = None
    normal_head_bounds = None
    projectile_head_display = None
    projectile_head_bounds = None
    projectile_head_center = None
    projectile_translation_matrix = None
    if head in displays:
        from scripts.skellington.projectile import build_attributes
        head_points = [tuple(round(value) for value in point)
                       for triangle in by_joint[head] for point in triangle['vertices']]
        normal_head_bounds = dict(
            min=[min(point[k] for point in head_points) for k in range(3)],
            max=[max(point[k] for point in head_points) for k in range(3)])
        # The fighter head pivots at the neck. A rolling projectile needs its
        # visual centre at its own origin, keeping native attack/map bounds
        # stationary while the graphics rotate. Share the original head DL.
        projectile_head_center = [round((a+b)/2) for a, b in
                                  zip(normal_head_bounds['min'], normal_head_bounds['max'])]
        projectile_head_bounds = {
            side: [value-center for value, center in zip(normal_head_bounds[side], projectile_head_center)]
            for side in ('min', 'max')}
        align()
        projectile_translation_matrix = len(data)
        data.extend(translation_matrix([-value for value in projectile_head_center]))
        projectile_head_display = len(data)
        for opcode, destination in ((0xDA380000, projectile_translation_matrix),
                                    (0xDE000000, displays[head])):
            field = len(data)+4
            data.extend(command(opcode, destination//4))
            fields.append(field)
            pointers[field] = destination
        data.extend(command(0xD8380002, 0x40))  # pop the one modelview matrix
        data.extend(command(0xDF000000))
        align()
        head_projectile_attributes = len(data)
        attributes, attribute_pointers = build_attributes(projectile_head_display, projectile_head_bounds)
        data.extend(attributes)
        for relative, destination in attribute_pointers.items():
            field = head_projectile_attributes + relative
            if relative % 4 or relative < 0 or relative + 4 > len(attributes):
                raise ValueError('Projectile pointer is outside its attributes block')
            fields.append(field)
            pointers[field] = destination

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
        "variants": alternatives,
        "normal_head_display": displays.get(head, empty),
        "normal_head_bounds": normal_head_bounds,
        "projectile_head_display": projectile_head_display,
        "projectile_head_bounds": projectile_head_bounds,
        "projectile_head_center": projectile_head_center,
        "projectile_translation_matrix": projectile_translation_matrix,
        "normal_hand_display": displays.get(hand, empty),
        "held_head_display": alternatives.get('held_head', {}).get('display_offset', empty),
        "scare_head_display": alternatives.get('scare_head', {}).get('display_offset', empty),
        "empty_display": empty,
        "head_projectile_attributes": head_projectile_attributes,
        "textures": [{"width": key[0], "height": key[1], "sha256": key[2],
                      "offset": offset, "bytes": key[0] * key[1] * 2, "format": "RGBA16"}
                     for key, offset in sorted(image_offsets.items())],
    }
