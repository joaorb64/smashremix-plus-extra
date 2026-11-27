"""Review the complete90+30 quiet entry plus one owned-Idle endpoint sample."""
import argparse,hashlib,json,math,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.entrance_data import ENTRY


def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)
def pixel_sha(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def coalesced(rows):
    result=[]
    for row in rows:
        if result and result[-1]['pixel_sha256']==row['pixel_sha256']:result[-1]['duration_ms']+=row['duration_ms']
        else:result.append(dict(row))
    return result


def board(frames,durations,path):
    if len(frames)!=len(durations):raise ValueError('Every actual frame needs its measured duration')
    cols=8;cell=(160,220);out=Image.new('RGB',(cols*cell[0],math.ceil(len(frames)/cols)*cell[1]),(17,23,36));draw=ImageDraw.Draw(out);start=0
    for i,(frame,duration)in enumerate(zip(frames,durations)):
        picture=frame.convert('RGB');picture.thumbnail((160,196));x=i%cols*cell[0];y=i//cols*cell[1];out.paste(picture,(x,y));draw.text((x+3,y+199),f'{i}: {start}ms +{duration}ms',font=font(10),fill=(225,235,250));start+=duration
    out.save(path)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--own-begin',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','packed','both'),default='both');args=p.parse_args()
    folder=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve earlier encoded reviews')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);audit=json.loads(args.audit.read_text(encoding='utf-8'));native=json.loads(args.own_begin.read_text(encoding='utf-8'))
    if sha(source)!=author['candidate_sha256']or not audit['pass_all']or audit['candidate_sha256']!=sha(source)or audit['source_native_quarter_samples']!=482 or audit['actual_source_attributed_native_faces']!=741:raise ValueError('Saved source/full strict482-quarter/741-face geometry differs')
    if not native['pass_all']or native['source_sha256']!=sha(source)or native['actual_body_rows']!=242 or len(native['controls'])!=5 or{r['facing']for r in native['rows']}!={-1,1}:raise ValueError('Both actual native90+30 begin/ownership/neutral-root controls required')
    for bank in native['rows']:
        facing=bank['facing'];start=0xE0 if facing==1 else 0xE1;end=0xE2 if facing==1 else 0xE3
        if bank['transitions']!=[[90,start,end],[120,end,0xA]]or[r['update']for r in bank['updates']]!=list(range(121)):raise ValueError('Actual native90/30 clock/Idle boundary differs')
        for r in bank['updates']:
            tick=r['update'];role='ENTRY_START'if tick<90 else'ENTRY_END'if tick<120 else'IDLE';pose_tick=tick if tick<90 else tick-90 if tick<120 else 0
            if r['role']!=role or r['pose_tick']!=pose_tick or r['maximum_native_body_TRS_error']>=.0001:raise ValueError('Native body player clock differs')
    baseline=author['canonical_package_sha256']
    if len(baseline)!=177 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Qualified177 inputs changed')
    for slot,row in ENTRY.items():
        if sha(folder/'animations'/f'{slot}.bin')!=author['animation_reports'][slot]['native_sha256']:raise ValueError('Reviewed mixed entry clip changed')
    out.mkdir(parents=True);outputs=[]
    for mode in(('source','packed')if args.mode=='both'else(args.mode,)):
        manifest=folder/(mode+'-side-full')/'preview-manifest.json';manifest_sha=sha(manifest);raw=json.loads(manifest.read_text(encoding='utf-8'))
        if raw['source_sha256']!=sha(source)or raw['geometry_audit_sha256']!=sha(args.audit)or raw['mode']!=mode or raw['contacts_only']or raw['evaluated_all_integer_pose_samples']!=122 or raw['maximum_repeated_pose_error_m']>1e-5 or raw['minimum_vertex_margin_pixels']<20:raise ValueError('Complete fixed-camera audited actor-only movie required')
        if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual741 native triangles and deterministic vertex reconstruction required')
        banks={slot:sorted((r for r in raw['records']if r['slot']==slot),key=lambda r:r['source_frame'])for slot in ENTRY}
        for slot,records in banks.items():
            if[r['source_frame']for r in records]!=list(range(ENTRY[slot]['duration_ticks']+1)):raise ValueError('Every integer frame including stage endpoint required')
            for record in records:
                if sha(record['image'])!=record['sha256']:raise ValueError('Sealed raw PNG changed')
        with Image.open(banks['ENTRY_START'][-1]['image'])as image:first_join=pixel_sha(image)
        with Image.open(banks['ENTRY_END'][0]['image'])as image:second_join=pixel_sha(image)
        if first_join!=second_join:raise ValueError('START90/END0 shared-pose rendered pixels differ')
        visible=banks['ENTRY_START'][:-1]+banks['ENTRY_END'];bounds=[round(t*100/60)for t in range(122)];durations=[10*(b-a)for a,b in zip(bounds,bounds[1:])];frames=[];rows=[]
        if len(visible)!=121 or len(durations)!=121 or sum(durations)!=2020:raise ValueError('120 native ticks plus one endpoint sample on exact10ms grid required')
        for tick,(record,duration)in enumerate(zip(visible,durations)):
            with Image.open(record['image'])as image:picture=image.convert('RGB')
            frame=Image.new('RGB',(picture.width,picture.height+106),(17,23,36));frame.paste(picture,(0,45));draw=ImageDraw.Draw(frame);draw.text((12,9),'Scorpion | Quiet guard arrival',font=font(18),fill=(240,245,252));draw.text((9,picture.height+49),'90+30 native ticks + one Idle endpoint sample',font=font(12),fill=(180,198,220));draw.text((9,picture.height+70),f'{mode} | tick {tick} | actor only; no FX/audio | NOT game footage',font=font(11),fill=(180,198,220));frames.append(frame);rows.append(dict(game_tick=tick,slot=record['slot'],pose_tick=record['source_frame'],duration_ms=duration,raw_image=record['image'],raw_sha256=record['sha256']))
        contact=Image.new('RGB',(frames[0].width*8,frames[0].height))
        for i in range(8):contact.paste(frames[round(i*120/7)],(frames[0].width*i,0))
        palette=contact.quantize(colors=224);indexed=[frame.quantize(palette=palette,dither=Image.Dither.NONE)for frame in frames];path=out/f'scorpion-quiet-entry-{mode}.gif';indexed[0].save(path,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
        decoded=[];actual=[];actual_durations=[]
        with Image.open(path)as image:
            for i in range(image.n_frames):
                image.seek(i);duration=image.info.get('duration',0);picture=image.convert('RGB')
                if duration<10 or picture.size!=indexed[0].size:raise ValueError('Decoded GIF timing/canvas differs')
                decoded.append(picture);actual_durations.append(duration);actual.append(dict(pixel_sha256=pixel_sha(picture),duration_ms=duration))
        expected=[dict(pixel_sha256=pixel_sha(frame),duration_ms=duration)for frame,duration in zip(indexed,durations)]
        if coalesced(expected)!=coalesced(actual)or sum(actual_durations)!=2020:raise ValueError('Actual decoded indexed-palette pixel/timeline differs')
        raw_board=path.with_suffix('.all-frames.png');decoded_board=path.with_suffix('.decoded-all-frames.png');board(frames,durations,raw_board);board(decoded,actual_durations,decoded_board)
        receipt=dict(mode=mode,source_sha256=sha(source),raw_manifest=str(manifest),raw_manifest_sha256=manifest_sha,geometry_audit_sha256=sha(args.audit),own_begin_prospective_native_proof_sha256=sha(args.own_begin),gif_path=str(path),gif_sha256=sha(path),all_frames_sheet_sha256=sha(raw_board),decoded_all_frames_sheet_sha256=sha(decoded_board),frames=rows,actual_decoded_frames=len(decoded),actual_decoded_durations_ms=actual_durations,actual_decoded_pixel_time=actual,expected_indexed_pixel_time=expected,coalesced_timeline=coalesced(actual),actual_duration_ms=2020,source_fps=60,native_start_duration_ticks=90,native_end_duration_ticks=30,total_game_ticks_with_endpoint_sample=121,omitted_duplicate_join=dict(slot='ENTRY_START',tick=90,sha256=banks['ENTRY_START'][-1]['sha256'],identical_to_END0_pixels=True),no_artificial_terminal_hold_added=True,looped_gif_only_for_review=True,raw_RGB_palette_losslessness_claimed=False,indexed_palette_decoded_pixel_timeline_exact=True,source_saved=False,actor_only_no_car_teleportFX_audio_stage_GPU_or_live_gameplay_claim=True)
        path.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');outputs.append(receipt)
        if sha(manifest)!=manifest_sha:raise ValueError('Encoder changed raw manifest')
    if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only encoding changed qualified177')
    (out/'timed-preview-review.json').write_text(json.dumps(dict(helper_sha256=sha(__file__),source_sha256=sha(source),outputs=outputs,all177_raw_preserved=True),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(gifs=len(outputs),frames_per_mode=121,duration_ms=2020)))


if __name__=='__main__':main()
