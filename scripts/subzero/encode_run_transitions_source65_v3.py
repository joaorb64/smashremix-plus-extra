"""Encode one actual source65 DASH/BRAKE paired contact/full image set.

GIF containers repeat(loop0). Each finite0..END source pose is shown once per
preview period, including terminal; timing is not native callback playback proof.
Contact mode has no GIF.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero.preview_run_transitions_source65_v3 import verify,sha,read,DURATIONS,CONTACTS
from scripts.subzero.encode_air_previews import font,frame_sheet


def pixel_hash(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Root existing sole heavy lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','study-dir','preview-root','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--slot',choices=tuple(DURATIONS),required=True)
    ap.add_argument('--mode',choices=('contact','complete'),required=True);a=ap.parse_args()
    package,study,previews,output=[getattr(a,n).resolve()for n in('package','study_dir','preview_root','output_dir')]
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(package)or output.is_relative_to(study):
        raise ValueError('Fresh disjoint ignored media output required')
    author=verify(package,study);duration=DURATIONS[a.slot];ticks=CONTACTS[a.slot]if a.mode=='contact'else list(range(duration+1));inputs=[]
    for subject in('source','packed'):
        for view in('front','side'):
            folder=previews/f'{a.mode}-{a.slot}-{subject}-{view}-v3';path=folder/'preview-manifest.json';report=read(path)
            if (report['schema']!='subzero-source65-transitions-paired-preview-v3'or report['slot']!=a.slot or report['subject']!=subject
                    or report['view']!=view or report['mode']!=a.mode or report['frames']!=ticks
                    or report['paired_image_count']!=2*len(ticks)or set(report['variants'])!={'current','candidate'}
                    or report['source65_sha256']!=author['candidate_sha256']or report['authoring_sha256']!=sha(study/'authoring.json')
                    or report['prefix_sha256']!=author['geometry_prefix_sha256']or report['helper_sha256']!=sha(ROOT/'scripts/subzero/preview_run_transitions_source65_v3.py')
                    or report['current102_unchanged']is not True or report['native_world_movement_omitted']is not True):
                raise ValueError('Actual complete paired preview domain/provenance differs')
            pair_dimensions=set()
            for variant in('current','candidate'):
                records=report['variants'][variant]['records']
                if [r['frame']for r in records]!=ticks or[r['source_frame']for r in records]!=ticks:raise ValueError('Missing/duplicate/reordered frame')
                for tick,r in zip(ticks,records):
                    image=Path(r['image']).resolve()
                    if image!=(folder/variant/f'frame-{tick:03}.png').resolve()or sha(image)!=r['sha256']or r['margin_pixels']<20:
                        raise ValueError('Exact full-frame image/path/margin required')
                    with Image.open(image)as im:pair_dimensions.add(im.size)
                inputs.append((subject,view,variant,path,sha(path),records))
            if len(pair_dimensions)!=1:raise ValueError('Current/candidate canvas dimensions differ')
    output.mkdir(parents=True);outputs=[]
    durations=[round((t+1)*100/60)*10-round(t*100/60)*10 for t in range(duration+1)]
    period=round((duration+1)*100/60)*10
    if sum(durations)!=period or any(d not in(10,20)for d in durations):raise ValueError('Actual60Hz finite-pose preview rounding changed')
    for subject,view,variant,path,manifest_sha,records in inputs:
        cards=[]
        for tick,r in zip(ticks,records):
            with Image.open(r['image'])as im:picture=im.convert('RGB')
            card=Image.new('RGB',(picture.width,picture.height+88),(17,23,36));card.paste(picture,(0,38));draw=ImageDraw.Draw(card)
            draw.text((10,8),f'SubZero {a.slot} native16 typed / {variant} / {subject} / {view}',font=font(16),fill=(240,245,252))
            suffix=f'END{duration}; finite terminal included'if tick==duration else f'tick{tick}; nominal60Hz preview'
            draw.text((8,picture.height+42),suffix,font=font(12),fill=(210,224,242))
            draw.text((8,picture.height+63),'Offline actor view; NOT native GPU/gameplay',font=font(11),fill=(180,198,220));cards.append(card)
        stem=output/f'transition-{a.slot}-{variant}-{subject}-{view}';raw=stem.with_suffix('.raw.png')
        frame_sheet(cards,[f'tick{t}'for t in ticks],raw)
        row=dict(subject=subject,view=view,variant=variant,raw_manifest=str(path),raw_manifest_sha256=manifest_sha,
            raw_board=str(raw),raw_board_sha256=sha(raw),raw_records=records,source_ticks=ticks,
            full_frame_no_crop=True,raw_RGB_GIF_pixel_equivalence_claim=False)
        if a.mode=='complete':
            palette_board=Image.new('RGB',(cards[0].width*5,cards[0].height*((len(cards)+4)//5)))
            for i,card in enumerate(cards):palette_board.paste(card,((i%5)*card.width,(i//5)*card.height))
            palette=palette_board.quantize(colors=224);indexed=[c.quantize(palette=palette,dither=Image.Dither.NONE)for c in cards]
            gif=stem.with_suffix('.gif');indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
            decoded=[];actual_durations=[]
            with Image.open(gif)as im:
                actual_loop=im.info['loop']
                for i in range(im.n_frames):im.seek(i);decoded.append(im.convert('RGB').copy());actual_durations.append(im.info['duration'])
            expected=[pixel_hash(f)for f,d in zip(indexed,durations)for _ in range(d//10)]
            actual=[pixel_hash(f)for f,d in zip(decoded,actual_durations)for _ in range(d//10)]
            if expected!=actual or sum(actual_durations)!=period or actual_loop!=0:raise ValueError('Decoded loop/timeline changed')
            board=stem.with_suffix('.decoded.png');frame_sheet(decoded,[f'frame{i}'for i in range(len(decoded))],board)
            endpoint=output/(stem.name+f'-terminal{duration}.png');shutil.copyfile(records[-1]['image'],endpoint)
            row.update(gif=str(gif),gif_sha256=sha(gif),gif_container_loop=0,finite_preview_source_ticks=list(range(duration+1)),
                finite_END_tick=duration,terminal_included_in_preview=True,terminal_image=str(endpoint),terminal_image_sha256=sha(endpoint),actual_period_ms=period,
                nominal_preview_period_seconds=(duration+1)/60,native_callback_timing_accepted=False,decoded_durations_ms=actual_durations,requested_durations_ms=durations,
                indexed_timeline_exact_after_decode=True,decoded_board=str(board),decoded_board_sha256=sha(board))
        outputs.append(row)
    verify(package,study)
    for _,_,_,path,h,records in inputs:
        if sha(path)!=h or any(sha(r['image'])!=r['sha256']for r in records):raise ValueError('Consumed media inputs changed')
    result=dict(schema='subzero-source65-transitions-paired-media-v3',slot=a.slot,mode=a.mode,source65_sha256=author['candidate_sha256'],
        encoder_sha256=sha(Path(__file__)),board_helper_sha256=sha(ROOT/'scripts/subzero/encode_air_previews.py'),
        font_sha256=sha(Path('C:/Windows/Fonts/segoeui.ttf')),primary_RAW_images=len(ticks)*8,RAW_boards=8,
        GIFs=8 if a.mode=='complete'else 0,decoded_boards=8 if a.mode=='complete'else 0,outputs=outputs,
        native_RSP_GPU_manual_or_visual_accepted=False)
    with(output/'encoding.json').open('x',encoding='utf-8',newline='\n')as f:f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='outputs'}))


if __name__=='__main__':main()
