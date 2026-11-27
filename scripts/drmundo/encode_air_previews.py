"""Encode existing air renders at measured native rates; never render or pose.

Every raw PNG/manifest remains unchanged. Finite resources get one terminal
GAME tick; heavy landing is .5 animation rate. Squat's unused tail and the
pre-callback RunTurn resource endpoint are labeled explicitly.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.air_data import SLOTS
PACKAGE=ROOT/'extra_characters/DrMundo'
TITLES={'RUN_TURN':'Run turn: finite resource','JUMP_SQUAT':'Jump squat: full resource study','JUMP_F':'Forward jump','JUMP_B':'Backward jump: original root','AIR_JUMP_F':'Forward aerial jump','AIR_JUMP_B':'Backward aerial jump: original pivot','FALL':'Fall: finite settle','FALL_AERIAL':'Fall aerial: small hold loop','LANDING_LIGHT':'Light landing','LANDING_HEAVY':'Heavy landing: native half rate'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)


def frame_sheet(items,labels,path):
    cols=8;width=168;height=226;sheet=Image.new('RGB',(cols*width,math.ceil(len(items)/cols)*height),(17,23,36));draw=ImageDraw.Draw(sheet)
    for i,(frame,label)in enumerate(zip(items,labels)):
        thumb=frame.copy();thumb.thumbnail((width,height-22));x=(i%cols)*width;y=(i//cols)*height;sheet.paste(thumb,(x,y));draw.text((x+4,y+height-20),label,font=font(11),fill=(215,228,244))
    sheet.save(path)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease for encoding')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--native-phase',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--mode',choices=('source','packed','both'),default='both');p.add_argument('--source-manifest',type=Path);p.add_argument('--packed-manifest',type=Path);p.add_argument('--slots',nargs='+',choices=SLOTS);p.add_argument('--fall-loop-cycles',type=int,default=0);a=p.parse_args();folder=a.study_dir.resolve();output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Keep prior timing/encoding receipts')
    if a.slots and len(a.slots)!=len(set(a.slots)):raise ValueError('Unique explicit slots required')
    if a.fall_loop_cycles and not 2<=a.fall_loop_cycles<=32:raise ValueError('Bound repeated visual study to2..32 actual cycles')
    author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));audit=json.loads(a.audit.read_text(encoding='utf-8'));phase=json.loads(a.native_phase.read_text(encoding='utf-8'));source=Path(author['candidate']);source_hash=sha(source)
    if source_hash!=author['candidate_sha256']or not audit['pass_all']or audit['source_sha256']!=source_hash or not phase['pass_all']or sha(a.native_phase)!=author['native_phase_sha256']or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Exact source/full audit/native timing/current239 required')
    rates={}
    for heavy,slot in((False,'LANDING_LIGHT'),(True,'LANDING_HEAVY')):
        observed={r['request']['rate']for r in phase['phase_rows']if r['group']=='landing'and r['heavy']==heavy}
        if observed!=({.5}if heavy else{1.}):raise ValueError('Actual native landing playback rate differs')
        rates[slot]=observed.pop()
    output.mkdir(parents=True);outputs=[];modes=('source','packed')if a.mode=='both'else(a.mode,);selected=[s for s in SLOTS if s in(a.slots or SLOTS)]
    for mode in modes:
        raw_path=((a.source_manifest if mode=='source'else a.packed_manifest)or folder/(mode+'-side-full')/'preview-manifest.json').resolve();raw_hash=sha(raw_path);raw=json.loads(raw_path.read_text(encoding='utf-8'))
        omission_key='native_world_travel_omitted'if mode=='source'else'native_world_motion_omitted'
        if raw.get(omission_key)is not True or any(raw[k]is not True for k in('native_world_travel_omitted','native_world_motion_omitted')if k in raw):raise ValueError('Explicit mode-specific actor-only world omission required')
        if not raw['pass_all']or raw['source_sha256']!=source_hash or raw.get('mode','source')!=mode or raw['sequence']=='contacts'or raw['source_fps']!=60 or raw['minimum_margin_pixels']<40-1e-6:raise ValueError('Complete same-source fixed/framed actor-only render required')
        if mode=='packed'and(raw['actual_native_faces']!=5295 or not raw['repeated_pose_clouds_exact']or not raw['conservative_early_z_matches_full_first_frame']):raise ValueError('Actual5295/UV/RGBA16/repeat raster proof required')
        if mode=='source'and raw['repeat_order_max_vertex_delta_source_m']>1e-6:raise ValueError('Source repeated-pose evaluation differs')
        for slot in selected:
            row=author['motion_tuning'][slot];end=row['duration_ticks'];rate=rates.get(slot,1.);records=sorted((r for r in raw['records']if r['slot']==slot),key=lambda r:r['source_frame'])
            if [r['source_frame']for r in records]!=list(range(end+1)):raise ValueError('Every resource frame is required: '+slot)
            if sha(folder/'animations'/f'{slot}.bin')!=author['actions'][slot]['sha256']or sha(folder/'body-animations'/f'{slot}.bin')!=author['actions'][slot]['body_sha256']:raise ValueError('Accepted actual native/body clips differ')
            for r in records:
                if sha(r['image'])!=r['sha256']:raise ValueError('Raw render changed')
                if mode=='source'and r['actual_evaluated_prefix_once_error_native']>.003:raise ValueError('Actual source hidden-root/size once proof differs')
            variants=[('resource',1)]
            if slot=='FALL_AERIAL'and a.fall_loop_cycles:variants.append(('repeated',a.fall_loop_cycles))
            for variant,cycles in variants:
                visible=records[:-1]if row['loop']else records;total=end*cycles/rate+(0 if row['loop']else 1);timeline=[(r,cycle,(cycle*end+r['source_frame'])/rate)for cycle in range(cycles)for r in visible];boundaries=[round(t*100/60)for r,cycle,t in timeline]+[round(total*100/60)];durations=[(b-a)*10 for a,b in zip(boundaries,boundaries[1:])]
                if any(d<10 for d in durations)or(slot=='LANDING_HEAVY'and total!=23):raise ValueError('Measured native rate/one-game-terminal timing differs')
                frames=[];frame_receipts=[]
                for(r,cycle,t),duration in zip(timeline,durations):
                    with Image.open(r['image'])as image:picture=image.convert('RGB')
                    canvas=Image.new('RGB',(picture.width,picture.height+106),(17,23,36));canvas.paste(picture,(0,45));draw=ImageDraw.Draw(canvas);title=TITLES[slot]
                    if author['placeholder_Fall_holds']and slot.startswith('FALL'):title+=' [placeholder neutral hold]'
                    draw.text((12,9),'Dr. Mundo | '+title,font=font(17),fill=(240,245,252))
                    if slot=='JUMP_SQUAT':label='Held source3/4 | private launch4 updates | tail5-11 unused'
                    elif slot=='RUN_TURN':label='Pre-callback resource end | detached carrier/travel omitted'
                    elif slot=='LANDING_HEAVY':label='Native0.5 rate |22 +1 terminal GAME ticks'
                    elif slot in('JUMP_B','AIR_JUMP_B'):label='Actual copied Root2+pivot once | world travel omitted'
                    elif variant=='repeated':label=f'Actual8-tick loop x{cycles} | repeated-cycle buzz review'
                    else:label='Actor-only resource study | world/terrain/events omitted'
                    draw.text((8,picture.height+49),label,font=font(12),fill=(180,198,220));draw.text((8,picture.height+70),f'{mode} | animation{r["source_frame"]} | game{t:g} | NOT game footage',font=font(12),fill=(180,198,220));frames.append(canvas);frame_receipts.append(dict(animation_tick=r['source_frame'],game_tick=t,cycle=cycle,duration_ms=duration,raw_image=r['image'],raw_sha256=r['sha256'],unused_squat_tail=slot=='JUMP_SQUAT'and r['source_frame']>=5))
                board=Image.new('RGB',(frames[0].width*min(8,len(frames)),frames[0].height))
                for i in range(min(8,len(frames))):board.paste(frames[round(i*(len(frames)-1)/max(1,min(8,len(frames))-1))],(i*frames[0].width,0))
                palette=board.quantize(colors=224);indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE)for f in frames];path=output/f'drmundo-{slot.lower()}-{mode}{"-cycles"+str(cycles)if variant=="repeated"else""}.gif';indexed[0].save(path,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False);decoded=[];actual_durations=[]
                with Image.open(path)as check:
                    for i in range(check.n_frames):check.seek(i);decoded.append(check.convert('RGB').copy());actual_durations.append(check.info.get('duration',0))
                expected_timeline=[hashlib.sha256(f.convert('RGB').tobytes()).hexdigest()for f,d in zip(indexed,durations)for unused in range(d//10)];actual_timeline=[hashlib.sha256(f.tobytes()).hexdigest()for f,d in zip(decoded,actual_durations)for unused in range(d//10)]
                if expected_timeline!=actual_timeline or sum(actual_durations)!=sum(durations):raise ValueError('Derived indexed GIF timeline differs after decode')
                sheet_path=path.with_suffix('.raw-all-frames.png');decoded_sheet_path=path.with_suffix('.decoded-all-frames.png');starts=[];elapsed=0
                for duration in actual_durations:starts.append(elapsed);elapsed+=duration
                frame_sheet(frames,[f'anim{r["animation_tick"]} game{r["game_tick"]:g}'for r in frame_receipts],sheet_path)
                frame_sheet(decoded,[f'{i}: {start}ms +{duration}ms'for i,(start,duration)in enumerate(zip(starts,actual_durations))],decoded_sheet_path)
                receipt=dict(slot=slot,mode=mode,variant=variant,source_sha256=source_hash,raw_manifest=str(raw_path),raw_manifest_sha256=raw_hash,native_phase_sha256=sha(a.native_phase),source_geometry_audit_sha256=sha(a.audit),native_rate=rate,resource_duration_ticks=end,total_game_ticks=total,finite_terminal_GAME_ticks=0 if row['loop']else 1,cycles=cycles,loop_endpoint_proof_sample_not_held=bool(row['loop']),frames=frame_receipts,actual_encoded_frame_count=len(decoded),actual_encoded_durations_ms=actual_durations,actual_encoded_duration_ms=sum(actual_durations),expected_seconds=total/60,gif_path=str(path),gif_sha256=sha(path),raw_all_frames_sheet=str(sheet_path),raw_all_frames_sheet_sha256=sha(sheet_path),decoded_all_frames_sheet=str(decoded_sheet_path),decoded_all_frames_sheet_sha256=sha(decoded_sheet_path),decoded_frame_start_ms=starts,indexed_palette_timeline_exact_after_decoding=True,raw_png_color_quantization_to224_palette=True,no_raw_png_to_GIF_pixel_equivalence_claim=True,source_fps=60,squat_full_resource_tail5_to11_unused=slot=='JUMP_SQUAT',squat_exact_scheduler_source_cut_not_claimed=slot=='JUMP_SQUAT',run_turn_pre_callback_terminal_not_next_RUN=slot=='RUN_TURN',native_body_sha256=author['actions'][slot]['body_sha256'],native_clip_sha256=author['actions'][slot]['sha256'],native_world_travel_omitted=True,gameplay_verified=False);path.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');outputs.append(receipt)
        if sha(raw_path)!=raw_hash:raise ValueError('Encoder changed raw manifest')
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in author['baseline239_files'].items()):raise ValueError('Encoder changed source/canonical inputs')
    (output/'timed-preview-review.json').write_text(json.dumps(dict(source_sha256=source_hash,outputs=outputs,helper_sha256=sha(__file__),raw_pngs_and_manifests_unchanged=True,source_and_packed_studies_not_game_footage=True),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(gifs=len(outputs),output=str(output),heavy_landing_game_ticks=23)))


if __name__=='__main__':main()
