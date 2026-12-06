"""Derive final-sized interface art from the reviewed exact-source head render."""
from pathlib import Path
import hashlib
import json
from PIL import Image,ImageEnhance
ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Bomberman'


def main():
    source=ROOT/'artifacts/bomberman/art-source/head.png'
    proof=json.loads(source.with_name('head-source.json').read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==proof['output_sha256']
    image=Image.open(source).convert('RGBA');crop=image.crop(image.getbbox())
    def fit(size,inset=0):
        result=Image.new('RGBA',size)
        im=crop.copy();im.thumbnail((size[0]-2*inset,size[1]-2*inset),Image.Resampling.LANCZOS)
        result.alpha_composite(im,((size[0]-im.width)//2,(size[1]-im.height)//2))
        return result
    fit((32,32),1).save(PACKAGE/'portrait.png')
    ImageEnhance.Brightness(fit((32,32),1)).enhance(1.35).save(PACKAGE/'portrait_flash.png')
    icon=fit((8,10))
    # Native stock art is CI4: reserve index zero for transparency and use
    # at most fifteen opaque colors, independent of portrait antialiasing.
    opaque=[p[:3]for p in icon.get_flattened_data()if p[3]>=128]
    samples=Image.new('RGB',(len(opaque),1));samples.putdata(opaque)
    palette=samples.quantize(colors=15,method=Image.Quantize.MEDIANCUT)
    reduced=icon.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE).convert('RGBA')
    reduced.putalpha(icon.getchannel('A').point(lambda a:255 if a>=128 else 0))
    icon=reduced
    assert len({p[:3]for p in icon.get_flattened_data()if p[3]>=128})<=15
    for n in range(5):icon.save(PACKAGE/f'stock_icon_{n}.png')
    fit((30,20),1).save(PACKAGE/'hud.png')
    names=['portrait.png','portrait_flash.png','hud.png']+[f'stock_icon_{n}.png'for n in range(5)]
    report=dict(schema='bomberman-interface-art-v1',source=proof,
        files={n:dict(sha256=hashlib.sha256((PACKAGE/n).read_bytes()).hexdigest(),size=list(Image.open(PACKAGE/n).size))for n in names},
        costume_note='Five interface palettes intentionally retain original white Bomberman; distinct body costumes are not claimed')
    (PACKAGE/'presentation_source.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(files=names,source_sha256=proof['source_blend_sha256']),indent=2))


if __name__=='__main__':main()
