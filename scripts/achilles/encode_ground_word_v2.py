"""Full raw+actual-decoded28 movies/boards; no sparsely sampled review claim."""
import argparse,json,os,sys
from pathlib import Path
from PIL import Image,ImageDraw
sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_reach_data_v4 as D
from scripts.achilles import ground_word_export_contract_v2 as C


def boards(frames,folder,label,cell=160):
    rows=[];cols=6;per=36
    for start in range(0,len(frames),per):
        group=frames[start:start+per];sheet=Image.new('RGB',(cols*cell,6*(cell+20)),(29,36,47));draw=ImageDraw.Draw(sheet)
        for n,(im,note)in enumerate(group):
            tile=im.copy();tile.thumbnail((cell,cell));x=(n%cols)*cell;y=(n//cols)*(cell+20)
            sheet.paste(tile,(x,y));draw.text((x+3,y+cell+2),note,fill='white')
        path=folder/(label+'-'+str(start//per).zfill(2)+'.png');sheet.save(path)
        rows.append(dict(image=str(path.resolve()),sha256=D.sha(path),first=start,count=len(group)))
    return rows


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--derived-dir',type=Path,required=True);p.add_argument('--derived-sha256',required=True);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--audit-sha256',required=True);p.add_argument('--source-front',type=Path,required=True);p.add_argument('--source-side',type=Path,required=True)
    p.add_argument('--packed-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();D.need(a.study_dir.resolve()==C.P.STUDY and a.author_sha256==C.P.AUTHOR,'Original source55 author/path required');author,derived,audit=C.require_audit(a.derived_dir,a.derived_sha256,a.audit,a.audit_sha256);a.output_dir.mkdir(parents=True,exist_ok=False)
    inputs=[];streams={}
    for view,folder in(('front',a.source_front),('side',a.source_side)):
        path=folder/'preview-manifest.json';r=D.read(path);D.need(r['schema']=='achilles-ground-word-source-movie-v1'and
            r['actual_author_sha256']==a.author_sha256 and r['actual_audit_sha256']==a.audit_sha256 and r['actual_derived_export_sha256']==a.derived_sha256 and r['view']==view and
            r['source_sha256']==author['candidate_sha256']and r['step']==1 and r['source_fps']==60 and
            len(r['records'])==D.EXPECTED_INTEGER_LABELS,'Actual full source manifests/front-side clocks')
        inputs.append(dict(path=str(path),sha256=D.sha(path)))
        for slot,spec in D.MOTIONS.items():
            selected=[row for row in r['records']if row['slot']==slot]
            D.need([row['source_frame']for row in selected]==list(range(spec['duration']+1)),'Complete source interval')
            streams[('source',slot,view)]=[(Path(row['image']),row['image_sha256'])for row in selected]
    path=a.packed_dir/'packed-preview.json';r=D.read(path);inputs.append(dict(path=str(path),sha256=D.sha(path)))
    D.need(r['schema']=='achilles-ground-word-packed-movie-v1'and r['actual_author_sha256']==a.author_sha256 and
           r['actual_audit_sha256']==a.audit_sha256 and r['actual_derived_export_sha256']==a.derived_sha256 and r['candidate_sha256']==author['candidate_sha256']and
           r['actual_source_native_faces']==2383 and len(r['original_native_texture_sha256'])==16 and
           len(r['records'])==2*D.EXPECTED_INTEGER_LABELS,'Actual full packed manifest')
    for slot,spec in D.MOTIONS.items():
        for view in('front','side'):
            selected=[row for row in r['records']if row['slot']==slot and row['view']==view]
            D.need([row['tick']for row in selected]==list(range(spec['duration']+1)),'Complete packed interval')
            streams[('packed',slot,view)]=[(Path(row['image']),row['sha256'])for row in selected]
    result=dict(schema='achilles-ground-word-full28-encoding-v1',pass_all=False,movies=[],boards=[],inputs=inputs,
        author_sha256=a.author_sha256,audit_sha256=a.audit_sha256,derived_export_sha256=a.derived_sha256,candidate_sha256=author['candidate_sha256'],
        native_GPU_gameplay_or_foot_synchronization_verified=False)
    raw_count=decoded_count=0
    for(kind,slot,view),files in streams.items():
        frames=[]
        for i,(path,h)in enumerate(files):
            D.need(D.sha(path)==h,'Actual RAW PNG changed')
            with Image.open(path)as im:frames.append((im.convert('RGB'),str(i)))
        raw_count+=len(frames);stem=kind+'-'+slot.lower()+'-'+view
        result['boards']+=boards(frames,a.output_dir,stem+'-RAW')
        timed=frames[:-1]if D.MOTIONS[slot]['loop']else frames
        boundaries=[round(i*100/60)*10 for i in range(len(timed)+1)];durations=[b-a for a,b in zip(boundaries,boundaries[1:])]
        palette=Image.new('RGB',(frames[0][0].width*6,frames[0][0].height))
        for i in range(6):palette.paste(timed[round(i*(len(timed)-1)/5)][0],(i*frames[0][0].width,0))
        palette=palette.quantize(colors=224)
        indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im,label in timed]
        movie=a.output_dir/(stem+'.gif');indexed[0].save(movie,save_all=True,append_images=indexed[1:],duration=durations,
            loop=0,disposal=2,optimize=False)
        decoded=[];elapsed=0
        with Image.open(movie)as im:
            for i in range(im.n_frames):
                im.seek(i);dt=im.info['duration'];D.need(dt>0,'Positive actual GIF intervals')
                decoded.append((im.convert('RGB'),str(elapsed)+'ms +'+str(dt)));elapsed+=dt
        D.need(elapsed==sum(durations),'Actual encoded timeline must match complete60Hz clock; no terminal pause')
        decoded_count+=len(decoded);result['boards']+=boards(decoded,a.output_dir,stem+'-DECODED')
        result['movies'].append(dict(kind=kind,slot=slot,view=view,gif=str(movie.resolve()),sha256=D.sha(movie),
            raw_image_sha256=[h for path,h in files],raw_labels=len(frames),timed_labels=len(timed),
            decoded_frames=len(decoded),actual_duration_ms=elapsed,extra_terminal_hold_ms=0))
    D.need(len(streams)==len(result['movies'])==28 and raw_count==4*D.EXPECTED_INTEGER_LABELS,'Complete28 movies/1340RAW')
    D.need(len(result['boards'])==96,'All96 complete RAW/decoded boards required')
    result.update(pass_all=True,verified_RAW_count=raw_count,actual_decoded_frames=decoded_count,
        actual_viewed_by_agent=False,full_visual_review_pending=True,helper_sha256=D.sha(__file__))
    (a.output_dir/'encoding.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,movies=28,RAW=raw_count,decoded=decoded_count,boards=len(result['boards']))))


if __name__=='__main__':main()
