"""Decode pinned Blitz surfaces and split them into lossless 4 KiB RGBA16 tiles.

This is a one-time authoring preparation step. Routine native exports read the
packed images in blitz.blend, so they never depend on the original downloads.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

from PIL import Image

SURFACES = ("armhnd.tga", "hedshu.tga", "BEAHLOD.wms")
TILE_WIDTH, TILE_HEIGHT = 64, 32


def decode_image(path: Path) -> Image.Image:
    if path.suffix.lower() != ".wms":
        with Image.open(path) as source:
            image = source.convert("RGBA")
        # The source authoring importer deliberately treats the skin/shoe TGAs
        # as opaque. Some legacy TGA headers have unused alpha bits.
        image.putalpha(255)
        return image
    data = path.read_bytes()
    width, height = struct.unpack_from("<II", data, 16)
    if struct.unpack_from("<I", data, 36)[0] != 11:
        raise ValueError("Expected the pinned Glide ARGB1555 uniform atlas")
    if len(data) < 40 + width * height * 2:
        raise ValueError("Uniform atlas base image is truncated")
    rgba = bytearray()
    # The trailing mip chain is unnecessary: native tiles load only this base.
    for value, in struct.iter_unpack("<H", data[40:40 + width * height * 2]):
        rgba.extend((round(((value >> 10) & 31) * 255 / 31),
                     round(((value >> 5) & 31) * 255 / 31),
                     round((value & 31) * 255 / 31),
                     255 if value & 0x8000 else 0))
    return Image.frombytes("RGBA", (width, height), bytes(rgba))


def prepare_textures(source_dir: Path, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    surfaces, tiles = [], []
    for index, name in enumerate(SURFACES):
        path = source_dir / name
        image = decode_image(path)
        width, height = image.size
        if width % TILE_WIDTH or height % TILE_HEIGHT:
            raise ValueError(f"Surface cannot tile losslessly: {name} {image.size}")
        columns, rows = width // TILE_WIDTH, height // TILE_HEIGHT
        surfaces.append(dict(index=index, source=name, width=width, height=height,
                             columns=columns, rows=rows,
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for row in range(rows):
            for column in range(columns):
                # row=0 is UV bottom; PNG coordinates start at image top.
                top = height - (row + 1) * TILE_HEIGHT
                tile = image.crop((column * TILE_WIDTH, top,
                                   (column + 1) * TILE_WIDTH, top + TILE_HEIGHT))
                filename = f"Blitz_{index}_{column}_{row}.png"
                tile.save(output_dir / filename)
                tiles.append(dict(surface=index, column=column, row=row, file=filename,
                                  pixels=[TILE_WIDTH, TILE_HEIGHT], rgba16_bytes=4096,
                                  sha256=hashlib.sha256((output_dir / filename).read_bytes()).hexdigest()))
    report = dict(schema="blitz-native-textures-v1", source_surfaces=surfaces, tiles=tiles,
                  tile_count=len(tiles), maximum_surface_bytes=4096,
                  resizing=False, alpha="opaque skin/shoes; binary uniform mask")
    (output_dir / "texture-manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = prepare_textures(args.source_dir, args.output_dir)
    print(json.dumps({key: value for key, value in report.items() if key != "tiles"}))


if __name__ == "__main__":
    main()
