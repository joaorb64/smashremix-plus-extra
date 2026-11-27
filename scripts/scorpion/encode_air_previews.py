"""Light encode-existing review: native-rate game positions, one GAME end tick.

Raw PNGs/manifests stay exact. Labels distinguish the unused squat resource tail
and source/packed actor studies from native gameplay. No poses are generated.
"""
import argparse
import json
import math
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.air_data import AIR_MOTIONS

TITLES={'RUN_TURN':'Run turn','JUMP_SQUAT':'Jump squat: full resource study','JUMP_F':'Forward jump','JUMP_B':'Back jump: inherited yaw','AIR_JUMP_F':'Forward aerial jump','AIR_JUMP_B':'Back aerial jump: inherited flip','FALL':'Fall: finite pose hold','FALL_AERIAL':'Fall aerial: loop','LANDING_LIGHT':'Light landing','LANDING_HEAVY':'Heavy landing: native half rate'}


def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)


def main():
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','packed','both'),default='both');args=p.parse_args();folder=args.study_dir
    if args.output_dir.exists():raise FileExistsError('Keep previous timing/GIF evidence')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);audit_path=folder/'audit-v1/source-native-air-audit.json';audit=json.loads(audit_path.read_text(encoding='utf-8'));phase_path=Path(author['native_preflight_path']);phase=json.loads(phase_path.read_text(encoding='utf-8'))
    if sha(source)!=author['candidate_sha256']or not audit['pass_all']or audit['candidate_sha256']!=sha(source)or sha(phase_path)!=author['native_preflight_sha256']or not phase['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['canonical_package_sha256'].items()):raise ValueError('Frozen candidate/native timing/geometry/current149 changed')
    rates={}
    for heavy,slot in((False,'LANDING_LIGHT'),(True,'LANDING_HEAVY')):
        observed={r['requested_animation_speed']for r in phase['phase_rows']if r['group']=='landing'and r['heavy']==heavy}
        if observed!=({.5}if heavy else{1.}):raise ValueError('Actual captured native landing rate differs')
        rates[slot]=observed.pop()
    args.output_dir.mkdir(parents=True);outputs=[];modes=('source','packed')if args.mode=='both'else(args.mode,)
    for mode in modes:
        raw_path=folder/(mode+'-side-full')/'preview-manifest.json';raw_hash=sha(raw_path);raw=json.loads(raw_path.read_text(encoding='utf-8'))
        if raw['source_sha256']!=sha(source)or raw['mode']!=mode or raw['contacts_only']or raw['maximum_repeated_pose_error_m']>1e-5 or raw['minimum_vertex_margin_pixels']<20:raise ValueError('Complete fixed/framed raw movie required')
        if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual native741 reconstruction proof required')
        for slot,row in AIR_MOTIONS.items():
            records=sorted((r for r in raw['records']if r['slot']==slot),key=lambda r:r['source_frame']);end=row['duration'];rate=rates.get(slot,1.)
            if [r['source_frame']for r in records]!=list(range(end+1)):raise ValueError('Every raw animation tick is required: '+slot)
            expected=audit['new_clips'][slot]
            if sha(folder/'animations'/f'{slot}.bin')!=expected['native_sha256']or sha(folder/'body-animations'/f'{slot}.bin')!=expected['strict_body_sha256']:raise ValueError('Movie native/body clip differs from accepted audit')
            for r in records:
                if sha(r['image'])!=r['sha256']:raise ValueError('A raw render changed')
            duplicate_endpoint=records[-1]if row['loop']else None;visible=records[:-1]if row['loop']else records;total_game_ticks=end/rate+(0 if row['loop']else 1);game_ticks=[r['source_frame']/rate for r in visible];boundaries=[round(t*100/60)for t in game_ticks]+[round(total_game_ticks*100/60)];durations=[(b-a)*10 for a,b in zip(boundaries,boundaries[1:])]
            if any(d<10 for d in durations)or(slot=='LANDING_HEAVY'and total_game_ticks!=23):raise ValueError('Native game timing or one-game-tick terminal differs')
            frames=[];frame_receipts=[]
            for r,t,d in zip(visible,game_ticks,durations):
                with Image.open(r['image'])as source_image:picture=source_image.convert('RGB')
                canvas=Image.new('RGB',(picture.width,picture.height+106),(17,23,36));canvas.paste(picture,(0,45));draw=ImageDraw.Draw(canvas);draw.text((12,9),'Scorpion | '+TITLES[slot],font=font(19),fill=(240,245,252))
                if slot=='JUMP_SQUAT':label='Native launch: 4 private updates | source tail 5-11 unused'
                elif slot=='RUN_TURN':label='Inherited carrier once | body pi / native LR 19 / Run 28'
                elif slot=='LANDING_HEAVY':label='Native 0.5 rate | 22 + 1 terminal GAME ticks'
                elif slot=='FALL':label='Finite resource; native holds end until a status change'
                elif row['root']=='XRotN':label='Original hidden root + moving pivot composed once'
                else:label='Actor study | native jump world travel / terrain omitted'
                draw.text((9,picture.height+49),label,font=font(12),fill=(180,198,220));draw.text((9,picture.height+70),f'{mode} | animation tick {r["source_frame"]} | game tick {t:g} | NOT game footage',font=font(12),fill=(180,198,220));frames.append(canvas);frame_receipts.append(dict(animation_tick=r['source_frame'],game_tick=t,duration_ms=d,raw_image=r['image'],raw_sha256=r['sha256']))
            palette_source=Image.new('RGB',(frames[0].width*min(8,len(frames)),frames[0].height))
            for i in range(min(8,len(frames))):palette_source.paste(frames[round(i*(len(frames)-1)/max(1,min(8,len(frames))-1))],(i*frames[0].width,0))
            palette=palette_source.quantize(colors=224);indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE)for f in frames];output=args.output_dir/f'scorpion-{slot.lower()}-{mode}.gif';indexed[0].save(output,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
            with Image.open(output)as check:
                actual_durations=[]
                for i in range(check.n_frames):check.seek(i);actual_durations.append(check.info.get('duration',0))
            if sum(actual_durations)!=sum(durations)or len(actual_durations)<2:raise ValueError('Actual encoded GIF timing differs')
            # Full-frame contact sheet for human review; raw images are pinned
            # individually above and remain separate from the labeled GIF.
            cols=8;width=160;height=196;sheet=Image.new('RGB',(cols*width,math.ceil(len(frames)/cols)*height),(17,23,36))
            for i,frame in enumerate(frames):thumb=frame.copy();thumb.thumbnail((width,height));sheet.paste(thumb,((i%cols)*width,(i//cols)*height))
            sheet_path=output.with_suffix('.all-frames.png');sheet.save(sheet_path);receipt=dict(slot=slot,mode=mode,candidate_sha256=sha(source),raw_manifest=str(raw_path.resolve()),raw_manifest_sha256=raw_hash,native_phase_proof_sha256=sha(phase_path),geometry_audit_sha256=sha(audit_path),native_animation_rate=rate,animation_duration_ticks=end,total_game_ticks=total_game_ticks,terminal_GAME_ticks=0 if row['loop']else 1,loop_duplicate_endpoint_omitted=duplicate_endpoint,source_fps=60,timing_uses_game_positions=True,frames=frame_receipts,actual_encoded_durations_ms=actual_durations,actual_encoded_duration_ms=sum(actual_durations),expected_duration_seconds=total_game_ticks/60,gif_path=str(output.resolve()),gif_sha256=sha(output),all_frames_sheet_sha256=sha(sheet_path),native_clip_sha256=expected['native_sha256'],strict_body_sha256=expected['strict_body_sha256'],squat_tail_unused_from_source_frame=5 if slot=='JUMP_SQUAT'else None,exact_squat_visible_clock_at_launch_not_claimed=slot=='JUMP_SQUAT',source_saved=False,gameplay_verified=False);output.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');outputs.append(receipt)
        if sha(raw_path)!=raw_hash:raise ValueError('Encoder modified a raw manifest')
    (args.output_dir/'timed-preview-review.json').write_text(json.dumps(dict(candidate_sha256=sha(source),outputs=outputs,helper_sha256=sha(__file__),raw_pngs_and_manifests_unchanged=True,native_rate_source=str(phase_path),source_and_packed_studies_not_game_footage=True),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(gifs=len(outputs),output=str(args.output_dir.resolve()),heavy_landing_game_ticks=23)))


if __name__=='__main__':main()
