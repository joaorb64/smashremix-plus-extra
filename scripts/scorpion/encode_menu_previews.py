"""Existing complete menu images at measured1x clocks; no extra terminal hold."""
import argparse,hashlib,json,math
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.menu_data import MENU

TITLES={'MENU_VICTORY_1':'Victory: quiet acknowledgment','MENU_VICTORY_2':'Victory: closed-fist salute',
    'MENU_SELECTED':'Selected: compact guard','MENU_LOSE':'Lose: lowered-head breath'}
NATIVE='74eab97c24c7556566492ee60dd31d06ec88677f66326516c7e8f521329f87a8'


def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)


def pixel_sha(image):return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def coalesced_timeline(rows):
    output=[]
    for row in rows:
        if output and output[-1]['pixel_sha256']==row['pixel_sha256']:output[-1]['duration_ms']+=row['duration_ms']
        else:output.append(dict(pixel_sha256=row['pixel_sha256'],duration_ms=row['duration_ms']))
    return output


def board(frames,path,durations):
    if len(frames)!=len(durations):raise ValueError('Board frame/timeline length differs')
    cols=8;cell=(160,218);sheet=Image.new('RGB',(cols*cell[0],math.ceil(len(frames)/cols)*cell[1]),(17,23,36));draw=ImageDraw.Draw(sheet);start=0
    for i,(frame,duration)in enumerate(zip(frames,durations)):
        thumb=frame.convert('RGB');thumb.thumbnail((160,196));x=(i%cols)*cell[0];y=(i//cols)*cell[1];sheet.paste(thumb,(x,y))
        draw.text((x+3,y+199),f'{i}: {start}ms +{duration}ms',font=font(10),fill=(225,235,250));start+=duration
    sheet.save(path)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','packed','both'),default='both');p.add_argument('--native-menu',type=Path,default=ROOT/'artifacts/scorpion/presentation-next-20261127/native-menu-v1.json');args=p.parse_args()
    folder=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve all previous encoded reviews')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);audit_path=folder/'audit-v1/source-native-menu-audit.json';audit=json.loads(audit_path.read_text(encoding='utf-8'));native=json.loads(args.native_menu.read_text(encoding='utf-8'))
    if sha(source)!=author['candidate_sha256']or not audit['pass_all']or audit['candidate_sha256']!=sha(source)or sha(args.native_menu)!=NATIVE or author['native_menu_observation_sha256']!=NATIVE or not native['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['canonical_package_sha256'].items()):raise ValueError('Frozen saved source/full geometry/native timing/current165 changed')
    measured={r['slot']:r for r in native['rows']if'slot'in r}
    out.mkdir(parents=True);outputs=[]
    for mode in(('source','packed')if args.mode=='both'else(args.mode,)):
        manifest=folder/(mode+'-side-full')/'preview-manifest.json';raw_sha=sha(manifest);raw=json.loads(manifest.read_text(encoding='utf-8'))
        if raw['source_sha256']!=sha(source)or raw['mode']!=mode or raw['contacts_only']or raw['maximum_repeated_pose_error_m']>1e-5 or raw['minimum_vertex_margin_pixels']<20:raise ValueError('Full fixed/framed saved menu movie required')
        if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual741-face deterministic reconstruction required')
        for slot,row in MENU.items():
            end=row['duration_ticks'];observed=measured[row['slots'][0]]
            if observed['resource_parser_frames']!=end+1 or observed['resource_parser_loop']!=row['loop']or observed['first_native_clock_zero_update']!=end or not observed['actual_screen_proc_update_is_NULL']or any(r['clock']!=r['update']for r in observed['actual_update_rows'][1:end]):raise ValueError('Actual1x/NULL/finite-or-loop clock differs: '+slot)
            records=sorted((r for r in raw['records']if r['slot']==slot),key=lambda r:r['source_frame'])
            if[r['source_frame']for r in records]!=list(range(end+1)):raise ValueError('Every integer source/native image required: '+slot)
            for r in records:
                if sha(r['image'])!=r['sha256']:raise ValueError('Reviewed raw image changed')
            clip=folder/'animations'/f'{slot}.bin'
            if sha(clip)!=author['animation_reports'][slot]['sha256']:raise ValueError('Native movie clip differs')
            visible=records[:-1]if row['loop']else records;total=end if row['loop']else end+1
            bounds=[round(r['source_frame']*100/60)for r in visible]+[round(total*100/60)];durations=[10*(b-a)for a,b in zip(bounds,bounds[1:])]
            if min(durations)<10:raise ValueError('Frame rate/timeline differs')
            frames=[];frame_rows=[]
            for r,d in zip(visible,durations):
                with Image.open(r['image'])as image:picture=image.convert('RGB')
                frame=Image.new('RGB',(picture.width,picture.height+106),(17,23,36));frame.paste(picture,(0,45));draw=ImageDraw.Draw(frame)
                draw.text((12,9),'Scorpion | '+TITLES[slot],font=font(18),fill=(240,245,252))
                description='36-tick loop; duplicate endpoint omitted'if row['loop']else'120-tick finite gesture; native terminal holds'
                draw.text((9,picture.height+49),description,font=font(12),fill=(180,198,220));draw.text((9,picture.height+70),f'{mode} | tick {r["source_frame"]} | UI/audio omitted | NOT game footage',font=font(12),fill=(180,198,220))
                frames.append(frame);frame_rows.append(dict(animation_tick=r['source_frame'],game_tick=r['source_frame'],duration_ms=d,raw_image=r['image'],raw_sha256=r['sha256']))
            sample_count=min(8,len(frames));contact=Image.new('RGB',(frames[0].width*sample_count,frames[0].height))
            for i in range(sample_count):contact.paste(frames[round(i*(len(frames)-1)/max(1,sample_count-1))],(frames[0].width*i,0))
            palette=contact.quantize(colors=224);indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE)for f in frames];path=out/f'scorpion-{slot.lower()}-{mode}.gif';indexed[0].save(path,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
            decoded=[];decoded_frames=[];decoded_rows=[]
            with Image.open(path)as check:
                for i in range(check.n_frames):
                    check.seek(i);duration=check.info.get('duration',0);picture=check.convert('RGB');decoded.append(duration);decoded_frames.append(picture)
                    if picture.size!=indexed[0].size or duration<10:raise ValueError('Decoded GIF canvas/tick duration differs')
                    decoded_rows.append(dict(pixel_sha256=pixel_sha(picture),duration_ms=duration))
            expected_rows=[dict(pixel_sha256=pixel_sha(picture),duration_ms=duration)for picture,duration in zip(indexed,durations)]
            expected_timeline=coalesced_timeline(expected_rows);actual_timeline=coalesced_timeline(decoded_rows)
            if expected_timeline!=actual_timeline or sum(decoded)!=sum(durations):raise ValueError('Decoded indexed-palette pixels or complete10ms timeline differ')
            sheet_path=path.with_suffix('.all-frames.png');decoded_sheet=path.with_suffix('.decoded-all-frames.png');board(frames,sheet_path,durations);board(decoded_frames,decoded_sheet,decoded)
            result=dict(slot=slot,mode=mode,candidate_sha256=sha(source),raw_manifest=str(manifest),raw_manifest_sha256=raw_sha,native_clock_proof_sha256=NATIVE,geometry_audit_sha256=sha(audit_path),native_animation_rate=1,
                animation_duration_ticks=end,total_game_ticks=total,terminal_GAME_ticks=0 if row['loop']else 1,loop_duplicate_endpoint_omitted=end if row['loop']else None,
                native_terminal_holds_beyond_preview=not row['loop'],frames=frame_rows,actual_encoded_durations_ms=decoded,actual_encoded_duration_ms=sum(decoded),gif_path=str(path),gif_sha256=sha(path),all_frames_sheet_sha256=sha(sheet_path),
                decoded_all_frames_sheet=str(decoded_sheet),decoded_all_frames_sheet_sha256=sha(decoded_sheet),actual_decoded_frames=len(decoded_frames),
                expected_indexed_frames=expected_rows,actual_decoded_frames_pixel_time=decoded_rows,coalesced_indexed_timeline=expected_timeline,
                indexed_palette_decoded_pixel_timeline_exact=True,raw_RGB_to_GIF_palette_lossless_claimed=False,
                native_clip_sha256=sha(clip),source_fps=60,ordinary_native_tree=audit['actual_native_tree'],all55_original_source_actions_and52_clips_preserved=True,
                sound_screen_UI_GPU_and_gameplay_not_previewed=True,looped_gif_only_for_review=True,exact_decoded_pixel_time_equivalence_claimed=True,source_saved=False,gameplay_verified=False)
            path.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');outputs.append(result)
        if sha(manifest)!=raw_sha:raise ValueError('Encoder modified raw manifest')
    (out/'timed-preview-review.json').write_text(json.dumps(dict(candidate_sha256=sha(source),helper_sha256=sha(__file__),outputs=outputs,raw_pngs_and_manifests_unchanged=True,source_and_packed_studies_not_game_footage=True),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(gifs=len(outputs),output=str(out),extra_terminal_hold_added=False)))


if __name__=='__main__':main()
