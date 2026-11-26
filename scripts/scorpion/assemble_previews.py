"""Label verified source/native images and use the existing GIF assembler."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import sha

TITLES={'USP_GROUND':'Scorpion Up B: Teleport Punch','USP_AIR':'Scorpion Up B: Teleport Punch',
        'DSP_GROUND':'Scorpion Down B: Flame Breath','DSP_AIR':'Scorpion Down B: Flame Breath',
        'FALL_SPECIAL':'Scorpion: Helpless fall','LANDING_SPECIAL':'Scorpion: Landing',
        'JAB_1':'Jab 1: Left punch','JAB_2':'Jab 2: Right punch',
        'FTILT_HIGH':'Forward tilt: High roundhouse','FTILT':'Forward tilt: Roundhouse','FTILT_LOW':'Forward tilt: Low roundhouse',
        'UTILT':'Up tilt: Uppercut','DTILT':'Down tilt: Footsweep',
        'FSMASH':'Forward smash: Roundhouse','USMASH':'Up smash: Uppercut','DSMASH':'Down smash: Twin sweep',
        'NAIR':'Neutral air: Scissor kick','FAIR':'Forward air: Flying kick','BAIR':'Back air: Reverse kick','UAIR':'Up air: Rising fist','DAIR':'Down air: Heel kick',
        'LANDING_NAIR':'Landing: Neutral air','LANDING_FAIR':'Landing: Forward air','LANDING_BAIR':'Landing: Back air','LANDING_UAIR':'Landing: Up air','LANDING_DAIR':'Landing: Down air',
        'GRAB':'Grab: Right-hand reach','GRAB_PULL':'Grab: Pull to held pose','THROW_F':'Forward throw: Knee and toss','THROW_B':'Back throw: Turn and toss'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--review-name',default='packed-review');a=p.parse_args();folder=a.output_dir.resolve();manifest=folder/a.review_name/'preview.json';raw=json.loads(manifest.read_text())
    proof=raw['packed_reconstruction']
    if raw['contacts_only'] or not proof or proof['triangles_verified_in_actual_native']!=741 or proof['maximum_actual_native_vertex_error']>.05 or proof['repeated_scrambled_order_error']>1e-5:raise ValueError('Use complete verified packed-body manifest')
    packet=folder/(a.review_name+'-gif-source');packet.mkdir(exist_ok=True);outputs={};font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
    for slot,view in sorted({(r['slot'],r['view']) for r in raw['records']}):
        records=[];sources=[]
        for row in sorted((r for r in raw['records'] if r['slot']==slot and r['view']==view),key=lambda r:r['frame']):
            original=Path(row['path']);image=Image.open(original).convert('RGB');canvas=Image.new('RGB',(image.width,image.height+70),(17,23,36));canvas.paste(image,(0,0));draw=ImageDraw.Draw(canvas)
            variant='Ground' if slot.endswith('GROUND') else 'Air' if slot.endswith('AIR') else ''
            lines=[f'Verified packed body | {variant} {view}',
                'Transport / hide not simulated' if slot.startswith('USP_') else 'Saved flame / proposed puff motion' if slot.startswith('DSP_') else 'Actor only / native victim not shown' if slot in ('GRAB','GRAB_PULL','THROW_F','THROW_B')else 'Original punch/kick animation study' if slot.startswith(('JAB_','FTILT','UTILT','DTILT')) else 'Body only / charge not simulated' if slot.endswith('SMASH') else 'Original combat animation study' if slot in ('NAIR','FAIR','BAIR','UAIR','DAIR') else 'Owned animation / engine travel pending',
                'NOT game footage | 60-tick source, 1x']
            for i,line in enumerate(lines):draw.text((8,image.height+3+21*i),line,font=font,fill=(180,198,220))
            path=packet/original.name;canvas.save(path);record=dict(row,path=str(path),raw_render_path=str(original),raw_render_sha256=sha(original));records.append(record);sources.append(dict(path=str(original),sha256=sha(original),frame=row['frame']))
        derived=packet/f'{slot.lower()}-{view}.json';derived.write_text(json.dumps(dict(records=records,original_render_manifest_sha256=sha(manifest),candidate_sha256=raw['candidate_sha256'],proof=proof),indent=2)+'\n')
        output=folder/(slot.lower()+'-'+view+'-packed.gif')
        command=[sys.executable,str(ROOT/'scripts/make_preview_gif.py'),'--manifest',str(derived),'--clip',slot,'--title',TITLES[slot],'--output',str(output),'--source-fps','60','--speed','1']
        done=subprocess.run(command,capture_output=True,text=True)
        if done.returncode:raise RuntimeError(done.stdout+done.stderr)
        outputs[slot+'_'+view]=dict(path=str(output),sha256=sha(output),source_frames=sources,derived_manifest_sha256=sha(derived),gif_report_sha256=sha(output.with_suffix('.json')))
    hashes={n:sha(ROOT/relative) for n,relative in dict(renderer='scripts/scorpion/render_specials.py',native_pose='scripts/scorpion/native_pose.py',source_contract='scripts/scorpion/source_contract.py',
        profile='extra_characters/Scorpion/profile.json',body='extra_characters/Scorpion/character.bin').items()}
    (folder/(a.review_name+'-verified-gifs.json')).write_text(json.dumps(dict(outputs=outputs,render_manifest_sha256=sha(manifest),native_geometry_proof=proof,
        candidate_sha256=raw['candidate_sha256'],helper_and_body_hashes=hashes,source_fps=60,speed=1,terminal_hold_ms=450,game_footage=False,
        actual_geometry_projection=raw['actual_geometry_projection'],
        body_travel_and_invisibility_not_simulated=True,flame_kinematics_study_not_compiled_weapon_footage=True),indent=2)+'\n')
    print(json.dumps({k:v['path'] for k,v in outputs.items()}))


if __name__=='__main__':main()
