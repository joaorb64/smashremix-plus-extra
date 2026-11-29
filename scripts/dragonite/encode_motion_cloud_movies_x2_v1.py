"""Eight complete source/native60Hz GIFs, RAW/guide/actual-decode boards.

LOOP duplicate EOF remains in RAW proof and is omitted from playback; finite
EOF would receive one ordinary sample with no added hold or forced repetition.
"""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import traceback

from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import movie_motion_x2_v1 as M
from scripts.dragonite import motion_x2_support as X
from scripts.dragonite import native_model_data_v1 as D


def pixels(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def board(frames,label,path):
    result=Image.new('RGB',(6*160,((len(frames)+5)//6)*190),(24,30,40));draw=ImageDraw.Draw(result)
    for i,frame in enumerate(frames):
        thumbnail=frame.copy();thumbnail.thumbnail((160,160));x,y=(i%6)*160,(i//6)*190
        result.paste(thumbnail,(x+(160-thumbnail.width)//2,y));draw.text((x+4,y+163),label+' '+str(i),fill='white')
    result.save(path)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('candidate','study','source-samples','native-hi','native-lo','root-review','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--preview',type=Path,action='append',required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-x2-eight-full-source-native-movies-v1',pass_all=False,movies=[],root_visually_accepted=False,
        native_display_GPU_or_functional_accepted=False)
    try:
        data=M.require_inputs(a)
        expected={(slot,mode,view)for slot in X.CLIPS for mode in ('source','native')for view in ('front','side')}
        manifests={}
        for manifest in a.preview:
            proof=D.read(manifest);rows=proof['frames'];key=rows[0]['slot'],proof['mode'],proof['view']
            D.need(key in expected and key not in manifests and proof['pass_all'] and proof['source_fps']==60,
                   'All eight distinct complete source/native Idle/Walk front/side manifests required')
            clip=X.CLIPS[key[0]]
            D.need(proof['source_sha256']==data['author']['candidate_sha256'] and proof['actual_source578_sha256']==M.ACTUAL_SOURCE578_SHA256 and
                proof['actual_native578_hi_sha256']==M.ACTUAL_NATIVE578_HI_SHA256 and proof['actual_native578_lo_sha256']==M.ACTUAL_NATIVE578_LO_SHA256 and
                proof['actual_root_quarter_review_sha256']==M.ACTUAL_ROOT_QUARTER_REVIEW_SHA256 and
                proof['candidate_sha256']==D.sha(a.candidate/'neutral-bind-candidate.json') and
                proof['helper_sha256']==D.sha(ROOT/'scripts/dragonite/render_motion_clouds_x2_v1.py') and
                proof['duration_ticks']==clip['duration'] and proof['loop']==clip['loop'] and
                [r['tick']for r in rows]==list(range(clip['duration']+1)) and rows[-1]['full_loop_endpoint'],
                'Actual same-source/native proofs and every integer/endpoint are required before encoding')
            manifests[key]=(manifest,proof)
        D.need(set(manifests)==expected,'No missing source/native/view/clip movie may be skipped')
        totalRAW=totaldecoded=0;protected=dict(data['protected'])
        for key in sorted(manifests):
            manifest,proof=manifests[key];protected[str(manifest.resolve())]=D.sha(manifest)
            raw,guides=[],[]
            for row in proof['frames']:
                path,gp=manifest.parent/row['image'],manifest.parent/row['guide_image']
                D.need(D.sha(path)==row['sha256'] and D.sha(gp)==row['guide_sha256'],'Actual RAW/guide frame changed')
                protected[str(path.resolve())]=row['sha256'];protected[str(gp.resolve())]=row['guide_sha256']
                with Image.open(path)as im:raw.append(im.convert('RGB').copy())
                with Image.open(gp)as im:guides.append(im.convert('RGB').copy())
            width,height=raw[0].size
            D.need(all(im.size==(width,height)for im in raw+guides),'Actual RAW/guide dimensions differ')
            strip=Image.new('RGB',(width,height*len(raw)))
            for i,image in enumerate(raw):strip.paste(image,(0,i*height))
            palette=strip.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
            indexed_raw=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in raw]
            indexed=indexed_raw[:-1]if proof['loop']else indexed_raw
            starts=[round(i*1000/60/10)*10 for i in range(len(indexed)+1)]
            durations=[b-a for a,b in zip(starts,starts[1:])]
            D.need(all(v in (10,20)for v in durations),'Ordinary60Hz-to-GIF centisecond schedule changed')
            slot,mode,view=key;name=slot.lower()+'-'+mode+'-'+view;gif=a.output/(name+'.gif')
            options=dict(save_all=True,append_images=indexed[1:],duration=durations,disposal=1,optimize=False)
            if proof['loop']:options['loop']=0
            indexed[0].save(gif,**options)
            expected_timeline=[pixels(im)for im,duration in zip(indexed,durations)for _ in range(duration//10)]
            actual_timeline,decoded,decoded_rows=[],[],[]
            decoded_dir=a.output/(name+'-ACTUAL-decoded');decoded_dir.mkdir()
            with Image.open(gif)as im:
                for i in range(im.n_frames):
                    im.seek(i);frame=im.convert('RGB').copy();duration=im.info.get('duration',0)
                    D.need(duration>=10 and duration%10==0,'Actual GIF timing leaves10ms grid')
                    path=decoded_dir/('%04d.png'%i);frame.save(path)
                    decoded.append(frame);actual_timeline.extend([pixels(frame)]*(duration//10))
                    decoded_rows.append(dict(frame=i,duration_ms=duration,path=str(path.resolve()),sha256=D.sha(path),RGB_pixels_sha256=pixels(frame)))
            D.need(actual_timeline==expected_timeline,'Actual indexed→decoded GIF pixel/timing timeline differs')
            expected_ms=round((proof['duration_ticks']+(0 if proof['loop']else 1))*1000/60/10)*10
            D.need(starts[-1]==expected_ms,'Ordinary finite/LOOP endpoint duration changed or terminal hold added')
            boards=[]
            for label,frames in [('RAW',raw),('GUIDE',guides),('ACTUAL-decoded',decoded)]:
                path=a.output/(name+'-'+label+'.png');board(frames,label,path)
                boards.append(dict(kind=label,all_frames=len(frames),path=str(path.resolve()),sha256=D.sha(path)))
            totalRAW+=len(raw);totaldecoded+=len(decoded)
            result['movies'].append(dict(slot=slot,mode=mode,view=view,GIF=str(gif.resolve()),GIF_sha256=D.sha(gif),
                source_manifest=str(manifest.resolve()),source_manifest_sha256=D.sha(manifest),RAW_samples=len(raw),encoded_samples=len(indexed),
                actual_decoded_frames=len(decoded),actual_decoded=decoded_rows,duration_ms=starts[-1],source_fps=60,
                ordinary_GIF_durations_ms=durations,loop=proof['loop'],loop_duplicate_EOF_omitted=proof['loop'],
                every_RAW_endpoint_retained=True,terminal_pause_added=False,indexed_to_decoded_timeline_exact=True,
                RAW_vs_indexed_palette_lossless=False,contact_boards=boards))
        D.need(len(result['movies'])==8 and totalRAW==584 and all(D.sha(path)==h for path,h in protected.items()),
               'All8 complete movies/all584 RAW frames and unchanged source/native inputs required')
        X.require_frozen(a.readiness)
        result.update(pass_all=True,actual_RAW_frames=totalRAW,actual_decoded_frames=totaldecoded,complete_contact_boards=24,
            source578_sha256=M.ACTUAL_SOURCE578_SHA256,native578_hi_sha256=M.ACTUAL_NATIVE578_HI_SHA256,native578_lo_sha256=M.ACTUAL_NATIVE578_LO_SHA256,
            actual_root_quarter_review_sha256=M.ACTUAL_ROOT_QUARTER_REVIEW_SHA256,helper_sha256=D.sha(__file__),
            protected_input_RAW_sha256=protected,
            endpoint_policy='RAW contains0..duration. LOOP duplicate EOF omitted in playback; ordinary finite EOF one60Hz sample, no extra pause/forced loop. Current96/48 clips bothLOOP.',
            boundary='Complete actual-cloud CPU movies and palette-indexed/decoded timeline, not RSP/RDP/display38/GPU/physics/items/Files/heap/live acceptance.')
        D.write(a.output/'encoding.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();D.write(a.output/'encoding.json',result);raise


if __name__=='__main__':main()
