"""Shape the R11 bomb's existing fuse vertices into a short wick and tapered flame."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import bomb_floor


# The flight DL consumes 522 consecutive N64 Vtx records in 18 batches.
# The 144 sphere triangles precede 12 shaft and 18 ember triangles.
WICK = 0xe0 + (144 * 3) * 16
END = WICK + (30 * 3) * 16
R12_BOMB = '906de777013b9be686f6a7cbd82529b4b250f0ccb74b41aee945d58ba768ffba'


def corners(short):
    """Yield position and vertex color for the original six-sided triangle order."""
    wick_ring = [(6, 0), (4, 6), (-2, 6), (-6, 0), (-4, -6), (4, -6)]
    fire_ring = [(8, 0), (4, 6), (-4, 6), (-8, 0), (-4, -6), (4, -6)]
    if short:
        stem = [(3, 0), (2, 3), (-2, 3), (-3, 0), (-2, -3), (2, -3)]
        base = [(7+x, 76, z) for x,z in stem]
        belly = [(9+x, 82, z) for x,z in [(5,0),(3,4),(-3,4),(-5,0),(-3,-4),(3,-4)]]
        tip = (12, 91, -1)
        low = [(x, 56, z) for x,z in stem]
        high = base
    else:
        low = [(x, 56, z) for x,z in wick_ring]
        high = [(x, 102, z) for x,z in wick_ring]
        base = [(x, 102, z) for x,z in fire_ring]
        belly = [(x, 120, z) for x,z in fire_ring]
        tip = (0, 120, 0)

    for i in range(6):
        j = (i + 1) % 6
        for pos in (low[i], low[j], high[j], low[i], high[j], high[i]):
            yield pos, (188, 153, 93) if short else (199, 166, 97)
    base_color = (246, 91, 21) if short else (255, 117, 8)
    belly_color = (255, 175, 34) if short else (255, 117, 8)
    cap_color = belly_color if short else (255, 214, 31)
    for i in range(6):
        j = (i + 1) % 6
        yield from ((base[i],base_color), (base[j],base_color), (belly[j],belly_color),
                    (base[i],base_color), (belly[j],belly_color), (belly[i],belly_color),
                    (tip, (255,238,137) if short else cap_color), (belly[i],cap_color), (belly[j],cap_color))


def reshape(raw, *, short):
    out = bytearray(raw)
    for i, (pos, color) in enumerate(corners(short)):
        off = WICK + i * 16
        struct.pack_into('>3h', out, off, *pos)
        struct.pack_into('>3B', out, off + 12, *color)
    return bytes(out)


def stage(raw):
    """Return the R12 packed item and its source-manifest wick metadata."""
    if bomb_floor.sha(raw) != bomb_floor.R10_BOMB or reshape(raw, short=False) != raw:
        raise ValueError('Expected the unchanged R11 sphere, shaft and flat-topped ember')
    new = reshape(raw, short=True)
    if bomb_floor.sha(new) != R12_BOMB:
        raise ValueError('Unexpected R12 packed wick')
    return new, dict(source_bomb_sha256=bomb_floor.R10_BOMB,
                     shaft_start=[0,56,0], shaft_end=[7,76,0], shaft_diameter=6,
                     shaft_tilt_degrees=round(math.degrees(math.atan2(7,20)),2),
                     flame_base=[7,76,0], flame_belly=[9,82,0], flame_tip=[12,91,-1],
                     old_wick_top=120, new_wick_top=91,
                     sphere_triangles=144, wick_triangles=12, flame_triangles=18)


def prior(raw):
    """Recover the exact R11 control from the revised item for source-only testing."""
    if bomb_floor.sha(raw) != R12_BOMB:
        raise ValueError('Expected the R12 wick')
    old = reshape(raw, short=False)
    if bomb_floor.sha(old) != bomb_floor.R10_BOMB:
        raise ValueError('Reconstruction did not yield the R11 source')
    return old


def preview(old, new, old_ground, new_ground, output, candidate_label='R12'):
    """Draw both packed items at identical scales using the observed grounded matrices."""
    import numpy as np
    from PIL import Image, ImageDraw
    from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF, PV, geometry
    from scripts.skellington.probe_entry_placement import unpack_matrix

    sheet = Image.new('RGB', (560, 370), (47, 47, 47))
    painter = ImageDraw.Draw(sheet)
    for idx, (raw, ground, label) in enumerate(((old, old_ground, 'R11'), (new, new_ground, candidate_label))):
        ptrs = MF.chain(raw, 0x40)
        triangles, _ = geometry(raw, ptrs, ptrs[ptrs[0x40] + 48])
        matrix = np.array(unpack_matrix(bytes.fromhex(ground['native_matrix']))).reshape(4,4).T
        normal = np.asarray(ground['normal'])
        world = []
        for xyz, *appearance in triangles:
            pts = xyz @ matrix[:3,:3].T + matrix[:3,3] - ground['floor']
            x = pts[:,0]*normal[1] - pts[:,1]*normal[0]
            world.append((np.column_stack((x, pts @ normal, pts[:,2])), *appearance))
        for size in (280, 58):
            low, high = np.array([-130.,-25.,-130.]), np.array([130.,235.,130.])
            image = PV.render(world, 0., size, (low, high))
            floor_y = round(235/260*(size-16)+8)
            pen = ImageDraw.Draw(image)
            pen.rectangle((0,floor_y,size,size), fill=(76,86,74))
            pen.line((0,floor_y,size,floor_y), fill=(180,200,168))
            x0, y0 = (idx * 280, 0) if size == 280 else (idx * 280 + 110, 309)
            sheet.paste(image, (x0,y0))
        painter.text((idx*280+10,9), label, fill='white')
        painter.text((idx*280+10,289), '25-pixel body', fill='white')
    sheet.save(output)


def capture(path, label):
    from tests.blitz_mips import symbols
    from tests.css_native_files import compiled_file_table
    from tests.test_css_preview_runtime import CssRom
    rom = CssRom(path / 'ssb64asm_extra.z64')
    build = json.loads((path / 'build.json').read_bytes())
    sym = path / 'symbols.log'
    sha = bomb_floor.sha(rom.data)
    if build['rom_sha256'] != sha or build['symbols_sha256'] != bomb_floor.sha(sym.read_bytes()):
        raise ValueError('Wick comparison requires a matched ROM and symbol capture')
    labels = symbols(sym)
    fighter = labels['Character.BOMBERMAN_character_struct']
    file = rom.word(fighter + 0x14)
    raw = bytes(compiled_file_table(rom)[file].extract('data'))
    if raw != (path / 'inputs/bomb.bin').read_bytes():
        raise ValueError('Native bomb File did not match the captured package')
    receipt = json.loads((path.parent / 'bomb-floor/floor.json').read_bytes())
    floor = receipt[label]
    if (not receipt['passed'] or floor['ROM_sha256'] != sha
            or floor['bomb_sha256'] != bomb_floor.sha(raw)):
        raise ValueError('Settled draw matrix belongs to another ROM or item')
    return raw, floor['observations']['settled'], dict(rom_sha256=sha, file=file, bomb_sha256=bomb_floor.sha(raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('baseline', 'capture', 'output'):
        parser.add_argument('--'+arg, type=Path, required=True)
    parser.add_argument('--candidate-label', choices=('R12','R13'), default='R12')
    args = parser.parse_args()
    old, old_ground, baseline = capture(args.baseline, 'R11')
    new, new_ground, candidate = capture(args.capture, args.candidate_label)
    expected, metadata = stage(old)
    if new != expected or prior(new) != old:
        raise ValueError('The compiled items differ beyond the reviewed fuse')
    keys = ('draw_width','support_ring_width','first_ring_distance','lowest_triangle_distance')
    if any(old_ground[k] != new_ground[k] for k in keys):
        raise ValueError('The grounded sphere footprint changed')
    args.output.mkdir(parents=True, exist_ok=False)
    image = 'wick-profile.png'
    preview(old, new, old_ground, new_ground, args.output/image, args.candidate_label)
    result = dict(passed=True, baseline=baseline, candidate=candidate, geometry=metadata,
                  grounded_footprint={k:new_ground[k] for k in keys}, preview=image,
                  view='Orthographic X/Y along -Z, registered on the observed floor. Detail and 25-pixel body scales.',
                  gameplay_capture=False)
    (args.output/'wick.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
