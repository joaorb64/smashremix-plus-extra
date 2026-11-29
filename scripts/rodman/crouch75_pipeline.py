"""Canonical75 source export through the existing donor/exporter path.

The explicit source-layer-only CLI supports the first installed repeat before
five production pins exist. It never installs, builds or qualifies anything.
"""
import argparse
from datetime import datetime,timezone
import os
from pathlib import Path
import subprocess
import sys
from scripts.blitz_humanoid.profile import read_donor,derive_profile
from scripts.rodman import crouch75_contract as C

ROOT=C.ROOT;PACKAGE=C.PACKAGE


def backup63(path,proof):
    if path is None:raise ValueError('Actual complete63 predecessor backup required')
    path=Path(path).resolve()
    if not path.is_relative_to((ROOT/'artifacts/rodman').resolve())or C.inventory(path)!=proof['predecessor63_RAW']:
        raise ValueError('Actual original63 scene/image/support backup must remain complete and RAW exact')
    return path


def export_current(blender,rom,backup,source_layer_only=False):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing sole coordinator lease required')
    proof,before=C.S.guard(PACKAGE)if source_layer_only else C.guard(PACKAGE)
    old_backup=backup63(backup,proof)
    if not Path(blender).is_file():raise FileNotFoundError(blender)
    resources,main,model=read_donor(rom)
    if derive_profile(resources,main,model)!=C.read(PACKAGE/'profile.json'):
        raise ValueError('Actual locked native26 profile changed')
    folder=ROOT/'artifacts/rodman/exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True,exist_ok=False);donor=folder/'donor';donor.mkdir()
    (donor/'main.bin').write_bytes(main);(donor/'character.bin').write_bytes(model)
    helper=ROOT/'scripts/rodman/export_crouch_kit.py'
    if C.sha(helper)!=C.SOURCE_EXPORT_HELPER:raise ValueError('Actual frozen source29 exporter changed')
    exported=folder/'actual-canonical-source-export'
    command=[str(blender),'--background','--threads','2','--disable-autoexec','--python-exit-code','1','--python',str(helper),
        '--','--package',str(PACKAGE),'--donor',str(donor),'--output',str(exported),'--canonical']
    env=dict(os.environ,PYTHONUNBUFFERED='1',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0)
    with(folder/'source-export.stdout.log').open('w')as stdout,(folder/'source-export.stderr.log').open('w')as stderr:
        child=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,env=env,timeout=900,creationflags=flags)
    if child.returncode:raise RuntimeError('Actual canonical75 source export failed; preserve '+str(folder))
    receipt=exported/'crouch-export.json';C.verify_source(receipt,proof,before,canonical=True)
    stage=exported/'package'
    if C.inventory(stage)!=before or C.inventory(PACKAGE)!=before:
        raise ValueError('Actual first/current/repeated source75 RAW differs')
    report=dict(schema='rodman-current75-canonical-source-stage-v1',pass_all=True,routine_canonical_only=True,
        source_layer_only=source_layer_only,source_authority=str((PACKAGE/'rodman.blend').resolve()),
        actual_export_command=command,actual_export_exit_code=child.returncode,actual_export_helper_sha256=C.sha(helper),
        actual_source_reexport=str(receipt.resolve()),actual_source_reexport_sha256=C.sha(receipt),
        source_sha256=C.SOURCE,source_Actions=29,native_clips=20,resources=23,all75_RAW=before,
        stage=str(stage.resolve()),original63_backup=str(old_backup),installed=False,qualified=False,live_gameplay_verified=False)
    path=folder/'canonical-source-stage.json';path.write_bytes(C.encode(report))
    return dict(report,stage_report=str(path.resolve()))


def run(args):
    if any(getattr(args,n,False)for n in('create','author_signatures'))or any(getattr(args,n,None)is not None for n in('kit_study','kit_native_proof','tilt_install_staged')):
        raise ValueError('Production75 rejects older author/study/proof/install overrides')
    result=export_current(args.blender,args.rom,getattr(args,'crouch_backup63',None)or getattr(args,'tilt_backup63',None))
    print(C.encode(result).decode(),flush=True);return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--blender',type=Path,required=True)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--backup63',type=Path,required=True)
    p.add_argument('--source-layer-only',action='store_true');a=p.parse_args()
    print(C.encode(export_current(a.blender,a.rom,a.backup63,a.source_layer_only)).decode(),flush=True)


if __name__=='__main__':main()
