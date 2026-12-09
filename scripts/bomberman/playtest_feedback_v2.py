"""Matched, guarded gameplay-feedback layer over the preserved owned56 source.

The body/rig and untouched packets stay exact. Changed packets must replay from
the saved new Actions; runtime, move and prop changes have explicit recipes.
"""
from pathlib import Path
import argparse,base64,hashlib,json,os,re,shutil,subprocess,sys
import yaml

ROOT=Path(__file__).resolve().parents[2]
SCHEMA='bomberman-playtest-feedback-package-v2'
PROFILE='feedback_source/profile.json'
SCENE='feedback_source/bomberman-playtest-feedback-v2.blend'
SIZZLE='sounds/fuse_sizzle.aifc'
SLOTS=('JAB1','JAB2','JAB3','FTILT','FSMASH','JUMP_SQUAT','JUMP','JUMP_AERIAL','FALL','LAND','NSP_GROUND','NSP_AIR')
CHANGED={*(f'animations/{s}.bin'for s in SLOTS),'animation_sources.json','moves_data.asm',
         'BombermanSpecial.asm','bomb.bin','config.yaml'}

def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(j):return (json.dumps(j,indent=2,allow_nan=False)+'\n').encode()
def files(root):
    root=Path(root).resolve();result={}
    for p in root.rglob('*'):
        if p.is_symlink():raise ValueError('Package link is not supported')
        if p.is_file():result[str(p.relative_to(root)).replace('\\','/')]=p.read_bytes()
    return result
def write(root,name,raw):
    p=Path(root)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
def moves(raw):
    text=raw.decode('utf-8').replace('\r\n','\n')
    for slot in SLOTS[:5]:
        pattern=r'('+slot+r':\n.*?Moveset.HITBOX\([^\n]+)'
        match=re.search(pattern,text,re.S)
        if not match:raise ValueError('Missing punch '+slot)
        old=match[1];new=old.replace(',0,0,0,35,1,1,',',0,0,0,65,1,1,')
        if new==old:raise ValueError('Expected original glove radius35: '+slot)
        text=text[:match.start(1)]+new+text[match.end(1):]
    return text.encode()
def config(raw):
    j=yaml.safe_load(raw)
    assert '7FF2'not in j['sounds'] and j['attributes']['push_range_width']==72.
    j['sounds']['7FF2']='fuse_sizzle'
    j['sounds_special']['7FF2']=dict(sample_rate=16000,fgm_type='VOICE',reverb=0,length=-1,loop=False)
    return yaml.safe_dump(j,sort_keys=False,default_flow_style=None).encode()

def prepare(study,out):
    from scripts.bomberman import owned_captured_source56_v1 as O
    from scripts.bomberman import playtest_runtime_v2 as R
    source=ROOT/'extra_characters/Bomberman';old=dict(O.guard(source)['files'])
    report=json.loads((study/'source.json').read_text());assert report['passed'] and report['actual_Actions']==68
    assert not out.exists();out.mkdir(parents=True)
    for n,b in old.items():write(out,n,b)
    scene=(study/'bomberman-playtest-feedback-v2.blend').read_bytes()
    assert sha(scene)==report['scene_sha256'];write(out,SCENE,scene)
    for slot in SLOTS:
        raw=(study/'animations'/f'{slot}.bin').read_bytes()
        assert sha(raw)==report['clips'][slot]['sha256'];write(out,f'animations/{slot}.bin',raw)
    write(out,'BombermanSpecial.asm',R.runtime(old['BombermanSpecial.asm'].decode()).encode())
    write(out,'bomb.bin',R.bomb(old['bomb.bin']))
    write(out,'moves_data.asm',moves(old['moves_data.asm']))
    write(out,'config.yaml',config(old['config.yaml']));write(out,SIZZLE,R.sizzle())
    sources=json.loads(old['animation_sources.json'])
    for slot in SLOTS:
        row=report['clips'][slot];sources['owned'][slot].update(action=row['action'],
            frames=row['frames'],ticks=row['frames']-1,bytes=row['bytes'],sha256=row['sha256'])
    write(out,'animation_sources.json',encoded(sources))
    profile=dict(schema=SCHEMA,predecessor='owned56 closed280',
        predecessor_inputs_SHA256={n:sha(b)for n,b in old.items()},
        predecessor_text_base64={n:base64.b64encode(old[n]).decode()for n in ('BombermanSpecial.asm','moves_data.asm','config.yaml')},
        original_Actions=report['original_Actions'],asset_sha256=report['asset_sha256'],
        active_scene=SCENE,active_scene_sha256=sha(scene),actual_source_Actions=68,
        changed_slots=SLOTS,clips={s:{k:v for k,v in report['clips'][s].items()if k!='source_values'}for s in SLOTS},
        parent_control_profile=O.PROFILE,reference_gltf_SHA256=report['reference_gltf_sha256'],
        intended_behaviors=dict(neutral_B='26 horizontal /44 upward lob; first stage/fighter/shield impact detonates',
            down_B='180-update timed, kickable bomb; owner cap3 retained',
            prop_scale=[1.45,1.75],blast_scale=1.25,blast_damage=12,impact_damage=1,
            glove_centered_radius=65,fuse_sound='quiet112ms deterministic crackle; nonlooping'),
        recipes_SHA256={n:sha((ROOT/'scripts/bomberman'/n).read_bytes())for n in ('playtest_runtime_v2.py','author_playtest_feedback_v2.py')},
        payload_SHA256={n:sha(b)for n,b in files(out).items()if n!='source-manifest.json'},
        GPU_or_gameplay_accepted=False)
    write(out,PROFILE,encoded(profile))
    manifest=json.loads(old['source-manifest.json'])
    manifest['retained_owned56_source_history']=manifest.pop('owned_captured_tuck_source')
    manifest['active_source_scene']=SCENE;manifest['blend_sha256']=sha(scene)
    manifest['bomb']['predecessor_sha256']=manifest['bomb']['sha256']
    manifest['bomb']['sha256']=sha((out/'bomb.bin').read_bytes())
    fireball=manifest['bomb']['owned_Hero_fireball']
    fireball['predecessor_sha256']=fireball['sha256'];fireball['sha256']=manifest['bomb']['sha256']
    fireball['instance_blast_scale']=1.25;fireball['active_damage_radius']=275
    manifest['bomb']['playtest_map_bounds']=[105,-53,-53,53]
    manifest['playtest_feedback']=dict(schema=SCHEMA,profile=PROFILE,profile_sha256=sha(encoded(profile)),
        active_source_scene=SCENE,actual_source_Actions=68,changed_bound_clips=12,
        recipe='explicit package-only playtest revision; body/Main/rig retained exact',
        GPU_or_gameplay_accepted=False)
    for n in CHANGED|{PROFILE,SCENE,SIZZLE}:manifest['files'][n]=sha((out/n).read_bytes())
    write(out,'source-manifest.json',encoded(manifest));guard(out)
    return out

def guard(source):
    from scripts.bomberman import playtest_runtime_v2 as R
    f=files(source);p=json.loads(f[PROFILE]);assert p['schema']==SCHEMA
    assert tuple(p['changed_slots'])==SLOTS and p['actual_source_Actions']==68
    expected=dict(p['payload_SHA256'])
    # The inherited editor backup is local evidence, never a required Git
    # payload. If present its original hash remains mandatory.
    if 'bomberman.blend1' not in f:expected.pop('bomberman.blend1',None)
    assert {n:sha(b)for n,b in f.items()if n not in (PROFILE,'source-manifest.json')}==expected
    old=p['predecessor_inputs_SHA256']
    assert {n for n in old if n!='source-manifest.json' and
        (n!='bomberman.blend1' or n in f) and sha(f[n])!=old[n]}==CHANGED
    for n,wanted in p['recipes_SHA256'].items():assert sha((ROOT/'scripts/bomberman'/n).read_bytes())==wanted,n
    text={n:base64.b64decode(b,validate=True)for n,b in p['predecessor_text_base64'].items()}
    for n,b in text.items():assert sha(b)==old[n]
    assert f['BombermanSpecial.asm']==R.runtime(text['BombermanSpecial.asm'].decode()).encode()
    assert f['moves_data.asm']==moves(text['moves_data.asm'])
    assert f['config.yaml']==config(text['config.yaml'])
    manifest=json.loads(f['source-manifest.json'])
    assert manifest['playtest_feedback']['profile_sha256']==sha(f[PROFILE])
    assert manifest['active_source_scene']==SCENE and sha(f[SCENE])==p['active_scene_sha256']
    assert all(sha(f[n])==h for n,h in manifest['files'].items())
    assert len([n for n in f if n.startswith('animations/')])==199
    return dict(files=f,profile=p,manifest=manifest)

def export(source,out):
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    checked=guard(source);assert not out.exists();out.mkdir(parents=True)
    from scripts.bomberman import playtest_runtime_v2 as R
    assert R.sizzle()==checked['files'][SIZZLE]
    argv=['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--background','--factory-startup',
        '--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/bomberman/extract_playtest_feedback_v2.py'),
        '--','--source-package',str(source),'--output',str(out/'replay')]
    with(out/'replay.stdout.log').open('wb')as so,(out/'replay.stderr.log').open('wb')as se:
        subprocess.run(argv,cwd=ROOT,stdout=so,stderr=se,check=True)
    stage=out/'Bomberman'
    for n,b in checked['files'].items():write(stage,n,b)
    for slot in SLOTS:
        raw=(out/'replay/animations'/f'{slot}.bin').read_bytes()
        assert raw==checked['files'][f'animations/{slot}.bin'],slot
        write(stage,f'animations/{slot}.bin',raw)
    assert guard(stage)['files']==checked['files']==guard(source)['files']
    result=dict(schema=SCHEMA,passed=True,installed=False,stage=str(stage),replayed_native_packets=12,
        unchanged_native_packets=187,all_original56_Actions_and_body_rig_exact=True,live_verified=False,
        source_SHA256={n:sha(b)for n,b in checked['files'].items()})
    write(out,'export.json',encoded(result));return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--prepare-study',type=Path)
    p.add_argument('--source-package',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    if a.prepare_study:print(prepare(a.prepare_study.resolve(),a.output.resolve()))
    else:print(json.dumps(export(a.source_package.resolve(),a.output.resolve()),indent=2))

if __name__=='__main__':main()
