"""Build complete family overview boards from the packed198 motion audit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--preview', type=Path, required=True)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh audit overview required')
    manifest = json.loads((args.preview/'manifest.json').read_bytes())
    if manifest['rendered_frames'] != sum(row['frames']*2 for row in manifest['clips'].values()):
        raise ValueError('Complete packed198 render required')
    bound = set(re.findall(r'File\.BOMBERMAN_ANIM_(\w+)', (args.package/'main.asm').read_text()))
    args.output.mkdir(parents=True)
    rows = []
    boards = []
    clips = sorted(manifest['clips'])
    for page, start in enumerate(range(0, len(clips), 18), 1):
        group = clips[start:start+18]
        sheet = Image.new('RGB', (1056, len(group)*122+28), (20, 20, 20))
        draw = ImageDraw.Draw(sheet)
        draw.text((5, 5), f'Bomberman packed motion audit {page}: start / third / two-thirds / end, front + side', fill='white')
        for line, slot in enumerate(group):
            meta = manifest['clips'][slot]
            y = 28+line*122
            draw.text((5, y+4), slot, fill='white')
            draw.text((5, y+20), f'{meta["frames"]}f; bound={slot in bound}', fill=(180, 200, 200))
            unique_poses = {}
            for column, view in enumerate(('front', 'side')):
                paths = sorted((args.preview/'frames'/slot/view).glob('*.png'))
                if len(paths) != meta['frames']:
                    raise ValueError('Missing raw motion ticks: '+slot)
                picks = [0, (len(paths)-1)//3, 2*(len(paths)-1)//3, len(paths)-1]
                pose_hashes = []
                for path in paths:
                    with Image.open(path) as image:
                        pose_hashes.append(hashlib.sha256(image.crop((0, 30, image.width, image.height)).tobytes()).hexdigest())
                unique_poses[view] = len(set(pose_hashes))
                for index, pick in enumerate(picks):
                    with Image.open(paths[pick]) as image:
                        thumb = image.resize((96, 118), Image.Resampling.LANCZOS)
                    x = 160+(column*4+index)*110
                    sheet.paste(thumb, (x, y))
                    draw.text((x+82, y+2), str(pick), fill='white')
            if start+line == 0:
                rows = []
            rows.append(dict(slot=slot, frames=meta['frames'], bound=slot in bound,
                loop=meta['source_loop'], animation_sha256=meta['animation_sha256'],
                unique_pose_frames=unique_poses, board=page))
        target = args.output/f'overview-{page:02d}.png'
        sheet.save(target)
        boards.append(target.name)
    report = dict(schema='bomberman-packed198-artistic-audit-overview-v1',
        clips=len(clips), reachable_bound_clips=len(bound), rendered_clips=len(clips),
        rendered_view_frames=manifest['rendered_frames'], boards=boards, rows=rows,
        review_scope='All reachable resources rendered at60Hz; overview boards supplement complete per-frame GIFs/PNGs',
        native_actor_or_GPU_or_gameplay=False)
    (args.output/'overview.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(clips=len(clips), boards=len(boards), reachable=len(bound))), flush=True)


if __name__ == '__main__':
    main()
