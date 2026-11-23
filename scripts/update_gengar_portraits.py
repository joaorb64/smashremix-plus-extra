#!/usr/bin/env python3
"""Derive native-size CSS portraits from a supplied transparent model render."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_runtime_layout import PACKAGE

SOURCE = PACKAGE / "assets/presentation-portrait-source.png"


def portraits(source: Image.Image) -> tuple[Image.Image, Image.Image]:
    source = source.convert("RGBA")
    bbox = source.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError("portrait source has no visible model")
    # Transparent renders only; an opaque background would give the fighter a
    # square border in the game's rounded portrait tile.
    if source.getchannel("A").getextrema()[0] != 0:
        raise ValueError("portrait source needs a transparent background")
    model = source.crop(bbox)
    model.thumbnail((30, 30), Image.Resampling.LANCZOS)
    normal = Image.new("RGBA", (32, 32))
    x, y = (32 - model.width) // 2, 31 - model.height
    # One-pixel neutral edge keeps dark spikes readable on dark CSS panels.
    alpha = Image.new("L", (32, 32))
    alpha.paste(model.getchannel("A"), (x, y))
    edge = alpha.filter(ImageFilter.MaxFilter(3))
    outline = Image.new("RGBA", (32, 32), (39, 25, 49, 255))
    outline.putalpha(edge)
    normal.alpha_composite(outline)
    normal.alpha_composite(model, (x, y))
    rgb = ImageEnhance.Contrast(normal.convert("RGB")).enhance(1.08)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=0.55, percent=130, threshold=2))
    normal = rgb.convert("RGBA")
    normal.putalpha(edge)
    flash = ImageOps.grayscale(normal).point(lambda value: min(255, round(value * 1.2 + 10))).convert("RGBA")
    flash.putalpha(edge)
    return normal, flash


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    args = parser.parse_args()
    source_bytes = args.source.read_bytes()
    normal, flash = portraits(Image.open(args.source))
    if args.source.resolve() != SOURCE.resolve():
        SOURCE.write_bytes(source_bytes)
    normal.save(PACKAGE / "portrait.png")
    flash.save(PACKAGE / "portrait_flash.png")
    (PACKAGE / "assets/presentation-portrait.json").write_text(json.dumps(dict(
        source=SOURCE.relative_to(ROOT).as_posix(),
        source_sha256=hashlib.sha256(source_bytes).hexdigest(),
        source_render_is_gameplay_evidence=False,
        dimensions=[32, 32],
    ), indent=2) + "\n", encoding="ascii")
    print("updated Gengar's 32x32 portrait and grayscale flash from transparent source")


if __name__ == "__main__":
    main()
