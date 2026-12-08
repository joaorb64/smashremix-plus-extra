"""Nominal 60-tick companions and a legible fixed-camera tech-roll inspection."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_compatibility8_v1 as C


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', type=Path, required=True)
    parser.add_argument('--model-export', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh media review required')
    parent = json.loads((a.preview/'preview.json').read_bytes())
    package = ROOT/'extra_characters/Bomberman'
    if not parent['complete'] or C.inventory(package) != parent['source_inventory']:
        raise ValueError('Exact current complete eight-packet preview required')
    if any(sha(ROOT/n) != h for n,h in parent['helpers'].items()):
        raise ValueError('Parent geometry/decoder/renderer changed')
    a.output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-compatibility8-media-review-v1', complete=False,
        parent_sha256=sha(a.preview/'preview.json'), nominal_60_tick_GIFs=[],
        every_terminal_pose_displayed_for_one_review_sample=True,
        finite_GIF_repetition_is_presentation_only=True,
        GPU_or_actor_or_native_travel_acceptance=False, tech_side=[])
    for slot, row in parent['clips'].items():
        for view in row['views']:
            paths = sorted((a.preview/'frames'/slot/view).glob('*.png'))
            if len(paths) != row['frames']:
                raise ValueError('Complete parent PNG timeline required')
            frames = [Image.open(p).convert('RGB') for p in paths]
            durations = [(round((i+1)*100/60)-round(i*100/60))*10 for i in range(len(frames))]
            dest = a.output/(slot+'-'+view+'-nominal60.gif')
            frames[0].save(dest, save_all=True, append_images=frames[1:], duration=durations,
                           loop=0, optimize=False, disposal=2)
            with Image.open(dest) as saved:
                total = 0
                for index in range(saved.n_frames):
                    saved.seek(index)
                    total += saved.info['duration']
                if saved.n_frames != len(frames) or total != sum(durations):
                    raise ValueError('Nominal review GIF changed frame/timing domain')
            report['nominal_60_tick_GIFs'].append(dict(slot=slot,view=view,file=dest.name,
                sha256=sha(dest),frames=len(frames),duration_ms=total))
    R = C.R
    fighter = R.native_fighter(package)
    model = R.AnimatedModel(package, a.model_export, fighter, 0)
    sprites = R.AttachedSprites(package, fighter)
    meta = json.loads((package/'animation_sources.json').read_bytes())['compatibility']['COMPAT_061']
    decoded = R.FT.load(fighter,(package/'animations/COMPAT_061.bin').read_bytes(),flags=meta['flags'])
    poses = C.compatibility_poses(fighter,decoded)
    bounds = tuple(np.array(x) for x in parent['clips']['COMPAT_061']['fixed_per_clip_bounds']['side'])
    full = a.output/'tech-side-fixed-world-1024'
    full.mkdir()
    crops = []
    for tick,pose in enumerate(poses):
        geometry = model.geometry(pose,0,{})+sprites.geometry(pose,np.pi/2)
        image = R.PV.render(geometry,np.pi/2,1024,bounds)
        pixels = np.array(image)
        y,x = np.where(np.any(pixels != 58,axis=2))
        if not len(x):
            raise ValueError('Empty high-resolution body inspection')
        box = [max(0,int(x.min())-4),max(0,int(y.min())-4),
               min(image.width,int(x.max())+5),min(image.height,int(y.max())+5)]
        path = full/f'{tick:04d}.png'
        image.save(path)
        crops.append(image.crop(box))
        report['tech_side'].append(dict(tick=tick,full_world_image=str(path.relative_to(a.output)),
            sha256=sha(path),supplemental_crop_box=box))
    width = max(p.width for p in crops)+12
    height = max(p.height for p in crops)+46
    sheet = Image.new('RGB',(width*5,height*((len(crops)+4)//5)),(24,24,24))
    for tick,crop in enumerate(crops):
        left,top=(tick%5)*width,(tick//5)*height
        sheet.paste(crop,(left+(width-crop.width)//2,top+42))
        ImageDraw.Draw(sheet).text((left+4,top+4),f'TechF side tick{tick}',fill='white')
        ImageDraw.Draw(sheet).text((left+4,top+18),'Recentered anatomy crop',fill='white')
        ImageDraw.Draw(sheet).text((left+4,top+30),'Root path: see full PNG',fill='white')
    sheet.save(a.output/'tech-side-anatomy-allframes.png')
    if C.inventory(package) != parent['source_inventory']:
        raise ValueError('Media review changed source inputs')
    report.update(complete=True,helper_sha256=sha(__file__),
        tech_fixed_world_camera=bounds[0].tolist()+bounds[1].tolist(),
        supplemental_crops_recentered_without_resampling=True,
        primary_full_world_frames_keep_every_absolute_root_translation=True)
    (a.output/'review-media.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(complete=True,normal_GIFs=32,tech_world_frames=len(poses))),flush=True)


if __name__ == '__main__':
    main()
