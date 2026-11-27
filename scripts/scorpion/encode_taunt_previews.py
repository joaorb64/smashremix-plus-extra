"""Encode existing finite60-clock taunt previews; raw inputs stay unchanged.

Raw PNGs/manifests stay exact. Actual native1x playback uses one terminal GAME
tick. Source/packed actor studies add no poses, audio, UI or world physics.
"""
import argparse
import json
import math
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.taunt_data import ACTION,DURATION,RETURN
TAUNT={'TAUNT':dict(action=ACTION,duration=DURATION)}

TITLES={'TAUNT':'Closed-fist challenge'}


def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)


def main():
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','packed','both'),default='both');args=p.parse_args();folder=args.study_dir
    if args.output_dir.exists():raise FileExistsError('Keep previous timing/GIF evidence')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);audit_path=folder/'audit-v1/source-native-taunt-audit.json';audit=json.loads(audit_path.read_text(encoding='utf-8'));phase_path=Path(author['native_clock_path']);phase=json.loads(phase_path.read_text(encoding='utf-8'))
    if sha(source)!=author['candidate_sha256']or not audit['pass_all']or audit['candidate_sha256']!=sha(source)or sha(phase_path)!=author['native_clock_sha256']or not phase['pass_all']or any(sha(PACKAGE/n)!=h for n,h in author['canonical_package_sha256'].items()):raise ValueError('Frozen candidate/native timing/geometry/current162 changed')
    if phase['natural_end_update']!=DURATION or len(phase['rows'])!=DURATION+1 or any(r['resource_clock']!=r['update']for r in phase['rows'][:-1])or phase['rows'][-1]['resource_clock']!=0 or phase['rows'][-1]['status_after']!=0xA:raise ValueError('Actual original60-clock1x/Idle timing differs')
    rates={'TAUNT':1.}
    args.output_dir.mkdir(parents=True);outputs=[];modes=('source','packed')if args.mode=='both'else(args.mode,)
    for mode in modes:
        raw_path=folder/(mode+'-side-full')/'preview-manifest.json';raw_hash=sha(raw_path);raw=json.loads(raw_path.read_text(encoding='utf-8'))
        if raw['source_sha256']!=sha(source)or raw['mode']!=mode or raw['contacts_only']or raw['maximum_repeated_pose_error_m']>1e-5 or raw['minimum_vertex_margin_pixels']<20:raise ValueError('Complete fixed/framed raw movie required')
        if mode=='packed'and(raw['actual_native_faces']!=741 or raw['maximum_actual_native_vertex_error']>.05):raise ValueError('Actual native741 reconstruction proof required')
        for slot,row in TAUNT.items():
            records=sorted((r for r in raw['records']if r['slot']==slot),key=lambda r:r['source_frame']);end=row['duration'];rate=rates.get(slot,1.)
            if [r['source_frame']for r in records]!=list(range(end+1)):raise ValueError('Every raw animation tick is required: '+slot)
            expected=dict(sha256=author['animation_reports'][slot]['sha256'],actual_native_tree=audit['actual_native_tree'])
            if sha(folder/'animations'/f'{slot}.bin')!=expected['sha256']:raise ValueError('Movie ordinary native clip differs from accepted audit')
            for r in records:
                if sha(r['image'])!=r['sha256']:raise ValueError('A raw render changed')
            duplicate_endpoint=None;visible=records;total_game_ticks=end/rate+1;game_ticks=[r['source_frame']/rate for r in visible];boundaries=[round(t*100/60)for t in game_ticks]+[round(total_game_ticks*100/60)];durations=[(b-a)*10 for a,b in zip(boundaries,boundaries[1:])]
            if any(d<10 for d in durations):raise ValueError('Native game timing or one-game-tick terminal differs')
            frames=[];frame_receipts=[]
            for r,t,d in zip(visible,game_ticks,durations):
                with Image.open(r['image'])as source_image:picture=source_image.convert('RGB')
                canvas=Image.new('RGB',(picture.width,picture.height+106),(17,23,36));canvas.paste(picture,(0,45));draw=ImageDraw.Draw(canvas);draw.text((12,9),'Scorpion | '+TITLES[slot],font=font(19),fill=(240,245,252))
                label='Finite60-tick taunt | neutral54-60 | audio/world omitted'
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
            sheet_path=output.with_suffix('.all-frames.png');sheet.save(sheet_path);receipt=dict(slot=slot,mode=mode,candidate_sha256=sha(source),raw_manifest=str(raw_path.resolve()),raw_manifest_sha256=raw_hash,native_clock_proof_sha256=sha(phase_path),geometry_audit_sha256=sha(audit_path),native_animation_rate=rate,animation_duration_ticks=end,total_game_ticks=total_game_ticks,terminal_GAME_ticks=1,loop_duplicate_endpoint_omitted=duplicate_endpoint,source_fps=60,timing_uses_game_positions=True,frames=frame_receipts,actual_encoded_durations_ms=actual_durations,actual_encoded_duration_ms=sum(actual_durations),expected_duration_seconds=total_game_ticks/60,gif_path=str(output.resolve()),gif_sha256=sha(output),all_frames_sheet_sha256=sha(sheet_path),native_clip_sha256=expected['sha256'],ordinary_native_tree=expected['actual_native_tree'],all54_original_source_actions_and51_clips_preserved=True,voice_and_world_not_previewed=True,original_finite_taunt=True,looped_gif_only_for_review=True,source_saved=False,gameplay_verified=False);output.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');outputs.append(receipt)
        if sha(raw_path)!=raw_hash:raise ValueError('Encoder modified a raw manifest')
    (args.output_dir/'timed-preview-review.json').write_text(json.dumps(dict(candidate_sha256=sha(source),outputs=outputs,helper_sha256=sha(__file__),raw_pngs_and_manifests_unchanged=True,native_rate_source=str(phase_path),source_and_packed_studies_not_game_footage=True),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(gifs=len(outputs),output=str(args.output_dir.resolve()),finite_resource_terminal_game_ticks=1)))


if __name__=='__main__':main()
