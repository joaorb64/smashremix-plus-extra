"""Build the seated bomb from R9's item, preserving its mesh and six blast lists."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


R9_BOMB = '1437b8a149460d208335515e09e53315cacfa0fb0abd28cd22a70813e4d4c61c'
R10_BOMB = '22ee7fe46df68fa52537a0f50fd7f78296de375b36165ca01060135b795f6a30'
R9_BOUNDS = (210, -106, -106, 106)
# ITAttributes stores top, center, bottom, half-width (unscaled world units).
# At scale 1.3125 the first latitude ring of the 60-unit sphere is 70.875
# below the origin. Its intersection with the floor gives a visible footprint.
BOUNDS = (168, 0, -70, 82)
GROUND_SCALE = 1.3125


def sha(data):
    return hashlib.sha256(data).hexdigest()


def with_ground_bounds(raw):
    if sha(raw) != R9_BOMB or struct.unpack_from('>4h', raw, 0x6a) != R9_BOUNDS:
        raise ValueError('Expected the R9 live bomb resource')
    out = bytearray(raw)
    struct.pack_into('>4h', out, 0x6a, *BOUNDS)
    return bytes(out)


def replace_once(source, previous, replacement):
    if source.count(previous) != 1:
        raise ValueError('Unexpected Bomberman item source near ' + previous[:80])
    return source.replace(previous, replacement)


def patch_special(source):
    source = replace_once(source, 'dw 0x1B000000 // translate + radians RPY + scale',
                          'dw 0x1C000000 // nGCMatrixKindTraRotRpyRSca')
    source = replace_once(source, 'constant FUSE_TICKS(180)', '''constant FUSE_TICKS(180)
    constant GROUNDED_SCALE_HI(0x3FA8) // 1.3125; seats the sphere on its first latitude ring''')
    # Map runs after main each tick. Set the draw scale on the contact frame
    # too, without issuing a second fuse tick or sizzle sound.
    source = replace_once(source, '''        jal 0x80173F54
        or a0, t0, r0
        _end:''', '''        jal 0x80173F54
        or a0, t0, r0
        lw t0, 0x18(sp)
        lw t2, 0x74(t0)
        lui t3, GROUNDED_SCALE_HI
        sw t3, 0x40(t2)
        sw t3, 0x44(t2)
        sw t3, 0x48(t2)
        _end:''')
    source = replace_once(source,
        'lui t3, 0x3FE0 // grounded body meets the -106 map bound', 'lui t3, GROUNDED_SCALE_HI')
    line = next(row for row in source.splitlines() if 'fuse_scales:; dw' in row)
    samples = [struct.pack('>f', 1.28 + .12 * math.sin(i * math.tau / 16)) for i in range(16)]
    source = replace_once(source, line, '    fuse_scales:; dw ' +
                          ', '.join('0x' + sample.hex().upper() for sample in samples))
    source = replace_once(source, '        lui t1, 0x430C //140 high: native bottom bound -106 starts above the floor',
        '''        lw t2, 0x84(s0)
        lw t2, 0x14C(t2)
        bnez t2, _drop_height
        lui t1, 0x430C // airborne placement retains its 140-unit offset
        lui t1, 0x4290 // grounded placement starts two units above the 70-unit bottom
        _drop_height:''')
    return source


def stage(package, output):
    raw = with_ground_bounds((package / 'bomb.bin').read_bytes())
    special = patch_special((package / 'BombermanSpecial.asm').read_text(encoding='utf-8')).encode()
    manifest = json.loads((package / 'source-manifest.json').read_bytes())
    bomb = manifest['bomb']
    fire = bomb['owned_Hero_fireball']
    bomb.update(sha256=sha(raw), playtest_map_bounds=list(BOUNDS), bytes=len(raw))
    fire.update(sha256=sha(raw), playtest_map_bounds=list(BOUNDS))
    bomb['floor_contact'] = dict(supersedes=R9_BOMB,
        item_transform_kind=28, grounded_scale=GROUND_SCALE, aerial_pulse=[1.16, 1.40],
        local_body_radius=60, grounded_support_ring_y=-54,
        map_bounds_order=['top', 'center', 'bottom', 'half_width'],
        matched_scale_diameter_ratio_to_R9=GROUND_SCALE,
        ground_spawn_height=72, air_spawn_height=140)
    manifest['files'].update({'bomb.bin': sha(raw), 'BombermanSpecial.asm': sha(special)})
    output.mkdir(parents=True, exist_ok=False)
    (output / 'bomb.bin').write_bytes(raw)
    (output / 'BombermanSpecial.asm').write_bytes(special)
    (output / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n',
                                                  encoding='utf-8', newline='\n')
    print(json.dumps(dict(output=str(output), bomb=sha(raw), special=sha(special),
                          bounds=BOUNDS, grounded_scale=GROUND_SCALE)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    stage(args.package, args.output)
