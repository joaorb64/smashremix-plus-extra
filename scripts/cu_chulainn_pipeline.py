"""Export the owned CuChulainn source using explicit native-compatible helpers.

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
from scripts.cu_chulainn.signature_data import SLOTS

PACKAGE=ROOT/'extra_characters/CuChulainn'
OUTPUTS=('main.bin','character.bin','spear.bin','moves_data.asm','main_reqlist.txt','character_reqlist.txt',
    'cu_chulainn.blend','animation_sources.json','source-provenance.json','source-manifest.json',
    *('animations/'+slot+'.bin' for slot in ('IDLE',*SLOTS)))


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def install(staged,package):
    report=json.loads((staged/'report.json').read_text())
    if set(report['files'])!=set(OUTPUTS):raise ValueError('Incomplete CuChulainn export set')
    for name,record in report['files'].items():
        path=staged/name
        if not path.is_file() or path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
            raise ValueError('CuChulainn export hash mismatch: '+name)
    compact=dict(report)
    if 'model' in report:compact['model']={key:value for key,value in report['model'].items() if key!='packed_triangles'}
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
    ap.add_argument('--source',type=Path,default=PACKAGE/'cu_chulainn.blend')
    ap.add_argument('--stage-only',action='store_true',help='Audit ignored candidate without installing anything')
    ap.add_argument('--install-staged',type=Path,help='Install an already inspected complete ignored stage without re-export')
    ap.add_argument('--timeout',type=int,default=600)
    ap.add_argument('--hurley-backup35',type=Path,help='Exact full original35 backup for reviewed matched42')
    ap.add_argument('--result-output',type=Path,help='Optional external matched42 routine receipt')
    args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run this pipeline through scripts/heavy_resource.py')
    if (PACKAGE/'hurley-source.json').is_file()or(args.install_staged and(args.install_staged/'hurley-source.json').is_file()):
        from scripts.cu_chulainn.hurley_pipeline import run
        return run(args)
    if args.hurley_backup35 or args.result_output:raise ValueError('Matched42 arguments require the reviewed hurley layer')
    if args.install_staged:
        stage=args.install_staged.resolve();allowed=(ROOT/'artifacts/cu_chulainn/exports').resolve()
        if not stage.is_relative_to(allowed) or stage.name!='staged' or args.stage_only:
            raise ValueError('Install only an explicit complete ignored Cu export stage')
        report=json.loads((stage/'report.json').read_text())
        if report.get('signature_moves_implemented_offline') is not True or report['profile_sha256']!=digest(PACKAGE/'profile.json'):
            raise ValueError('Signature stage/native profile contract differs')
        report=install(stage,PACKAGE)
        print(json.dumps(dict(character='CuChulainn',status='reviewed_signature_stage_installed_gameplay_unverified',
            staged=str(stage),source_blend_sha256=report['blend_sha256'],model_bytes=report['model_bytes'])))
        return
    if not args.blender.is_file():raise FileNotFoundError(args.blender)
    resources,native_main,native_model=read_donor(args.rom)
    profile=derive_profile(resources,native_main,native_model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists() and json.loads(profile_path.read_text())!=profile:
        raise ValueError('Native profile changed; do not overwrite an authored skeleton')
    if not profile_path.is_file():raise FileNotFoundError('Preserved authored native profile required')
    run=ROOT/'artifacts/cu_chulainn/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    blend=args.source.resolve()
    if blend!= (PACKAGE/'cu_chulainn.blend').resolve() and not blend.is_relative_to((ROOT/'artifacts/cu_chulainn').resolve()):
        raise ValueError('Noncanonical source candidates must remain in ignored Cu artifacts')
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,command):
        with (run/f'{name}.stdout.log').open('w') as out,(run/f'{name}.stderr.log').open('w') as err:
            subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    if not blend.exists():
        if not args.create_if_missing:raise FileNotFoundError('Create the source once with --create-if-missing')
        step('create',[str(args.blender),'--background','--threads','2','--python-exit-code','1',
                      '--python',str(ROOT/'scripts/cu_chulainn/create_source.py'),'--','--output',str(blend)])
    source_hash=digest(blend)
    staged=run/'staged'
    step('export',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                   '--disable-autoexec','--python',str(ROOT/'scripts/cu_chulainn/export_signatures.py'),'--','--donor-dir',str(donor),
                   '--output-dir',str(staged)])
    if digest(blend)!=source_hash:raise ValueError('Routine export changed authored source')
    report=json.loads((staged/'report.json').read_text())
    if args.stage_only:
        print(json.dumps(dict(character='CuChulainn',status='signature_stage_passed_not_installed',source_blend_sha256=source_hash,
            model_bytes=report['files']['character.bin']['bytes'],staged=str(staged),logs=str(run))))
        return
    report=install(staged,PACKAGE)
    if not (PACKAGE/'portrait.png').is_file() or not (PACKAGE/'stock_icon_0.png').is_file():
        step('identity',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                        '--python',str(ROOT/'scripts/cu_chulainn/render_identity.py'),'--','--evidence-dir',str(run/'identity')])
    print(json.dumps(dict(character='CuChulainn',source_blend_sha256=source_hash,
                         model_bytes=report['files']['character.bin']['bytes'],logs=str(run),
                         status='signature_export_passed_runtime_unverified',signature_spear_chariot='implemented_offline_gameplay_unverified')))


if __name__=='__main__':main()
