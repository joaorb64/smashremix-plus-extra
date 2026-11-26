"""Place genuine raw/fitted source previews at equal visible height for review."""
import argparse
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw


def panel(path,label):
    with Image.open(path) as image:
        image=image.convert('RGB');difference=ImageChops.difference(image,Image.new('RGB',image.size,image.getpixel((0,0))))
        bounds=difference.convert('L').point(lambda v:255 if v>14 else 0).getbbox()
        if bounds is None:raise ValueError('Empty source preview')
        body=image.crop(bounds);scale=400/body.height
        body=body.resize((round(body.width*scale),400),Image.Resampling.LANCZOS)
        result=Image.new('RGB',(520,460),(24,31,42));result.paste(body,((520-body.width)//2,44))
        ImageDraw.Draw(result).text((12,14),label,fill='white')
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw-dir',type=Path,required=True);p.add_argument('--fit-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    sheet=Image.new('RGB',(1040,920),(24,31,42))
    for row,view in enumerate(('front','side')):
        sheet.paste(panel(args.raw_dir/f'without-syringe-{view}.png',f'Original classic no-syringe {view}'),(0,row*460))
        sheet.paste(panel(args.fit_dir/f'classic-fit-{view}.png',f'Native fixed-rig fit {view}'),(520,row*460))
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(args.output)
    print(args.output)


if __name__=='__main__':main()
