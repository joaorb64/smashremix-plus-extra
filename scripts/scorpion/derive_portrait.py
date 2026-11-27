"""Draft: derive32px source crops, append/decode actual0A05 normal/flash copies.

No canonical image is written. Source render/menus must already be qualified.
The exact existing appender path executes on a local captured-resource copy;
native UI/GPU and the final crop choice still require separate visual review.
"""
import argparse,hashlib,json,os,shutil,struct,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
from scripts.scorpion.source_contract import PACKAGE,sha
from smashremix_extra.image_appender import append_image,get_image_data,ImageMode,rgba5551,interleave


def decode5551(data):
    out=[]
    for word, in struct.iter_unpack('>H',data):
        r,g,b=(word>>11)&31,(word>>6)&31,(word>>1)&31
        out.append(((r<<3)|(r>>2),(g<<3)|(g>>2),(b<<3)|(b>>2),255 if word&1 else 0))
    image=Image.new('RGBA',(32,32));image.putdata(out);return image


def board(source,native,path):
    canvas=Image.new('RGB',(800,480),(24,29,40));draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
    for i,(name,image)in enumerate((('Source32',source),('Decoded native5551',native))):
        for j,color in enumerate(((22,25,33),(225,229,235))):
            back=Image.new('RGBA',(32,32),(*color,255));back.alpha_composite(image);large=back.convert('RGB').resize((192,192),Image.Resampling.NEAREST);x=i*400+j*196;canvas.paste(large,(x,40));draw.text((x+2,10),name+(' / dark'if j==0 else' / light'),font=font,fill=(238,242,250))
    draw.text((8,252),'Actual32px source/decoded texture comparison. Offline composition; NOT a CSS screenshot.',font=font,fill=(238,242,250));canvas.save(path)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-study',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();study=args.source_study.resolve();capture=args.capture.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve all prior source/native crop attempts')
    if not out.is_relative_to(ROOT/'artifacts/scorpion'):raise ValueError('Portrait drafts stay in ignored Scorpion artifacts')
    source=json.loads((study/'source-portraits.json').read_text(encoding='utf-8'));build=json.loads((capture/'build.json').read_text(encoding='utf-8'));inputs=json.loads((capture/'source-inputs.json').read_text(encoding='utf-8'))
    if build.get('compiled_callback_checks')!='passed'or not build.get('custom_menu_presentation_implemented')or source['source_capture_rom_sha256']!=build['rom_sha256']or sha(capture/'ssb64asm_extra.z64')!=build['rom_sha256']or len(inputs)!=171 or any(sha(PACKAGE/n)!=h for n,h in inputs.items()):raise ValueError('Use exact qualified171 menu capture/source preview')
    table=SSBtbl.fromROM(N64((capture/'ssb64asm_extra.z64').read_bytes()));baseline=bytes(table[0xA05].extract('data'))
    if len(baseline)+2*0x860>=0x3FFFC:raise ValueError('Actual0A05 cannot fit one normal/flash pair')
    out.mkdir(parents=True);(out/'captured-0A05.bin').write_bytes(baseline);results=[]
    for row in source['records']:
        path=Path(row['path'])
        if sha(path)!=row['sha256']or row['source_pixels']!=[512,512]or row['minimum_head_margin_in_planned32_pixels']<1.8:raise ValueError('Exact source head/crop proof required')
        with Image.open(path)as image:
            if image.size!=(512,512)or image.mode!='RGBA':raise ValueError('Source RGBA512 crop changed')
            reduced=image.resize((32,32),Image.Resampling.LANCZOS)
        before=list(reduced.getdata());pixels=[(r,g,b,255)if a>=128 else(0,0,0,0)for r,g,b,a in before];portrait=Image.new('RGBA',(32,32));portrait.putdata(pixels)
        if portrait.size!=(32,32)or not portrait.getbbox():raise ValueError('Exactly32x32 nonempty source portrait required')
        target=out/(row['view']+'-portrait32.png');portrait.save(target);loaded,w,h=get_image_data(target)
        if(w,h)!=(32,32)or loaded!=pixels:raise ValueError('Reject wrong dimensions; never depend on appender resizing')
        packet=out/(row['view']+'-0A05.bin');packet.write_bytes(baseline);normal=append_image(packet,packet,loaded,w,h,ImageMode.RGBA5551);flash=append_image(packet,packet,loaded,w,h,ImageMode.RGBA5551);data=packet.read_bytes()
        if flash-normal!=0x860 or len(data)-len(baseline)!=2*0x860:raise ValueError('Actual normal/flash0x860 structure differs')
        # The appender updates exactly one previous image chain pointer. No
        # original texel/header bytes outside those two bytes may change.
        oldfield=len(baseline)-(0x14 if baseline[-0x14:-0x12]==b'\xff\xff'else 0xC)
        differences=[i for i,(a,b)in enumerate(zip(baseline,data))if a!=b]
        if any(i not in(oldfield,oldfield+1)for i in differences):raise ValueError('Append changed old0A05 outside its exact previous-tail pointer')
        decoded_images=[];headers=[];expected=bytes(rgba5551(pixels))
        for offset in(normal,flash):
            header=data[offset:offset+88];width1,width2=struct.unpack_from('>HH',header);data1=struct.unpack_from('>H',header,10)[0]*4
            if(width1,width2,header[13],struct.unpack_from('>HH',header,20))!=(32,32,32,(32,32)):raise ValueError('Actual native image header dimensions differ')
            texels=bytearray(data[data1:data1+2048]);interleave(texels,32)
            if bytes(texels)!=expected:raise ValueError('Actual appended/deinterleaved5551 does not match original appender quantization')
            decoded_images.append(decode5551(texels));headers.append(dict(struct_offset=offset,actual_CSS_texture_offset=offset+0x10,texel_offset=data1,width=32,height=32))
        if decoded_images[0].tobytes()!=decoded_images[1].tobytes():raise ValueError('Native same-image flash fallback differs')
        native_path=out/(row['view']+'-decoded-native32.png');decoded_images[0].save(native_path);review=out/(row['view']+'-source-native-review.png');board(portrait,decoded_images[0],review)
        results.append(dict(view=row['view'],source_render_sha256=row['sha256'],portrait32=str(target),portrait32_sha256=sha(target),decoded_native32=str(native_path),decoded_native32_sha256=sha(native_path),review_board=str(review),review_board_sha256=sha(review),appended_packet=str(packet),appended_packet_sha256=sha(packet),baseline_previous_tail_field=oldfield,baseline_changed_byte_indices=differences,headers=headers,
            alpha_cutoff=128,source_partial_alpha_pixels=sum(0<a<255 for r,g,b,a in before),opaque_native_pixels=sum(a>0 for r,g,b,a in pixels),actual_native_alpha_bbox=decoded_images[0].getbbox(),normal_flash_pixels_exact=True,native_pair_stride=0x860,raw_source_texture_pixels_not_replaced=True))
    if any(sha(PACKAGE/n)!=h for n,h in inputs.items()):raise ValueError('Portrait derivation changed canonical171')
    result=dict(source_sha256=source['source_sha256'],qualified_menu_rom_sha256=build['rom_sha256'],captured_original_0A05_sha256=hashlib.sha256(baseline).hexdigest(),source_record_sha256=sha(study/'source-portraits.json'),helper_sha256=sha(__file__),records=results,
        canonical171_unchanged=True,shared_appender_changed=False,native_same_image_flash_fallback_used=True,source_rig_actions_or_face_changed=False,visual_acceptance_and_compiled_CSS_table_proof_pending=True,actual_UI_or_GPU_verified=False)
    (out/'derived-portraits.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
