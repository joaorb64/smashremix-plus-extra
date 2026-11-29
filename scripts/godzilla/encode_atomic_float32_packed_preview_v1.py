"""Complete actual Float32 packed finite movies; unchanged pixel/timing proof."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.godzilla.encode_atomic_coherent_packets_v1 import need,read,sha
DURATION=72
STUDY=('GROUND','AIR')


def pixel_sha(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def board(images,labels,path,title):
    out=Image.new('RGB',(960,48+184*math.ceil(len(images)/6)),(24,31,43));draw=ImageDraw.Draw(out);draw.text((10,10),title,fill='white')
    for i,(frame,label)in enumerate(zip(images,labels)):
        small=frame.copy();small.thumbnail((160,160),Image.Resampling.LANCZOS);x,y=i%6*160,48+i//6*184
        out.paste(small,(x+(160-small.width)//2,y));draw.text((x+4,y+162),label,fill='white')
    out.save(path)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Use root existing sole resource lease')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--preview-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    manifest=a.preview_dir/'preview.json';r=read(manifest)
    need(r['schema']=='godzilla-actual-Float32-packed-preview-v1'and r['pass_all']and
         not r['source_or_oracle_poses_used_for_motion']and r['native_aliases_semantically_flattened_offline']and
         not r['actual_native_alias_refresh_draw']and r['actual_faces']==600 and r['actual_corners_per_frame']==1800 and
         r['slot']in STUDY and r['view']in('front','side')and r['source_fps']==60 and r['duration']==DURATION and r['loop']is False and
         [v['tick']for v in r['records']]==list(range(DURATION+1)),'Actual complete finite73 encoded-byte packed manifest required')
    need(not a.output_dir.exists(),'Preserve every encoding attempt')
    frames=[]
    for row in r['records']:
        path=a.preview_dir/row['image'];need(sha(path)==row['sha256'],'Every actual RAW image must match')
        with Image.open(path)as image:frames.append(image.convert('RGB'))
    need(len({f.size for f in frames})==1,'Fixed full clip dimensions required')
    width,height=frames[0].size;strip=Image.new('RGB',(width,height*len(frames)))
    for i,frame in enumerate(frames):strip.paste(frame,(0,i*height))
    palette=strip.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE)for f in frames]
    starts=[round(i*1000/60/10)*10 for i in range(len(frames)+1)];durations=[b-a for a,b in zip(starts,starts[1:])]
    a.output_dir.mkdir(parents=True);gif=a.output_dir/'packed.gif'
    indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=1,optimize=False)
    expected=[pixel_sha(f)for f,d in zip(indexed,durations)for _ in range(d//10)];actual=[];decoded=[];details=[];elapsed=0
    with Image.open(gif)as image:
        for i in range(image.n_frames):
            image.seek(i);duration=image.info.get('duration');need(type(duration)is int and duration>=10 and duration%10==0,'Real decoded10ms timing required')
            frame=image.convert('RGB').copy();digest=pixel_sha(frame);decoded.append(frame);actual.extend([digest]*(duration//10))
            details.append(dict(index=i,start_ms=elapsed,duration_ms=duration,RGB_sha256=digest));elapsed+=duration
    need(expected==actual and elapsed==starts[-1],'Complete actual decoded pixel/time sequence must equal indexed inputs')
    raw_board=a.output_dir/'all-RAW.png';decoded_board=a.output_dir/'all-decoded.png'
    board(frames,['tick'+str(i)for i in range(len(frames))],raw_board,r['slot']+' '+r['view']+' / ALL PACKED RAW')
    board(decoded,[str(x['start_ms'])+'ms'for x in details],decoded_board,r['slot']+' '+r['view']+' / ALL ACTUAL GIF DECODE')
    result=dict(schema='godzilla-actual-Float32-packed-encoding-v1',pass_packed_encoding=True,preview_manifest_sha256=sha(manifest),
        actual_source_scene_sha256=r['actual_source_scene_sha256'],actual_packet_sha256=r['actual_packet_sha256'],
        actual_encoding_sha256=r['actual_encoding_sha256'],actual_byte578_sha256=r['actual_byte578_sha256'],
        corresponding_source_preview_sha256=r['corresponding_source_preview_sha256'],slot=r['slot'],view=r['view'],
        original_RAW_records=r['records'],packed_integer_samples=73,actual_decoded_frames=len(decoded),actual_duration_ms=elapsed,
        indexed_to_decoded_pixel_timeline_exact=True,actual_decoded_rows=details,
        encoded_clip_finite=True,presentation_GIF_repeats=True,extra_terminal_hold_ms=0,
        endpoint_policy='Every0..72 actual decoded pose retained; ordinary finite endpoint. GIF includes73 display samples, not a chosen gameplay duration.',
        GIF_sha256=sha(gif),RAW_board_sha256=sha(raw_board),decoded_board_sha256=sha(decoded_board),
        quantization_is_lossy=True,actual_native_alias_draw_Size_File_GPU_firing_or_gameplay_accepted=False,
        semantic_alias_flattening_and_nearest_repeat_diffuse_CPU_proxy_only=True)
    (a.output_dir/'encoding.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
