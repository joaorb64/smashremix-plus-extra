"""Label saved-source or actual-packed grab movies without adding motion or terminal holds."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT))
from scripts.drmundo.grab_data import GRABS

TITLES={'GRAB':'Grab: Left-hand reach','GRAB_PULL':'Grab: Pull and hold',
        'THROW_F':'Forward throw: Shove','THROW_B':'Back throw: Sweep and toss'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','native'),required=True);a=p.parse_args();folder=a.study_dir.resolve();font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14);outputs=[]
    for slot,row in GRABS.items():
        manifest_path=folder/(a.mode+'-full-'+slot)/'preview-manifest.json';manifest=json.loads(manifest_path.read_text());records=manifest['records'];ticks=[r['frame']for r in records]
        expected=list(range(0,row['duration']+1,2))
        if expected[-1]!=row['duration']:expected.append(row['duration'])
        if ticks!=expected or manifest['source_fps']!=60 or not manifest['native_world_motion_omitted']:raise ValueError('Exact complete actor timeline required')
        frames=[];sources=[]
        for record in records:
            image=Path(record['image'])
            if sha(image)!=record['sha256']:raise ValueError('Original render bytes changed')
            with Image.open(image)as original:
                original=original.convert('RGB');canvas=Image.new('RGB',(original.width,original.height+69),(17,23,36));canvas.paste(original,(0,0))
            draw=ImageDraw.Draw(canvas);draw.text((10,original.height+3),'Classic Mundo | '+TITLES[slot],font=font,fill=(238,245,255))
            draw.text((10,original.height+24),('Saved source'if a.mode=='source'else'Actual packed5295faces')+' | side | 60Hz / 1x',font=font,fill=(185,205,230))
            draw.text((10,original.height+45),'Actor only; victim/world/native turn omitted',font=font,fill=(185,205,230));frames.append(canvas);sources.append(dict(frame=record['frame'],path=str(image),sha256=sha(image)))
        palette_source=Image.new('RGB',(frames[0].width*min(7,len(frames)),frames[0].height))
        for i in range(min(7,len(frames))):palette_source.paste(frames[round(i*(len(frames)-1)/max(1,min(7,len(frames))-1))],(i*frames[0].width,0))
        palette=palette_source.quantize(colors=224);indexed=[frame.quantize(palette=palette,dither=Image.Dither.NONE)for frame in frames]
        boundaries=[round(t*100/60)*10 for t in [*ticks,row['duration']+1]];durations=[b-a for a,b in zip(boundaries,boundaries[1:])]
        output=folder/('mundo-'+slot.lower()+'-'+a.mode+'.gif');indexed[0].save(output,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
        encoded=[];actual_durations=[];times=[];total=0
        with Image.open(output)as gif:
            for index in range(gif.n_frames):gif.seek(index);times.append(total);encoded.append(gif.convert('RGB').copy());actual_durations.append(gif.info['duration']);total+=gif.info['duration']
        timeline=lambda images,ds:[hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()for image,duration in zip(images,ds)for unused in range(duration//10)]
        if timeline(indexed,durations)!=timeline(encoded,actual_durations):raise ValueError('Encoded visual/timing timeline differs')
        for label,images in (('raw',frames),('encoded',encoded)):
            columns=6;rows=(len(images)+columns-1)//columns;board=Image.new('RGB',(columns*224,rows*264),(17,23,36))
            for index,image in enumerate(images):
                thumb=image.copy();thumb.thumbnail((224,246));x=index%columns*224;y=index//columns*264;board.paste(thumb,(x,y));ImageDraw.Draw(board).text((x+5,y+246),'tick'+str(ticks[index])if label=='raw'else str(times[index])+'ms',font=font,fill='white')
            board.save(folder/('mundo-'+slot.lower()+'-'+a.mode+'-'+label+'-all-frames.png'))
        result=dict(slot=slot,mode=a.mode,gif=str(output),gif_sha256=sha(output),manifest_sha256=sha(manifest_path),source_sha256=manifest['source_sha256'],
                    rendered_frames=len(frames),encoded_frames=len(encoded),duration_ms=total,source_fps=60,speed=1,source_integer_samples=row['duration']+1,
                    terminal_tick_count=1,editorial_terminal_hold=False,exact_decoded_10ms_visual_timeline=True,game_footage=False,victim_world_native_facing_turn_omitted=True,sources=sources)
        output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');outputs.append(result)
    (folder/(a.mode+'-verified-gifs.json')).write_text(json.dumps(dict(outputs=outputs),indent=2)+'\n',encoding='utf-8');print(json.dumps([r['gif']for r in outputs]))


if __name__=='__main__':main()
