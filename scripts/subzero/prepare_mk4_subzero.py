"""Adapt actual MK4 ninja diffuse colors using the user's MKX Klassic guide.

No source texture is resized or replaced by a flat fill. Yellow cloth/mask
pixels retain their original value/detail with a blue hue; skin/black are kept.
"""
from pathlib import Path
import argparse
import colorsys
import hashlib
import json
import sys
from PIL import Image
from PIL import ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.mk4_source import read_source


def adapt(image,filename):
    image=image.convert('RGBA');pixels=list(image.get_flattened_data());changed=0;eyes=0
    preserve_skin=filename.startswith(('Face','Bicep','Body')) or filename=='Hand (2).png'
    # These are actual MK4 atlas regions, inspected separately from the fitted
    # mesh. Hand (1) mixes skin with two triangular back-of-hand plates. Keep
    # its skin outside those plates; Hand (2) contains the palm, without gold.
    hand_mask=Image.new('1',image.size)
    if filename=='Hand (1).png':
        draw=ImageDraw.Draw(hand_mask)
        draw.polygon(((0,3),(27,12),(0,21)),fill=1)
        draw.polygon(((7,35),(30,44),(7,54)),fill=1)
    hand_pixels=list(hand_mask.get_flattened_data())
    result=[]
    for index,(r,g,b,a) in enumerate(pixels):
        original=(r,g,b,a)
        if not preserve_skin:
            hue,saturation,value=colorsys.rgb_to_hsv(r/255,g/255,b/255)
            # Whole costume atlases include orange/brown shadows as well as
            # bright yellow. A narrow yellow threshold leaves Scorpion flecks.
            costume=.015<=hue<=.215 and saturation>=.18
            if filename.startswith('Arm'):
                costume=.08<=hue<=.215 and saturation>=.24
            if filename=='Hand (1).png':
                costume=bool(hand_pixels[index]) and .015<=hue<=.215 and saturation>=.18
            if costume and value>.035:
                r,g,b=(round(channel*255) for channel in colorsys.hsv_to_rgb(.582,max(.62,saturation*.87),value*.78))
        if filename=='Face.png':
            x,y=index%image.width,index//image.width
            if 10<=x<=45 and 15<=y<=19 and min(r,g,b)>200:
                r,g,b=91,126,159;eyes+=1
        result.append((r,g,b,a));changed+=((r,g,b,a)!=original)
    output=Image.new('RGBA',image.size);output.putdata(result)
    return output,dict(changed_pixels=changed,eye_pixels=eyes,preserved_skin_material=preserve_skin)


def prepare(folder,output):
    source=read_source(folder);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    records=[];changes=[]
    for index,(material,path) in enumerate(source['maps'].items()):
        with Image.open(path) as original:image,change=adapt(original,path.name)
        changes.append(dict(source=path.name,**change))
        width,height=image.size;native_width=1<<(max(4,width)-1).bit_length();rows=4096//(native_width*2)
        for top in range(0,height,rows):
            bottom=min(top+rows,height);tile=Image.new('RGBA',(native_width,bottom-top))
            tile.paste(image.crop((0,top,width,bottom)),(0,0))
            for x in range(width,native_width):tile.paste(image.crop((width-1,top,width,bottom)),(x,0))
            filename=f'{index:02d}_{top:02d}.png';tile.save(output/filename)
            records.append(dict(material=material,source=path.name,
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_size=[width,height],top=top,bottom=bottom,
                native_size=list(tile.size),file=filename,rgba_sha256=hashlib.sha256(tile.tobytes()).hexdigest(),
                binary_alpha=set(tile.getchannel('A').tobytes())!={255}))
    report=dict(schema='subzero-mk4-blue-diffuse-v2',mesh_basis='Actual MK4 N64 Scorpion',
        guide='User-supplied MKX Mobile Klassic Sub-Zero; visual guide only, no mobile geometry imported',
        method='Original pixels/detail/dimensions; full gold/orange costume palette to blue, explicit mixed hand-armor mask, preserved face/torso/bicep/palm skin, two subdued eye pixels, lossless row splitting/padding',
        source_materials=len(source['maps']),tiles=records,adaptations=changes,no_downsample=True,
        texture_payload_bytes=sum(w*h*2 for w,h in (entry['native_size'] for entry in records)))
    (output/'textures.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(prepare(args.source,args.output),indent=2))
