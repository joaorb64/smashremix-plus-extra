"""Four labeled sample contact boards from existing80 PNGs; no movie claim."""
import argparse,hashlib,json,os,sys
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=next(p for p in Path(__file__).resolve().parents if(p/'Pipfile').is_file())
sys.path[:0]=[str(Path(__file__).resolve().parent),str(ROOT)]
import defensive_data_v2 as D
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing coordinator sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();D.guard_readiness(a.readiness)
    study=a.study.resolve();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'artifacts/rodman')or out.exists():raise ValueError('Fresh artifact output required')
    allrecords=[];sources=set();authors=set();audits=set();boards=[];out.mkdir(parents=True)
    for mode in ('source','packed'):
        for view in ('front','side'):
            folder=study/(mode+'-'+view+'-prefix');m=json.loads((folder/'preview.json').read_bytes());records=m['records']
            expected=[(s,t)for s in D.TAKES for t in D.PREFIX[s]]
            if not m['pass_all']or m['frame_count']!=20 or m['full_visual_acceptance']or [(r['slot'],r['tick'])for r in records]!=expected:raise ValueError('Exact selected20 identity/order required')
            sources.add(m['source_sha256']);authors.add(m['authoring_sha256']);audits.add(m['audit_sha256'])
            board=Image.new('RGB',(5*192,4*224),(23,29,38));draw=ImageDraw.Draw(board)
            for i,r in enumerate(records):
                image=folder/r['image']
                if sha(image)!=r['sha256']:raise ValueError('Actual preview bytes changed')
                with Image.open(image)as im:thumb=im.convert('RGB');thumb.thumbnail((192,192))
                x,y=i%5*192,i//5*224;board.paste(thumb,(x+(192-thumb.width)//2,y));draw.text((x+3,y+193),r['slot']+' '+str(r['tick']),fill='white');draw.text((x+3,y+207),mode+' '+view+' / sample only',fill=(190,205,220));allrecords.append(dict(path=str(image),sha256=r['sha256'],slot=r['slot'],tick=r['tick'],mode=mode,view=view))
            path=out/(mode+'-'+view+'-selected20.png');board.save(path);boards.append(dict(path=str(path),sha256=sha(path),numeric_prefix_pass=m['numeric_prefix_pass']))
    if len(sources)!=1 or len(authors)!=1 or len(audits)!=1 or len(allrecords)!=80:raise ValueError('Matched source/packed prefix identities required')
    value=dict(schema='rodman-selected20-defensive-source-packed-boards-v1',completed=True,source_sha256=sources.pop(),author_sha256=authors.pop(),audit_sha256=audits.pop(),RAW_frames=80,boards=boards,records=allrecords,full_movie_or_visual_acceptance=False,native_or_installed=False)
    (out/'boards.json').write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(completed=True,images=80,boards=4)))
if __name__=='__main__':main()
