"""Create native Blitz display assets from a rendered helmet portrait.

The football emblem is original vector geometry. The 8x10 helmet is deliberate
pixel art. Nameplates use the repository's calibrated native fonts. This is an
explicit authoring command; ordinary builds use the saved PNG/OBJ package files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.character import series_logo
from smashremix_extra.character.gen_nameplate import generate_1p_name_image, generate_css_nameplate

PACKAGE = ROOT / "extra_characters/Blitz"
NATIVE_SIZES = {"portrait.png": (32, 32), "portrait_flash.png": (32, 32),
                "stock_icon_0.png": (8, 10), "stock_icon_1.png": (8, 10),
                "stock_icon_2.png": (8, 10), "stock_icon_3.png": (8, 10), "nameplate.png": (72, 16),
                "series_logo.png": (64, 48)}


def native_rgba(image):
    """Quantize to the RGBA5551 representation used by portrait and stock art."""
    source = image.convert("RGBA")
    result = Image.new("RGBA", source.size)
    result.putdata([tuple((channel >> 3) * 255 // 31 for channel in pixel[:3]) + (255,)
                    if pixel[3] >= 128 else (0, 0, 0, 0)
                    for pixel in source.get_flattened_data()])
    return result


def helmet_icon(team=0):
    # Face right. An orange crown stripe and pale cage survive the native scale.
    rows = ("..rroo..", ".rnnnor.", "rnnnnnor", "rnbnnnor", "rnnnnbff",
            "rnnnff.f", ".rnnff.f", "..rn.fff", "..rn.ff.", "...rr...")
    palette = {".": (0, 0, 0, 0), "n": (24, 41, 66, 255),
               "r": (99, 123, 148, 255), "b": (66, 90, 123, 255), "o": (231, 82, 24, 255),
               "f": (214, 222, 222, 255)}
    if team not in range(4):
        raise ValueError('Blitz stock icons support the four saved team costumes')
    # Same authored silhouette/CI4 texel indices, distinct native team palettes.
    if team == 1:
        palette.update(n=(239,247,247,255),r=(66,156,156,255),b=(0,115,123,255),o=(239,90,24,255))
    elif team == 2:
        palette.update(n=(198,156,82,255),r=(123,90,41,255),b=(173,24,33,255),o=(222,41,41,255))
    elif team == 3:
        palette.update(n=(181,198,206,255),r=(107,132,156,255),b=(24,49,99,255),o=(41,66,115,255))
    image = Image.new("RGBA", (8, 10))
    image.putdata([palette[code] for row in rows for code in row])
    return native_rgba(image)


def football_obj():
    """A thin, closed football emblem with an open seam and five lace bridges.

    Separate watertight pieces preserve the lace silhouette in monochrome and
    avoid material-dependent details in the player-colored results emblem.
    """
    upper = [(-1, 0), (-.73, -.035), (.73, -.035), (1, 0),
             (.72, .31), (.35, .46), (0, .50), (-.35, .46), (-.72, .31)]
    lower = [(x, -y) for x, y in reversed(upper)]
    # A 0.07-unit seam is cut out except where each vertical lace crosses it.
    upper = [(x, max(.035, y) if abs(x) < .99 else y) for x, y in upper]
    lower = [(x, min(-.035, y) if abs(x) < .99 else y) for x, y in lower]
    pieces = [upper, lower]
    pieces += [[(x-.025, -.14), (x+.025, -.14), (x+.025, .14), (x-.025, .14)]
               for x in (-.36, -.18, 0, .18, .36)]
    angle = math.radians(22)
    co, si = math.cos(angle), math.sin(angle)
    lines = ["# Blitz football. Original geometry; Y up, front +Z.", "o Blitz_Football_Emblem"]
    index = 1
    for polygon in pieces:
        area = sum(polygon[i][0]*polygon[(i+1) % len(polygon)][1] -
                   polygon[(i+1) % len(polygon)][0]*polygon[i][1] for i in range(len(polygon)))
        if area < 0:
            polygon = list(reversed(polygon))
        count = len(polygon)
        for depth in (.045, -.045):
            lines.extend(f"v {x*co-y*si:.6f} {x*si+y*co:.6f} {depth:.6f}" for x, y in polygon)
        lines.append("f " + " ".join(str(index+i) for i in range(count)))
        lines.append("f " + " ".join(str(index+count+i) for i in reversed(range(count))))
        for i in range(count):
            j = (i+1) % count
            lines.append(f"f {index+i} {index+count+i} {index+count+j} {index+j}")
        index += 2*count
    return "\n".join(lines) + "\n"


def checkerboard(size):
    image = Image.new("RGBA", size)
    image.putdata([(51, 56, 66, 255) if (x//8+y//8) % 2 else (38, 42, 51, 255)
                   for y in range(size[1]) for x in range(size[0])])
    return image


def preview_sheet(items, path):
    sheet = Image.new("RGB", (1120, 600), (18, 25, 39))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    for i, (title, source) in enumerate(items):
        x, y = (i % 4)*280, (i//4)*300
        draw.text((x+16, y+16), title, fill=(239, 242, 247), font=font)
        draw.text((x+16, y+41), f"{source.width} x {source.height} native", fill=(167, 182, 203), font=font)
        asset = source.convert("RGBA")
        native = checkerboard(asset.size)
        native.alpha_composite(asset)
        sheet.paste(native.convert("RGB"), (x+16, y+74))
        scale = min(220//asset.width, 150//asset.height)
        enlarged = asset.resize((asset.width*scale, asset.height*scale), Image.Resampling.NEAREST)
        panel = checkerboard(enlarged.size)
        panel.alpha_composite(enlarged)
        sheet.paste(panel.convert("RGB"), (x+16, y+128))
    sheet.save(path)


def prepare(render, package, output_dir):
    package.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(render) as image:
        portrait = native_rgba(image.resize((32, 32), Image.Resampling.LANCZOS))
    if portrait.getbbox() is None:
        raise ValueError("The portrait render is fully transparent")
    portrait.save(package/"portrait.png")
    flash = portrait.copy()
    flash.putdata([tuple(round(channel*.4+255*.6) for channel in pixel[:3]) + (255,)
                   if pixel[3] else pixel for pixel in portrait.get_flattened_data()])
    native_rgba(flash).save(package/"portrait_flash.png")
    for costume in range(4):helmet_icon(costume).save(package/f"stock_icon_{costume}.png")
    generate_css_nameplate("BLITZ", str(package/"nameplate.png"))
    visible_width = generate_1p_name_image("Blitz", str(package/"nameplate_singleplayer.png"))
    (package/"series_logo.obj").write_text(football_obj(), encoding="ascii")
    triangles, _ = series_logo.load_mesh(str(package))
    series_logo.render_css(triangles).save(package/"series_logo.png")
    series_logo.render_hud(triangles).save(package/"hud.png")
    block, _, logo_info = series_logo.build_logo(triangles)
    (output_dir/"series_logo_3d.bin").write_bytes(block)
    assets = {}
    for name in (*NATIVE_SIZES, "nameplate_singleplayer.png", "hud.png", "series_logo.obj"):
        path = package/name
        entry = {"bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        if path.suffix == ".png":
            with Image.open(path) as image:
                entry.update(size=list(image.size), mode=image.mode,
                             colors=len(image.getcolors(65536) or []))
                if name in NATIVE_SIZES and image.size != NATIVE_SIZES[name]:
                    raise AssertionError(f"Wrong native dimensions: {name}")
        assets[name] = entry
    report = dict(schema="blitz-identity-v1", assets=assets,
                  source="Saved Blitz native model portrait; original football vector/helmet pixel art; native font tools",
                  renderer_input_sha256=hashlib.sha256(render.read_bytes()).hexdigest(),
                  singleplayer_visible_width=visible_width,
                  logo=dict(logo_info, bytes=len(block)),
                  identity=dict(name="Blitz", working_uniform="Chicago Bears arcade home",
                                final_team_selected=True, custom_costume_variants=True,
                                team_costumes=["Chicago Bears","Miami Dolphins","San Francisco 49ers","Dallas Cowboys"],
                                stock_palettes="Four matching8x10 helmet palettes; shared CI4 silhouette"),
                  evidence="Offline art/export validation; emulator appearance is a separate gate")
    (output_dir/"identity-manifest.json").write_text(json.dumps(report, indent=2)+"\n")
    items = [(title, Image.open(package/name)) for title, name in
             (("CSS portrait", "portrait.png"), ("Selection flash", "portrait_flash.png"),
              ("Helmet stock", "stock_icon_0.png"), ("Football HUD", "hud.png"),
              ("CSS name", "nameplate.png"), ("Single-player name", "nameplate_singleplayer.png"),
              ("Football series", "series_logo.png"))]
    preview_sheet(items, output_dir/"identity-preview.png")
    for _, image in items:
        image.close()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", type=Path, required=True)
    parser.add_argument("--package", type=Path, default=PACKAGE)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.render.resolve(), args.package.resolve(), args.output_dir.resolve()), indent=2))


if __name__ == "__main__":
    main()
