"""Prepare KH2 atlas tiles with the existing locked Pillow dependency."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for index, size in ((0, (128, 64)), (1, (128, 64))):
        source = args.input_dir / f'texture{index:03}.png'
        with Image.open(source) as original:
            image = original.convert('RGBA').resize(size, Image.Resampling.LANCZOS)
        for row in range(size[1] // 32):
            for col in range(size[0] // 64):
                # UV v=0 is the image bottom; Pillow's origin is the top.
                image_row = size[1] // 32 - 1 - row
                tile = image.crop((col*64, image_row*32, (col+1)*64, (image_row+1)*32))
                path = args.output_dir / f'Skellington_{index}_{col}_{row}.png'
                tile.save(path)
                report.append(dict(file=path.name, pixels=list(tile.size), rgba16_bytes=4096,
                                   source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    (args.output_dir/'texture-manifest.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
