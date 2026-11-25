"""Create Boris's native-size UI art from his model render and game glyphs."""
import argparse
from pathlib import Path
from PIL import Image,ImageEnhance,ImageDraw
from smashremix_extra.character.bitmap_font import BitmapFont

ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser();p.add_argument('--render',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();out=a.output_dir;out.mkdir(parents=True,exist_ok=True)
    source=Image.open(a.render).convert('RGBA')
    portrait=source.crop((85,55,425,395)).resize((32,32),Image.Resampling.LANCZOS)
    # RGBA5551 has binary alpha; remove fringes before conversion.
    portrait.putalpha(portrait.getchannel('A').point(lambda x:255 if x>=128 else 0))
    portrait.save(out/'portrait.png')
    flash=ImageEnhance.Brightness(ImageEnhance.Contrast(portrait).enhance(1.12)).enhance(1.35)
    flash.save(out/'portrait_flash.png')
    font=BitmapFont(str(ROOT/'extra_resources/fonts/works'),letter_spacing=1)
    word=Image.new('RGBA',(font.text_width('BORIS'),font.line_height));font.draw(word,'BORIS',0,0)
    # IA8 uses intensity and alpha; keep the game's glyph shapes white.
    white=Image.new('RGBA',word.size,'white');white.putalpha(word.getchannel('A'));word=white
    for name,size,scale in [('nameplate.png',(72,16),1.4),('nameplate_singleplayer.png',(40,12),1),('nameplate_boss.png',(40,12),1)]:
        text=word.resize((round(word.width*scale),round(word.height*scale)),Image.Resampling.LANCZOS)
        image=Image.new('RGBA',size);image.alpha_composite(text,((size[0]-text.width)//2,(size[1]-text.height)//2));image.save(out/name)
    # Hand-authored 16px stock portrait: blocky swept hair, round spectacles,
    # long face and the orange checked shirt. CI4 uses this exact small palette.
    palette={' ': (0,0,0,0), 'h':(49,49,40,255),'H':(74,73,53,255),
             's':(189,148,115,255),'l':(218,181,140,255),'d':(139,99,78,255),
             'g':(55,49,40,255),'e':(146,146,123,255),'n':(167,119,91,255),
             'o':(205,130,49,255),'b':(82,57,37,255),'t':(181,195,132,255)}
    rows=['     hhhh       ','   hHHHHHhh     ','   hHHHHHHhh    ','   hHHHHHHhh    ',
          '   hssHHsshh    ','   sssllsssh    ','   sggsggssh    ','   gesgesgss    ',
          '   sggsggsss    ','   sssnnsssd    ','    sslsssd     ','    ssnnssd     ',
          '     ssssd      ','    otssotb     ','   obottobob    ','  bobottobobo   ']
    assert all(len(row)==16 for row in rows)
    stock=Image.new('RGBA',(16,16));stock.putdata([palette[c] for row in rows for c in row]);stock.save(out/'stock_icon.png')
    stock.save(out/'dpad.png')
    portrait.resize((24,24),Image.Resampling.LANCZOS).save(out/'1p_icon.png')
    portrait.resize((24,24),Image.Resampling.LANCZOS).save(out/'boss_icon.png')
    sheet=Image.new('RGBA',(640,192),(31,35,43,255));draw=ImageDraw.Draw(sheet)
    for x,(label,image) in enumerate([('Portrait',portrait),('Selection flash',flash),('Stock / D-pad',stock)]):
        sheet.alpha_composite(image.resize((128,128),Image.Resampling.NEAREST),(16+x*176,16));draw.text((16+x*176,153),label,fill='white')
    plate=Image.open(out/'nameplate.png');sheet.alpha_composite(plate.resize((144,32),Image.Resampling.NEAREST),(480,16))
    sheet.save(a.render.parent/'ui-contact-sheet.png')

if __name__=='__main__':main()
