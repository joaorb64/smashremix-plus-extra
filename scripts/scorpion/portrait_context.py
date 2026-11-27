"""Offline native sprite context at measured26px and32px; not a screenshot."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from blitz_mips import CompiledRom,symbols
from scripts.scorpion.source_contract import PACKAGE,sha
from smashremix_extra.image_appender import interleave


def decode(data,css_offset):
    header=css_offset-16
    if struct.unpack_from('>HH',data,header)!=(32,32)or data[header+13]!=32:raise ValueError('Actual native context portrait is not32x32')
    start=struct.unpack_from('>H',data,header+10)[0]*4;pixels=bytearray(data[start:start+2048])
    if len(pixels)!=2048:raise ValueError('Actual captured texture is truncated')
    interleave(pixels,32);colors=[]
    for value, in struct.iter_unpack('>H',pixels):
        r,g,b=value>>11&31,value>>6&31,value>>1&31;colors.append(((r<<3)|(r>>2),(g<<3)|(g>>2),(b<<3)|(b>>2),255 if value&1 else 0))
    image=Image.new('RGBA',(32,32));image.putdata(colors);return image


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();capture=args.capture.resolve();study=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve previous crop/context reviews')
    build=json.loads((capture/'build.json').read_text(encoding='utf-8'));inputs=json.loads((capture/'source-inputs.json').read_text(encoding='utf-8'));derived_path=study/'derived-portraits.json';derived=json.loads(derived_path.read_text(encoding='utf-8'))
    if build.get('compiled_callback_checks')!='passed'or build['rom_sha256']!=derived['qualified_menu_rom_sha256']or sha(capture/'ssb64asm_extra.z64')!=build['rom_sha256']or any(sha(PACKAGE/n)!=h for n,h in inputs.items()):raise ValueError('Qualified source/ROM/current171 changed')
    baseline=(study/'captured-0A05.bin').read_bytes()
    if hashlib.sha256(baseline).hexdigest()!=derived['captured_original_0A05_sha256']:raise ValueError('Captured native sprite resource changed')
    labels=symbols(capture/'symbols.log');rom=CompiledRom(capture/'ssb64asm_extra.z64');start=labels['CharacterSelect.draw_portraits_'];length=labels['CharacterSelect.draw_portraits_._end']-start;words=list(struct.unpack('>'+str(length//4)+'I',rom.block(start,length)))
    # Actual captured code sets s5=.8125, then optionally sets1x for12CB.
    if not any(words[i:i+3]==[0x3C153F50,0x54800001,0x3C153F80]for i in range(len(words)-2)):raise ValueError('Actual native CSS scale instruction changed')
    table=labels['CharacterSelect.portrait_offset_by_character_table'];own=int(build['fighter_id'],16);source_offsets={name:rom.word(table+i*4)for name,i in(('MARIO',0),('LINK',5),('CAPTAIN',7),('FOX',1))}
    neighbors={name:decode(baseline,offset)for name,offset in source_offsets.items()};font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',10);out.mkdir(parents=True);results=[]
    for row in derived['records']:
        if sha(row['decoded_native32'])!=row['decoded_native32_sha256']:raise ValueError('Actual decoded candidate pixels changed')
        with Image.open(row['decoded_native32'])as source:candidate=source.convert('RGBA')
        for scale,pixels,step,mode in((.8125,26,24,'ordinary-CSS'),(1.,32,32,'12CB-one-to-one')):
            canvas=Image.new('RGBA',(320,120),(35,40,53,255));draw=ImageDraw.Draw(canvas);draw.text((5,5),f'OFFLINE {row["view"]} | {mode} | {pixels}px',font=font,fill=(242,245,251,255));draw.text((5,20),'Native texture pixels; test-cell placement, NOT a screenshot',font=font,fill=(200,212,230,255))
            ordered=[('MARIO',neighbors['MARIO']),('LINK',neighbors['LINK']),('SCORPION',candidate),('CAPTAIN',neighbors['CAPTAIN']),('FOX',neighbors['FOX'])];cell_rows=[]
            for i,(name,image)in enumerate(ordered):
                x=29+i*step;y=44;tile=image.resize((pixels,pixels),Image.Resampling.NEAREST);canvas.alpha_composite(tile,(x,y));short={'MARIO':'MAR','LINK':'LNK','SCORPION':'SCP','CAPTAIN':'CAP','FOX':'FOX'}[name];draw.text((x,y+pixels+4),short,font=font,fill=(235,240,250,255));cell_rows.append(dict(name=name,x=x,y=y,source_pixels=[32,32],display_pixels=[pixels,pixels],logical_spacing=step,decoded_RGBA_sha256=hashlib.sha256(image.tobytes()).hexdigest()))
            path=out/f'{row["view"]}-{pixels}px-context.png';canvas.convert('RGB').save(path);large=out/f'{row["view"]}-{pixels}px-context-4x.png';canvas.convert('RGB').resize((1280,480),Image.Resampling.NEAREST).save(large)
            results.append(dict(view=row['view'],actual_pixel_context=str(path),actual_pixel_context_sha256=sha(path),nearest4x_review=str(large),nearest4x_review_sha256=sha(large),measured_scale=scale,display_pixels=pixels,cells=cell_rows,actual_roster_layout_claimed=False,hardware_filter_or_UI_capture_claimed=False))
    if any(sha(PACKAGE/n)!=h for n,h in inputs.items()):raise ValueError('Offline context changed canonical171')
    result=dict(pass_all=True,qualified_menu_rom_sha256=build['rom_sha256'],source_sha256=derived['source_sha256'],derived_portraits_sha256=sha(derived_path),helper_sha256=sha(__file__),captured_scale_witness=dict(routine_address=hex(start),ordinary_lui_s5='0x3C153F50',ordinary_scale=.8125,optional12CB_lui_s5='0x3C153F80',optional12CB_scale=1.,native_file_dimensions=[32,32]),native_neighbor_offsets=source_offsets,current_unmodified_own_portrait_offset=rom.word(table+own*4),candidate_portrait_not_installed=True,records=results,
        meaning='Actual decoded native sprites placed at measured26/32px for offline crop/readability review. Scorpion occupies an explicit test cell between real captured native neighbors; this is not an emulator screenshot or actual roster placement. Nearest sampling is a preview; hardware filtering/compositor remain manual.',canonical171_unchanged=True)
    (out/'portrait-context.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
