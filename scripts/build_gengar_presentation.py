#!/usr/bin/env python3
"""Build Gengar-owned costumes/expressions without changing the model ABI.

The immutable file-6 resource shares the canonical character's vertices and UVs.
Each actor installs its own table entries in its DObj links. Only palettes,
expression eye tiles and self-contained command streams are duplicated.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_runtime_layout import (
    CHARACTER, CONTRACT, DESCRIPTOR_OFFSET, MATERIALS, PACKAGE, RUNTIME_TEXTURES,
)
from scripts.build_gengar_articulated_model import chain, target, SENTINEL
from scripts.gengar_tongue_geometry import is_mouth_cavity, source_contract

JOINTS = (1, 3, 4, 5, 11, 12, 13, 15, 19, 20, 21, 25, 26, 27)
EXPRESSIONS = ("grin", "focused", "laugh", "hurt")
COSTUMES = (
    ("purple", 0x805889), ("gameboy", 0x302C3A), ("pink", 0xB93682),
    ("red_team", 0x9C354B), ("blue_team", 0x3C65B0), ("gold_team", 0xC89C24),
    ("green_team", 0x58AD43), ("pale_ghost", 0xCBC4D2),
)
TABLE = 0x40
INTERNAL_HEAD = 4


def rgba5551(rgb: tuple[int, int, int], alpha: int = 255) -> int:
    r, g, b = rgb
    return (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | (alpha >= 128)


def rgba(value: int) -> tuple[int, int, int, int]:
    return tuple(((value >> shift) & 31) * 255 // 31 for shift in (11, 6, 1)) + (255 if value & 1 else 0,)


def recolor(value: int, color: int) -> int:
    r, g, b, a = rgba(value)
    # The skin/background is purple; leave tongue reds, iris orange, black and
    # white teeth intact. Relative shading remains consistent across parts.
    if b >= r * 0.95 and r > g * 1.12 and b > g * 1.15 and b > 24:
        rgb = tuple(min(255, round(((color >> shift) & 255) * b / 99)) for shift in (16, 8, 0))
        return rgba5551(rgb, a)
    return value


def decode_texture(material: int) -> Image.Image:
    meta = json.loads((RUNTIME_TEXTURES / f"Texture_{material}.json").read_text())
    raw = (RUNTIME_TEXTURES / f"Texture_{material}.ci").read_bytes()
    pal = (RUNTIME_TEXTURES / f"Texture_{material}.palette.rgba16").read_bytes()
    colors = [rgba(v[0]) for v in struct.iter_unpack(">H", pal)]
    ids = list(raw) if meta["bits"] == 8 else [n for value in raw for n in (value >> 4, value & 15)]
    image = Image.new("RGBA", (32, 32))
    image.putdata([colors[i] for i in ids])
    return image


def expression_eye(material: int, expression: int) -> Image.Image:
    image = decode_texture(material)
    if expression == 0:
        return image
    # These two source tiles are the actual iris and inner eyelid surfaces;
    # no changes to absent face bones or shared engine material state.
    bg = rgba(0x59D9)
    if expression == 1:
        result = Image.new("RGBA", (32, 32), bg)
        eye = image.resize((32, 21), Image.Resampling.NEAREST)
        result.alpha_composite(eye, (0, 7))
        return result
    result = Image.new("RGBA", (32, 32), bg)
    draw = ImageDraw.Draw(result)
    if expression == 2:
        # Closed laughing eye: preserve each tile's mirrored eye direction.
        points = [(9, 19), (15, 12), (22, 18)] if material == 4 else [(9, 18), (16, 12), (23, 19)]
        draw.line(points, fill=(20, 12, 25, 255), width=3)
    else:
        # Startled/hurt iris, light sclera and small dark pupil.
        box = (9, 8, 22, 24) if material == 4 else (10, 9, 23, 25)
        draw.ellipse(box, fill=(255, 176, 116, 255), outline=(28, 15, 31, 255), width=2)
        draw.ellipse((14, 12, 18, 21), fill=(20, 12, 25, 255))
        draw.point((14, 12), fill=(255, 255, 239, 255))
    return result


def encode_ci8(image: Image.Image, color: int) -> tuple[bytes, bytes]:
    palette, lookup, indexes = [], {}, bytearray()
    for r, g, b, a in image.get_flattened_data():
        value = recolor(rgba5551((r, g, b), a), color)
        if value not in lookup:
            lookup[value] = len(palette)
            palette.append(value)
        indexes.append(lookup[value])
    if len(palette) > 256:
        raise ValueError("expression tile exceeds CI8 palette")
    return bytes(indexes), b"".join(struct.pack(">H", c) for c in palette)


def source_layout(data: bytes) -> tuple[dict, dict]:
    """Recover verified generated textures/displays from the pinned ABI layout."""
    cursor = CONTRACT["provenance"]["runtime_donor"]["bytes"]
    textures = {}
    for entry in MATERIALS:
        material = entry["id"]
        meta = json.loads((RUNTIME_TEXTURES / f"Texture_{material}.json").read_text())
        indexes = (RUNTIME_TEXTURES / f"Texture_{material}.ci").read_bytes()
        palette = (RUNTIME_TEXTURES / f"Texture_{material}.palette.rgba16").read_bytes()
        cursor = (cursor + 7) & ~7
        index_offset = cursor
        cursor += len(indexes)
        cursor = (cursor + 7) & ~7
        palette_offset = cursor
        cursor += len(palette)
        if data[index_offset:index_offset + len(indexes)] != indexes or data[palette_offset:cursor] != palette:
            raise ValueError(f"canonical material {material} differs from pinned generated layout")
        textures[palette_offset] = dict(material=material, indexes=index_offset, palette=palette,
                                       bits=meta["bits"], colors=meta["colors"])
    displays = {}
    for joint in JOINTS:
        wrapper = target(data, DESCRIPTOR_OFFSET + joint * 44 + 4)
        start = target(data, wrapper + 4)
        cursor = start + (8 if joint == 15 else 0)
        while cursor + 8 <= len(data) and data[cursor] != 0xDF:
            cursor += 8
        if cursor + 8 > len(data):
            raise ValueError(f"unterminated canonical joint {joint}")
        displays[joint] = (start, cursor + 8 - start)
    return textures, displays


def build() -> tuple[bytes, dict]:
    canonical = CHARACTER.read_bytes()
    expected = CONTRACT["outputs"]["character"]["sha256"]
    digest = hashlib.sha256(canonical).hexdigest()
    if digest != expected:
        raise ValueError("presentation source differs from canonical model ABI character hash")
    textures, displays = source_layout(canonical)
    data = bytearray(TABLE + len(COSTUMES) * len(EXPRESSIONS) * len(JOINTS) * 4)
    struct.pack_into(">IIIIIIII", data, 0, 0x47505231, TABLE // 4, 1, 8, 4, len(JOINTS), 0, 0)
    internal = [4]
    external = []
    variants, palette_cache, index_cache, display_cache = {}, {}, {}, {}

    def append(raw: bytes) -> int:
        data.extend(bytes((-len(data)) % 8))
        offset = len(data)
        data.extend(raw)
        return offset

    for costume, (name, color) in enumerate(COSTUMES):
        for expression in range(4):
            for joint_index, joint in enumerate(JOINTS):
                # Facial textures live on the body; other islands are shared
                # across expressions but never across costume palettes.
                key = (costume, expression if joint == 1 else 0, joint)
                if key not in display_cache:
                    start, length = displays[joint]
                    output = append(canonical[start:start + length])
                    display_cache[key] = output
                    material = None
                    palette_len = None
                    private_indexes = None
                    for relative in range(8 if joint == 15 else 0, length, 8):
                        command = output + relative
                        w0, w1 = struct.unpack_from(">II", data, command)
                        field = command + 4
                        source_target = (w1 & 65535) * 4
                        if w0 == 0xFD100000:
                            source = textures[source_target]
                            material = source["material"]
                            private_indexes = None
                            if material in (4, 5):
                                raw_indexes, raw_palette = encode_ci8(expression_eye(material, expression), color)
                                eye_key = (expression, material)
                                if eye_key not in index_cache:
                                    index_cache[eye_key] = append(raw_indexes)
                                private_indexes = index_cache[eye_key]
                                # Both eye materials use CI8 variants, including
                                # Texture_5 which is CI4 in the canonical model.
                                struct.pack_into(">I", data, command - 8, 0xF5480800)
                            else:
                                raw_palette = b"".join(struct.pack(">H", recolor(v[0], color))
                                                       for v in struct.iter_unpack(">H", source["palette"]))
                            palette_len = len(raw_palette) // 2
                            if raw_palette not in palette_cache:
                                palette_cache[raw_palette] = append(raw_palette)
                            struct.pack_into(">I", data, field, palette_cache[raw_palette] // 4)
                            internal.append(field)
                        elif w0 == 0xF0000000:
                            struct.pack_into(">I", data, field, 0x05000000 | ((palette_len - 1) << 14))
                        elif w0 == 0xFD500000:
                            if private_indexes is not None:
                                struct.pack_into(">I", data, field, private_indexes // 4)
                                struct.pack_into(">I", data, command + 20, 0x071FF200)
                                internal.append(field)
                            else:
                                struct.pack_into(">I", data, field, source_target // 4)
                                external.append(field)
                        elif w0 >> 24 == 0x01:
                            struct.pack_into(">I", data, field, source_target // 4)
                            external.append(field)
                        elif w0 >> 24 == 0xDE:
                            raise ValueError("unexpected nested canonical display list")
                        elif w0 >> 24 in (0x05, 0x06) and is_mouth_cavity(joint, material):
                            # Joint15 includes a disconnected broad mouth
                            # cavity as well as the actual tongue. Lick's
                            # stretch pulls that cavity through the face.
                            # Suppress only its draws in the owned resource.
                            # Keep command layout, texture/vertex relocation
                            # fields and the hidden-list/+8 ABI unchanged.
                            struct.pack_into(">II", data, command, 0xE7000000, 0)
                output = display_cache[key]
                field = TABLE + ((costume * 4 + expression) * len(JOINTS) + joint_index) * 4
                struct.pack_into(">I", data, field, output // 4)
                internal.append(field)
                variants[f"{costume}:{expression}:{joint}"] = output
    data.extend(bytes((-len(data)) % 8))
    if len(data) >= SENTINEL:
        raise ValueError(f"presentation resource exceeds relocation limit: {len(data)}")
    for fields in (internal, external):
        if len(fields) != len(set(fields)):
            raise ValueError("duplicate presentation relocation field")
        for i, field in enumerate(fields):
            following = fields[i + 1] if i + 1 < len(fields) else SENTINEL
            struct.pack_into(">H", data, field, following // 4)
        if chain(data, fields[0]) != fields:
            raise ValueError("presentation relocation chain did not round trip")
    struct.pack_into(">II", data, 24, len(data), len(external))
    metadata = dict(version=1, character_sha256=digest, bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest(), internal_head=INTERNAL_HEAD,
                    external_head=external[0], internal_fields=len(internal),
                    external_fields=len(external), table_offset=TABLE,
                    joints=list(JOINTS), expressions=list(EXPRESSIONS),
                    costumes=[dict(id=i, name=n, rgb=f"{c:06X}") for i, (n, c) in enumerate(COSTUMES)],
                    display_lists=len(display_cache), variants=variants,
                    portrait_script="scripts/update_gengar_portraits.py",
                    tongue_surface_filter=source_contract(),
                    audio_assets_pending=True,
                    effects="existing move effects retained; no new particle emitter")
    return bytes(data), metadata


def generate_names() -> int:
    from smashremix_extra.character.gen_nameplate import generate_1p_name_image, generate_css_nameplate
    generate_css_nameplate("GENGAR", PACKAGE / "nameplate.png",
                           font_path=str(ROOT / "templates/FOT-Rodin Pro UB.otf"))
    return generate_1p_name_image("Gengar", PACKAGE / "nameplate_singleplayer.png",
                                 font_path=str(ROOT / "templates/DFGothic EB.ttf"))


def previews(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (8 * 128, 4 * 112), "#24202D")
    draw = ImageDraw.Draw(sheet)
    for c, (name, color) in enumerate(COSTUMES):
        for e, expression in enumerate(EXPRESSIONS):
            eye = expression_eye(4, e)
            idx, pal = encode_ci8(eye, color)
            colors = [rgba(v[0]) for v in struct.iter_unpack(">H", pal)]
            eye.putdata([colors[n] for n in idx])
            sheet.paste(eye.resize((80, 80), Image.Resampling.NEAREST), (c * 128 + 24, e * 112 + 20))
            draw.text((c * 128 + 4, e * 112 + 4), name if e == 0 else expression, fill="white")
    sheet.save(output / "eyes-and-costumes.png")


def write_costume_textures(output: Path, costume: int = 0, expression: int = 0) -> None:
    """Export decoded RGBA5551 colors for an offline model/portrait renderer.

    Use the exact same quantization/recolor path as presentation.bin. These
    preview-only PNGs never overwrite the canonical runtime texture sources.
    """
    output.mkdir(parents=True, exist_ok=True)
    color = COSTUMES[costume][1]
    for entry in MATERIALS:
        material = entry["id"]
        source = expression_eye(material, expression) if material in (4, 5) else decode_texture(material)
        indexes, palette = encode_ci8(source, color)
        colors = [rgba(value[0]) for value in struct.iter_unpack(">H", palette)]
        decoded = Image.new("RGBA", (32, 32))
        decoded.putdata([colors[index] for index in indexes])
        decoded.save(output / f"Texture_{material}.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-dir", type=Path)
    args = parser.parse_args()
    data, metadata = build()
    (PACKAGE / "presentation.bin").write_bytes(data)
    (PACKAGE / "presentation_reqlist.txt").write_text(
        "${CHARACTER}\n" * metadata["external_fields"] + "END OF REQ LIST\n", encoding="ascii")
    metadata["nameplate_singleplayer_visible_width"] = generate_names()
    (PACKAGE / "assets/presentation.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="ascii")
    if args.preview_dir:
        previews(args.preview_dir)
    print(f"presentation.bin {len(data)} bytes; internal=0004 external={metadata['external_head']:04X}; "
          f"{metadata['display_lists']} displays; 1P width={metadata['nameplate_singleplayer_visible_width']}")


if __name__ == "__main__":
    main()
