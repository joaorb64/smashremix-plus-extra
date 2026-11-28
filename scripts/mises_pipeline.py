"""Export the owned Mises source using explicit native-compatible helpers.

Invoke inside scripts/heavy_resource.py; does not install dependencies.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import read_donor, derive_profile
from scripts.mises.signature_data import SLOTS,IMPLEMENTED
from scripts.mises.source_contract import content_sha,content_bytes

PACKAGE=ROOT/'extra_characters/Mises'
OUTPUTS=('main.bin','character.bin',*(f'animations/{slot}.bin' for slot in SLOTS),
         'moves_data.asm','signature-contract.json','animation_sources.json','mises.blend')


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def install(staged,package):
    report=json.loads((staged/'report.json').read_text())
    if set(report['files'])!=set(OUTPUTS):raise ValueError('Incomplete Mises export set')
    for name,record in report['files'].items():
        path=staged/name
        if (not path.is_file() or path.stat().st_size!=record['stage_bytes'] or digest(path)!=record['stage_sha256']
                or len(content_bytes(path))!=record['bytes'] or content_sha(path)!=record['sha256']):
            raise ValueError('Mises export hash mismatch: '+name)
    if report.get('source_blend_sha256')!=report['files']['mises.blend']['sha256']:
        raise ValueError('Matched Mises source is not the exported scene')
    required_runtime={'main.asm','MisesSpecial.asm','falcon_runtime.asm','config.yaml','signature-source.json'}
    if set(report.get('runtime_sources',{}))!=required_runtime:raise ValueError('Incomplete Mises runtime source identity')
    for name,expected in report['runtime_sources'].items():
        if not (package/name).is_file() or content_sha(package/name)!=expected:raise ValueError('Runtime source changed after export: '+name)
    compact=dict(report);compact['model']={key:value for key,value in report['model'].items() if key!='packed_triangles'}
    payloads={name:(staged/name).read_bytes() for name in OUTPUTS}
    payloads['export-manifest.json']=(json.dumps(compact,indent=2)+'\n').encode()
    originals={name:(package/name).read_bytes() if (package/name).is_file() else None for name in payloads}
    changed=[]
    temporary_files=[]
    try:
        for name,data in payloads.items():
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            descriptor,temporary_name=tempfile.mkstemp(prefix=target.name+'.',suffix='.installing',dir=target.parent)
            temporary=Path(temporary_name);temporary_files.append(temporary)
            with os.fdopen(descriptor,'wb') as stream:stream.write(data)
            os.replace(temporary,target);changed.append(name)
    except BaseException:
        for name in reversed(changed):
            target=package/name
            if originals[name] is None:target.unlink(missing_ok=True)
            else:target.write_bytes(originals[name])
        raise
    finally:
        for temporary in temporary_files:temporary.unlink(missing_ok=True)
    # Keep per-vertex evidence in ignored staging. Commit only compact package
    # statistics and hashes; assets remain exactly the validated export set.
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    ap.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    ap.add_argument('--create-if-missing',action='store_true')
    ap.add_argument('--refresh-identity',action='store_true')
    ap.add_argument('--correct-reviewed-nose',action='store_true',
                    help='One-time guarded edit of the exact reviewed saved scene; never recreates it')
    ap.add_argument('--timeout',type=int,default=600)
    ap.add_argument('--blend',type=Path,default=PACKAGE/'mises.blend')
    ap.add_argument('--bindings',type=Path,default=PACKAGE/'animation_sources.json')
    ap.add_argument('--stage-only',action='store_true',help='Validate a complete candidate without replacing the active package')
    args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run this pipeline through scripts/heavy_resource.py')
    if (PACKAGE/'normal-source.json').is_file():
        from scripts.mises.normal41_pipeline import run as export_current41
        export_current41(args)
        return
    if not args.blender.is_file():raise FileNotFoundError(args.blender)
    resources,native_main,native_model=read_donor(args.rom)
    profile=derive_profile(resources,native_main,native_model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists() and json.loads(profile_path.read_text())!=profile:
        raise ValueError('Native profile changed; do not overwrite an authored skeleton')
    if not profile_path.exists():profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    for name in ('main','character'):
        lines=['${CHARACTER}' if file_id==0x14C else f'{file_id:04X} native donor resource'
               for file_id in resources[name]['dependencies']]
        content='\n'.join([*lines,'END OF REQ LIST'])+'\n'
        req=PACKAGE/f'{name}_reqlist.txt'
        if req.exists() and req.read_text()!=content:
            raise ValueError('Dependencies changed outside matched export: '+str(req))
        if not req.exists():req.write_text(content)
    run=ROOT/'artifacts/mises/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    blend=args.blend.resolve()
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,command):
        with (run/f'{name}.stdout.log').open('w') as out,(run/f'{name}.stderr.log').open('w') as err:
            subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    if not blend.exists():
        if not args.create_if_missing:raise FileNotFoundError('Create the source once with --create-if-missing')
        step('create',[str(args.blender),'--background','--threads','2','--python-exit-code','1',
                      '--python',str(ROOT/'scripts/mises/create_source.py'),'--','--output',str(blend)])
    if args.correct_reviewed_nose:
        step('nose-edit',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                          '--python',str(ROOT/'scripts/mises/edit_saved_nose.py'),'--',
                          '--evidence-dir',str(run/'nose-correction')])
    source_hash=digest(blend)
    staged=run/'staged'
    step('export',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/mises/export_package.py'),'--','--donor-dir',str(donor),
                   '--output-dir',str(staged),'--bindings',str(args.bindings.resolve())])
    if digest(blend)!=source_hash:raise ValueError('Routine export changed authored source')
    report=json.loads((staged/'report.json').read_text())
    if not args.stage_only:report=install(staged,PACKAGE)
    if not args.stage_only and (args.correct_reviewed_nose or args.refresh_identity or not (PACKAGE/'portrait.png').is_file() or not (PACKAGE/'stock_icon_0.png').is_file()):
        step('identity',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                        '--python',str(ROOT/'scripts/mises/render_identity.py'),'--','--evidence-dir',str(run/'identity')])
    print(json.dumps(dict(character='Mises',source_blend_sha256=source_hash,
                         model_bytes=report['files']['character.bin']['bytes'],logs=str(run),
                         stage=str(staged),installed=not args.stage_only,
                         status='signature_export_passed_runtime_unverified',custom_moves=list(IMPLEMENTED))))


if __name__=='__main__':main()
