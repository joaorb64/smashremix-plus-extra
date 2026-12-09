"""Diagnostic saved41/failed-LIN integer movies; fractional errors remain unqualified.

RAW quantization is lossy; indexed input versus actual GIF-decoded pixels and
the10ms timeline must match exactly. No renderer, source save or native CPU.
"""
import argparse,hashlib,os,sys,traceback
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import drive41_lin_diagnostic_context_v1 as D
from scripts.zangief.assemble_punches import board,pixel_sha


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--study',required=True,type=Path);p.add_argument('--author-sha256',required=True)
    p.add_argument('--audit',required=True,type=Path);p.add_argument('--source-front',required=True,type=Path)
    p.add_argument('--source-side',required=True,type=Path);p.add_argument('--packed-front',required=True,type=Path)
    p.add_argument('--packed-side',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();study=a.study.resolve();out=a.output.resolve();D.need(out==ROOT/'artifacts/zangief/drive41-failed-LIN-movies-20261209-v1/media','Exact fresh diagnostic media destination required');out.mkdir(parents=True,exist_ok=False)
    proof=dict(schema='zangief-source41-failed-LIN-integer-movie-encoding-v1',pass_all=False,movies=[])
    def save():(out/'encoding.json').write_bytes(D.encode(proof))
    try:
        author,audit=D.require_diagnostic(study,a.author_sha256,a.audit);audit_sha=D.sha(a.audit)
        D.need(audit['pass_all']is False and (audit['quarter_rows'],audit['hurt_rows_count'])==(319,3509),'This media is tied to the exact failed LIN subject, not qualification')
        folders={('source','front'):a.source_front.resolve(),('source','side'):a.source_side.resolve(),
            ('packed','front'):a.packed_front.resolve(),('packed','side'):a.packed_side.resolve()}
        manifests={k:D.read(folder/'preview.json')for k,folder in folders.items()}
        raw_count=0
        for (mode,view),manifest in manifests.items():
            helper=ROOT/'scripts/zangief'/('render_drive41_source_v1.py'if mode=='source'else'render_drive41_decoded_v1.py')
            D.need(manifest['pass_all']and manifest['mode']==mode and manifest['view']==view and
                manifest['sequence']=='all'and manifest['source_fps']==60 and
                manifest['source_sha256']==author['candidate_sha256']and manifest['authoring_sha256']==a.author_sha256 and
                manifest['audit_sha256']==audit_sha and manifest['helper_sha256']==D.sha(helper)and
                manifest['frame_count']==D.EXPECTED_INTEGERS==82,
                'Four actual complete82-frame saved-source/failed-LIN diagnostic views required')
            if mode=='packed':D.need(manifest['actual_source_preview_sha256']==D.sha(folders['source',view]/'preview.json'),'Actual source/decoded camera subject must match')
            records=manifest['records'];folder=folders[mode,view]
            D.need(len(records)==82 and {r['slot']for r in records}==set(D.MOTIONS)and
                all(D.sha(folder/r['image'])==r['image_sha256']for r in records),'Every complete RAW image must retain its actual hash')
            raw_count+=len(records)
            for slot,tuning in D.MOTIONS.items():
                rows=[r for r in records if r['slot']==slot]
                D.need([r['tick']for r in rows]==list(range(tuning['duration']+1))and
                    all(r['duration_ticks']==tuning['duration']and r['loop']==tuning['loop']for r in rows),
                    'Every integer ground pose once in original order required')
                raw=[]
                for r in rows:
                    with Image.open(folder/r['image'])as image:raw.append(image.convert('RGB'))
                D.need(len({f.size for f in raw})==1,'Constant image dimensions required')
                frames=raw;timed=rows;endpoint=None
                if tuning['loop']:
                    endpoints=[r for r in audit['loop_endpoints']if r['slot']==slot]
                    D.need(len(endpoints)==1 and endpoints[0]['source_vertex_error']==0 and
                        endpoints[0]['native_vertex_error']==0,'Only geometrically exact loop duplicate endpoints may be untimed')
                    endpoint=dict(actual_actor_geometry=endpoints[0],audit_sha256=audit_sha,
                        RAW_pixel_equality=pixel_sha(raw[0])==pixel_sha(raw[-1]),labels_can_differ=True)
                    frames=frames[:-1];timed=timed[:-1]
                width,height=frames[0].size;strip=Image.new('RGB',(width,height*len(frames)))
                for i,f in enumerate(frames):strip.paste(f,(0,i*height))
                palette=strip.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
                indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE)for f in frames]
                starts=[round(i*1000/60/10)*10 for i in range(len(frames)+1)]
                durations=[b-a for a,b in zip(starts,starts[1:])]
                D.need(min(durations)>=10 and all(d%10==0 for d in durations),'Exact positive10ms GIF timeline required')
                stem='FAILED-LIN-DIAGNOSTIC-zangief-'+slot.lower().replace('_','-')+'-'+('decoded'if mode=='packed'else'source')+'-'+view;gif=out/(stem+'.gif')
                indexed[0].save(gif,save_all=True,append_images=indexed[1:],loop=0,duration=durations,disposal=1,optimize=False)
                expected=[]
                for image,duration in zip(indexed,durations):expected.extend([pixel_sha(image)]*(duration//10))
                decoded=[];actual=[];decoded_rows=[];elapsed=0
                with Image.open(gif)as image:
                    for i in range(image.n_frames):
                        image.seek(i);duration=image.info.get('duration');frame=image.convert('RGB').copy()
                        D.need(type(duration)is int and duration>=10 and duration%10==0,'Actual GIF duration must retain the10ms grid')
                        h=pixel_sha(frame);decoded.append(frame);actual.extend([h]*(duration//10))
                        decoded_rows.append(dict(decoded_frame=i,start_ms=elapsed,duration_ms=duration,RGB_sha256=h));elapsed+=duration
                D.need(expected==actual and elapsed==starts[-1],'Actual decoded GIF pixels/timeline must match indexed input exactly')
                raw_board=out/(stem+'-RAW.png');decoded_board=out/(stem+'-ACTUAL-decoded.png')
                labels=[(f'tick{r["tick"]}',f'{starts[i]}ms +{durations[i]}ms'if i<len(durations)else'duplicate endpoint / untimed')for i,r in enumerate(rows)]
                board(raw,labels,raw_board,slot+' / FAILED LIN DIAGNOSTIC / '+mode+' '+view+' / ALL RAW RGB')
                board(decoded,[(f'decoded{r["decoded_frame"]}',f'{r["start_ms"]}ms +{r["duration_ms"]}ms')for r in decoded_rows],
                    decoded_board,slot+' / FAILED LIN DIAGNOSTIC / '+mode+' '+view+' / ACTUAL GIF decode')
                proof['movies'].append(dict(slot=slot,mode=mode,view=view,GIF=str(gif),GIF_sha256=D.sha(gif),
                    source_integer_samples=len(rows),timed_source_integer_samples=len(timed),native_clip_loop=tuning['loop'],
                    presentation_GIF_repeats=True,GIF_container_loop=0,extra_hold_ms_added=0,finite_endpoint_pose_shown_once=not tuning['loop'],resource_duration_ticks=tuning['duration'],native_scheduler_or_EOF_timing_proven=False,loop_duplicate_endpoint_geometry=endpoint,
                    actual_decoded_frames=len(decoded),duration_ms=elapsed,all_RAW_records=rows,
                    RAW_sheet=str(raw_board),RAW_sheet_sha256=D.sha(raw_board),actual_decoded_sheet=str(decoded_board),
                    actual_decoded_sheet_sha256=D.sha(decoded_board),actual_decoded_rows=decoded_rows,
                    indexed_rows=[dict(tick=r['tick'],start_ms=s,duration_ms=d,indexed_RGB_sha256=pixel_sha(f))
                        for r,s,d,f in zip(timed,starts,durations,indexed)],
                    indexed_to_decoded_timeline_sha256=hashlib.sha256(''.join(expected).encode('ascii')).hexdigest()))
        D.need(raw_count==328 and len(proof['movies'])==12,'Exactly328 RAW samples and12 complete movies required')
        for key,manifest in manifests.items():
            D.need(all(D.sha(folders[key]/r['image'])==r['image_sha256']for r in manifest['records']),'Read-only encoding changed a RAW input')
        D.require_diagnostic(study,a.author_sha256,a.audit)
        proof.update(pass_all=True,source_sha256=author['candidate_sha256'],authoring_sha256=a.author_sha256,audit_sha256=audit_sha,
            preview_proofs={mode+'-'+view:dict(path=str(folder/'preview.json'),sha256=D.sha(folder/'preview.json'))for(mode,view),folder in folders.items()},
            helper_sha256=D.sha(__file__),movie_count=12,complete_RAW_boards=12,complete_actual_decoded_boards=12,
            raw_frame_count=328,RAW_RGB_quantization_is_lossy=True,indexed_to_decoded_pixels_and_timeline_exact=True,
            no_render_native_execution_source_or_package_change=True,GPU_or_manual_acceptance=False,decoded_or_fractional_qualification=False,diagnostic_only=True,actual_LIN_audit_passed=False,user_full_acting_verdict_pending=True)
        save()
    except BaseException:
        proof['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(proof['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
