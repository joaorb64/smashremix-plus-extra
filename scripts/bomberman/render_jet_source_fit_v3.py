"""Complete sprite-inclusive Jet prop study on immutable current native inputs."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R
from scripts.bomberman.render_jet_textured_diagnostic_v2 import source_tris as source_tris_unlit
from scripts.bomberman.inspect_jet_demo_hierarchies_v3 import local



def source_tris(component, texture, frames, tick, images, materials):
    output = source_tris_unlit(component, texture, frames, tick, images)
    if not materials['passed'] or (len(output), len(materials['triangles'])) != (120, 120):
        raise ValueError('Exact all120 source-program ledger required')
    result = []
    for tri, record in zip(output, materials['triangles']):
        program = materials['programs'][record['program']]
        color = lambda word: np.array([(word >> shift) & 255 for shift in (24, 16, 8)], float) / 255
        normals = np.array([c['signed_normal'] for c in record['corners']], float)
        lengths = np.linalg.norm(normals, axis=1)
        if np.any(lengths < 1e-8):
            raise ValueError('Unexpected zero source normal')
        normals /= lengths[:, None]
        fit_matrix = local(frames[tick][0], component['transform_program'])
        normals = (np.linalg.inv(fit_matrix[:3, :3]).T @ normals.T).T
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        shading = (tuple(program['combiner']), np.ones(4), np.ones(4), True,
            color(program['VTX_light2_words'][0]), color(program['VTX_ambient3_words'][0]))
        result.append((*tri[:6], (normals, tri[6][1]), tri[7], shading, *tri[9:]))
    return result

def inventory(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in path.rglob('*') if p.is_file()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--decoded', type=Path, required=True)
    p.add_argument('--geometry', type=Path, required=True)
    p.add_argument('--textures', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--materials', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh uninstalled study required')
    before = inventory(a.package)
    fighter = R.native_fighter(a.package)
    model = R.AnimatedModel(a.package, a.decoded, fighter, 0)
    events = R.VisualEvents(a.package)
    sprites = R.AttachedSprites(a.package, fighter)
    clips = R.clip_data(a.package, fighter, ['IDLE', 'USP_AIR', 'USP_GROUND'])
    if clips['USP_AIR'][0]['sha256'] != clips['USP_GROUND'][0]['sha256']:
        raise ValueError('Ground/air pose-sharing domain differs')
    for tick, (air, ground) in enumerate(zip(clips['USP_AIR'][1], clips['USP_GROUND'][1])):
        if any(not np.array_equal(x, y) for x, y in zip(air, ground)) or events.state('USP_AIR', tick) != events.state('USP_GROUND', tick):
            raise ValueError('Ground/air actual matrices or visual events differ')
    g = json.loads((a.geometry / 'geometry.json').read_bytes())
    t = json.loads((a.textures / 'textures.json').read_bytes())
    if not g['passed'] or not t['passed'] or g['decoded_bank_sha256'] != t['decoded_bank_sha256']:
        raise ValueError('Matching qualified source bank required')
    component, texture = g['components'][2], t['components'][2]
    if component['component'] != 2 or len(component['nodes']) != 1 or texture['instance_triangles'] != 120:
        raise ValueError('Exact original120-triangle single-root component required')
    images = {}
    for rec in texture['textures']:
        image = a.textures / 'component2' / (rec['name'] + '.png')
        if hashlib.sha256(image.read_bytes()).hexdigest() != rec['decoded_PNG_sha256']:
            raise ValueError('Original prop image changed')
        images[rec['name']] = np.asarray(Image.open(image).convert('RGBA')).astype(float)
    materials = json.loads(a.materials.read_bytes())
    if materials['source_bank_sha256'] != t['decoded_bank_sha256']:
        raise ValueError('Source material bank identity differs')
    transform = [0., 0., -20., -90., 0., 0., 1.4, 1.4, 1.4]
    prop = source_tris(component, texture, np.array([[transform]]), 0, images, materials)
    a.output.mkdir(parents=True)

    def geometry(slot, tick, source):
        pose = clips[slot][1][tick]
        face, parts = events.state(slot, tick)
        if not source:
            return model.geometry(pose, face, parts)
        # Base torso0 contains the preserved body without the authored pods.
        # The prop is present only while the existing Jet event selects1 or2.
        active = parts.get(2) in (1, 2)
        parts = dict(parts)
        if active:
            parts[2] = 0
        output = model.geometry(pose, face, parts)
        if active:
            matrix = pose[0][2]
            for tri in prop:
                points = (matrix @ np.column_stack([tri[0], np.ones(3)]).T).T[:, :3]
                normal_matrix = np.linalg.inv(matrix[:3, :3]).T
                normals = (normal_matrix @ tri[6][0].T).T
                normals /= np.linalg.norm(normals, axis=1)[:, None]
                output.append((points, *tri[1:6], (normals, tri[6][1]), *tri[7:]))
        return output

    views = [('front', 0.), ('quarter', math.pi / 4), ('side', math.pi / 2), ('back', math.pi)]
    selected = [('IDLE', 0), ('USP_AIR', 0), ('USP_AIR', 8), ('USP_AIR', 24), ('USP_AIR', 35), ('USP_AIR', 51)]
    sheet = Image.new('RGB', (8 * 160, len(selected) * 184), (25, 25, 25))
    rows = []
    for y, (slot, tick) in enumerate(selected):
        for col, (view, yaw) in enumerate(views):
            attached = sprites.geometry(clips[slot][1][tick], yaw)
            old, new = geometry(slot, tick, False) + attached, geometry(slot, tick, True) + attached
            bounds = R.square_bounds(*R.PV.bounds_of(old + new, yaw, 0.))
            for study, tris in enumerate((old, new)):
                image = R.PV.render(tris, yaw, 160, bounds)
                plate = Image.new('RGB', (160, 184), (25, 25, 25))
                plate.paste(image, (0, 24))
                label = 'original-prop fit' if study else 'current approximation'
                ImageDraw.Draw(plate).text((3, 3), label, fill='white')
                ImageDraw.Draw(plate).text((3, 13), f'{slot} {tick} {view}', fill='white')
                sheet.paste(plate, ((col * 2 + study) * 160, y * 184))
        rows.append(dict(slot=slot, tick=tick, existing_parts=events.state(slot, tick)[1]))
    sheet.save(a.output / 'whole-source-prop-fit.png')
    for slot in ['USP_AIR']:
        all_frames = [[geometry(slot, tick, source) for tick in range(len(clips[slot][1]))] for source in (False, True)]
        for view, yaw in [('front', 0.), ('side', math.pi / 2)]:
            view_frames = [[frame + sprites.geometry(clips[slot][1][tick], yaw) for tick, frame in enumerate(variant)] for variant in all_frames]
            flat = [tri for variant in view_frames for frame in variant for tri in frame]
            bounds = R.square_bounds(*R.PV.bounds_of(flat, yaw, 0.))
            frames = []
            for tick in range(len(clips[slot][1])):
                plate = Image.new('RGB', (2 * 224, 248), (25, 25, 25))
                for source in (0, 1):
                    plate.paste(R.PV.render(view_frames[source][tick], yaw, 224, bounds), (source * 224, 24))
                draw = ImageDraw.Draw(plate)
                draw.text((3, 3), f'current {slot} tick{tick} {view}', fill='white')
                draw.text((227, 3), 'source prop; UNINSTALLED FIT', fill='white')
                frames.append(plate)
            frames[0].save(a.output / f'{slot}-{view}.gif', save_all=True, append_images=frames[1:],
                duration=[30 if i % 3 != 2 else 40 for i in range(len(frames))], loop=0, disposal=2)
            R.board(frames, columns=8, width=224).save(a.output / f'{slot}-{view}-every-frame.png')
    if before != inventory(a.package):
        raise ValueError('Canonical package changed during uninstalled study')
    report = dict(schema='Bomberman-sprite-complete-original-JetQuick-component2-fit-v3', installed=False,
        source_material_ledger_sha256=hashlib.sha256(a.materials.read_bytes()).hexdigest(),
        source_prop_triangles=120, source_to_torso_TRS=transform,
        source_pivot_not_recentered=True, proper_axis_rotation_no_mirror_or_nonuniform_scale=True,
        package265_RAW_unchanged=len(before) == 265, package_inputs=before,
        original_gloves_and_ornament_attached_sprites_in_all_views=True,
        full_USP_AIR_53_pose_movies=True, USP_GROUND_pose_and_event_alias_exact=True,
        selected_rows=rows, clips={slot: dict(integer_poses=len(clips[slot][1]), sha256=clips[slot][0]['sha256'])
            for slot in ['USP_AIR', 'USP_GROUND']}, review_playback_fps=30, native_pose_tick_rate=60,
        limits=['Authored placement on current torso; original gameplay attachment not proven.',
            'Source light2/ambient3 colors with diagnostic camera light; source light1 runtime/directions not measured. No original Hero or native Smash shading acceptance.',
            'Existing approximation exhaust omitted on source study; body/rig/actions/events unchanged.',
            'No export, installed model, physics, native GPU or live gameplay acceptance.'])
    (a.output / 'fit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'package_inputs'}), flush=True)


if __name__ == '__main__':
    main()
