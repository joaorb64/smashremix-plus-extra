"""One-time native identity assets from the model portrait and bow-tie vector.

Render the portrait with render_identity.py first. This helper uses the locked
Pillow/native logo tools and does not modify the Blender source or build ROMs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.character import series_logo

PACKAGE = ROOT / 'extra_characters/Skellington'

# One silhouette serves the HUD, CSS and the lit, rotating results emblem.
BOW_TIE = [(-1, .48), (-.65, .29), (-.28, .20), (-.13, .25),
           (-.18, .58), (-.03, .46), (.03, .46), (.18, .58),
           (.13, .25), (.28, .20), (.65, .29), (1, .48),
           (.78, .02), (.64, .10), (.52, -.14), (.38, -.05),
           (.22, -.24), (.10, -.09), (0, -.16), (-.10, -.09),
           (-.22, -.24), (-.38, -.05), (-.52, -.14), (-.64, .10),
           (-.78, .02)]


def native_rgba(image):
    """Preview exactly the alpha/5-bit color that RGBA5551 will preserve."""
    image = image.convert('RGBA')
    result = Image.new('RGBA', image.size)
    result.putdata([tuple((c >> 3) * 255 // 31 for c in pixel[:3]) + (255,)
                    if pixel[3] >= 128 else (0, 0, 0, 0)
                    for y in range(image.height) for x in range(image.width)
                    for pixel in (image.getpixel((x, y)),)])
    return result


def bow_tie_obj():
    outline = list(reversed(BOW_TIE))  # positive front normal (+Z)
    lines = ['# Skellington bat bow tie. Y up, front +Z; thin solid extrusion.',
             'o Skellington_Bat_Bow_Tie']
    for depth in (.035, -.035):
        lines.extend(f'v {x:.5f} {y:.5f} {depth:.5f}' for x, y in outline)
    count = len(outline)
    lines.append('f ' + ' '.join(str(i+1) for i in range(count)))
    lines.append('f ' + ' '.join(str(i+count+1) for i in reversed(range(count))))
    for index in range(count):
        next_index = (index + 1) % count
        lines.append(f'f {index+1} {index+count+1} {next_index+count+1} {next_index+1}')
    return '\n'.join(lines) + '\n'


def skull_icon():
    # Deliberate 8x10 pixel art: round skull, oversized black sockets, narrow
    # nose and stitched smile. Three visible colors plus transparent background.
    rows = ('..mmmm..', '.mhhhhm.', 'mhhhhhhm', 'mhxxhxxm', 'mhxxhxxm',
            'mhhhxhhm', '.mhhhhm.', '.mxhxxm.', '..mmmm..', '.mm..mm.')
    palette = {'.': (0, 0, 0, 0), 'm': (165, 162, 148, 255),
               'h': (239, 235, 214, 255), 'x': (16, 16, 16, 255)}
    icon = Image.new('RGBA', (8, 10))
    icon.putdata([palette[value] for row in rows for value in row])
    return native_rgba(icon)


def checkerboard(size):
    image = Image.new('RGBA', size)
    pixels = image.load()
    for y in range(size[1]):
        for x in range(size[0]):
            gray = 44 if (x//8+y//8) % 2 else 58
            pixels[x, y] = (gray, gray, gray, 255)
    return image


def preview_sheet(items, destination):
    sheet = Image.new('RGB', (960, 416), (25, 29, 35))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for index, (title, asset) in enumerate(items):
        x, y = (index % 4)*240, (index//4)*208
        draw.text((x+12, y+10), title, font=font, fill=(239, 239, 232))
        draw.text((x+12, y+32), f'{asset.width} x {asset.height} native', font=font,
                  fill=(166, 176, 188))
        asset = asset.convert('RGBA')
        native = checkerboard(asset.size)
        native.alpha_composite(asset)
        sheet.paste(native.convert('RGB'), (x+14, y+62))
        scale = min(144//asset.width, 132//asset.height)
        enlarged = asset.resize((asset.width*scale, asset.height*scale), Image.Resampling.NEAREST)
        background = checkerboard(enlarged.size)
        background.alpha_composite(enlarged)
        sheet.paste(background.convert('RGB'), (x+82, y+62))
    sheet.save(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    portrait = native_rgba(Image.open(args.render).convert('RGBA').resize(
        (32, 32), Image.Resampling.LANCZOS))
    portrait.save(PACKAGE/'portrait.png')
    flash = portrait.copy()
    flash.putdata([tuple(round(c*.4+255*.6) for c in pixel[:3]) + (255,)
                   if pixel[3] else pixel
                   for y in range(portrait.height) for x in range(portrait.width)
                   for pixel in (portrait.getpixel((x, y)),)])
    native_rgba(flash).save(PACKAGE/'portrait_flash.png')
    skull_icon().save(PACKAGE/'stock_icon_0.png')
    (PACKAGE/'series_logo.obj').write_text(bow_tie_obj(), encoding='ascii')
    triangles, _ = series_logo.load_mesh(str(PACKAGE))
    css = series_logo.render_css(triangles)
    hud = series_logo.render_hud(triangles)
    css.save(args.output_dir/'series_logo.png')
    hud.save(args.output_dir/'hud.png')
    block, _, info = series_logo.build_logo(triangles)
    (args.output_dir/'series_logo_3d.bin').write_bytes(block)
    assets = {}
    for name in ('portrait.png', 'portrait_flash.png', 'stock_icon_0.png', 'series_logo.obj'):
        path = PACKAGE/name
        entry = dict(bytes=path.stat().st_size,
                     sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        if path.suffix == '.png':
            image = Image.open(path)
            entry.update(size=list(image.size), colors=len(image.getcolors(1024) or []))
        assets[name] = entry
    report = dict(assets=assets, logo=dict(info, bytes=len(block)),
                  renderer_input_sha256=hashlib.sha256(args.render.read_bytes()).hexdigest(),
                  source='Existing Skellington model portrait + original bat bow-tie vector/pixel icon',
                  custom_costume_variants=False, stock_palettes='same white skull for six existing costume slots')
    (args.output_dir/'identity-manifest.json').write_text(json.dumps(report, indent=2)+'\n')
    items = [('Face portrait', portrait), ('Selection flash', Image.open(PACKAGE/'portrait_flash.png')),
             ('Stock skull', Image.open(PACKAGE/'stock_icon_0.png')), ('HUD bat bow tie', hud),
             ('CSS bat bow tie', Image.merge('RGBA', (css, css, css, css.point(lambda v: 255))))]
    preview_sheet(items, args.output_dir/'identity-preview.png')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
