"""Encode sealed source/packed kit frames; exact indexed/decoded10ms timelines.

RAW RGB quantization is lossy and is explicitly not claimed exact. Actual GIF
decodes must match the quantized RGB pixels at every10ms interval. Review boards
include RAW and ACTUAL decoded images with start/duration labels. No rendering,
new native execution or character-package write is performed.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief.punch_data import PUNCHES


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pixel_sha(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))


def board(images,labels,path,title):
    columns=6;rows=math.ceil(len(images)/columns);out=Image.new('RGB',(columns*160,58+rows*190),(24,31,43));draw=ImageDraw.Draw(out);draw.text((10,8),title,fill='white');draw.text((10,28),'Review thumbnails only / actual selected actor / world physics+VI+GPU omitted',fill=(190,205,220))
    for i,(image,label) in enumerate(zip(images,labels)):
        thumb=image.convert('RGB').copy();thumb.thumbnail((160,160),Image.Resampling.LANCZOS);x=(i%columns)*160;y=58+(i//columns)*190;out.paste(thumb,(x+(160-thumb.width)//2,y));draw.text((x+4,y+161),label[0],fill=(235,240,250));draw.text((x+4,y+175),label[1],fill=(190,205,220))
    out.save(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--render-steps',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();study=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every encoded preview attempt')
    steps=read(a.render_steps);author=read(study/'authoring.json');audit_path=a.audit.resolve();audit=read(audit_path)
    if not audit['pass_all']or (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(522,5742,204)or sha(audit_path)!=steps['strict_audit_sha256']:raise ValueError('Same passed strict522 audit required for loop endpoint geometry identity')
    if not steps['pass_all'] or steps['main_review_RAW_frames']!=316 or steps['source_sha256']!=author['candidate_sha256'] or sha(author['candidate'])!=author['candidate_sha256']:raise ValueError('Actual sealed316-frame render set required')
    folders={'source':study/'source-full-side','native':study/'packed-full-side'};manifests={k:read(v/'preview.json') for k,v in folders.items()};front=read(study/'packed-contact-front/preview.json')
    for name,manifest in [*manifests.items(),('front',front)]:
        if not manifest['pass_all'] or manifest['source_sha256']!=author['candidate_sha256'] or manifest['audit_sha256']!=steps['strict_audit_sha256'] or manifest['source_fps']!=60:raise ValueError('Same-source passed60Hz render/audit required')
        folder=study/'packed-contact-front' if name=='front' else folders[name]
        if any(sha(folder/r['image'])!=r['image_sha256'] for r in manifest['records']):raise ValueError('A sealed RAW frame changed')
    out.mkdir(parents=True);proof=dict(pass_all=False,source_sha256=author['candidate_sha256'],render_steps_sha256=sha(a.render_steps),helper_sha256=sha(__file__),RAW_RGB_quantization_is_lossy=True,indexed_to_actual_decoded_pixels_and_timeline_exact=True,endpoint_policy='Finite jab/start/end clips show every integer pose once without extra terminal hold; rapid40 excludes only its proved duplicate endpoint from timing and retains all41 RAW images',movies=[])
    for mode,manifest in manifests.items():
        for slot,tuning in PUNCHES.items():
            records=[r for r in manifest['records'] if r['slot']==slot]
            if [r['tick'] for r in records]!=list(range(tuning['duration']+1)):raise ValueError('Every finite integer source pose must appear exactly once: '+str((mode,slot)))
            frames=[]
            for r in records:
                with Image.open(folders[mode]/r['image']) as image:frames.append(image.convert('RGB'))
            if len({f.size for f in frames})!=1:raise ValueError('Constant full-frame dimensions required')
            raw_frames=frames;raw_records=records;endpoint_identity=None
            if tuning['loop']:
                endpoints=[r for r in audit['joins']if r['slot']==slot and r['tick']in(0,tuning['duration'])]
                if len(endpoints)!=2 or any(r['reference']!='GUARD' or r['source_vertex_error']!=0 or r['native_vertex_error']!=0 for r in endpoints):raise ValueError('Actual complete source/native loop endpoint geometry must repeat first exactly before timing exclusion')
                endpoint_identity=dict(audit_sha256=sha(audit_path),actual_actor_join_rows=endpoints,RAW_pixel_equality=pixel_sha(frames[0])==pixel_sha(frames[-1]),native_frame_labels_may_differ=True)
                frames=frames[:-1];records=records[:-1]
            width,height=frames[0].size;strip=Image.new('RGB',(width,height*len(frames)))
            for i,f in enumerate(frames):strip.paste(f,(0,i*height))
            palette=strip.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE);indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
            starts=[round(i*1000/60/10)*10 for i in range(len(frames)+1)];durations=[b-a for a,b in zip(starts,starts[1:])]
            if min(durations)<10 or any(d%10 for d in durations):raise ValueError('Exact10ms presentation grid required')
            stem='zangief-'+slot.lower().replace('_','-')+'-'+mode;gif=out/(stem+'.gif');indexed[0].save(gif,save_all=True,append_images=indexed[1:],loop=0,duration=durations,disposal=1,optimize=False)
            expected=[]
            for image,duration in zip(indexed,durations):expected.extend([pixel_sha(image)]*(duration//10))
            decoded=[];actual=[];actual_rows=[];elapsed=0
            with Image.open(gif) as image:
                for i in range(image.n_frames):
                    image.seek(i);duration=image.info.get('duration');frame=image.convert('RGB').copy()
                    if not isinstance(duration,int) or duration<10 or duration%10:raise ValueError('Actual decoded duration differs from10ms grid')
                    h=pixel_sha(frame);decoded.append(frame);actual.extend([h]*(duration//10));actual_rows.append(dict(decoded_frame=i,start_ms=elapsed,duration_ms=duration,RGB_sha256=h));elapsed+=duration
            if expected!=actual or elapsed!=starts[-1]:raise ValueError('Actual decoded GIF pixels/timeline differ from indexed input: '+stem)
            raw_sheet=out/(stem+'-RAW.png');actual_sheet=out/(stem+'-ACTUAL-decoded.png');board(raw_frames,[(f'tick{r["tick"]}',f'{starts[i]}ms +{durations[i]}ms'if i<len(durations)else'duplicate loop endpoint / untimed')for i,r in enumerate(raw_records)],raw_sheet,'Zangief '+slot+' / '+mode+' / ALL RAW RGB');board(decoded,[(f'decoded{r["decoded_frame"]}',f'{r["start_ms"]}ms +{r["duration_ms"]}ms') for r in actual_rows],actual_sheet,'Zangief '+slot+' / '+mode+' / ACTUAL GIF decode')
            proof['movies'].append(dict(slot=slot,mode=mode,GIF=str(gif),GIF_sha256=sha(gif),native_clip_loop=tuning['loop'],presentation_GIF_repeats=True,source_integer_samples=len(raw_records),timed_source_integer_samples=len(records),loop_duplicate_endpoint_excluded_from_timing=tuning['loop'],exact_loop_endpoint_geometry_proof=endpoint_identity,all_RAW_records=raw_records,actual_decoded_frames=len(decoded),duration_ms=elapsed,RAW_sheet_sha256=sha(raw_sheet),actual_decoded_sheet_sha256=sha(actual_sheet),RAW_sheet=str(raw_sheet),actual_decoded_sheet=str(actual_sheet),raw_records=[dict(tick=r['tick'],image=r['image'],PNG_sha256=r['image_sha256'],start_ms=s,duration_ms=d,indexed_RGB_sha256=pixel_sha(f)) for r,s,d,f in zip(records,starts,durations,indexed)],actual_decoded_rows=actual_rows,indexed_to_decoded_timeline_sha256=hashlib.sha256(''.join(expected).encode('ascii')).hexdigest()))
    front_images=[]
    for r in front['records']:
        with Image.open(study/'packed-contact-front'/r['image']) as f:front_images.append(f.convert('RGB'))
    front_board=out/'all46-packed-front-RAW.png';board(front_images,[(r['slot'],'tick'+str(r['tick'])) for r in front['records']],front_board,'Zangief / all46 ACTUAL packed front contact poses')
    for mode,manifest in manifests.items():
        if any(sha(folders[mode]/r['image'])!=r['image_sha256'] for r in manifest['records']):raise ValueError('Encoding changed a RAW input')
    if any(sha(study/'packed-contact-front'/r['image'])!=r['image_sha256'] for r in front['records']) or sha(author['candidate'])!=author['candidate_sha256']:raise ValueError('Encoding changed a contact/source input')
    if len(proof['movies'])!=12 or len(front['records'])!=46:raise ValueError('Exactly six source/six packed movies and46front contacts required')
    proof.update(pass_all=True,actual_packed_front_board=str(front_board),actual_packed_front_board_sha256=sha(front_board),movie_count=12,raw_main_frame_count=316,no_render_or_package_change=True)
    (out/'encoding.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(pass_all=True,movies=12,output=str(out/'encoding.json'))))


if __name__=='__main__':main()
