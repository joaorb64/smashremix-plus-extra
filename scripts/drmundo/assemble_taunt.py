"""Exact10ms indexed/decoded timing proof for finite60-tick source/native studies.

61 sampled poses are shown for1020ms, including one ordinary terminal sample;
there is no extra terminal hold. GIF repetition is an inspection convenience.
"""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pixels(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
def edge(tick):return round(tick*1000/60/10)*10


def board(frames,path,title):
    width,height=232,260;columns=8;rows=math.ceil(len(frames)/columns);image=Image.new('RGB',(columns*width,rows*height+40),(22,29,41));draw=ImageDraw.Draw(image);draw.text((10,10),title,fill=(240,245,255))
    for i,(frame,caption)in enumerate(frames):
        x=(i%columns)*width;y=(i//columns)*height+40;preview=frame.copy();preview.thumbnail((width-6,height-38));image.paste(preview,(x+(width-preview.width)//2,y));draw.text((x+4,y+height-32),caption,fill=(210,220,235))
    image.save(path)


def assemble(manifest_path,out,label,source_sha,audit_sha):
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'));records=manifest['records']
    if not manifest['pass_all']or manifest['sequence']!='all'or manifest['view']!='side'or manifest['source_fps']!=60 or manifest['source_sha256']!=source_sha or manifest['source_audit_sha256']!=audit_sha or len(records)!=61 or[r['source_frame']for r in records]!=list(range(61)):raise ValueError('Same-source complete61 integer side poses required')
    originals=[]
    for row in records:
        p=Path(row['image'])
        if sha(p)!=row['sha256']:raise ValueError('Sealed rendered PNG differs: '+str(p))
        with Image.open(p)as raw:originals.append(raw.convert('RGB'))
    if len({im.size for im in originals})!=1:raise ValueError('Fixed rendered canvas dimensions required')
    # One shared palette stabilizes both indexed reference and decoded frames.
    # Quantization loss versus RAW is measured separately, never called zero.
    sample=np.concatenate([np.asarray(im)[::4,::4].reshape((-1,3))for im in originals],axis=0);palette=Image.fromarray(sample.reshape((-1,1,3))).quantize(colors=256,method=Image.Quantize.MEDIANCUT);indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in originals];expected=[im.convert('RGB')for im in indexed];durations=[edge(i+1)-edge(i)for i in range(61)];gif=out/f'quiet-boast-{label}.gif';indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
    decoded=[];clock=0
    with Image.open(gif)as image:
        for i in range(image.n_frames):
            image.seek(i);duration=image.info.get('duration');frame=image.convert('RGB')
            if type(duration)is not int or duration<=0 or duration%10:raise ValueError('Actual decoded GIF has invalid10ms duration')
            decoded.append(dict(index=i,start_ms=clock,duration_ms=duration,end_ms=clock+duration,image=frame));clock+=duration
    if clock!=edge(61)or clock!=sum(durations):raise ValueError('Actual decoded timeline differs from61 quantized source ticks')
    expected_ticks=[];actual_ticks=[]
    for i,duration in enumerate(durations):expected_ticks.extend([pixels(expected[i])]*(duration//10))
    for row in decoded:actual_ticks.extend([pixels(row['image'])]*(row['duration_ms']//10))
    if expected_ticks!=actual_ticks:raise ValueError('Indexed reference and actual decoded GIF pixels differ on10ms timeline')
    raw_frames=[(im,f'tick{i} | start_ms={edge(i)}\nduration_ms={durations[i]}')for i,im in enumerate(originals)];decoded_frames=[(row['image'],f"decoded{row['index']} | start_ms={row['start_ms']}\nduration_ms={row['duration_ms']}")for row in decoded];raw_board=out/f'{label}-RAW-all-frames.png';actual_board=out/f'{label}-ACTUAL-decoded-all-frames.png';board(raw_frames,raw_board,'Classic Mundo original quiet boast | RAW '+label+' | finite60ticks/61poses/no extra hold');board(decoded_frames,actual_board,'Classic Mundo original quiet boast | ACTUAL decoded '+label+' | measured timestamps/durations')
    errors=[np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16))for a,b in zip(originals,expected)]
    return dict(mode=label,manifest=str(manifest_path),manifest_sha256=sha(manifest_path),raw_pngs={str(Path(r['image'])):r['sha256']for r in records},gif=str(gif),gif_sha256=sha(gif),raw_frames=61,actual_decoded_frames=len(decoded),actual_total_ms=clock,native_resource_intervals=60,terminal_sample_has_only_ordinary_tick_duration=True,extra_terminal_hold_ms=0,indexed_reference_to_actual_decoded_10ms_pixels_exact=True,raw_to_indexed_quantization_max_channel_error=max(int(q.max())for q in errors),raw_to_indexed_quantization_mean_channel_error=float(np.mean([q.mean()for q in errors])),raw_board=dict(path=str(raw_board),sha256=sha(raw_board)),actual_decoded_board=dict(path=str(actual_board),sha256=sha(actual_board)),expected_timeline=[dict(tick=i,start_ms=edge(i),duration_ms=durations[i],indexed_RGB_sha256=pixels(im))for i,im in enumerate(expected)],actual_decoded_timeline=[{k:v for k,v in row.items()if k!='image'}|dict(actual_RGB_sha256=pixels(row['image']))for row in decoded],raw_images_unchanged=all(sha(r['image'])==r['sha256']for r in records))


def main():
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--source-manifest',type=Path,required=True);p.add_argument('--packed-manifest',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every accepted encoding/decoded review')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['source_sha256']!=author['candidate_sha256']or audit['native_animation_sha256']!=sha(folder/'animations/TAUNT.bin')or sha(author['candidate'])!=author['candidate_sha256']:raise ValueError('Exact saved source/audit/native required')
    out.mkdir(parents=True);rows=[assemble(a.source_manifest.resolve(),out,'source',author['candidate_sha256'],sha(a.audit)),assemble(a.packed_manifest.resolve(),out,'native',author['candidate_sha256'],sha(a.audit))];proof=dict(pass_all=True,source_sha256=author['candidate_sha256'],authoring_sha256=sha(folder/'authoring.json'),source_audit_sha256=sha(a.audit),native_animation_sha256=sha(folder/'animations/TAUNT.bin'),rows=rows,all_raw_PNGs_preserved=all(r['raw_images_unchanged']for r in rows),finite60tick_motion_GIF_repeats_for_review_only=True,quiet_placeholder_no_audio_or_authentic_voice_claim=True,native_VI_and_live_gameplay_not_claimed=True)
    if not proof['all_raw_PNGs_preserved']:raise ValueError('Encoding changed a sealed RAW PNG')
    (out/'encoding-proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,movies=len(rows),actual_decoded_frames=[r['actual_decoded_frames']for r in rows],durations_ms=[r['actual_total_ms']for r in rows])))


if __name__=='__main__':main()
