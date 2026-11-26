"""Assemble only verified render-manifest records; no historical PNG globbing."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();folder=a.output_dir.resolve()
    manifest_path=folder/'packed-review/preview.json';m=json.loads(manifest_path.read_text())
    if m['contacts_only'] or m['packed_reconstruction']['repeated_scrambled_order_error']>1e-5:raise ValueError('Use complete verified packed-motion manifest')
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14);result={}
    titles={'NSP_GROUND':('Neutral B: book strike','Ground'),'NSP_AIR':('Neutral B: book strike','Air'),
        'USP_GROUND':('Up B: book hop','Ground'),'USP_AIR':('Up B: book hop','Air'),
        'FALL_SPECIAL':('Helpless fall',''),'LANDING_SPECIAL':('Landing','')}
    for slot,view in sorted({(r['slot'],r['view']) for r in m['records']}):
        rows=sorted((r for r in m['records'] if r['slot']==slot and r['view']==view),key=lambda r:r['frame']);frames=[];sources=[]
        for row in rows:
            source=Path(row['path']);image=Image.open(source).convert('RGB');canvas=Image.new('RGB',(360,525),(17,23,36));canvas.paste(image,(20,52));draw=ImageDraw.Draw(canvas)
            title,variant=titles[slot];draw.text((10,8),'Mises | '+title,font=font,fill='white');draw.text((10,30),variant,font=small,fill=(180,198,220))
            draw.text((10,467),'Original fictional design | verified packed poses',font=small,fill=(180,198,220))
            draw.text((10,488),'Gameplay travel/effects not simulated',font=small,fill=(180,198,220))
            draw.text((10,509),'NOT game footage',font=small,fill=(180,198,220));frames.append(canvas)
            sources.append(dict(frame=row['frame'],path=str(source),sha256=sha(source)))
        palette=Image.new('RGB',(360*min(8,len(frames)),525))
        for i in range(min(8,len(frames))):palette.paste(frames[round(i*(len(frames)-1)/max(1,min(8,len(frames))-1))],(i*360,0))
        palette=palette.quantize(colors=224);indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
        times=[round(r['frame']*100/60)*10 for r in rows];durations=[b-a for a,b in zip(times,times[1:])]+[500]
        path=folder/(slot.lower()+'-'+view+'-packed.gif');indexed[0].save(path,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
        columns=min(4,len(frames));count=min(8,len(frames));sheet=Image.new('RGB',(360*columns,525*((count+columns-1)//columns)),(17,23,36))
        for i in range(count):sheet.paste(frames[round(i*(len(frames)-1)/max(1,count-1))],(i%columns*360,i//columns*525))
        sheet.save(path.with_suffix('.sheet.png'));result[slot]=dict(path=str(path),sha256=sha(path),source_frames=sources,total_duration_ms=sum(durations),rest_pause_ms=500,source_fps=60)
    root=Path(__file__).resolve().parents[2]
    evidence_hashes={name:sha(root/path) for name,path in {
        'renderer':'scripts/mises/render_signatures.py','native_pose_helper':'scripts/mises/native_pose.py',
        'profile':'extra_characters/Mises/profile.json','actual_native_model':'extra_characters/Mises/character.bin'}.items()}
    (folder/'verified-gifs.json').write_text(json.dumps(dict(outputs=result,render_manifest_sha256=sha(manifest_path),native_geometry=m['packed_reconstruction'],
        source_candidate_sha256=m['candidate_sha256'],evidence_hashes=evidence_hashes,game_footage=False),indent=2)+'\n')
    print(json.dumps({slot:r['path'] for slot,r in result.items()}))


if __name__=='__main__':main()
