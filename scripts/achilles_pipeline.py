"""Create/export Achilles's own native baseline with a rollback-safe matched install."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile,chain
from scripts.blitz_pipeline import install_outputs
PACKAGE=ROOT/'extra_characters/Achilles'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    if not args.create:
        from scripts.achilles.signature_pipeline import run as signature_run
        return signature_run(args)
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Invoke through scripts/heavy_resource.py; do not nest resource wrappers')
    blend=PACKAGE/'achilles.blend'
    if args.create and blend.exists():raise FileExistsError('Preserve the authored Achilles scene')
    if not args.create and not blend.is_file():raise FileNotFoundError('Use --create once for the source mesh fit')
    resources,main,model=read_donor(args.rom);profile=derive_profile(resources,main,model)
    PACKAGE.mkdir(parents=True,exist_ok=True);profile_path=PACKAGE/'profile.json'
    if profile_path.exists():
        if json.loads(profile_path.read_text())!=profile:raise ValueError('Native skeleton profile changed')
    else:profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    folder=ROOT/'artifacts/achilles/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=folder/'donor';donor.mkdir(parents=True);stage=folder/'package';stage.mkdir()
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    if args.create:
        from scripts.achilles.fetch_sources import fetch
        fetch(args.source)
        from scripts.achilles.prepare_textures import prepare
        prepare(args.source,stage/'textures')
        blend_input=folder/'achilles-candidate.blend'
    else:blend_input=blend
    command=[str(args.blender),'--threads','2','--background','--disable-autoexec',
        '--python-exit-code','1','--python',str(ROOT/'scripts/achilles/create_source.py'),'--',
        '--profile',str(profile_path),'--source',str(args.source),'--textures',str(stage/'textures'),'--donor',str(donor),
        '--stage',str(stage),'--blend',str(blend_input)]
    if args.create:command.append('--create')
    with (folder/'blender.stdout.log').open('w') as out,(folder/'blender.stderr.log').open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Achilles create/export failed; logs: {folder}')
    report=json.loads((stage/'model-report.json').read_text())
    for name in ('main','character'):
        data=(stage/f'{name}.bin').read_bytes()
        chain(data,resources[name]['table_head']);chain(data,resources[name]['resource_head'])
        dependencies=['${CHARACTER}' if item==0x14c else f'{item:04X} native donor resource'
                      for item in resources[name]['dependencies']]
        (stage/f'{name}_reqlist.txt').write_text('\n'.join(dependencies+['END OF REQ LIST'])+'\n')
    if report['model_bytes']>256000:raise ValueError('Achilles exceeds working model budget')
    manifest=dict(schema='achilles-source-export-v1',source='gamekorp CC0 warrior OBJ/diffuse plus original spear/shield props',
        source_lock_sha256=sha(ROOT/'scripts/achilles/source-lock.json'),
        blend_sha256=sha(blend_input),profile_sha256=sha(profile_path),
        main_sha256=sha(stage/'main.bin'),character_sha256=sha(stage/'character.bin'),
        triangles=report['triangles'],model_bytes=report['model_bytes'],
        import_report=report['import_report'],
        custom_signature_mechanics_implemented=False,live_gameplay_verified=False)
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json')
    if args.create:
        shutil.copyfile(blend_input,stage/'achilles.blend');expected+=('achilles.blend',)
        expected+=tuple(path.relative_to(stage).as_posix() for path in sorted((stage/'textures').rglob('*')) if path.is_file())
    (stage/'report.json').write_text(json.dumps(dict(files={name:dict(
        sha256=sha(stage/name),bytes=(stage/name).stat().st_size) for name in expected}),indent=2)+'\n')
    install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(**manifest,evidence=str(folder)),indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--source',type=Path,default=ROOT/'artifacts/achilles/source')
    p.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p.add_argument('--create',action='store_true')
    p.add_argument('--source-scene',type=Path,help='Explicit already reviewed signature candidate; routine builds use canonical saved scene')
    p.add_argument('--stage-only',action='store_true',help='Validate ignored complete export without installing')
    p.add_argument('--install-staged',type=Path,help='Validate and install a previously reviewed matched package folder')
    run(p.parse_args())
