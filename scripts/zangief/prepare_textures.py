"""Make small native-compatible skins from the actual acquired BMP surfaces."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'artifacts/zangief/source/cadnav.com_model/GameCharacter_A1017425'
SURFACES=('t0189_0.bmp','t0190_0.bmp','t0191_0.bmp','t0199_0.bmp')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source-dir',type=Path,default=SOURCE)
    ap.add_argument('--output-dir',type=Path,default=ROOT/'extra_characters/Zangief/textures')
    args=ap.parse_args();args.output_dir.mkdir(parents=True,exist_ok=True)
    records=[]
    for name in SURFACES:
        source=args.source_dir/name
        output=args.output_dir/(source.stem+'.png')
        if output.exists():raise FileExistsError('Preserve authored skin: '+str(output))
        with Image.open(source) as image:
            dimensions=image.size
            image.convert('RGBA').resize((64,32),Image.Resampling.LANCZOS).save(output)
        records.append(dict(source=name,source_dimensions=dimensions,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),file=output.name,
            dimensions=[64,32],rgba16_bytes=4096,sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    (args.output_dir/'sources.json').write_text(json.dumps(dict(kind='reduced acquired CadNav skins',
        source_page='https://www.cadnav.com/3d-models/model-22670.html',surfaces=records),indent=2)+'\n')
    print(json.dumps(dict(skins=len(records),texture_bytes=4*4096)))


if __name__=='__main__':main()
