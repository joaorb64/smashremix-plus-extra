"""Fresh actualowned56 scene model/all56roles/199packets; private only."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import yaml
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.prepare import BASE,PACKAGE,REFERENCE,load_folder
from scripts.bomberman.compatibility import build,build_shield,linear_animation
from scripts.bomberman.moves_captured_tuck_v1 import generate
from scripts.bomberman.captured_tuck_source_contract_v1 import validate_clips,SLOT,FILE_STEM
from scripts.bomberman.lower_grab_linear_v1 import linear_plateau_animation
from scripts.bomberman import captured_tuck_matched_contract_v2 as OWN
import model_files as MF
import jointattrs as JAT

BLENDER='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ensure_support():
    """Recreate ignored native support from the local locked ROM when absent."""
    import export_model as EX
    import new_character as NC
    if not (BASE/'profile.json').exists():
        from scripts.bomberman.prepare import main as prepare
        prepare()
    if not (REFERENCE/'model.gltf').exists():
        EX.main([str(BASE),str(REFERENCE),'--no-preview','--no-animations','--no-reference'])
    original=ROOT/'artifacts/bomberman/native-mario'
    if not (original/'manifest.json').exists():
        donor=ROOT/'artifacts/bomberman/original_native/Bomberman'
        if not (donor/'config.yaml').exists():NC.main(['MARIO',str(donor),'--name','Bomberman'])
        EX.main([str(donor),str(original),'--no-preview','--no-reference'])


def remove_donor_hand_variants(stage):
    f=load_folder(stage);raw=bytearray(f.main);cfg=yaml.safe_load((stage/'config.yaml').read_text())
    ih,eh=[int(v,16)for v in cfg['offsets']['main']]
    mp=f.ptr_main(f.attr+MF.A_MODELPARTS)
    req=(stage/'main_reqlist.txt').read_text().splitlines()
    externals=list(MF.chain(raw,eh));lines=[i for i,s in enumerate(req)if not s.startswith('END OF')]
    removes=set()
    for joint,variants in f.modelparts.items():
        for pair in variants:
            for part in pair:
                removes.update(part['field']+o for o in (0,4,8,12)if part['field']+o in f.main_ext)
        ih=JAT.unlink_internal(raw,ih,mp[1]+4*joint)
        struct.pack_into('>I',raw,mp[1]+4*joint,0)
    drops={lines[externals.index(field)]for field in removes}
    for field in sorted(removes):
        eh=JAT.unlink_internal(raw,eh,field);struct.pack_into('>I',raw,field,0)
    (stage/'main_reqlist.txt').write_text('\n'.join(s for i,s in enumerate(req)if i not in drops)+'\n')
    cfg['offsets']['main']=[f'{ih:04X}',f'{eh:04X}']
    (stage/'config.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False,default_flow_style=None))
    (stage/'main.bin').write_bytes(raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--source-package',type=Path,required=True)
    parser.add_argument('--predecessor-source',type=Path,required=True)
    parser.add_argument('--study',type=Path,required=True)
    parser.add_argument('--packets',type=Path,required=True)
    for name in ('parent-capture','merged-study','cubic-study'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--bomb-profile',choices=('hero',),default='hero')
    args=parser.parse_args();source_package=OWN.chain(args.source_package)
    checked=OWN.guard(source_package,args.parent_capture,args.predecessor_source,args.study,args.packets,args.merged_study,args.cubic_study)
    if source_package!=PACKAGE.resolve() and args.output is None:
        raise ValueError('An external source package requires a fresh uninstalled output')
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use heavy_resource.py')
    def check_originals():
        source=json.loads((source_package/'model_sources.json').read_text())
        for entry in source['contents']:
            relative=entry['path'].split('Nintendo 64 - Bomberman Hero - Characters - Bomberman/',1)[1]
            if sha(source_package/'source'/relative)!=entry['sha256']:
                raise ValueError('Original supplied source changed: '+relative)
        return len(source['contents'])
    original_sources=check_originals()
    for name in ('artifacts/bomberman/native_fit/Bomberman/profile.json','artifacts/bomberman/authoring-reference/model.gltf','artifacts/bomberman/native-mario/manifest.json'):
        if not(ROOT/name).is_file():raise ValueError('Required existing support absent; no regeneration permitted: '+name)
    ensure_support()
    run=OWN.chain(args.output,True)
    if run.is_relative_to(source_package)or source_package.is_relative_to(run)or not run.is_relative_to(ROOT/'artifacts/bomberman'):
        raise ValueError('Fresh private artifact output must be disjoint from source')
    if run.exists():raise ValueError('Fresh export run required')
    stage=run/'Bomberman';work=run/'work';stage.mkdir(parents=True)
    (work/'images').mkdir(parents=True)
    original_ball=Image.open(source_package/'source/Bomberman (Hero 64)/Balls.png').convert('RGBA')
    electric_ball=Image.new('RGBA',(36,34));electric_ball.paste(original_ball,(0,0))
    electric_ball.save(work/'images/electric-ball-padded.png')
    for name in ('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','config.yaml','main.asm'):
        shutil.copyfile(BASE/name,stage/name)
    for path in [*source_package.glob('*.png'),source_package/'presentation_source.json']:
        if path.exists():shutil.copyfile(path,stage/path.name)
    remove_donor_hand_variants(stage)
    source_sha=sha(source_package/OWN.SCENE)
    command=[BLENDER,'--threads','2','--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
             '--python',str(ROOT/'scripts/bomberman/extract_captured_source56_normals_v1.py'),'--','--work',str(work),
             '--blend',str(source_package/OWN.SCENE),'--source-package',str(source_package),'--sprites']
    with (run/'scene.stdout.log').open('w')as out,(run/'scene.stderr.log').open('w')as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err)
    if result.returncode:raise RuntimeError('Scene extraction failed: '+str(run))
    check_originals()
    # Read actual exporter discovery; do not reconstruct palette JSON or images.
    costumes=json.loads((work/'costumes.json').read_bytes())
    actual_body=costumes['materials']['BombermanBody']
    if set(actual_body)!={str(i)for i in range(5)}:raise ValueError('Actual saved scene must discover all five Body costumes')
    palette_rows=[]
    for i in range(1,5):
        relative=f'palettes/suit-c{i}.png'
        path=OWN.chain(actual_body[str(i)]['image'])
        expected=OWN.chain(source_package/relative)
        if path!=expected or path.read_bytes()!=checked['files'][relative]:raise ValueError('Actual scene-relative Body palette differs: '+relative)
        palette_rows.append(dict(costume=i,path=str(path),sha256=sha(path),source_path=relative))
    (run/'palette-discovery.json').write_bytes(OWN.encode(dict(schema='bomberman-root-scene-five-suit-discovery-v1',passed=True,scene=str(source_package/OWN.SCENE),rows=palette_rows,manual_palette_reconstruction=False)))
    command=[sys.executable,str(ROOT/'scripts/ssb64_model/import_fighter.py'),str(stage),str(work),
             '--manifest',str(work/'manifest.json')]
    with (run/'model.stdout.log').open('w')as out,(run/'model.stderr.log').open('w')as err:
        result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err)
    if result.returncode:raise RuntimeError('Native model import failed: '+str(run))
    if not (stage/'character_reqlist.txt').exists():
        (stage/'character_reqlist.txt').write_text('END OF REQ LIST\n')
    compat,reports=build(stage,ROOT/'artifacts/bomberman/native-mario')
    fitted=load_folder(BASE)
    clips=json.loads((work/'owned-actions.json').read_text());owned={};source_mode=validate_clips(clips)
    quarter=json.loads((work/'captured-quarter-local.json').read_bytes())
    if quarter['scene_sha256']!=OWN.SCENE_SHA:raise ValueError('Fresh actual56 quarter subject differs')
    captured=OWN.replay_packet(load_folder(stage),quarter['rows'],checked['merged']['captured_readbacks']['saved56-reload'])
    for slot,clip in clips.items():
        if slot==SLOT:
            raw=captured;filename=FILE_STEM+'.bin'
        else:
            writer=linear_plateau_animation if slot=='GRAB_LOWER_REACH_STUDY_V1'else linear_animation
            raw=writer(fitted,clip['flags'],clip['values'],clip['loop']);filename=slot+'.bin'
        (stage/'animations'/filename).write_bytes(raw)
        owned[slot]=dict(action=clip['action'],frames=clip['frames'],ticks=clip['ticks'],loop=clip['loop'],
                         flags=clip['flags'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        if slot==SLOT:owned[slot]=OWN.packet_metadata(raw)
    shield=build_shield(stage,ROOT/'artifacts/bomberman/native-mario')
    cfg=yaml.safe_load((stage/'config.yaml').read_text());f=load_folder(stage)
    main=bytearray(f.main);eh=int(cfg['offsets']['main'][1],16)
    # This source scene owns its measured collision data through prepare.py,
    # rather than Blender helper meshes. The generic mesh importer clears an
    # absent Hurtboxes collection; restore the complete fitted native array.
    main[f.attr+0x104:f.attr+0x290]=fitted.main[fitted.attr+0x104:fitted.attr+0x290]
    struct.pack_into('>f',main,f.attr+0x74,shield['radius'])
    ext=list(MF.chain(main,eh));req=(stage/'main_reqlist.txt').read_text().splitlines()
    rows=[i for i,s in enumerate(req)if not s.startswith('END OF')]
    for field,target in zip([f.attr+0x2D8]+[f.attr+0x2DC+4*k for k in range(8)],
                            [shield['lookup']]+shield['sectors']):
        struct.pack_into('>H',main,field+2,target//4);req[rows[ext.index(field)]]='${SHIELD_POSE}'
    # Native gait rates derive from the saved source's measured walk cycle.
    for off in (4,8,12):struct.pack_into('>f',main,f.attr+off,float(owned['WALK']['ticks']))
    # Own model-part removal can make the stock palette field the chain head.
    # Keep the pointer graph exact while choosing another existing field as
    # the head, allowing the standard guarded HUD writer to retire that node.
    ih=int(cfg['offsets']['main'][0],16)
    original_internal=MF.chain(main,ih)
    sprite_container=original_internal[f.attr+0x340]
    rotation=dict(old_head=ih,new_head=ih,targets_preserved=True)
    if ih==sprite_container+4:
        order=list(original_internal)
        if len(order)<2:raise ValueError('No alternative native Main relocation head')
        order=order[1:]+order[:1]
        for i,field in enumerate(order):
            struct.pack_into('>H',main,field,order[i+1]//4 if i+1<len(order)else 0xFFFF)
        ih=order[0]
        if MF.chain(main,ih)!=original_internal:raise ValueError('Main chain rotation changed native pointer targets')
        cfg['offsets']['main'][0]=f'{ih:04X}';rotation['new_head']=ih
    from smashremix_extra.character.hud_icons import HudIcons
    icon_check=HudIcons(main,ih,eh,req)
    if not icon_check.ok:raise ValueError('Own HUD inputs cannot be installed: '+icon_check.reason)
    (stage/'main.bin').write_bytes(main);(stage/'main_reqlist.txt').write_text('\n'.join(req)+'\n')
    cfg['shield_pose']=[f"{shield['int_head']:04X}",'3FFFC']
    from scripts.bomberman.runtime.build_bomb import create
    from scripts.bomberman.sprites.make_resource import make
    bomb=create(stage,ROOT/'smashremix/roms/original.z64')
    if args.bomb_profile=='hero':
        from scripts.bomberman.runtime.hero_fireball_v8 import create as create_fireball
        fireball=create_fireball(stage/'bomb.bin',work/'hero-fireball')
        for name in ('bomb.bin','bomb_fx_layout.asm'):
            shutil.copyfile(work/'hero-fireball'/name,stage/name)
        bomb=dict(bomb,owned_Hero_fireball=fireball)

    profile=json.loads((BASE/'profile.json').read_text())
    profile['resource_heads']=dict(main_internal=ih,main_external=eh,character_internal=int(cfg['offsets']['character'][0],16),character_external=int(cfg['offsets']['character'][1],16))
    profile['shield_fit']=shield['fit']
    (stage/'profile.json').write_text(json.dumps(profile,indent=2)+'\n')
    sprites=make(stage/'profile.json',source_package/'source/Bomberman (Hero 64)',stage)
    cfg['files']=[['bomb',bomb['internal_head'],'3FFFC'],['sprites',f"{sprites['internal_head']:04X}",'3FFFC'],'0x129','0x0']
    cfg['tag_team_preloads']=['bomb','sprites','0x129']
    # Standard fighter setup publishes miscellaneous pointers by lookup only.
    # Use the existing structured processor to load these owned roots with Main.
    if cfg.get('extend_main_reqlist',0) != 0:
        raise ValueError('Native base unexpectedly owns extra Main dependency slots')
    requests=(stage/'main_reqlist.txt').read_text().splitlines()
    if sum(line.startswith('END OF') for line in requests)!=1 or any(line.startswith(('${FILE_6}','${FILE_7}')) for line in requests):
        raise ValueError('Expected untouched ordered Main request prefix')
    end=next(i for i,line in enumerate(requests) if line.startswith('END OF'))
    requests[end:end]=['${FILE_6}','${FILE_7}']
    (stage/'main_reqlist.txt').write_bytes(('\n'.join(requests)+'\n').encode('utf-8'))
    cfg['extend_main_reqlist']=2

    # Keep donor actor voice out of Bomberman's presentation pending own audio.
    cfg['attributes']={n:'02B7'for n in ('death_fgm','death_fgm_2','star_ko_fgm','damaged_fgm','attack_sfx_1','attack_sfx_2','attack_sfx_3','heavy_lift_fgm')}
    cfg['results']=dict(name='BOMBERMAN',name_scale=.7,name_x=25,wins_x=174)
    (stage/'config.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False,default_flow_style=None))
    for src,name in [(ROOT/'scripts/bomberman/runtime/BombermanSpecial.asm','BombermanSpecial.asm'),
                     (ROOT/'scripts/bomberman/runtime/BombermanEntrance.asm','BombermanEntrance.asm'),
                     (ROOT/'scripts/bomberman/sprites/BombermanSprites.asm','BombermanSprites.asm')]:shutil.copyfile(src,stage/name)
    if args.bomb_profile=='hero':
        shutil.copyfile(ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm',stage/'BombermanSpecial.asm')
    grab_geometry=json.loads((work/'grab-geometry.json').read_text()) if source_mode=='captured_tuck56' else None
    generate(stage,compat,profile,clips,grab_geometry)
    shutil.copyfile(source_package/'BombermanCaptureAlignment.asm',stage/'BombermanCaptureAlignment.asm')
    if source_mode=='captured_tuck56' and int.from_bytes((stage/'main.bin').read_bytes()[f.attr+0x334:f.attr+0x338],'big')!=28:
        raise ValueError('Actual unchanged captor attachment must remain game28')
    declared_order=list(json.loads((source_package/'animation_sources.json').read_bytes())['owned'])
    if set(declared_order)!=set(owned):raise ValueError('Full56 emitted animation domain differs')
    owned={name:owned[name]for name in declared_order}
    (stage/'animation_sources.json').write_bytes(OWN.encode(dict(owned=owned,compatibility=reports,
         compatibility_note='Mario status-specific rotations, translations fitted to measured Bomberman origins; not Hero animation rips')))
    if sha(source_package/OWN.SCENE)!=source_sha:raise RuntimeError('Source scene changed during export')
    excluded={'resolved-character.bin','bomb-report.json','sprites-layout.json'}
    files={str(p.relative_to(stage)).replace('\\','/'):sha(p)for p in stage.rglob('*')if p.is_file()and p.name not in excluded}
    receipt=dict(schema='bomberman-matched-v1',blend_sha256=source_sha,files=files,owned_clips=len(owned),
                 original_source_files_verified=original_sources,
                 compatibility_clips=len(reports),body_source_triangles=292,static_body_triangles=286,
                 attached_source_triangles=6,bomb=bomb,sprites=sprites,main_chain_normalization=rotation,live_verified=False)
    (stage/'source-manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
    from scripts.bomberman.verify_captured_source56_v1 import verify
    pose_audit=verify(stage,work/'owned-actions.json',source_package/OWN.SCENE)
    (run/'source-packed-audit.json').write_text(json.dumps(pose_audit,indent=2)+'\n')
    check=subprocess.run([sys.executable,str(ROOT/'scripts/bomberman/runtime/audit_pose_contacts.py'),
        '--package',str(stage),'--output',str(run/'pose-contacts.json')],cwd=ROOT,capture_output=True,text=True)
    (run/'pose-contacts.stdout.log').write_text(check.stdout);(run/'pose-contacts.stderr.log').write_text(check.stderr)
    if check.returncode:raise ValueError('Staged contact/grounding gate failed: '+str(run))
    if args.output is not None:
        result=dict(stage=str(stage),installed=False,source_sha256=source_sha,files=len(files),
                    source_mode=source_mode,bomb_profile=args.bomb_profile,own_clips=len(owned))
        (run/'export.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)
        return
    raise ValueError('Private lower source producer never installs')


if __name__=='__main__':main()
