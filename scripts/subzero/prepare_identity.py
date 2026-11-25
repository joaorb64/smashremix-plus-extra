"""Original small placeholder ninja UI art in the repository's native sizes.

No source picture is edited or represented as a sourced game portrait.
This one-time operation refuses to overwrite subsequently authored assets.
"""
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
PATTERN=(
    '  KKKK  ',
    ' KKKKKK ',
    'KKSSSSKK',
    'KKWKYWKK',
    'KKBBBBKK',
    ' KBBBBK ',
    '  BBBB  ',
    ' BBKKBB ',
    'BBKKKKBB',
    ' BKKKKB ',
)
COLORS={' ': (0,0,0,0),'K':(9,17,29,255),'B':(12,91,205,255),
        'S':(176,123,82,255),'W':(172,232,255,255),'Y':(9,17,29,255)}


def main():
    package=ROOT/'extra_characters/SubZero'
    icon=Image.new('RGBA',(8,10))
    icon.putdata([COLORS[char] for row in PATTERN for char in row])
    portrait=Image.new('RGBA',(32,32))
    face=icon.crop((0,0,8,7)).resize((32,28),Image.Resampling.NEAREST)
    portrait.alpha_composite(face,(0,2))
    for name,image in (('stock_icon_0.png',icon),('portrait.png',portrait)):
        path=package/name
        if path.exists():raise FileExistsError('Preserve existing identity art: '+str(path))
        image.save(path)
    print('Prepared original temporary Sub-Zero portrait and stock icon.')


if __name__=='__main__':main()
