"""Derive native classic identity from its saved-source render, no painted proxy."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageEnhance


def write_identity(preview,output_dir):
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    source=Image.open(preview).convert('RGBA')
    if source.getchannel('A').getbbox() is None:raise ValueError('Classic identity render is fully transparent')
    portrait=source.resize((32,32),Image.Resampling.LANCZOS);portrait.save(output_dir/'portrait.png')
    flash=ImageEnhance.Brightness(portrait).enhance(1.35);flash.putalpha(portrait.getchannel('A'));flash.save(output_dir/'portrait_flash.png')
    small=source.resize((8,10),Image.Resampling.LANCZOS)
    stock=small.convert('RGB').quantize(colors=15,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).convert('RGBA')
    stock.putalpha(small.getchannel('A').point(lambda a:255 if a>=128 else 0));stock.save(output_dir/'stock_icon_0.png')
    opaque={p[:3] for p in stock.getdata() if p[3]}
    if len(opaque)>15:raise ValueError('Classic stock exceeds native CI4 opaque budget')
    report=dict(source_render_sha256=hashlib.sha256(Path(preview).read_bytes()).hexdigest(),source_variant='classic-11.11',
        files={p.name:dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),pixels=list(Image.open(p).size))
            for p in (output_dir/n for n in ('portrait.png','portrait_flash.png','stock_icon_0.png'))},
        stock_opaque_colors=len(opaque),stock_zero_reserved_for_transparency=True,live_gameplay_verified=False)
    (output_dir/'identity-source.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args();print(json.dumps(write_identity(args.preview,args.output_dir)))
