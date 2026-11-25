"""Make a labeled GIF from an existing character render manifest (Pillow only).

This assembles real rendered frames; it adds no poses, projectiles or physics.
Keep output GIFs and the accompanying provenance in ignored artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(size):
    path=Path('C:/Windows/Fonts/segoeui.ttf')
    return ImageFont.truetype(str(path),size) if path.is_file() else ImageFont.load_default()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--clip',required=True)
    parser.add_argument('--title',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-fps',type=float,default=60)
    parser.add_argument('--speed',type=float,default=1)
    args=parser.parse_args()
    if args.source_fps<=0 or args.speed<=0:raise ValueError('FPS and speed must be positive')
    manifest=json.loads(args.manifest.read_text(encoding='utf-8-sig'))
    records=manifest if isinstance(manifest,list) else manifest['records']
    records=[row for row in records if args.clip in (row.get('stem'),row.get('slot'),row.get('action'))]
    records=sorted(records,key=lambda row:row['frame'])
    if len(records)<2:raise ValueError('An animation needs at least two rendered frames')
    if len({row['frame'] for row in records})!=len(records):
        raise ValueError('Choose one camera/clip per GIF; duplicate source frames found')
    frames=[];sources=[]
    for row in records:
        path=Path(row.get('image',row.get('path','')))
        with Image.open(path) as image:
            image=image.convert('RGBA')
            width,height=image.size
            canvas=Image.new('RGB',(max(420,width),height+91),(17,23,36))
            canvas.paste(image,((canvas.width-width)//2,53),image)
        draw=ImageDraw.Draw(canvas)
        draw.text((18,12),args.title,font=font(21),fill=(241,245,252))
        label='Animation render | in-game test pending'
        if args.speed!=1:label+=f' | {args.speed:g}x'
        draw.text((18,canvas.height-27),label,font=font(13),fill=(163,183,208))
        frames.append(canvas)
        sources.append(dict(frame=row['frame'],path=str(path.resolve()),
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    # One palette for the entire loop avoids per-frame color flicker.
    palette_source=Image.new('RGB',(frames[0].width*min(8,len(frames)),frames[0].height))
    for index in range(min(8,len(frames))):
        palette_source.paste(frames[round(index*(len(frames)-1)/max(1,min(8,len(frames))-1))],
                             (index*frames[0].width,0))
    palette=palette_source.quantize(colors=224)
    indexed=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames]
    ticks=[float(row['frame']) for row in records]
    boundaries=[round((tick-ticks[0])*100/args.source_fps/args.speed)*10 for tick in ticks]
    durations=[max(10,b-a) for a,b in zip(boundaries,boundaries[1:])]
    durations.append(450)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    indexed[0].save(args.output,save_all=True,append_images=indexed[1:],duration=durations,
                    loop=0,disposal=2,optimize=False)
    with Image.open(args.output) as check:
        if check.n_frames<2:raise ValueError('GIF contains no visible motion')
        count=check.n_frames
    report=dict(title=args.title,clip=args.clip,frames=count,source_fps=args.source_fps,
                speed=args.speed,gameplay_evidence=False,source_manifest=str(args.manifest.resolve()),
                source_manifest_sha256=hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
                gif_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),sources=sources)
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    # A contact sheet is convenient for checking silhouette and framing.
    choices=sorted({round(index*(len(frames)-1)/5) for index in range(6)})
    thumbs=[]
    for index in choices:
        thumb=frames[index].copy();thumb.thumbnail((210,240));thumbs.append(thumb)
    sheet=Image.new('RGB',(210*len(thumbs),240),(17,23,36))
    for index,thumb in enumerate(thumbs):sheet.paste(thumb,(index*210,0))
    sheet.save(args.output.with_suffix('.sheet.png'))
    print(json.dumps(dict(output=str(args.output.resolve()),frames=count,bytes=args.output.stat().st_size)))


if __name__=='__main__':main()
