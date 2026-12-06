"""Fit/export the saved Dr.Mundo source with existing native resource helpers."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor,derive_profile,chain
from scripts.blitz_pipeline import install_outputs
PACKAGE=ROOT/'extra_characters/DrMundo'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    if args.create:
        from scripts.drmundo.signature_pipeline import canonical_air_request
        canonical_air_request(PACKAGE,args)
    if not args.create:
        from scripts.drmundo.signature_pipeline import run as signature_run
        return signature_run(args)
    blend=PACKAGE/'drmundo.blend'
    if args.create and blend.exists():raise FileExistsError('Preserve the authored Mundo scene')
    if not args.create and not blend.is_file():raise FileNotFoundError('Use --create once for the source import')
    resources,main,model=read_donor(args.rom);profile=derive_profile(resources,main,model)
    PACKAGE.mkdir(parents=True,exist_ok=True);profile_path=PACKAGE/'profile.json'
    if profile_path.exists():
        if json.loads(profile_path.read_text())!=profile:raise ValueError('Native skeleton profile changed')
    else:profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    folder=ROOT/'artifacts/drmundo/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=folder/'donor';donor.mkdir(parents=True);stage=folder/'package';stage.mkdir()
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    if args.create:
        from scripts.drmundo.fetch_sources import SOURCES
        lock=json.loads((ROOT/'scripts/drmundo/source-lock.json').read_text())['files']
        from PIL import Image
        for name in SOURCES:
            path=args.source/name
            if name.endswith('.png'):
                with Image.open(path) as image:
                    pixels=image.convert('RGBA')
                    identity=hashlib.sha256(pixels.tobytes()).hexdigest()
                    if identity!=lock[name]['rgba_sha256']:raise ValueError(f'Texture source differs: {name}')
            elif sha(path)!=lock[name]['sha256']:raise ValueError(f'Model source differs: {name}')
        completed=subprocess.run([sys.executable,str(ROOT/'scripts/drmundo/prepare_textures.py'),
            '--source',str(args.source),'--output',str(folder/'textures')],cwd=ROOT,
            timeout=60,creationflags=flags,capture_output=True,text=True)
        if completed.returncode:raise RuntimeError(completed.stderr)
        blend_input=folder/'drmundo-candidate.blend'
    else:blend_input=blend
    command=[str(args.blender),'--threads','2','--background','--disable-autoexec',
        '--python-exit-code','1','--python',str(ROOT/'scripts/drmundo/create_source.py'),'--',
        '--profile',str(profile_path),'--source',str(args.source),'--textures',str(folder/'textures'),
        '--donor',str(donor),'--stage',str(stage),'--blend',str(blend_input)]
    if args.create:command.append('--create')
    with (folder/'blender.stdout.log').open('w') as out,(folder/'blender.stderr.log').open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err,timeout=600,creationflags=flags)
    if completed.returncode:raise RuntimeError(f'Mundo import/export failed; logs: {folder}')
    report=json.loads((stage/'model-report.json').read_text())
    for name in ('main','character'):
        payload=(stage/f'{name}.bin').read_bytes()
        chain(payload,resources[name]['table_head']);chain(payload,resources[name]['resource_head'])
        dependencies=['${CHARACTER}' if item==0x14c else f'{item:04X} native donor resource'
                      for item in resources[name]['dependencies']]
        (stage/f'{name}_reqlist.txt').write_text('\n'.join(dependencies+['END OF REQ LIST'])+'\n')
    if (stage/'character.bin').stat().st_size>256000:raise ValueError('Mundo exceeds working model budget')
    manifest=dict(schema='drmundo-source-export-v1',source='Riot League of Legends patch15.8 SKN geometry and diffuse textures',
        source_lock_sha256=sha(ROOT/'scripts/drmundo/source-lock.json'),
        blend_sha256=sha(blend_input),profile_sha256=sha(profile_path),
        main_sha256=sha(stage/'main.bin'),character_sha256=sha(stage/'character.bin'),
        triangles=report['triangles'],model_bytes=report['model_bytes'],
        import_report=report['import_report'],custom_cleaver_implemented=False,
        custom_regeneration_implemented=False,live_gameplay_verified=False)
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=('main.bin','character.bin','main_reqlist.txt','character_reqlist.txt','source-manifest.json')
    if args.create:
        shutil.copyfile(blend_input,stage/'drmundo.blend');expected+=('drmundo.blend',)
    (stage/'report.json').write_text(json.dumps(dict(files={name:dict(
        sha256=sha(stage/name),bytes=(stage/name).stat().st_size) for name in expected}),indent=2)+'\n')
    install_outputs(stage,PACKAGE,expected)
    print(json.dumps(dict(**manifest,evidence=str(folder)),indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--source',type=Path,default=ROOT/'artifacts/drmundo/source')
    p.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    p.add_argument('--create',action='store_true')
    p.add_argument('--author-signatures',action='store_true',help='Add owned Actions to a fresh preserved candidate')
    p.add_argument('--refine-bonesaw',action='store_true',help='Refine only saved ground/air throws in a preserved candidate')
    p.add_argument('--source-blend',type=Path,help='Install an explicitly reviewed classic visual candidate; preserve native motion/mechanics')
    p.add_argument('--stage-only',action='store_true',help='Export/strictly validate a candidate without installation')
    p.add_argument('--install-staged',type=Path,help='Install an explicitly reviewed matched recovery stage')
    p.add_argument('--runtime-reference',type=Path,help='Explicitly qualify recovery runtime using a frozen successful capture')
    p.add_argument('--grab-runtime',type=Path,help='Explicit new grab runtime for the first reviewed matched stage; canonical runtime on repeat')
    p.add_argument('--motion-audit',type=Path,help='Reviewed complete seven-motion geometry receipt for first staging; embedded proof on repeat')
    p.add_argument('--air-evidence',type=Path,help='Complete reviewed air source/native/visual evidence for first staging; embedded canonical proof on repeat')
    p.add_argument('--taunt-evidence',type=Path,help='Exact reviewed quiet-taunt source/geometry/timed proof for first253 stage; canonical embedded proof on repeat')
    p.add_argument('--hud-evidence',type=Path,help='Exact qualified253/source-fit/native320B proof for first source HUD stage')
    p.add_argument('--hud-input',type=Path,help='Exact reviewed source-derived face PNG; canonical hud.png on repeat')
    p.add_argument('--menu-study',type=Path,help='Exact reviewed saved menu source study for first stage only')
    p.add_argument('--menu-native-proof',type=Path,help='Accepted prospective twelve-initializer menu player proof for first stage only')
    p.add_argument('--arrival-study',type=Path,help='Exact reviewed source61 arrival study for first matched stage only')
    p.add_argument('--arrival-native-proof',type=Path,help='Actual reviewed own90/30/Wait unbound lifecycle proof for first stage only')
    args=p.parse_args()
    if args.install_staged:
        import os
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
        if args.source_blend or args.create or args.stage_only or args.author_signatures or args.refine_bonesaw or args.runtime_reference or args.grab_runtime or args.motion_audit or args.air_evidence or args.taunt_evidence or args.hud_evidence or args.hud_input or args.menu_study or args.menu_native_proof or args.arrival_study or args.arrival_native_proof:raise ValueError('Choose export or reviewed install')
        from scripts.drmundo.recovery_stage import validate
        report=validate(args.install_staged);install_outputs(args.install_staged,PACKAGE,tuple(report['files']))
        print(json.dumps(dict(stage=str(args.install_staged),installed=True,files=len(report['files']))))
    else:run(args)
