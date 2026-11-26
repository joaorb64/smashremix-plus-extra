"""Lossless original-pixel tiles/padding for native RGBA16 TMEM; no resize."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.mk4_source import read_source


def prepare(folder,output):
    source=read_source(folder);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    records=[]
    for index,(name,path) in enumerate(source['maps'].items()):
        with Image.open(path) as im:image=im.convert('RGBA')
        width,height=image.size;native_width=1<<(max(4,width)-1).bit_length()
        rows=4096//(native_width*2)
        for top in range(0,height,rows):
            bottom=min(top+rows,height);tile=Image.new('RGBA',(native_width,bottom-top))
            tile.paste(image.crop((0,top,width,bottom)),(0,0))
            # Extend the final source column into padding. UVs still address
            # only the original pixel width, matching original edge clamping.
            for x in range(width,native_width):tile.paste(image.crop((width-1,top,width,bottom)),(x,0))
            filename=f'{index:02d}_{top:02d}.png';tile.save(output/filename)
            records.append(dict(material=name,source=path.name,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                source_size=[width,height],top=top,bottom=bottom,native_size=list(tile.size),file=filename,
                rgba_sha256=hashlib.sha256(tile.tobytes()).hexdigest(),binary_alpha=set(tile.getchannel('A').tobytes())!={255}))
    report=dict(schema='scorpion-mk4-native-diffuse-v1',method='Original RGBA pixels; lossless row split and repeated edge column padding; UV clipping',
        source_materials=len(source['maps']),tiles=records,no_downsample=True)
    (output/'textures.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();prepare(a.source,a.output)
