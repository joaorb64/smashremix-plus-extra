"""Lightweight packed-geometry scale plate; no native actor or GPU execution."""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_preview as R
from scripts.bomberman import hurt_audio_contract_v1 as H


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bounds(triangles):
    p = np.concatenate(triangles)
    return dict(low=p.min(0).tolist(), high=p.max(0).tolist(),
                extent=np.ptp(p, axis=0).tolist(),
                maximum_radius_from_origin=float(np.linalg.norm(p, axis=1).max()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ROOT/'extra_characters/Bomberman')
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    if a.output.exists():
        raise ValueError('Fresh scale diagnostic required')
    package = a.package.resolve()
    before = H.inventory(package)
    fighter = R.native_fighter(package)
    _, poses = R.clip_data(package, fighter, {'IDLE'})['IDLE']
    face, parts = R.VisualEvents(package).state('IDLE', 0)
    if parts:
        raise ValueError('Explicit alternate-part resolution required for this Idle')
    detail = fighter.details['hi']
    geo, _ = R.MF.decode_model(fighter, detail['joints'], detail['mobjs'],
                              [(j.index, j.dl) for j in detail['joints']])
    # Each corner retains its VTX-load owner, which can differ from its draw joint.
    body = [np.array([(poses[0][0][c[0]] @ np.r_[c[1], 1])[:3]
                      for c in tri.corners]) for tri in geo.tris]
    sprites = [t[0] for t in R.AttachedSprites(package, fighter).geometry(poses[0], 0.)]
    raw = (package/'bomb.bin').read_bytes()
    ptrs = R.MF.chain(raw, 0x40)
    descriptor = ptrs[0x40]
    for offset, identity in ((descriptor, 0), (descriptor+44, 1)):
        row = struct.unpack_from('>II9f', raw, offset)
        if row[0] != identity or row[2:] != (0., 0., 0., 0., 0., 0., 1., 1., 1.):
            raise ValueError('Actual Item wrapper/child transform is not identity')
        if identity == 0 and row[1] != 0:
            raise ValueError('Disposable parent unexpectedly draws geometry')
    if struct.unpack_from('>I', raw, descriptor+88)[0] != 0x12:
        raise ValueError('Actual two-descriptor Item tree sentinel differs')
    layout = (package/'bomb_fx_layout.asm').read_text(encoding='utf-8')
    for key, expected in [('RESOURCE_BYTES', len(raw)), ('VISUAL_TICKS', 18),
                          ('DAMAGE_TICKS', 3), ('ACTIVE_RADIUS', 220)]:
        found = re.findall(r'constant '+key+r'\((0x[0-9A-Fa-f]+|\d+)\)', layout)
        if len(found) != 1 or int(found[0], 0) != expected:
            raise ValueError('Actual layout constant differs: '+key)
    offsets = {int(k): int(v, 16) for k, v in
               re.findall(r'constant PHASE(\d+)_DL\(0x([0-9A-Fa-f]+)\)', layout)}
    if set(offsets) != set(range(6)):
        raise ValueError('Actual six-phase layout required')
    subject = SimpleNamespace(char=raw, char_int=ptrs)
    def item(dl):
        g, _ = R.MF.decode_model(subject, [], {}, [(0, dl)])
        return [np.array([c[1] for c in tri.corners], dtype=float) for tri in g.tris]
    bomb = item(ptrs[descriptor+48])
    phase0, phase2 = item(offsets[0]), item(offsets[2])
    if len(phase0) != 216 or len(phase2) != 216:
        raise ValueError('Actual96-core/120-outer phase geometry required')
    groups = [('Idle mesh + sprite quads', body+sprites), ('Bomb prop', bomb),
              ('Active blast / ages0-2', phase0), ('Fading blast / ages8-12', phase2)]
    measurements = {name: bounds(tris) for name, tris in groups}
    a.output.mkdir(parents=True)
    scale, column, origin_y = .7, 350, 340
    image = Image.new('RGB', (4*column, 630), '#181c23')
    draw = ImageDraw.Draw(image)
    font_path = Path('C:/Windows/Fonts/segoeui.ttf')
    font = ImageFont.truetype(str(font_path), 17) if font_path.exists() else ImageFont.load_default()
    small = ImageFont.truetype(str(font_path), 14) if font_path.exists() else ImageFont.load_default()
    draw.text((20, 12), 'Bomberman: packed geometry at one common scale', font=font, fill='white')
    draw.text((20, 40), 'XY projection | declared player/Item scale1 | model origins retained | no stage clipping', font=small, fill='#bcc5d3')
    for i, (name, tris) in enumerate(groups):
        cx = column*(i+.5)
        datum = bounds(body)['low'][1] if i == 0 else 0
        line_y = origin_y-scale*datum
        draw.line((i*column+8, line_y, (i+1)*column-8, line_y), fill='#596575')
        draw.text((i*column+14, 105), 'Line: mesh foot datum' if i == 0 else 'Line: Item origin datum Y0', font=small, fill='#bcc5d3')
        for tri in (body if i == 0 else tris):
            p = [(cx+scale*x, origin_y-scale*y) for x, y, z in tri]
            draw.polygon(p, fill=('#aebcca' if i == 0 else '#dcc49a'), outline=None)
        if i == 0:
            for tri in sprites:
                p = [(cx+scale*x, origin_y-scale*y) for x, y, z in tri]
                draw.line(p+[p[0]], fill='#67d8e8', width=2)
        b = measurements[name]
        draw.text((i*column+14, 75), name, font=font, fill='white')
        draw.text((i*column+14, 518), f"W {b['extent'][0]:.2f} / H {b['extent'][1]:.2f} units", font=small, fill='#bcc5d3')
    draw.text((20, 550), 'Neutral silhouettes show size only. Cyan: three attached sprite quads, including transparent margins.', font=small, fill='#bcc5d3')
    draw.text((20, 575), 'Separate datums are not native ground or actor placement. Phase0 damages for3 updates (50ms); blast18 updates (300ms).', font=small, fill='#bcc5d3')
    mesh_height = bounds(body)['extent'][1]
    draw.text((20, 600), f'Mesh height {mesh_height:.2f}: active diameter {440/mesh_height:.2f}x / harmless tail {484/mesh_height:.2f}x. No native Size or GPU proof.', font=small, fill='#bcc5d3')
    path = a.output/'packed-fireball-common-scale.png'
    image.save(path)
    if H.inventory(package) != before:
        raise ValueError('Read-only scale analysis changed source')
    height = measurements[groups[0][0]]['extent'][1]
    result = dict(schema='bomberman-packed-fireball-scale-diagnostic-v1', completed=True,
        source_package_RAW=before, helper_sha256=sha(Path(__file__).read_bytes()),
        pose=dict(action='IDLE', clock=0, face=face, active_parts=parts),
        body_triangles=len(body), attached_sprite_triangles=len(sprites), mesh_only=bounds(body),
        measurements=measurements, pixels_per_unit=scale, projection_axes=['X', 'Y'],
        player_scale=dict(value=1, authority='Declared model-space comparison; no captured actor Size'),
        item_scale=dict(value=1, authority='Identity wrapper/child descriptors; native actor scale not measured'),
        same_item_origin_for_all_phases=True, reference_line='Model origin; not native ground or contact placement',
        actual_default_DL_joint_indices=[j.index for j in detail['joints'] if j.dl is not None],
        default_selection='Actual default joint DLs; no visual-event override',
        transform_scope='Owner-local VTX transformed once by its actual Idle hierarchy; sprite helper already applies attachment',
        sprite_bounds_scope='Complete quads including transparent margins; not anatomical or opaque-pixel height',
        nominal_radii=dict(active=220, harmless_tail=242),
        nominal_diameter_to_sprite_inclusive_height=dict(active=440/height, harmless_tail=484/height),
        nominal_diameter_to_mesh_height=dict(active=440/mesh_height, harmless_tail=484/mesh_height),
        output_sha256=sha(path.read_bytes()), package_unchanged=True,
        native_actor_placement_or_GPU_style_or_contact_or_gameplay_accepted=False)
    (a.output/'scale.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(dict(completed=True, body_triangles=len(body), sprite_inclusive_height=height,
                         nominal_diameter_to_height=result['nominal_diameter_to_sprite_inclusive_height'])))


if __name__ == '__main__':
    main()
