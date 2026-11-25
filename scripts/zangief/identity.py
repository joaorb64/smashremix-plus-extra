"""Make native-sized identity art, including the stock icon's CI4 budget."""
import argparse
from pathlib import Path
from PIL import Image


def write_identity(preview, output_dir):
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    with Image.open(preview) as source:
        portrait=source.convert('RGBA').resize((32,32),Image.Resampling.LANCZOS)
        portrait.save(output_dir/'portrait.png')
        small=source.convert('RGBA').resize((8,10),Image.Resampling.LANCZOS)
        # Native stocks reserve palette index zero for transparency, leaving
        # fifteen opaque entries. Lanczos by itself exceeds that CI4 budget.
        stock=small.convert('RGB').quantize(colors=15,method=Image.Quantize.MEDIANCUT,
                                           dither=Image.Dither.NONE).convert('RGBA')
        stock.putalpha(small.getchannel('A').point(lambda alpha:255 if alpha>=128 else 0))
        stock.save(output_dir/'stock_icon_0.png')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--preview',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args();write_identity(args.preview,args.output_dir)


if __name__=='__main__':main()
