"""Expand generated F3DEX displays for cache and lossless-stream verification."""
import hashlib
import struct

from scripts.skellington_humanoid.profile import chain, target


def display_stream(model, offset, relocations, textures):
    """Keep ordered drawing/state semantics, removing only cache loads/addresses."""
    stream, triangles, cache, loads = [], [], (), []
    for address in range(offset, len(model) - 7, 8):
        first, second = struct.unpack_from(">II", model, address)
        opcode = first >> 24
        if opcode == 1:
            count, end = (first >> 12) & 255, (first & 255) // 2
            assert first == (0x01000000 | count << 12 | count << 1)
            assert 0 < count <= 30 and end == count
            assert address + 4 in relocations
            start = target(model, address + 4)
            assert start % 8 == 0 and start + count * 16 <= len(model)
            cache = tuple(model[start + i * 16:start + (i + 1) * 16] for i in range(count))
            loads.append(count)
        elif opcode == 5:
            raw = ((first >> 16) & 255, (first >> 8) & 255, first & 255)
            assert not any(index & 1 for index in raw) and second == 0
            indices = tuple(index // 2 for index in raw)
            assert all(index < len(cache) for index in indices)
            triangle = tuple(cache[index] for index in indices)
            triangles.append(triangle)
            stream.append(("triangle", triangle))
        elif opcode == 0xFD:
            assert address + 4 in relocations
            start = target(model, address + 4)
            texture = textures[start]
            image = model[start:start + texture["bytes"]]
            assert len(image) == texture["bytes"] and start % 8 == 0
            assert hashlib.sha256(image).hexdigest() == texture["sha256"]
            stream.append(("texture", first, texture["width"], texture["height"], image))
        else:
            assert opcode != 0xDE, "Pass direct geometry displays, not combined wrappers"
            stream.append(("state", first, second))
        if opcode == 0xDF:
            return stream, triangles, loads
    raise AssertionError("Unterminated display")


def audit_package(profile, main, model, report):
    """Validate pointers/cache and return all body/attachment drawing streams."""
    relocations = chain(model, profile["donor"]["character"]["table_head"])
    assert len(relocations) == len(set(relocations))
    for field in relocations:
        assert field % 4 == 0 and field + 4 <= len(model)
        assert target(model, field) % 4 == 0 and target(model, field) < len(model)
    displays = {"body_" + str(owner): offset for owner, offset in report["display_offsets"].items()}
    textures = {item["offset"]: item for item in report["textures"]}
    for name, attachment in report["attachments"].items():
        displays[name + "_weapon"] = attachment["weapon_display_offset"]
        wrappers = [(attachment["display_offset"], [attachment["normal_display_offset"], attachment["weapon_display_offset"]])]
        if "flash_geometry_display_offset" in attachment:
            displays[name + "_flash"] = attachment["flash_geometry_display_offset"]
            wrappers.append((attachment["flash_display_offset"], [attachment["normal_display_offset"], attachment["weapon_display_offset"], attachment["flash_geometry_display_offset"]]))
        for wrapper, destinations in wrappers:
            for index, destination in enumerate(destinations):
                address = wrapper + index * 8
                assert struct.unpack_from(">I", model, address)[0] == 0xDE000000
                assert address + 4 in relocations and target(model, address + 4) == destination
            assert model[wrapper + len(destinations) * 8:wrapper + len(destinations) * 8 + 8] == bytes.fromhex("df00000000000000")
    for detail in ("high_offset", "low_offset"):
        for joint in profile["joints"]:
            field = profile["descriptor"][detail] + joint["index"] * profile["descriptor"]["stride_bytes"] + 4
            owner = "body_" + str(joint["index"])
            if owner in displays:
                assert field in relocations and target(model, field) == displays[owner]
    for visual in (*profile["visuals"]["model_variants"], *profile["visuals"]["electric_skeleton_displays"]):
        destination = target(main, visual["field"])
        owner = "body_" + str(visual["joint"])
        if owner in displays:
            assert destination == displays[owner]
        else:
            assert model[destination:destination + 8] == bytes.fromhex("df00000000000000")
    return {name: display_stream(model, offset, set(relocations), textures)
            for name, offset in displays.items()}
