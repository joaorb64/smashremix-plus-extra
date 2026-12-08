"""V10 matched export plus an explicitly selected, checked Hero audio layer."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import yaml
from scripts.bomberman.prepare import PACKAGE
from scripts.bomberman.audio_contract_v1 import check_source,runtime,marker,INPUTS,SOUND


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-package',type=Path,default=PACKAGE)
    p.add_argument('--output',type=Path)
    p.add_argument('--bomb-profile',choices=('hero',),default='hero')
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing shared heavy lease required')
    source=a.source_package.resolve()
    if source!=PACKAGE.resolve() and a.output is None:
        raise ValueError('External source packages require a fresh uninstalled output')
    old=json.loads((source/'source-manifest.json').read_bytes())
    contract=check_source(source,old)
    if contract is None:raise ValueError('Explicit Hero audio selection required for V11')
    template=(ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes()
    expected=runtime(template)
    if (source/'BombermanSpecial.asm').read_bytes() not in (template,expected):
        raise ValueError('Source runtime has unrelated changes outside the audio profile')
    out=a.output.resolve() if a.output else ROOT/'artifacts/bomberman/audio-exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    if out.exists():raise ValueError('Fresh export directory required')
    command=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export_v10.py'),'--source-package',str(source),'--output',str(out),'--bomb-profile','hero']
    subprocess.run(command,cwd=ROOT,check=True,timeout=1800)
    execution=json.loads((out/'export.json').read_bytes());stage=Path(execution['stage'])
    before=json.loads((stage/'source-manifest.json').read_bytes())
    if (stage/'BombermanSpecial.asm').read_bytes()!=template:raise ValueError('Frozen V10 runtime producer differs')
    cfg=yaml.safe_load((stage/'config.yaml').read_bytes())
    if cfg.get('sounds') or cfg.get('sounds_special'):raise ValueError('Unexpected pre-existing sound mappings')
    cfg['sounds']={'7FF0':SOUND}
    cfg['sounds_special']={'7FF0':dict(sample_rate=16000,fgm_type='VOICE',reverb=0,length=-1,loop=False)}
    (stage/'config.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False,default_flow_style=None),encoding='utf-8')
    (stage/'BombermanSpecial.asm').write_bytes(expected)
    (stage/'audio_source').mkdir()
    for name in INPUTS:shutil.copyfile(source/'audio_source'/name,stage/'audio_source'/name)
    (stage/'sounds').mkdir()
    shutil.copyfile(source/'audio_source'/INPUTS[1],stage/'sounds'/f'{SOUND}.aifc')
    if check_source(source,old)!=contract:raise ValueError('Audio source changed during export')
    protected=[name for name in before['files'] if name not in ('config.yaml','BombermanSpecial.asm')]
    if any(sha(stage/name)!=before['files'][name] for name in protected):raise ValueError('Audio layer changed an unrelated matched output')
    files={name:sha(stage/name) for name in before['files']}
    for name in [*(f'audio_source/{name}' for name in INPUTS),f'sounds/{SOUND}.aifc']:files[name]=sha(stage/name)
    before['files']=files;before['owned_audio']=marker((stage/'audio_source/profile.json').read_bytes())
    (stage/'source-manifest.json').write_bytes((json.dumps(before,indent=2)+'\n').encode('utf-8'))
    if check_source(stage,before) is None:raise ValueError('Exported audio contract not self-contained')
    execution.update(files=len(files),audio_profile=before['owned_audio'],audio_layer_protected_outputs=len(protected),installed=False)
    if a.output is None:
        if set(old['files'])-set(files):raise ValueError('Unexpected obsolete managed audio output requires a scoped migration')
        audio_names=[*(f'audio_source/{name}' for name in INPUTS),f'sounds/{SOUND}.aifc']
        names=[*audio_names,*(name for name in files if name not in audio_names and name not in ('config.yaml','BombermanSpecial.asm')),
               'config.yaml','BombermanSpecial.asm','source-manifest.json']
        if any(not (source/name).resolve().is_relative_to(source) for name in names):
            raise ValueError('Managed export path escaped the selected package')
        backups={name:(source/name).read_bytes() if (source/name).exists() else None for name in names}
        new_directories=[source/name for name in ('audio_source','sounds') if not (source/name).exists()]
        shutil.copytree(source,out/'previous-package')
        for name,data in backups.items():
            if data is not None:
                dest=out/'previous'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        try:
            for name in names:
                dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,dest)
                if sha(dest)!=sha(stage/name):raise ValueError('Installed audio-layer bytes differ')
        except BaseException:
            for name,data in backups.items():
                dest=source/name
                if data is None:
                    if dest.exists() and sha(dest)!=sha(stage/name):raise ValueError('New output changed outside the installation transaction: '+name)
                    dest.unlink(missing_ok=True)
                else:dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            for directory in new_directories:
                if directory.is_dir() and not any(directory.iterdir()):directory.rmdir()
            raise
        execution['installed']=True
    (out/'export.json').write_text(json.dumps(execution,indent=2)+'\n',encoding='utf-8')
    if execution['installed']:
        (ROOT/'artifacts/bomberman/latest-export.json').write_bytes((out/'export.json').read_bytes())
    print(json.dumps(execution),flush=True)


if __name__=='__main__':main()
