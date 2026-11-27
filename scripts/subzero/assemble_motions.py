"""Light GIF encoding of verified source/native ground-motion manifests only."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

SLOTS=('WALK_SLOW','WALK_MEDIUM','WALK_FAST','DASH','RUN','RUN_BRAKE','TURN')
TITLES=dict(WALK_SLOW='Slow walk: measured ninja steps',WALK_MEDIUM='Medium walk: guarded stride',
    WALK_FAST='Fast walk: guarded stride',DASH='Dash startup',RUN='Run: compact guard',
    RUN_BRAKE='Run brake',TURN='Turn: body acting')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assemble(study,mode,view,manifest_path=None,selected_slot=None):
    author=json.loads((study/'authoring.json').read_text(encoding='utf-8'));font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14);outputs=[]
    family=json.loads(manifest_path.read_text(encoding='utf-8'))if manifest_path else None
    if family and family.get('sequence')!='all'and(not selected_slot or family.get('sequence')!=selected_slot):
        raise ValueError('Use a complete family manifest, or --slot with that exact single-clip manifest')
    slots=(selected_slot,)if selected_slot else SLOTS
    summary=study/f'verified-{mode}-{view}-{selected_slot.lower()+"-"if selected_slot else""}motion-gifs.json'
    targets=[summary]
    for slot in slots:
        stem=f'{mode}-{slot.lower()}-{view}'
        targets.extend(study/(stem+ending)for ending in('.gif','.json','-raw-all-frames.png','-encoded-all-frames.png'))
    if any(path.exists()for path in targets):raise FileExistsError('Preserve existing motion GIFs/receipts; use a fresh output study')
    for slot in slots:
        row=author['motion_tuning'][slot];name=f'{mode}-full-{slot}'+(f'-{view}'if mode=='native'else'')
        path=manifest_path or study/name/'preview-manifest.json';manifest=family or json.loads(path.read_text(encoding='utf-8'));end=row['duration_ticks']
        if manifest['view']!=view:raise ValueError('GIF view label differs from the actual camera')
        if family and family.get('sequence')=='all':
            records=[dict(r,frame=r['source_frame'],sequence_tick=r['source_frame'],family_manifest_frame=r['frame'])for r in manifest['records']if r['slot']==slot]
            if [r['frame']for r in records]!=list(range(end+1)):raise ValueError('All native ticks of the selected clip are required')
        else:records=manifest['records']
        ticks=[r['frame']for r in records]
        if selected_slot and(ticks!=list(range(end+1))or any(r.get('slot',slot)!=slot for r in records)):
            raise ValueError('The selected complete single clip must contain every native tick and no other slot')
        if manifest['source_sha256']!=author['candidate_sha256']or not manifest['native_world_motion_omitted']or manifest['source_fps']!=60 or ticks[0]!=0 or ticks[-1]!=end or ticks!=sorted(set(ticks)):
            raise ValueError('Complete accepted actual-time source/native manifest required: '+slot)
        # The loop endpoint is a proof sample equal to frame0. Displaying it
        # for an extra tick would lengthen the measured native loop.
        selected=[r for r in records if not(row['loop']and r['frame']==end)]
        duration=end if row['loop']else end+1;selected_ticks=[r['frame']for r in selected];frames=[];sources=[]
        for entry in selected:
            image=Path(entry['image'])
            if sha(image)!=entry['sha256']:raise ValueError('Actual preview image changed')
            with Image.open(image)as raw:
                raw=raw.convert('RGB');canvas=Image.new('RGB',(raw.width,raw.height+69),(17,23,36));canvas.paste(raw,(0,0))
            draw=ImageDraw.Draw(canvas)
            footer='Facing flip/world movement omitted | Not game footage'if slot=='TURN'else'Native world movement omitted | Not game footage'
            for line,text in enumerate((TITLES[slot],('Saved source'if mode=='source'else'Actual packed741-face body')+' | '+view+' | 1x /60Hz',footer)):
                draw.text((10,raw.height+3+line*21),text,font=font,fill=(230,240,255)if line==0 else(185,205,230))
            frames.append(canvas);sources.append(dict(frame=entry['frame'],family_manifest_frame=entry.get('family_manifest_frame'),image=str(image),sha256=sha(image)))
        palette_board=Image.new('RGB',(frames[0].width*7,frames[0].height))
        for i,index in enumerate(round(i*(len(frames)-1)/6)for i in range(7)):palette_board.paste(frames[index],(i*frames[0].width,0))
        palette=palette_board.quantize(colors=224);indexed=[frame.quantize(palette=palette,dither=Image.Dither.NONE)for frame in frames]
        boundaries=[round(t*100/60)*10 for t in[*selected_ticks,duration]];durations=[b-a for a,b in zip(boundaries,boundaries[1:])]
        if any(d<=0 for d in durations):raise ValueError('GIF centisecond timeline cannot represent this selected sampling')
        output=study/f'{mode}-{slot.lower()}-{view}.gif';indexed[0].save(output,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
        encoded=[];times=[];encoded_durations=[]
        with Image.open(output)as gif:
            total=0
            for i in range(gif.n_frames):gif.seek(i);times.append(total);encoded.append(gif.convert('RGB').copy());encoded_durations.append(gif.info['duration']);total+=gif.info['duration']
        expected=[hashlib.sha256(f.convert('RGB').tobytes()).hexdigest()for f,d in zip(indexed,durations)for unused in range(d//10)]
        actual=[hashlib.sha256(f.tobytes()).hexdigest()for f,d in zip(encoded,encoded_durations)for unused in range(d//10)]
        if expected!=actual or total!=boundaries[-1]:raise ValueError('Actual encoded pixels or timing differs')
        for kind,items in(('raw',frames),('encoded',encoded)):
            board=Image.new('RGB',(7*224,math.ceil(len(items)/7)*264),(17,23,36))
            for i,image in enumerate(items):
                small=image.copy();small.thumbnail((224,246));x=i%7*224;y=i//7*264;board.paste(small,(x,y));ImageDraw.Draw(board).text((x+5,y+246),f'tick{selected_ticks[i]}'if kind=='raw'else f'{times[i]}ms',font=font,fill='white')
            board.save(output.with_name(output.stem+f'-{kind}-all-frames.png'))
        receipt=dict(output=str(output),gif_sha256=sha(output),manifest_path=str(path),manifest_sha256=sha(path),source_sha256=author['candidate_sha256'],sources=sources,
            source_fps=60,speed=1,source_duration_ticks=duration,encoded_duration_ms=total,loop_endpoint_proof_sample_not_held=bool(row['loop']),
            finite_terminal_tick_count=0 if row['loop']else 1,editorial_terminal_hold=False,exact_10ms_visual_timeline=True,native_world_movement_omitted=True,game_footage=False,
            view_heading='Source and native side projections have opposite horizontal headings'if view=='side'else'Front projection')
        output.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');outputs.append(receipt)
    summary.write_text(json.dumps(dict(outputs=outputs),indent=2)+'\n',encoding='utf-8')
    return [r['output']for r in outputs]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','native'),required=True);p.add_argument('--view',choices=('front','side'),default='side');p.add_argument('--manifest',type=Path);p.add_argument('--slot',choices=SLOTS)
    a=p.parse_args();print(json.dumps(assemble(a.study_dir.resolve(),a.mode,a.view,a.manifest.resolve()if a.manifest else None,a.slot)))
