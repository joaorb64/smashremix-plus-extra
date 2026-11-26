"""Export the owned Sub-Zero source using explicit native-compatible helpers.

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
from scripts.subzero.ice_move import OUTPUTS

PACKAGE=ROOT/'extra_characters/SubZero'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def install(staged,package):
    report=json.loads((staged/'report.json').read_text())
    if set(report['files'])!=set(OUTPUTS):raise ValueError('Incomplete Sub-Zero export set')
    for name,record in report['files'].items():
        path=staged/name
        if not path.is_file() or path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
            raise ValueError('Sub-Zero export hash mismatch: '+name)
    originals={name:(package/name).read_bytes() if (package/name).is_file() else None for name in OUTPUTS}
    changed=[]
    temporary_files=[]
    try:
        for name in OUTPUTS:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            descriptor,temporary_name=tempfile.mkstemp(prefix=target.name+'.',suffix='.installing',dir=target.parent)
            temporary=Path(temporary_name);temporary_files.append(temporary)
            with os.fdopen(descriptor,'wb') as stream:stream.write((staged/name).read_bytes())
            os.replace(temporary,target);changed.append(name)
    except BaseException:
        for name in reversed(changed):
            target=package/name
            if originals[name] is None:target.unlink(missing_ok=True)
            else:target.write_bytes(originals[name])
        raise
    finally:
        for temporary in temporary_files:temporary.unlink(missing_ok=True)
    # Preserve per-vertex export evidence in the ignored stage report.
    manifest=dict(report,model={key:value for key,value in report.get('model',{}).items()
                                if key!='packed_triangles'})
    (package/'export-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    ap.add_argument('--blender',type=Path,default=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'))
    ap.add_argument('--create-if-missing',action='store_true',help='Retired: source must be a reviewed actual-mesh scene')
    ap.add_argument('--author-ice-shot',action='store_true',help='Add original cast Actions in a fresh staged source candidate')
    ap.add_argument('--replace-ice-shot',action='store_true',help='Explicitly replace only existing owned ice-shot Actions')
    ap.add_argument('--source-candidate',type=Path,help='Export a separately reviewed fitted source, installing it with the complete matched set')
    ap.add_argument('--timeout',type=int,default=600)
    args=ap.parse_args()
    if args.create_if_missing:
        raise ValueError('Procedural body creation is retired; supply the reviewed actual-MK4 source candidate')
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Run this pipeline through scripts/heavy_resource.py')
    if not args.blender.is_file():raise FileNotFoundError(args.blender)
    resources,native_main,native_model=read_donor(args.rom)
    profile=derive_profile(resources,native_main,native_model)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    profile_path=PACKAGE/'profile.json'
    if profile_path.exists() and json.loads(profile_path.read_text())!=profile:
        raise ValueError('Native profile changed; do not overwrite an authored skeleton')
    profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    run=ROOT/'artifacts/subzero/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    donor=run/'donor';donor.mkdir(parents=True)
    (donor/'main.bin').write_bytes(native_main);(donor/'character.bin').write_bytes(native_model)
    blend=args.source_candidate.resolve() if args.source_candidate else PACKAGE/'subzero.blend'
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0
    def step(name,command):
        with (run/f'{name}.stdout.log').open('w') as out,(run/f'{name}.stderr.log').open('w') as err:
            subprocess.run(command,cwd=ROOT,check=True,timeout=args.timeout,stdout=out,stderr=err,creationflags=flags)
    if not blend.exists():
        raise FileNotFoundError('The reviewed actual-mesh source is required; procedural fallback is disabled')
    if args.author_ice_shot or args.replace_ice_shot:
        shutil.copy2(blend,run/'source-before.blend')
        candidate=run/'authored/subzero-ice-shot.blend'
        step('author',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                      '--python',str(ROOT/'scripts/subzero/author_ice_shot.py'),'--','--output',str(candidate),
                      '--evidence-dir',str(run/'authoring'),*(['--replace-existing'] if args.replace_ice_shot else [])])
        blend=candidate
    source_hash=digest(blend)
    staged=run/'staged'
    step('export',[str(args.blender),'--background','--threads','2',str(blend),'--python-exit-code','1',
                   '--python',str(ROOT/'scripts/subzero/export_package.py'),'--','--donor-dir',str(donor),
                   '--output-dir',str(staged)])
    if digest(blend)!=source_hash:raise ValueError('Routine export changed authored source')
    report=install(staged,PACKAGE)
    print(json.dumps(dict(character='Sub-Zero',source_blend_sha256=source_hash,
                         model_bytes=report['files']['character.bin']['bytes'],logs=str(run),
                         status='export_passed_runtime_unverified',signature_ice_shot='implemented_offline_runtime_unverified')))


if __name__=='__main__':main()
