"""Prepare/export Scorpion's own matched native baseline without dependencies."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile,chain
from scripts.blitz_pipeline import install_outputs

PACKAGE=ROOT/'extra_characters/Scorpion'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Invoke through heavy_resource.py')
    source=args.blend.resolve()
    if not args.create_proxy and not source.is_file():
        raise FileNotFoundError('Create the explicit proxy once or supply the authored source')
    resources,main,model=read_donor(args.rom)
    profile=derive_profile(resources,main,model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists():
        if json.loads(profile_path.read_text())!=profile: raise ValueError('Native profile changed')
    else: profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    run_dir=ROOT/'artifacts/scorpion/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run_dir/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    stage=run_dir/'package';stage.mkdir()
    command=[str(args.blender),'--threads','2','--background','--disable-autoexec',
             '--python-exit-code','1','--python',str(ROOT/'scripts/scorpion/create_source.py'),'--',
             '--profile',str(profile_path),'--donor-dir',str(donor),'--output-dir',str(stage),
             '--blend',str(source)]
    if args.create_proxy: command.append('--create-proxy')
    with (run_dir/'blender.stdout.log').open('w') as out,(run_dir/'blender.stderr.log').open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if completed.returncode: raise RuntimeError(f'Blender failed; logs: {run_dir}')
    report=json.loads((stage/'model-report.json').read_text())
    for name in ('main','character'):
        generated=(stage/f'{name}.bin').read_bytes()
        chain(generated,resources[name]['table_head']);chain(generated,resources[name]['resource_head'])
    if (stage/'character.bin').stat().st_size>=0x3fffc: raise ValueError('Model exceeds resource limit')
    # Install the pair, lists, and source identity through the existing generic
    # rollback-safe installer, always supplying Scorpion's explicit destination.
    for name in ('main','character'):
        dependencies=['${CHARACTER}' if item==0x14c else f'{item:04X} native donor resource'
                      for item in resources[name]['dependencies']]
        (stage/f'{name}_reqlist.txt').write_text('\n'.join(dependencies+['END OF REQ LIST'])+'\n')
    manifest=dict(schema='scorpion-spear-source-export-v2',source='original procedural proxy with authored spear Actions and projectile geometry',
                  blend_sha256=sha(source),profile_sha256=sha(profile_path),
                  main_sha256=sha(stage/'main.bin'),character_sha256=sha(stage/'character.bin'),
                  donor_main_sha256=hashlib.sha256(main).hexdigest(),
                  donor_character_sha256=hashlib.sha256(model).hexdigest(),
                  triangles=report['triangles'],model_bytes=report['model_bytes'],
                  custom_spear_implemented=True,live_gameplay_verified=False,
                  bindings_sha256=sha(PACKAGE/'animation_sources.json'),
                  animations={name:dict(sha256=sha(stage/'animations'/f'{name}.bin'),duration_ticks=value['duration_ticks'],markers=value['markers'])
                              for name,value in report['animations'].items()},
                  moves_sha256=sha(stage/'moves_data.asm'),projectile_data_sha256=sha(stage/'projectile_data.asm'),
                  runtime_sha256=sha(PACKAGE/'ScorpionSpear.asm'),config_sha256=sha(PACKAGE/'config.yaml'),
                  audio_sources_sha256=sha(PACKAGE/'audio_sources.json'),voice_sha256=sha(PACKAGE/'sounds/get_over_here.wav'))
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json',
              'moves_data.asm','projectile_data.asm','animations/NSP_GROUND.bin','animations/NSP_AIR.bin')
    if args.install_source:
        shutil.copyfile(source,stage/'scorpion.blend');expected+=('scorpion.blend',)
    (stage/'report.json').write_text(json.dumps(dict(files={name:dict(
        sha256=sha(stage/name),bytes=(stage/name).stat().st_size) for name in expected}),indent=2)+'\n')
    install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(**manifest,evidence=str(run_dir)),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p.add_argument('--create-proxy',action='store_true')
    p.add_argument('--blend',type=Path,default=PACKAGE/'scorpion.blend')
    p.add_argument('--install-source',action='store_true')
    run(p.parse_args())
